-- Set the project database context
USE HotelBookingDemand;
GO

-- Prevent accidental table recreation
IF OBJECT_ID(N'dbo.hotel_bookings', N'U') IS NOT NULL
BEGIN
    THROW 50003, 'The analytical table already exists.', 1;
END;

-- Create the typed analytical table
CREATE TABLE dbo.hotel_bookings
(
   -- Original columns
    hotel NVARCHAR(30) NOT NULL,
    is_canceled TINYINT NOT NULL,
    lead_time INT NOT NULL,
    arrival_date_year INT NOT NULL,
    arrival_date_month NVARCHAR(20) NOT NULL,
    arrival_date_week_number INT NOT NULL,
    arrival_date_day_of_month INT NOT NULL,
    stays_in_weekend_nights INT NOT NULL,
    stays_in_week_nights INT NOT NULL,
    adults INT NOT NULL,
    children INT NULL,
    babies INT NOT NULL,
    meal NVARCHAR(30) NOT NULL,
    country NVARCHAR(10) NOT NULL,
    market_segment NVARCHAR(50) NOT NULL,
    distribution_channel NVARCHAR(50) NOT NULL,
    is_repeated_guest TINYINT NOT NULL,
    previous_cancellations INT NOT NULL,
    previous_bookings_not_canceled INT NOT NULL,
    reserved_room_type NVARCHAR(10) NOT NULL,
    assigned_room_type NVARCHAR(10) NOT NULL,
    booking_changes INT NOT NULL,
    deposit_type NVARCHAR(30) NOT NULL,
    agent BIGINT NULL,
    company BIGINT NULL,
    days_in_waiting_list INT NOT NULL,
    customer_type NVARCHAR(30) NOT NULL,
    adr FLOAT(53) NOT NULL,
    required_car_parking_spaces INT NOT NULL,
    total_of_special_requests INT NOT NULL,
    reservation_status NVARCHAR(30) NOT NULL,
    reservation_status_date DATE NOT NULL,

    -- Cleaning features
    company_missing TINYINT NOT NULL,
    agent_missing TINYINT NOT NULL,
    children_missing TINYINT NOT NULL,
    country_missing TINYINT NOT NULL,
    negative_adr_flag TINYINT NOT NULL,
    extreme_adr_flag TINYINT NOT NULL,
    adr_for_analysis FLOAT(53) NULL,
    zero_guests_flag TINYINT NOT NULL,
    zero_adults_flag TINYINT NOT NULL,
    zero_nights_flag TINYINT NOT NULL,

    -- Technical identifier
    source_row_id BIGINT NOT NULL,

    -- Engineered features
    arrival_date DATE NOT NULL,
    booking_date DATE NOT NULL,
    arrival_iso_year INT NOT NULL,
    arrival_iso_week INT NOT NULL,
    total_guests INT NULL,
    total_nights INT NOT NULL,
    expected_checkout_date DATE NOT NULL,
    checkout_date_mismatch_flag TINYINT NOT NULL,
    lead_time_group NVARCHAR(10) NOT NULL,
    booked_value_proxy FLOAT(53) NULL,
    canceled_value_proxy FLOAT(53) NULL,
    stayed_value_proxy FLOAT(53) NULL,

    -- Primary key
    CONSTRAINT PK_hotel_bookings
        PRIMARY KEY CLUSTERED (source_row_id),

    -- Binary variable and flag constraints
    CONSTRAINT CK_hotel_bookings_binary_flags
        CHECK
        (
            is_canceled IN (0, 1)
            AND is_repeated_guest IN (0, 1)
            AND company_missing IN (0, 1)
            AND agent_missing IN (0, 1)
            AND children_missing IN (0, 1)
            AND country_missing IN (0, 1)
            AND negative_adr_flag IN (0, 1)
            AND extreme_adr_flag IN (0, 1)
            AND zero_guests_flag IN (0, 1)
            AND zero_adults_flag IN (0, 1)
            AND zero_nights_flag IN (0, 1)
            AND checkout_date_mismatch_flag IN (0, 1)
        ),

    -- Lead time constraint
    CONSTRAINT CK_hotel_bookings_lead_time
        CHECK (lead_time >= 0),

    -- Guest count constraint
    CONSTRAINT CK_hotel_bookings_guest_counts
        CHECK
        (
            adults >= 0
            AND (children IS NULL OR children >= 0)
            AND babies >= 0
            AND (total_guests IS NULL OR total_guests >= 0)
        ),

    -- Night count constraint
    CONSTRAINT CK_hotel_bookings_night_counts
        CHECK
        (
            stays_in_weekend_nights >= 0
            AND stays_in_week_nights >= 0
            AND total_nights >= 0
        ),

    -- ISO week constraint
    CONSTRAINT CK_hotel_bookings_iso_week
        CHECK (arrival_iso_week BETWEEN 1 AND 53),

    -- Analytical ADR constraint
    CONSTRAINT CK_hotel_bookings_analytical_adr
        CHECK
        (
            adr_for_analysis IS NULL
            OR adr_for_analysis >= 0
        )
);
GO

-- Verify column types and nullability
SELECT

    DATA_TYPE AS data_type,

    COUNT(*) AS column_count,

    SUM(
        CASE WHEN IS_NULLABLE = 'YES'
            THEN 1 ELSE 0 END
    ) AS nullable_columns,

    SUM(
        CASE WHEN IS_NULLABLE = 'NO'
            THEN 1 ELSE 0 END
    ) AS non_nullable_columns


FROM INFORMATION_SCHEMA.COLUMNS

WHERE TABLE_SCHEMA = 'dbo'
    AND TABLE_NAME = 'hotel_bookings'
GROUP BY DATA_TYPE

ORDER BY column_count DESC;

-- Verify the table constraints
SELECT
    CONSTRAINT_NAME AS constraint_name,
    CONSTRAINT_TYPE AS constraint_type

FROM INFORMATION_SCHEMA.TABLE_CONSTRAINTS

WHERE TABLE_SCHEMA = 'dbo'
    AND TABLE_NAME = 'hotel_bookings'

ORDER BY
    constraint_type,
    constraint_name;

-- Verify the primary key index and identifier policy
SELECT
    i.name AS index_name,
    i.type_desc AS index_type,
    i.is_primary_key,
    i.is_unique,
    c.name AS column_name,
    c.is_identity,
    c.is_nullable

FROM sys.indexes AS i

INNER JOIN sys.index_columns AS ic
    ON i.object_id = ic.object_id
    AND i.index_id = ic.index_id

INNER JOIN sys.columns AS c
    ON ic.object_id = c.object_id
    AND ic.column_id = c.column_id

WHERE i.object_id = OBJECT_ID(N'dbo.hotel_bookings')
    AND i.is_primary_key = 1
    AND ic.key_ordinal > 0;

-- Verify row counts before loading the analytical table
SELECT
    'staging' AS table_layer,
    COUNT_BIG(*) AS row_count
FROM stg.hotel_bookings_raw

UNION ALL

SELECT
    'analytical' AS table_layer,
    COUNT_BIG(*) AS row_count
FROM dbo.hotel_bookings;
