-- Set the project database context
USE HotelBookingDemand;
GO

-- Create the staging schema if it does not exist
IF SCHEMA_ID(N'stg') IS NULL
BEGIN
	EXEC(N'CREATE SCHEMA stg AUTHORIZATION dbo;');
END;
GO

-- Create the staging table
CREATE TABLE stg.hotel_bookings_raw
(
    hotel NVARCHAR(MAX) NULL,
    is_canceled NVARCHAR(MAX) NULL,
    lead_time NVARCHAR(MAX) NULL,
    arrival_date_year NVARCHAR(MAX) NULL,
    arrival_date_month NVARCHAR(MAX) NULL,
    arrival_date_week_number NVARCHAR(MAX) NULL,
    arrival_date_day_of_month NVARCHAR(MAX) NULL,
    stays_in_weekend_nights NVARCHAR(MAX) NULL,
    stays_in_week_nights NVARCHAR(MAX) NULL,
    adults NVARCHAR(MAX) NULL,
    children NVARCHAR(MAX) NULL,
    babies NVARCHAR(MAX) NULL,
    meal NVARCHAR(MAX) NULL,
    country NVARCHAR(MAX) NULL,
    market_segment NVARCHAR(MAX) NULL,
    distribution_channel NVARCHAR(MAX) NULL,
    is_repeated_guest NVARCHAR(MAX) NULL,
    previous_cancellations NVARCHAR(MAX) NULL,
    previous_bookings_not_canceled NVARCHAR(MAX) NULL,
    reserved_room_type NVARCHAR(MAX) NULL,
    assigned_room_type NVARCHAR(MAX) NULL,
    booking_changes NVARCHAR(MAX) NULL,
    deposit_type NVARCHAR(MAX) NULL,
    agent NVARCHAR(MAX) NULL,
    company NVARCHAR(MAX) NULL,
    days_in_waiting_list NVARCHAR(MAX) NULL,
    customer_type NVARCHAR(MAX) NULL,
    adr NVARCHAR(MAX) NULL,
    required_car_parking_spaces NVARCHAR(MAX) NULL,
    total_of_special_requests NVARCHAR(MAX) NULL,
    reservation_status NVARCHAR(MAX) NULL,
    reservation_status_date NVARCHAR(MAX) NULL,

    -- Cleaning features
    company_missing NVARCHAR(MAX) NULL,
    agent_missing NVARCHAR(MAX) NULL,
    children_missing NVARCHAR(MAX) NULL,
    country_missing NVARCHAR(MAX) NULL,
    negative_adr_flag NVARCHAR(MAX) NULL,
    extreme_adr_flag NVARCHAR(MAX) NULL,
    adr_for_analysis NVARCHAR(MAX) NULL,
    zero_guests_flag NVARCHAR(MAX) NULL,
    zero_adults_flag NVARCHAR(MAX) NULL,
    zero_nights_flag NVARCHAR(MAX) NULL,

    -- Technical identifier
    source_row_id NVARCHAR(MAX) NULL,

    -- Engineered features
    arrival_date NVARCHAR(MAX) NULL,
    booking_date NVARCHAR(MAX) NULL,
    arrival_iso_year NVARCHAR(MAX) NULL,
    arrival_iso_week NVARCHAR(MAX) NULL,
    total_guests NVARCHAR(MAX) NULL,
    total_nights NVARCHAR(MAX) NULL,
    expected_checkout_date NVARCHAR(MAX) NULL,
    checkout_date_mismatch_flag NVARCHAR(MAX) NULL,
    lead_time_group NVARCHAR(MAX) NULL,
    booked_value_proxy NVARCHAR(MAX) NULL,
    canceled_value_proxy NVARCHAR(MAX) NULL,
    stayed_value_proxy NVARCHAR(MAX) NULL
);
GO

-- Verify the staging table structure
SELECT
    TABLE_CATALOG AS database_name,
    TABLE_SCHEMA AS schema_name,
    TABLE_NAME AS table_name,
    COUNT(*) AS column_count,
    SUM(
        CASE
            WHEN DATA_TYPE = 'nvarchar'
                AND CHARACTER_MAXIMUM_LENGTH = -1
                AND IS_NULLABLE = 'YES'
            THEN 1
            ELSE 0
        END
    ) AS staging_text_columns
FROM INFORMATION_SCHEMA.COLUMNS
WHERE TABLE_SCHEMA = 'stg'
    AND TABLE_NAME = 'hotel_bookings_raw'
GROUP BY
    TABLE_CATALOG,
    TABLE_SCHEMA,
    TABLE_NAME;
GO

-- Verify the initial row count
SELECT
    COUNT(*) AS row_count
FROM stg.hotel_bookings_raw;
GO
