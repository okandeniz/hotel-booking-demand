USE HotelBookingDemand;
GO

-- Create a booking-level analytical view
CREATE OR ALTER VIEW dbo.vw_booking_detail
AS

SELECT
	source_row_id,
    hotel,
    is_canceled,
    lead_time,
    lead_time_group,

    arrival_date,
    booking_date,
    expected_checkout_date,
    reservation_status_date,
    arrival_iso_year,
    arrival_iso_week,

    DATEFROMPARTS(
        YEAR(arrival_date),
        MONTH(arrival_date),
        1
    ) AS arrival_month,

    DATEFROMPARTS(
        YEAR(booking_date),
        MONTH(booking_date),
        1
    ) AS booking_month,

    DATEADD(
        DAY,
        -(DATEDIFF(
            DAY,
            CONVERT(DATE, '19000101'),
            arrival_date
        ) % 7),
        arrival_date
    ) AS arrival_week_start,

    country,
    meal,
    market_segment,
    distribution_channel,
    customer_type,
    deposit_type,

    is_repeated_guest,
    previous_cancellations,
    previous_bookings_not_canceled,

    reserved_room_type,
    assigned_room_type,
    booking_changes,
    days_in_waiting_list,

    agent,
    company,

    adults,
    children,
    babies,
    total_guests,

    stays_in_weekend_nights,
    stays_in_week_nights,
    total_nights,

    adr,
    adr_for_analysis,

    booked_value_proxy,
    canceled_value_proxy,
    stayed_value_proxy,

    required_car_parking_spaces,
    total_of_special_requests,
    reservation_status,

    company_missing,
    agent_missing,
    children_missing,
    country_missing,
    negative_adr_flag,
    extreme_adr_flag,
    zero_guests_flag,
    zero_adults_flag,
    zero_nights_flag,
    checkout_date_mismatch_flag

FROM dbo.hotel_bookings;
GO

-- Monthly KPI View

-- Create a monthly hotel performance view
CREATE OR ALTER VIEW dbo.vw_hotel_monthly
AS

SELECT
    hotel,
    arrival_month,

    COUNT_BIG(*) AS total_bookings,

    SUM(CAST(is_canceled AS BIGINT))
        AS canceled_bookings,

    COUNT_BIG(*) - SUM(CAST(is_canceled AS BIGINT))
        AS non_canceled_bookings,

    COUNT_BIG(adr_for_analysis)
        AS valid_adr_count,

    SUM(adr_for_analysis)
        AS adr_sum,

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

FROM dbo.vw_booking_detail

GROUP BY
    hotel,
    arrival_month;
GO

-- Weekly Demand View

-- Create a descriptive weekly arrival-cohort view
CREATE OR ALTER VIEW dbo.vw_hotel_weekly_demand
AS

WITH data_coverage AS
(
    SELECT
        MIN(arrival_date) AS coverage_start,
        MAX(arrival_date) AS coverage_end

    FROM dbo.vw_booking_detail
),

weekly_metrics AS
(
    SELECT
        hotel,
        arrival_iso_year,
        arrival_iso_week,
        arrival_week_start,

        COUNT_BIG(*) AS total_bookings,

        SUM(CAST(is_canceled AS BIGINT))
            AS canceled_bookings,

        COUNT_BIG(*) - SUM(CAST(is_canceled AS BIGINT))
            AS non_canceled_bookings,

        COUNT(DISTINCT arrival_date)
            AS observed_arrival_days,

        COUNT_BIG(adr_for_analysis)
            AS valid_adr_count,

        SUM(adr_for_analysis)
            AS adr_sum,

        COUNT_BIG(booked_value_proxy)
            AS calculable_bookings,

        SUM(booked_value_proxy)
            AS booked_value_proxy,

        SUM(canceled_value_proxy)
            AS canceled_value_proxy,

        SUM(stayed_value_proxy)
            AS stayed_value_proxy

    FROM dbo.vw_booking_detail

    GROUP BY
        hotel,
        arrival_iso_year,
        arrival_iso_week,
        arrival_week_start
)

SELECT
    w.*,

    DATEADD(DAY, 6, w.arrival_week_start)
        AS arrival_week_end,

    CAST(
        CASE
            WHEN w.arrival_week_start < c.coverage_start
                OR DATEADD(DAY, 6, w.arrival_week_start)
                    > c.coverage_end
            THEN 1
            ELSE 0
        END AS BIT
    ) AS partial_week_flag

FROM weekly_metrics AS w

CROSS JOIN data_coverage AS c;
GO

-- Reconcile booking counts and commercial totals
WITH reconciliation AS
(
    SELECT
        'Booking Detail' AS data_source,
        COUNT_BIG(*) AS row_count,
        COUNT_BIG(*) AS total_bookings,
        SUM(CAST(is_canceled AS BIGINT)) AS canceled_bookings,
        SUM(booked_value_proxy) AS booked_value_proxy,
        SUM(canceled_value_proxy) AS canceled_value_proxy,
        SUM(stayed_value_proxy) AS stayed_value_proxy

    FROM dbo.vw_booking_detail

    UNION ALL

    SELECT
        'Monthly View',
        COUNT_BIG(*),
        SUM(total_bookings),
        SUM(canceled_bookings),
        SUM(booked_value_proxy),
        SUM(canceled_value_proxy),
        SUM(stayed_value_proxy)

    FROM dbo.vw_hotel_monthly

    UNION ALL

    SELECT
        'Weekly View',
        COUNT_BIG(*),
        SUM(total_bookings),
        SUM(canceled_bookings),
        SUM(booked_value_proxy),
        SUM(canceled_value_proxy),
        SUM(stayed_value_proxy)

    FROM dbo.vw_hotel_weekly_demand
)

SELECT
    data_source,
    row_count,
    total_bookings,
    canceled_bookings,

    CAST(booked_value_proxy AS DECIMAL(18, 2))
        AS booked_value_proxy,

    CAST(canceled_value_proxy AS DECIMAL(18, 2))
        AS canceled_value_proxy,

    CAST(stayed_value_proxy AS DECIMAL(18, 2))
        AS stayed_value_proxy

FROM reconciliation;


-- Inspect partial weeks
SELECT *
FROM dbo.vw_hotel_weekly_demand
WHERE partial_week_flag = 1
ORDER BY hotel, arrival_week_start;
