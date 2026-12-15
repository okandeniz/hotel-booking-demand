USE HotelBookingDemand;
GO

-- Calculate lead time metrics overall and by hotel
WITH lead_time_metrics AS
(
	SELECT
		CASE
			WHEN GROUPING(hotel) = 1 THEN 'All Hotels'
			ELSE hotel
		END AS hotel_scope,

		lead_time_group,

		COUNT_BIG(*) AS total_bookings,

		SUM(CAST(is_canceled AS BIGINT))
            AS canceled_bookings,

		AVG(CAST(is_canceled AS FLOAT))
            AS cancellation_rate,

        AVG(lead_time * 1.0)
            AS average_lead_time,

        AVG(adr_for_analysis)
            AS average_adr,

        COUNT_BIG(booked_value_proxy)
            AS calculable_bookings,

        SUM(booked_value_proxy)
            AS booked_value_proxy,

        SUM(canceled_value_proxy)
            AS canceled_value_proxy,

        SUM(stayed_value_proxy)
            AS stayed_value_proxy

	FROM dbo.hotel_bookings

	GROUP BY GROUPING SETS
	(
		(lead_time_group),
		(hotel, lead_time_group)
	)
),

risk_metrics AS
(
	SELECT
		*,

		MAX(
			CASE
				WHEN lead_time_group = '0-7'
				THEN cancellation_rate
			END
		) OVER (
			PARTITION BY hotel_scope
		) AS reference_rate

	FROM lead_time_metrics
)

SELECT
	hotel_scope,
    lead_time_group,
    total_bookings,
    canceled_bookings,

    total_bookings - canceled_bookings
        AS non_canceled_bookings,

    CAST(
        cancellation_rate * 100.0
        AS DECIMAL(10, 4)
    ) AS cancellation_rate_pct,

    CAST(
        reference_rate * 100.0
        AS DECIMAL(10, 4)
    ) AS reference_rate_pct,

    CAST(
        cancellation_rate / NULLIF(reference_rate, 0)
        AS DECIMAL(10, 4)
    ) AS relative_risk,

    CAST(
        (cancellation_rate - reference_rate) * 100.0
        AS DECIMAL(10, 4)
    ) AS risk_difference_pp,

    CAST(average_lead_time AS DECIMAL(10, 2))
        AS average_lead_time,

    CAST(average_adr AS DECIMAL(10, 2))
        AS average_adr,

    calculable_bookings,

    CAST(booked_value_proxy AS DECIMAL(18, 2))
        AS booked_value_proxy,

    CAST(canceled_value_proxy AS DECIMAL(18, 2))
        AS canceled_value_proxy,

    CAST(stayed_value_proxy AS DECIMAL(18, 2))
        AS stayed_value_proxy,

    CAST(
        100.0 * canceled_value_proxy
        / NULLIF(booked_value_proxy, 0)
        AS DECIMAL(10, 4)
    ) AS canceled_value_share_pct

FROM risk_metrics

ORDER BY
	CASE
        WHEN hotel_scope = 'All Hotels' THEN 0
        ELSE 1
    END,

    hotel_scope,

    CASE lead_time_group
        WHEN '0-7' THEN 1
        WHEN '8-30' THEN 2
        WHEN '31-90' THEN 3
        WHEN '91-180' THEN 4
        WHEN '181+' THEN 5
        ELSE 6
    END;

-- Lead Time Risk by Priority Market Segments

-- Compare lead time risk across priority market segments

SELECT
    market_segment,
    lead_time_group,

    COUNT_BIG(*) AS total_bookings,

    SUM(CAST(is_canceled AS BIGINT))
        AS canceled_bookings,

    CAST(
        AVG(CAST(is_canceled AS FLOAT)) * 100.0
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

WHERE market_segment IN ('Online TA', 'Groups')

GROUP BY
    market_segment,
    lead_time_group

ORDER BY
    market_segment,

    CASE lead_time_group
        WHEN '0-7' THEN 1
        WHEN '8-30' THEN 2
        WHEN '31-90' THEN 3
        WHEN '91-180' THEN 4
        WHEN '181+' THEN 5
        ELSE 6
    END;
