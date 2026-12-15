-- Set the project database context
USE HotelBookingDemand;
GO

SET XACT_ABORT ON;
SET ANSI_WARNINGS ON;
SET NOCOUNT ON;

BEGIN TRY

	BEGIN TRANSACTION;

	-- Prevent duplicate data loading
    IF EXISTS (SELECT 1 FROM dbo.hotel_bookings)
    BEGIN
        THROW 50004, 'The analytical table is not empty.', 1;
    END;

    -- Verify the staging row count
    DECLARE @source_rows BIGINT;
    DECLARE @target_rows BIGINT;

    SELECT @source_rows = COUNT_BIG(*)
    FROM stg.hotel_bookings_raw;

    IF @source_rows <> 119390
    BEGIN
        THROW 50005, 'Unexpected staging row count.', 1;
    END;

    -- Load the validated data into the analytical table
    INSERT INTO dbo.hotel_bookings
    (
        hotel,
        is_canceled,
        lead_time,
        arrival_date_year,
        arrival_date_month,
        arrival_date_week_number,
        arrival_date_day_of_month,
        stays_in_weekend_nights,
        stays_in_week_nights,
        adults,
        children,
        babies,
        meal,
        country,
        market_segment,
        distribution_channel,
        is_repeated_guest,
        previous_cancellations,
        previous_bookings_not_canceled,
        reserved_room_type,
        assigned_room_type,
        booking_changes,
        deposit_type,
        agent,
        company,
        days_in_waiting_list,
        customer_type,
        adr,
        required_car_parking_spaces,
        total_of_special_requests,
        reservation_status,
        reservation_status_date,

        -- Cleaning features
        company_missing,
        agent_missing,
        children_missing,
        country_missing,
        negative_adr_flag,
        extreme_adr_flag,
        adr_for_analysis,
        zero_guests_flag,
        zero_adults_flag,
        zero_nights_flag,

        -- Technical identifier
        source_row_id,

        -- Engineered features
        arrival_date,
        booking_date,
        arrival_iso_year,
        arrival_iso_week,
        total_guests,
        total_nights,
        expected_checkout_date,
        checkout_date_mismatch_flag,
        lead_time_group,
        booked_value_proxy,
        canceled_value_proxy,
        stayed_value_proxy
    )

    SELECT
        hotel,
        CONVERT(TINYINT, is_canceled),
        CONVERT(INT, lead_time),
        CONVERT(INT, arrival_date_year),
        arrival_date_month,
        CONVERT(INT, arrival_date_week_number),
        CONVERT(INT, arrival_date_day_of_month),
        CONVERT(INT, stays_in_weekend_nights),
        CONVERT(INT, stays_in_week_nights),
        CONVERT(INT, adults),
        CONVERT(INT, children),
        CONVERT(INT, babies),
        meal,
        country,
        market_segment,
        distribution_channel,
        CONVERT(TINYINT, is_repeated_guest),
        CONVERT(INT, previous_cancellations),
        CONVERT(INT, previous_bookings_not_canceled),
        reserved_room_type,
        assigned_room_type,
        CONVERT(INT, booking_changes),
        deposit_type,
        CONVERT(BIGINT, agent),
        CONVERT(BIGINT, company),
        CONVERT(INT, days_in_waiting_list),
        customer_type,
        CONVERT(FLOAT(53), adr),
        CONVERT(INT, required_car_parking_spaces),
        CONVERT(INT, total_of_special_requests),
        reservation_status,
        CONVERT(DATE, reservation_status_date, 23),

        -- Cleaning features
        CONVERT(TINYINT, company_missing),
        CONVERT(TINYINT, agent_missing),
        CONVERT(TINYINT, children_missing),
        CONVERT(TINYINT, country_missing),
        CONVERT(TINYINT, negative_adr_flag),
        CONVERT(TINYINT, extreme_adr_flag),
        CONVERT(FLOAT(53), adr_for_analysis),
        CONVERT(TINYINT, zero_guests_flag),
        CONVERT(TINYINT, zero_adults_flag),
        CONVERT(TINYINT, zero_nights_flag),

        -- Technical identifier
        CONVERT(BIGINT, source_row_id),

        -- Engineered features
        CONVERT(DATE, arrival_date, 23),
        CONVERT(DATE, booking_date, 23),
        CONVERT(INT, arrival_iso_year),
        CONVERT(INT, arrival_iso_week),
        CONVERT(INT, total_guests),
        CONVERT(INT, total_nights),
        CONVERT(DATE, expected_checkout_date, 23),
        CONVERT(TINYINT, checkout_date_mismatch_flag),
        lead_time_group,
        CONVERT(FLOAT(53), booked_value_proxy),
        CONVERT(FLOAT(53), canceled_value_proxy),
        CONVERT(FLOAT(53), stayed_value_proxy)

    FROM stg.hotel_bookings_raw;

    -- Verify the analytical table row count
    SELECT @target_rows = COUNT_BIG(*)
    FROM dbo.hotel_bookings;

    IF @target_rows <> @source_rows
    BEGIN
        THROW 50006, 'Source and target row counts do not match.', 1;
    END;

    COMMIT TRANSACTION;

    -- Report the loading result
    SELECT
        @source_rows AS source_rows,
        @target_rows AS target_rows,
        @source_rows - @target_rows AS row_difference,
        'Load completed' AS load_status;

END TRY

BEGIN CATCH

    IF XACT_STATE() <> 0
    BEGIN
        ROLLBACK TRANSACTION;
    END;

    THROW;

END CATCH;
GO

-- Inspect the analytical table after loading
SELECT

    COUNT_BIG(*) AS total_bookings,

    COUNT_BIG(DISTINCT source_row_id) AS unique_ids,

    MIN(source_row_id) AS min_source_id,

    MAX(source_row_id) AS max_source_id,

    SUM(CONVERT(BIGINT, is_canceled))
        AS canceled_bookings,

    COUNT_BIG(*) - SUM(CONVERT(BIGINT, is_canceled))
        AS non_canceled_bookings,

    MIN(arrival_date) AS first_arrival_date,

    MAX(arrival_date) AS last_arrival_date

FROM dbo.hotel_bookings;

-- Calculate initial business KPIs
SELECT
    COUNT_BIG(*) AS total_bookings,

    ROUND(
        100.0 * SUM(CONVERT(BIGINT, is_canceled))
        / NULLIF(COUNT_BIG(*), 0),
        4
    ) AS cancellation_rate_pct,

    ROUND(AVG(lead_time * 1.0), 4)
        AS average_lead_time,

    ROUND(AVG(adr_for_analysis), 4)
        AS average_analytical_adr,

    COUNT_BIG(booked_value_proxy)
        AS calculable_bookings,

    ROUND(SUM(booked_value_proxy), 2)
        AS total_booked_value_proxy,

    ROUND(SUM(canceled_value_proxy), 2)
        AS total_canceled_value_proxy,

    ROUND(SUM(stayed_value_proxy), 2)
        AS total_stayed_value_proxy

FROM dbo.hotel_bookings;
