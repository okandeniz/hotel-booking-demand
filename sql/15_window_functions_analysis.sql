USE HotelBookingDemand;
GO

-- Monthly Performance, MoM, YoY & Rolling Metrics

-- Aggregate monthly booking performance
WITH monthly_metrics AS
(
	SELECT
		hotel,

		DATEFROMPARTS(
            YEAR(arrival_date),
            MONTH(arrival_date),
            1
        ) AS arrival_month,

		COUNT_BIG(*) AS total_bookings,

        SUM(CAST(is_canceled AS BIGINT))
            AS canceled_bookings,

        AVG(adr_for_analysis) AS average_adr,

        SUM(booked_value_proxy)
            AS booked_value_proxy

	FROM dbo.hotel_bookings

	GROUP BY
		hotel,
		DATEFROMPARTS(
			YEAR(arrival_date),
			MONTH(arrival_date),
			1
		)
),

-- Calculate temporal window metrics
window_metrics AS
(
	SELECT
		*,

		LAG(arrival_month, 1) OVER (
			PARTITION BY hotel
			ORDER BY arrival_month
		) AS previous_month_date,

		LAG(total_bookings, 1) OVER (
            PARTITION BY hotel
            ORDER BY arrival_month
        ) AS previous_month_bookings,

		LAG(arrival_month, 12) OVER (
            PARTITION BY hotel
            ORDER BY arrival_month
        ) AS previous_year_date,

		LAG(total_bookings, 12) OVER (
            PARTITION BY hotel
            ORDER BY arrival_month
        ) AS previous_year_bookings,

		LEAD(total_bookings, 1) OVER (
            PARTITION BY hotel
            ORDER BY arrival_month
        ) AS next_month_bookings,

		SUM(total_bookings) OVER (
			PARTITION BY hotel, YEAR(arrival_month)
			ORDER BY arrival_month
			ROWS BETWEEN UNBOUNDED PRECEDING
				AND CURRENT ROW
		) AS ytd_bookings,

		AVG(total_bookings * 1.0) OVER (
            PARTITION BY hotel
            ORDER BY arrival_month
            ROWS BETWEEN 2 PRECEDING
                AND CURRENT ROW
        ) AS moving_average_3m,

		COUNT(*) OVER (
            PARTITION BY hotel
            ORDER BY arrival_month
            ROWS BETWEEN 2 PRECEDING
                AND CURRENT ROW
        ) AS rolling_month_count,

		LAG(arrival_month, 2) OVER (
            PARTITION BY hotel
            ORDER BY arrival_month
        ) AS two_months_ago


	FROM monthly_metrics
)

SELECT
    hotel,
    arrival_month,
    total_bookings,
    canceled_bookings,

    CAST(
        100.0 * canceled_bookings
        / NULLIF(total_bookings, 0)
        AS DECIMAL(10, 4)
    ) AS cancellation_rate_pct,

    CAST(average_adr AS DECIMAL(12, 2))
        AS average_adr,

    previous_month_bookings,

    CASE
        WHEN previous_month_date =
             DATEADD(MONTH, -1, arrival_month)
        THEN CAST(
            100.0 *
            (total_bookings - previous_month_bookings)
            / NULLIF(previous_month_bookings, 0)
            AS DECIMAL(10, 4)
        )
    END AS mom_growth_pct,

    previous_year_bookings,

    CASE
        WHEN previous_year_date =
             DATEADD(YEAR, -1, arrival_month)
        THEN CAST(
            100.0 *
            (total_bookings - previous_year_bookings)
            / NULLIF(previous_year_bookings, 0)
            AS DECIMAL(10, 4)
        )
    END AS yoy_growth_pct,

    next_month_bookings,

    ytd_bookings,

    CASE
        WHEN rolling_month_count = 3
            AND two_months_ago =
                DATEADD(MONTH, -2, arrival_month)
        THEN CAST(
            moving_average_3m AS DECIMAL(12, 2)
        )
    END AS moving_average_3m,

    CAST(booked_value_proxy AS DECIMAL(18, 2))
        AS booked_value_proxy

FROM window_metrics

ORDER BY
    hotel,
    arrival_month;

-- Ranking & Pareto Analysis

-- Segment Ranking & Cumulative Contribution

-- Aggregate commercial metrics by market segment
WITH segment_metrics AS
(
    SELECT
        hotel,
        market_segment,

        COUNT_BIG(*) AS total_bookings,

        SUM(CAST(is_canceled AS BIGINT))
            AS canceled_bookings,

        SUM(booked_value_proxy)
            AS booked_value_proxy,

        SUM(canceled_value_proxy)
            AS canceled_value_proxy

    FROM dbo.hotel_bookings

    GROUP BY
        hotel,
        market_segment
),

-- Calculate rankings and cumulative contribution
ranked_segments AS
(
    SELECT
        *,

        ROW_NUMBER() OVER (
            PARTITION BY hotel
            ORDER BY
                canceled_value_proxy DESC,
                market_segment
        ) AS row_number_value,

        RANK() OVER (
            PARTITION BY hotel
            ORDER BY canceled_value_proxy DESC
        ) AS rank_value,

        DENSE_RANK() OVER (
            PARTITION BY hotel
            ORDER BY canceled_value_proxy DESC
        ) AS dense_rank_value,

        SUM(canceled_value_proxy) OVER (
            PARTITION BY hotel
        ) AS hotel_canceled_value,

        SUM(canceled_value_proxy) OVER (
            PARTITION BY hotel
            ORDER BY
                canceled_value_proxy DESC,
                market_segment
            ROWS BETWEEN UNBOUNDED PRECEDING
                AND CURRENT ROW
        ) AS cumulative_canceled_value

    FROM segment_metrics
)

SELECT
    hotel,
    market_segment,
    row_number_value,
    rank_value,
    dense_rank_value,
    total_bookings,
    canceled_bookings,

    CAST(
        100.0 * canceled_bookings
        / NULLIF(total_bookings, 0)
        AS DECIMAL(10, 4)
    ) AS cancellation_rate_pct,

    CAST(booked_value_proxy AS DECIMAL(18, 2))
        AS booked_value_proxy,

    CAST(canceled_value_proxy AS DECIMAL(18, 2))
        AS canceled_value_proxy,

    CAST(
        100.0 * canceled_value_proxy
        / NULLIF(hotel_canceled_value, 0)
        AS DECIMAL(10, 4)
    ) AS contribution_pct,

    CAST(
        100.0 * cumulative_canceled_value
        / NULLIF(hotel_canceled_value, 0)
        AS DECIMAL(10, 4)
    ) AS cumulative_contribution_pct

FROM ranked_segments

ORDER BY
    hotel,
    row_number_value;
