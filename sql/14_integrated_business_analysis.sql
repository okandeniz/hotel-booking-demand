USE HotelBookingDemand;
GO

-- Integrated Risk & Commercial Impact Analysis

-- Calculate benchmark risk by hotel and market segment

WITH segment_benchmark AS
(
	SELECT
		hotel,
		market_segment,
		COUNT_BIG(*) AS segment_bookings,
		AVG(CAST(is_canceled AS FLOAT))
			AS segment_cancellation_rate

	FROM dbo.hotel_bookings

	GROUP BY
		hotel,
		market_segment
),

-- Calculate detailed booking risk profiles
risk_profiles AS
(
	SELECT
		hotel,
        market_segment,
        deposit_type,

        COUNT_BIG(*) AS total_bookings,

        SUM(CAST(is_canceled AS BIGINT))
            AS canceled_bookings,

        AVG(CAST(is_canceled AS FLOAT))
            AS cancellation_rate,

        AVG(lead_time * 1.0)
            AS average_lead_time,

        AVG(adr_for_analysis)
            AS average_adr,

        SUM(booked_value_proxy)
            AS booked_value_proxy,

        SUM(canceled_value_proxy)
            AS canceled_value_proxy

	FROM dbo.hotel_bookings

	GROUP BY
        hotel,
        market_segment,
        deposit_type
)

SELECT
    r.hotel,
    r.market_segment,
    r.deposit_type,
    r.total_bookings,
    r.canceled_bookings,

    CAST(
        r.cancellation_rate * 100.0
        AS DECIMAL(10, 4)
    ) AS cancellation_rate_pct,

    CAST(
        b.segment_cancellation_rate * 100.0
        AS DECIMAL(10, 4)
    ) AS benchmark_rate_pct,

    CAST(
        r.cancellation_rate
        / NULLIF(b.segment_cancellation_rate, 0)
        AS DECIMAL(10, 4)
    ) AS relative_risk,

    CAST(
        (r.cancellation_rate - b.segment_cancellation_rate)
        * 100.0
        AS DECIMAL(10, 4)
    ) AS risk_difference_pp,

    CAST(
        r.average_lead_time AS DECIMAL(10, 2)
    ) AS average_lead_time,

    CAST(
        r.average_adr AS DECIMAL(12, 2)
    ) AS average_adr,

    CAST(
        r.booked_value_proxy AS DECIMAL(18, 2)
    ) AS booked_value_proxy,

    CAST(
        r.canceled_value_proxy AS DECIMAL(18, 2)
    ) AS canceled_value_proxy,

    CAST(
        100.0 * r.canceled_value_proxy
        / NULLIF(r.booked_value_proxy, 0)
        AS DECIMAL(10, 4)
    ) AS canceled_value_share_pct,

    CAST(
        100.0 * r.canceled_value_proxy
        / NULLIF(
            (
                SELECT SUM(canceled_value_proxy)
                FROM dbo.hotel_bookings
            ), 0
        )
        AS DECIMAL(10, 4)
    ) AS overall_canceled_value_contribution_pct

FROM risk_profiles AS r

INNER JOIN segment_benchmark AS b
    ON r.hotel = b.hotel
    AND r.market_segment = b.market_segment

WHERE r.total_bookings >= 100

ORDER BY
    r.canceled_value_proxy DESC,
    r.hotel,
    r.market_segment,
    r.deposit_type;
