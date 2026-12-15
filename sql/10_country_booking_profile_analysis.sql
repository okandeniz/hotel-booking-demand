USE HotelBookingDemand;
GO

SELECT
	COLUMN_NAME,
    DATA_TYPE
FROM INFORMATION_SCHEMA.COLUMNS
WHERE TABLE_NAME = 'hotel_bookings'
	AND TABLE_SCHEMA = 'dbo'
ORDER BY ORDINAL_POSITION;
GO

--Top 10 Country Performance
-- Analyze the top 10 known country markets

WITH country_metrics AS
(
	SELECT
		country,

		COUNT_BIG(*) AS total_bookings,

		SUM(CAST(is_canceled AS BIGINT))
			AS canceled_bookings,

		AVG(lead_time * 1.0)
            AS average_lead_time,

        AVG(adr_for_analysis)
            AS average_adr,

        AVG(total_nights * 1.0)
            AS average_nights,

        COUNT_BIG(booked_value_proxy)
            AS calculable_bookings,

        SUM(booked_value_proxy)
            AS booked_value_proxy,

        SUM(canceled_value_proxy)
            AS canceled_value_proxy,

        SUM(stayed_value_proxy)
            AS stayed_value_proxy

	FROM dbo.hotel_bookings

	WHERE country_missing = 0

	GROUP BY country
),

overall_metrics AS
(
    SELECT
        COUNT_BIG(*) AS all_bookings
    FROM dbo.hotel_bookings
)

SELECT TOP(10)
    c.country,
    c.total_bookings,

    CAST(
        100.0 * c.total_bookings
        / NULLIF(o.all_bookings, 0)
        AS DECIMAL(10, 4)
    ) AS booking_share_pct,

    c.canceled_bookings,

    CAST(
        100.0 * c.canceled_bookings
        / NULLIF(c.total_bookings, 0)
        AS DECIMAL(10, 4)
    ) AS cancellation_rate_pct,

    CAST(c.average_lead_time AS DECIMAL(10, 2))
        AS average_lead_time,

    CAST(c.average_adr AS DECIMAL(10, 2))
        AS average_adr,

    CAST(c.average_nights AS DECIMAL(10, 2))
        AS average_nights,

    c.calculable_bookings,

    CAST(c.booked_value_proxy AS DECIMAL(18, 2))
        AS booked_value_proxy,

    CAST(c.canceled_value_proxy AS DECIMAL(18, 2))
        AS canceled_value_proxy,

    CAST(c.stayed_value_proxy AS DECIMAL(18, 2))
        AS stayed_value_proxy,

    CAST(
        100.0 * c.canceled_value_proxy
        / NULLIF(c.booked_value_proxy, 0)
        AS DECIMAL(10, 4)
    ) AS canceled_value_share_pct

FROM country_metrics AS c

CROSS JOIN overall_metrics AS o

ORDER BY
    c.total_bookings DESC,
    c.country;

-- Country Information Coverage

-- Measure country information coverage
SELECT
    CASE
        WHEN country_missing = 1 THEN 'Missing'
        ELSE 'Known'
    END AS country_information_status,

    COUNT_BIG(*) AS total_bookings,

    SUM(CAST(is_canceled AS BIGINT))
        AS canceled_bookings,

    CAST(
        100.0 * SUM(CAST(is_canceled AS BIGINT))
        / NULLIF(COUNT_BIG(*), 0)
        AS DECIMAL(10, 4)
    ) AS cancellation_rate_pct,

    CAST(
        SUM(booked_value_proxy)
        AS DECIMAL(18, 2)
    ) AS booked_value_proxy

FROM dbo.hotel_bookings

GROUP BY country_missing

ORDER BY country_missing;

-- Customer Type and Repeated Guest Analysis

-- Analyze booking profiles by customer type
-- and repeated guest status

SELECT
    customer_type,

    CASE
        WHEN is_repeated_guest = 1
            THEN 'Repeated Guest'
        ELSE 'Non-repeated Guest'
    END AS guest_status,

    COUNT_BIG(*) AS total_bookings,

    SUM(CAST(is_canceled AS BIGINT))
        AS canceled_bookings,

    COUNT_BIG(*) - SUM(CAST(is_canceled AS BIGINT))
        AS non_canceled_bookings,

    CAST(
        100.0 * SUM(CAST(is_canceled AS BIGINT))
        / NULLIF(COUNT_BIG(*), 0)
        AS DECIMAL(10, 4)
    ) AS cancellation_rate_pct,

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
    ) AS total_booked_value_proxy,

    CAST(
        SUM(canceled_value_proxy)
        AS DECIMAL(18, 2)
    ) AS total_canceled_value_proxy

FROM dbo.hotel_bookings

GROUP BY
    customer_type,
    is_repeated_guest

ORDER BY
    customer_type,
    is_repeated_guest;
