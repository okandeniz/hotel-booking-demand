USE HotelBookingDemand;
GO

-- ADR Distribution Statistics by Hotel

-- Calculate ADR distribution statistics by hotel
WITH adr_percentiles AS
(
	SELECT
		hotel,
		adr_for_analysis,
		total_nights,
		booked_value_proxy,

		PERCENTILE_CONT(0.10)
            WITHIN GROUP (
                ORDER BY adr_for_analysis
            ) OVER (
                PARTITION BY hotel
            ) AS p10,

		PERCENTILE_CONT(0.25)
            WITHIN GROUP (
                ORDER BY adr_for_analysis
            ) OVER (
                PARTITION BY hotel
            ) AS q1,

        PERCENTILE_CONT(0.50)
            WITHIN GROUP (
                ORDER BY adr_for_analysis
            ) OVER (
                PARTITION BY hotel
            ) AS median_adr,

        PERCENTILE_CONT(0.75)
            WITHIN GROUP (
                ORDER BY adr_for_analysis
            ) OVER (
                PARTITION BY hotel
            ) AS q3,

        PERCENTILE_CONT(0.90)
            WITHIN GROUP (
                ORDER BY adr_for_analysis
            ) OVER (
                PARTITION BY hotel
            ) AS p90,

        PERCENTILE_CONT(0.95)
            WITHIN GROUP (
                ORDER BY adr_for_analysis
            ) OVER (
                PARTITION BY hotel
            ) AS p95,

        PERCENTILE_CONT(0.99)
            WITHIN GROUP (
                ORDER BY adr_for_analysis
            ) OVER (
                PARTITION BY hotel
            ) AS p99

	FROM dbo.hotel_bookings
)

SELECT
    hotel,

    COUNT_BIG(*) AS total_bookings,

    COUNT_BIG(adr_for_analysis)
        AS valid_adr_count,

    COUNT_BIG(*) - COUNT_BIG(adr_for_analysis)
        AS missing_adr_count,

    CAST(MIN(adr_for_analysis) AS DECIMAL(12, 2))
        AS minimum_adr,

    CAST(MAX(adr_for_analysis) AS DECIMAL(12, 2))
        AS maximum_adr,

    CAST(AVG(adr_for_analysis) AS DECIMAL(12, 2))
        AS mean_adr,

    CAST(MAX(median_adr) AS DECIMAL(12, 2))
        AS median_adr,

    CAST(STDEV(adr_for_analysis) AS DECIMAL(12, 2))
        AS std_adr,

    CAST(MAX(p10) AS DECIMAL(12, 2)) AS p10,

    CAST(MAX(q1) AS DECIMAL(12, 2)) AS q1,

    CAST(MAX(q3) AS DECIMAL(12, 2)) AS q3,

    CAST(MAX(p90) AS DECIMAL(12, 2)) AS p90,

    CAST(MAX(p95) AS DECIMAL(12, 2)) AS p95,

    CAST(MAX(p99) AS DECIMAL(12, 2)) AS p99,

    CAST(
        MAX(q3) - MAX(q1)
        AS DECIMAL(12, 2)
    ) AS iqr,

    CAST(
        MAX(q1) - 1.5 * (MAX(q3) - MAX(q1))
        AS DECIMAL(12, 2)
    ) AS lower_iqr_bound,

    CAST(
        MAX(q3) + 1.5 * (MAX(q3) - MAX(q1))
        AS DECIMAL(12, 2)
    ) AS upper_iqr_bound,

    CAST(
        SUM(booked_value_proxy)
        / NULLIF(
            SUM(
                CASE
                    WHEN adr_for_analysis IS NOT NULL
                    THEN CAST(total_nights AS BIGINT)
                END
            ), 0
        )
        AS DECIMAL(12, 2)
    ) AS night_weighted_adr

FROM adr_percentiles

GROUP BY hotel

ORDER BY hotel;

