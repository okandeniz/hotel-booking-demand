USE HotelBookingDemand;
GO

-- Reconcile missing values in nullable columns
SELECT

	COUNT_BIG(*) - COUNT_BIG(company)
        AS company_nulls,

    COUNT_BIG(*) - COUNT_BIG(agent)
        AS agent_nulls,

    COUNT_BIG(*) - COUNT_BIG(children)
        AS children_nulls,

    COUNT_BIG(*) - COUNT_BIG(total_guests)
        AS total_guests_nulls,

    COUNT_BIG(*) - COUNT_BIG(adr_for_analysis)
        AS analytical_adr_nulls,

    COUNT_BIG(*) - COUNT_BIG(booked_value_proxy)
        AS booked_value_nulls,

    COUNT_BIG(*) - COUNT_BIG(canceled_value_proxy)
        AS canceled_value_nulls,

    COUNT_BIG(*) - COUNT_BIG(stayed_value_proxy)
        AS stayed_value_nulls,

    COUNT_BIG(*) * 8
        - (
            COUNT_BIG(company)
            + COUNT_BIG(agent)
            + COUNT_BIG(children)
            + COUNT_BIG(total_guests)
            + COUNT_BIG(adr_for_analysis)
            + COUNT_BIG(booked_value_proxy)
            + COUNT_BIG(canceled_value_proxy)
            + COUNT_BIG(stayed_value_proxy)
        ) AS total_missing_cells

FROM dbo.hotel_bookings;

SELECT

    hotel,
    COUNT(*) AS booking_count

FROM dbo.hotel_bookings
GROUP BY hotel
HAVING COUNT(*) > 50000;

-- Reconcile original booking patterns
WITH booking_patterns AS
(
    SELECT
        COUNT_BIG(*) AS pattern_count

    FROM dbo.hotel_bookings

    GROUP BY
        hotel COLLATE Latin1_General_100_BIN2,
        is_canceled,
        lead_time,
        arrival_date_year,
        arrival_date_month COLLATE Latin1_General_100_BIN2,
        arrival_date_week_number,
        arrival_date_day_of_month,
        stays_in_weekend_nights,
        stays_in_week_nights,
        adults,
        children,
        babies,
        meal COLLATE Latin1_General_100_BIN2,
        country COLLATE Latin1_General_100_BIN2,
        market_segment COLLATE Latin1_General_100_BIN2,
        distribution_channel COLLATE Latin1_General_100_BIN2,
        is_repeated_guest,
        previous_cancellations,
        previous_bookings_not_canceled,
        reserved_room_type COLLATE Latin1_General_100_BIN2,
        assigned_room_type COLLATE Latin1_General_100_BIN2,
        booking_changes,
        deposit_type COLLATE Latin1_General_100_BIN2,
        agent,
        company,
        days_in_waiting_list,
        customer_type COLLATE Latin1_General_100_BIN2,
        adr,
        required_car_parking_spaces,
        total_of_special_requests,
        reservation_status COLLATE Latin1_General_100_BIN2,
        reservation_status_date,
        country_missing
)

SELECT
    SUM(pattern_count) AS total_records,

    COUNT_BIG(*) AS distinct_patterns,

    COUNT_BIG(
        CASE WHEN pattern_count > 1 THEN 1 END
    ) AS duplicate_groups,

    SUM(
        CASE
            WHEN pattern_count > 1
            THEN pattern_count
            ELSE 0
        END
    ) AS duplicate_group_records,

    SUM(pattern_count - 1) AS duplicate_excess,

    ROUND(
        100.0 * SUM(pattern_count - 1)
        / NULLIF(SUM(pattern_count), 0),
        4
    ) AS duplicate_excess_pct

FROM booking_patterns;

-- Validate row-level booking value formulas
SELECT
    COUNT_BIG(*) AS total_records,

    COUNT_BIG(booked_value_proxy)
        AS calculable_records,

    COUNT_BIG(*) - COUNT_BIG(booked_value_proxy)
        AS non_calculable_records,

    COUNT_BIG(
        CASE
            WHEN adr_for_analysis IS NULL
                AND booked_value_proxy IS NOT NULL
            THEN 1

            WHEN adr_for_analysis IS NOT NULL
                AND (
                    booked_value_proxy IS NULL
                    OR ABS(
                        booked_value_proxy
                        - adr_for_analysis * total_nights
                    ) > 0.00000001
                )
            THEN 1
        END
    ) AS booked_value_errors,

    COUNT_BIG(
        CASE
            WHEN is_canceled = 1
                AND (
                    stayed_value_proxy IS NULL
                    OR stayed_value_proxy <> 0
                )
            THEN 1

            WHEN is_canceled = 1
                AND booked_value_proxy IS NULL
                AND canceled_value_proxy IS NOT NULL
            THEN 1

            WHEN is_canceled = 1
                AND booked_value_proxy IS NOT NULL
                AND (
                    canceled_value_proxy IS NULL
                    OR ABS(
                        canceled_value_proxy
                        - booked_value_proxy
                    ) > 0.00000001
                )
            THEN 1
        END
    ) AS canceled_value_errors,

    COUNT_BIG(
        CASE
            WHEN is_canceled = 0
                AND (
                    canceled_value_proxy IS NULL
                    OR canceled_value_proxy <> 0
                )
            THEN 1

            WHEN is_canceled = 0
                AND booked_value_proxy IS NULL
                AND stayed_value_proxy IS NOT NULL
            THEN 1

            WHEN is_canceled = 0
                AND booked_value_proxy IS NOT NULL
                AND (
                    stayed_value_proxy IS NULL
                    OR ABS(
                        stayed_value_proxy
                        - booked_value_proxy
                    ) > 0.00000001
                )
            THEN 1
        END
    ) AS stayed_value_errors,

    COUNT_BIG(
        CASE
            WHEN booked_value_proxy IS NOT NULL
                AND (
                    canceled_value_proxy IS NULL
                    OR stayed_value_proxy IS NULL
                    OR ABS(
                        booked_value_proxy
                        - canceled_value_proxy
                        - stayed_value_proxy
                    ) > 0.00000001
                )
            THEN 1
        END
    ) AS value_balance_errors

FROM dbo.hotel_bookings;

-- Inspect the preserved negative ADR record
SELECT
    source_row_id,
    hotel,
    is_canceled,
    adr,
    negative_adr_flag,
    adr_for_analysis,
    total_nights,
    booked_value_proxy,
    canceled_value_proxy,
    stayed_value_proxy

FROM dbo.hotel_bookings

WHERE negative_adr_flag = 1;
