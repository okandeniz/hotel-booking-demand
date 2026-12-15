USE HotelBookingDemand;
GO

SELECT
	TOP(10) *
FROM dbo.hotel_bookings;
GO

SELECT
	COLUMN_NAME,
    DATA_TYPE
FROM INFORMATION_SCHEMA.COLUMNS
WHERE TABLE_NAME = 'hotel_bookings'
	AND TABLE_SCHEMA = 'dbo'
ORDER BY ORDINAL_POSITION;
GO

-- Hotel Level KPI Analysis
-- Calculate business KPIs by hotel

WITH hotel_metrics AS
(
	SELECT
		hotel,

        COUNT_BIG(*) AS total_bookings,

		SUM(CAST(is_canceled AS BIGINT))
			AS canceled_bookings,

		COUNT_BIG(*) - SUM(CAST(is_canceled AS BIGINT))
            AS non_canceled_bookings,

		AVG(lead_time * 1.0)
			AS average_lead_time,

		AVG(adr_for_analysis)
            AS average_adr,

		AVG(total_nights * 1.0)
            AS average_nights,

        COUNT_BIG(booked_value_proxy)
            AS calculable_bookings,

        SUM(booked_value_proxy)
            AS total_booked_value,

        SUM(canceled_value_proxy)
            AS total_canceled_value,

        SUM(stayed_value_proxy)
            AS total_stayed_value

	FROM dbo.hotel_bookings

    GROUP BY hotel
),

overall_metrics AS
(
	SELECT
		SUM(total_bookings) AS all_bookings,
        SUM(canceled_bookings) AS all_cancellations
	FROM hotel_metrics
)

SELECT
	h.hotel,
    h.total_bookings,

	CAST(
		100.0 * h.total_bookings
		/ NULLIF(o.all_bookings, 0)
		AS DECIMAL(10, 4)
	) AS booking_share_pct,

	h.canceled_bookings,
    h.non_canceled_bookings,

	CAST(
        100.0 * h.canceled_bookings
        / NULLIF(h.total_bookings, 0)
        AS DECIMAL(10, 4)
    ) AS cancellation_rate_pct,

    CAST(
        100.0 * h.canceled_bookings
        / NULLIF(o.all_cancellations, 0)
        AS DECIMAL(10, 4)
    ) AS cancellation_share_pct,

    CAST(h.average_lead_time AS DECIMAL(10, 2))
        AS average_lead_time,

    CAST(h.average_adr AS DECIMAL(10, 2))
        AS average_adr,

    CAST(h.average_nights AS DECIMAL(10, 2))
        AS average_nights,

    CAST(
        100.0 * h.calculable_bookings
        / NULLIF(h.total_bookings, 0)
        AS DECIMAL(10, 4)
    ) AS value_coverage_pct,

    CAST(h.total_booked_value AS DECIMAL(18, 2))
        AS booked_value_proxy,

    CAST(h.total_canceled_value AS DECIMAL(18, 2))
        AS canceled_value_proxy,

    CAST(h.total_stayed_value AS DECIMAL(18, 2))
        AS stayed_value_proxy,

    CAST(
        100.0 * h.total_canceled_value
        / NULLIF(h.total_booked_value, 0)
        AS DECIMAL(10, 4)
    ) AS canceled_value_share_pct

FROM hotel_metrics AS h

CROSS JOIN overall_metrics AS o

ORDER BY h.total_bookings DESC;

-- Hotel and Cancellation Status Comparison

-- Compare booking behavior by hotel and cancellation status
SELECT
    hotel,

    CASE
        WHEN is_canceled = 1 THEN 'Canceled'
        ELSE 'Non-canceled'
    END AS booking_status,

    COUNT_BIG(*) AS total_bookings,

    CAST(
        AVG(lead_time * 1.0)
        AS DECIMAL(10, 2)
    ) AS average_lead_time,

    CAST(
        AVG(adr_for_analysis)
        AS DECIMAL(10, 2)
    ) AS average_adr,

    CAST(
        AVG(total_nights * 1.0)
        AS DECIMAL(10, 2)
    ) AS average_nights,

    CAST(
        AVG(total_guests * 1.0)
        AS DECIMAL(10, 2)
    ) AS average_guests,

    COUNT_BIG(booked_value_proxy)
        AS calculable_bookings,

    CAST(
        AVG(booked_value_proxy)
        AS DECIMAL(18, 2)
    ) AS average_booked_value_proxy,

    CAST(
        SUM(booked_value_proxy)
        AS DECIMAL(18, 2)
    ) AS total_booked_value_proxy

FROM dbo.hotel_bookings

GROUP BY
    hotel,
    is_canceled

ORDER BY
    hotel,
    is_canceled;