-- Classify ADR observations using hotel-specific IQR bounds
WITH adr_quartiles AS
(
    SELECT
        hotel,
        is_canceled,
        adr_for_analysis,
        booked_value_proxy,
        canceled_value_proxy,
        extreme_adr_flag,

        PERCENTILE_CONT(0.25)
            WITHIN GROUP (
                ORDER BY adr_for_analysis
            ) OVER (
                PARTITION BY hotel
            ) AS q1,

        PERCENTILE_CONT(0.75)
            WITHIN GROUP (
                ORDER BY adr_for_analysis
            ) OVER (
                PARTITION BY hotel
            ) AS q3

    FROM dbo.hotel_bookings
),

adr_bounds AS
(
    SELECT
        *,
        q3 - q1 AS iqr,

        q1 - 1.5 * (q3 - q1)
            AS lower_bound,

        q3 + 1.5 * (q3 - q1)
            AS upper_bound

    FROM adr_quartiles
),

adr_classification AS
(
    SELECT
        *,

        CASE
            WHEN adr_for_analysis IS NULL
                THEN 'Missing ADR'

            WHEN CAST(adr_for_analysis AS DECIMAL(18, 8))
                < CAST(lower_bound AS DECIMAL(18, 8))
                THEN 'Lower Outlier'

            WHEN CAST(adr_for_analysis AS DECIMAL(18, 8))
                > CAST(upper_bound AS DECIMAL(18, 8))
                THEN 'Upper Outlier'

            ELSE 'Within IQR Bounds'
        END AS adr_category

    FROM adr_bounds
)

SELECT
    hotel,
    adr_category,

    COUNT_BIG(*) AS total_bookings,

    CAST(
        100.0 * COUNT_BIG(*)
        / NULLIF(
            SUM(COUNT_BIG(*)) OVER (
                PARTITION BY hotel
            ), 0
        )
        AS DECIMAL(10, 4)
    ) AS booking_share_pct,

    SUM(CAST(is_canceled AS BIGINT))
        AS canceled_bookings,

    CAST(
        AVG(CAST(is_canceled AS FLOAT)) * 100.0
        AS DECIMAL(10, 4)
    ) AS cancellation_rate_pct,

    SUM(
        CAST(
            CASE
                WHEN adr_for_analysis = 0 THEN 1
                ELSE 0
            END AS BIGINT
        )
    ) AS zero_adr_bookings,

    SUM(CAST(extreme_adr_flag AS BIGINT))
        AS extreme_adr_flag_count,

    CAST(
        MIN(adr_for_analysis)
        AS DECIMAL(12, 2)
    ) AS minimum_adr,

    CAST(
        MAX(adr_for_analysis)
        AS DECIMAL(12, 2)
    ) AS maximum_adr,

    CAST(
        AVG(adr_for_analysis)
        AS DECIMAL(12, 2)
    ) AS average_adr,

    COUNT_BIG(booked_value_proxy)
        AS calculable_bookings,

    CAST(
        SUM(booked_value_proxy)
        AS DECIMAL(18, 2)
    ) AS booked_value_proxy,

    CAST(
        SUM(canceled_value_proxy)
        AS DECIMAL(18, 2)
    ) AS canceled_value_proxy

FROM adr_classification

GROUP BY
    hotel,
    adr_category

ORDER BY
    hotel,
    adr_category;

-- Investigate the five highest ADR bookings per hotel

WITH ranked_adr AS
(
    SELECT
        source_row_id,
        hotel,
        arrival_date,
        market_segment,
        distribution_channel,
        customer_type,
        reserved_room_type,
        assigned_room_type,
        is_canceled,
        lead_time,
        adr,
        adr_for_analysis,
        total_nights,
        total_guests,
        booked_value_proxy,
        extreme_adr_flag,

        ROW_NUMBER() OVER (
            PARTITION BY hotel
            ORDER BY
                adr_for_analysis DESC,
                source_row_id
        ) AS adr_rank

    FROM dbo.hotel_bookings

    WHERE adr_for_analysis IS NOT NULL
)

