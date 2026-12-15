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

-- Market Segment Performance

-- Analyze booking performance by market segment
SELECT
	market_segment,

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
        SUM(stayed_value_proxy)
        AS DECIMAL(18, 2)
    ) AS stayed_value_proxy,

    CAST(
        100.0 * SUM(canceled_value_proxy)
        / NULLIF(SUM(booked_value_proxy), 0)
        AS DECIMAL(10, 4)
    ) AS canceled_value_share_pct

FROM dbo.hotel_bookings

GROUP BY market_segment

ORDER BY
    total_bookings DESC,
    market_segment;

-- Distribution Channel Performance
-- Analyze distribution channels overall and by hotel
SELECT
    CASE
        WHEN GROUPING(hotel) = 1 THEN 'All Hotels'
        ELSE hotel
    END AS hotel,

    distribution_channel,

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

FROM dbo.hotel_bookings

GROUP BY GROUPING SETS
(
    (distribution_channel),
    (hotel, distribution_channel)
)

ORDER BY
    GROUPING(hotel) DESC,
    hotel,
    total_bookings DESC,
    distribution_channel;
