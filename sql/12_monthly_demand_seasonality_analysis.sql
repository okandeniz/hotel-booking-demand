USE HotelBookingDemand;
GO

-- Monthly Arrival Demand by Hotel

-- Analyze monthly arrival-cohort demand by hotel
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

		AVG(adr_for_analysis)
            AS average_adr,

        AVG(lead_time * 1.0)
            AS average_lead_time,

        SUM(CAST(total_nights AS BIGINT))
            AS total_booked_nights,

        COUNT_BIG(booked_value_proxy)
            AS calculable_bookings,

        SUM(booked_value_proxy)
            AS booked_value_proxy,

        SUM(canceled_value_proxy)
            AS canceled_value_proxy,

        SUM(stayed_value_proxy)
            AS stayed_value_proxy

	FROM dbo.hotel_bookings

	GROUP BY
		hotel,
		DATEFROMPARTS(
			YEAR(arrival_date),
			MONTH(arrival_date),
			1
		)
)

SELECT
	hotel,
	arrival_month,
	total_bookings,
	canceled_bookings,

	total_bookings - canceled_bookings
        AS non_canceled_bookings,

	CAST(
        100.0 * canceled_bookings
        / NULLIF(total_bookings, 0)
        AS DECIMAL(10, 4)
    ) AS cancellation_rate_pct,

	CAST(average_adr AS DECIMAL(10, 2))
        AS average_adr,

    CAST(average_lead_time AS DECIMAL(10, 2))
        AS average_lead_time,

	total_booked_nights,
    calculable_bookings,

    CAST(booked_value_proxy AS DECIMAL(18, 2))
        AS booked_value_proxy,

    CAST(canceled_value_proxy AS DECIMAL(18, 2))
        AS canceled_value_proxy,

    CAST(stayed_value_proxy AS DECIMAL(18, 2))
        AS stayed_value_proxy

FROM monthly_metrics

ORDER BY
	hotel,
	arrival_month;

-- Calendar Month Seasonality

-- Compare calendar-month seasonality
-- using observed monthly cohorts
WITH monthly_metrics AS
(
    SELECT
        hotel,
        YEAR(arrival_date) AS arrival_year,
        MONTH(arrival_date) AS month_number,

        COUNT_BIG(*) AS total_bookings,

        SUM(CAST(is_canceled AS BIGINT))
            AS canceled_bookings,

        COUNT_BIG(adr_for_analysis)
            AS valid_adr_count,

        SUM(adr_for_analysis)
            AS total_adr

    FROM dbo.hotel_bookings

    GROUP BY
        hotel,
        YEAR(arrival_date),
        MONTH(arrival_date)
)

SELECT

    hotel,
    month_number,

    COUNT(*) AS observed_year_months,

    SUM(total_bookings)
        AS total_bookings,

    CAST(
        AVG(total_bookings * 1.0)
        AS DECIMAL(12, 2)
    ) AS average_monthly_bookings,

    SUM(canceled_bookings)
        AS total_canceled_bookings,

    CAST(
        100.0 * SUM(canceled_bookings)
        / NULLIF(SUM(total_bookings), 0)
        AS DECIMAL(10, 4)
    ) AS cancellation_rate_pct,

    CAST(
        SUM(total_adr)
        / NULLIF(SUM(valid_adr_count), 0)
        AS DECIMAL(10, 2)
    ) AS average_adr

FROM monthly_metrics

GROUP BY
    hotel,
    month_number

ORDER BY
    hotel,
    month_number;

-- Monthly Booking Creation and Arrival Demand

-- Compare booking creation and arrival cohorts
WITH booking_monthly AS
(
    SELECT
        DATEFROMPARTS(
            YEAR(booking_date),
            MONTH(booking_date),
            1
        ) AS month_start,

        COUNT_BIG(*) AS created_bookings

    FROM dbo.hotel_bookings

    GROUP BY
        DATEFROMPARTS(
            YEAR(booking_date),
            MONTH(booking_date),
            1
        )
),

arrival_monthly AS
(
    SELECT
        DATEFROMPARTS(
            YEAR(arrival_date),
            MONTH(arrival_date),
            1
        ) AS month_start,

        COUNT_BIG(*) AS arrival_bookings

    FROM dbo.hotel_bookings

    GROUP BY
        DATEFROMPARTS(
            YEAR(arrival_date),
            MONTH(arrival_date),
            1
        )
)

SELECT
    COALESCE(
        b.month_start,
        a.month_start
    ) AS month_start,

    b.created_bookings,
    a.arrival_bookings

FROM booking_monthly AS b

FULL OUTER JOIN arrival_monthly AS a
    ON b.month_start = a.month_start

ORDER BY month_start;