SELECT
    *
FROM ranked_adr
WHERE adr_rank <= 5
ORDER BY
    hotel,
    adr_rank;

-- Investigate floating-point precision at the IQR boundary
WITH adr_quartiles AS
(
    SELECT
        hotel,
        adr_for_analysis,

        PERCENTILE_CONT(0.25)
            WITHIN GROUP (
                ORDER BY adr_for_analysis
            ) OVER (
                PARTITION BY hotel
            ) AS q1,

        PERCENTILE_CONT(0.75)
            WITHIN GROUP (
                ORDER BY adr_for_analysis
            ) OVER (
                PARTITION BY hotel
            ) AS q3

    FROM dbo.hotel_bookings
),

adr_bounds AS
(
    SELECT
        *,
        q1 - 1.5 * (q3 - q1) AS lower_bound

    FROM adr_quartiles
)

SELECT
    hotel,

    CONVERT(VARCHAR(40), MAX(lower_bound), 3)
        AS exact_lower_bound,

    COUNT_BIG(*) AS boundary_bookings,

    SUM(
        CASE
            WHEN adr_for_analysis < lower_bound
            THEN 1
            ELSE 0
        END
    ) AS float_lower_outlier_count,

    SUM(
        CASE
            WHEN CAST(adr_for_analysis AS DECIMAL(18, 8))
                 < CAST(lower_bound AS DECIMAL(18, 8))
            THEN 1
            ELSE 0
        END
    ) AS decimal_lower_outlier_count

FROM adr_bounds

WHERE hotel = 'City Hotel'
    AND CAST(adr_for_analysis AS DECIMAL(18, 8)) = 9

GROUP BY hotel;

-- Analyze cancellation behavior across common ADR bands
WITH price_segments AS
(
    SELECT
        hotel,
        is_canceled,
        adr_for_analysis,
        total_nights,
        lead_time,
        booked_value_proxy,
        canceled_value_proxy,

        CASE
            WHEN adr_for_analysis IS NULL THEN 0
            WHEN adr_for_analysis = 0 THEN 1
            WHEN adr_for_analysis < 50 THEN 2
            WHEN adr_for_analysis < 100 THEN 3
            WHEN adr_for_analysis < 150 THEN 4
            WHEN adr_for_analysis < 200 THEN 5
            ELSE 6
        END AS price_band
    FROM dbo.hotel_bookings
)

SELECT
    hotel,

    CASE price_band
        WHEN 0 THEN 'Missing ADR'
        WHEN 1 THEN 'Zero ADR'
        WHEN 2 THEN '(0, 50)'
        WHEN 3 THEN '[50, 100)'
        WHEN 4 THEN '[100, 150)'
        WHEN 5 THEN '[150, 200)'
        WHEN 6 THEN '[200, +inf)'
    END AS adr_segment,

    COUNT_BIG(*) AS total_bookings,

    CAST(
        100.0 * COUNT_BIG(*)
        / NULLIF(
            SUM(COUNT_BIG(*)) OVER (
                PARTITION BY hotel
            ), 0
        )
        AS DECIMAL(10, 4)
    ) AS booking_share_pct,

    SUM(CAST(is_canceled AS BIGINT))
        AS canceled_bookings,

     CAST(
        AVG(CAST(is_canceled AS FLOAT)) * 100.0
        AS DECIMAL(10, 4)
    ) AS cancellation_rate_pct,

    CAST(
        AVG(adr_for_analysis)
        AS DECIMAL(12, 2)
    ) AS average_adr,

    CAST(
        AVG(total_nights * 1.0)
        AS DECIMAL(10, 2)
    ) AS average_nights,

    CAST(
        AVG(lead_time * 1.0)
        AS DECIMAL(10, 2)
    ) AS average_lead_time,

    COUNT_BIG(booked_value_proxy)
        AS calculable_bookings,

    CAST(
        SUM(booked_value_proxy)
        AS DECIMAL(18, 2)
    ) AS booked_value_proxy,

    CAST(
        SUM(canceled_value_proxy)
        AS DECIMAL(18, 2)
    ) AS canceled_value_proxy,

    CAST(
        100.0 * SUM(canceled_value_proxy)
        / NULLIF(SUM(booked_value_proxy), 0)
        AS DECIMAL(10, 4)
    ) AS canceled_value_share_pct

FROM price_segments

GROUp BY
    hotel,
    price_band

ORDER BY
    hotel,
    price_band;

-- Booking Value & Cancellation Analysis

-- Analyze cancellation risk by booking value segment
WITH value_segments AS
(
    SELECT
        hotel,
        is_canceled,
        adr_for_analysis,
        total_nights,
        lead_time,
        booked_value_proxy,
        canceled_value_proxy,
        stayed_value_proxy,

        CASE
            WHEN booked_value_proxy IS NULL THEN 0
            WHEN booked_value_proxy = 0 THEN 1
            WHEN booked_value_proxy < 100 THEN 2
            WHEN booked_value_proxy < 500 THEN 3
            WHEN booked_value_proxy < 1000 THEN 4
            WHEN booked_value_proxy < 2000 THEN 5
            ELSE 6
        END AS value_band

    FROM dbo.hotel_bookings
)

SELECT
    hotel,

    CASE value_band
        WHEN 0 THEN 'Missing Value'
        WHEN 1 THEN 'Zero Value'
        WHEN 2 THEN 'Very Low'
        WHEN 3 THEN 'Low'
        WHEN 4 THEN 'Medium'
        WHEN 5 THEN 'High'
        WHEN 6 THEN 'Very High'
    END AS booking_value_segment,

    COUNT_BIG(*) AS total_bookings,

    SUM(CAST(is_canceled AS BIGINT))
        AS canceled_bookings,

    CAST(
        AVG(CAST(is_canceled AS FLOAT)) * 100.0
        AS DECIMAL(10, 4)
    ) AS cancellation_rate_pct,

    CAST(
        AVG(adr_for_analysis)
        AS DECIMAL(12, 2)
    ) AS average_adr,

    CAST(
        AVG(total_nights * 1.0)
        AS DECIMAL(10, 2)
    ) AS average_nights,

    CAST(
        AVG(lead_time * 1.0)
        AS DECIMAL(10, 2)
    ) AS average_lead_time,

    COUNT_BIG(booked_value_proxy)
        AS calculable_bookings,

    CAST(
        AVG(booked_value_proxy)
        AS DECIMAL(18, 2)
    ) AS average_booked_value_proxy,

    CAST(
        SUM(booked_value_proxy)
        AS DECIMAL(18, 2)
    ) AS booked_value_proxy,

    CAST(
        SUM(canceled_value_proxy)
        AS DECIMAL(18, 2)
    ) AS canceled_value_proxy,

    CAST(
        SUM(stayed_value_proxy)
        AS DECIMAL(18, 2)
    ) AS stayed_value_proxy,

    CAST(
        100.0 * SUM(canceled_value_proxy)
        / NULLIF(SUM(booked_value_proxy), 0)
        AS DECIMAL(10, 4)
    ) AS canceled_value_share_pct,

    CAST(
        100.0 * SUM(canceled_value_proxy)
        / NULLIF(
            SUM(SUM(canceled_value_proxy)) OVER (
                PARTITION BY hotel
            ), 0
        )
        AS DECIMAL(10, 4)
    ) AS hotel_canceled_value_contribution_pct

FROM value_segments

GROUP BY
    hotel,
    value_band

ORDER BY
    hotel,
    value_band;
