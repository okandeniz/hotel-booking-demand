USE HotelBookingDemand;
GO

-- Remove the previous session-level profile if it exists
DROP TABLE IF EXISTS #staging_profile;

-- Profile all staging columns
SELECT
    c.column_name,
    c.target_type,
    c.is_nullable,
    c.max_chars,

    COUNT_BIG(*) AS inspected_rows,

    COUNT_BIG(
        CASE WHEN c.raw_value IS NULL THEN 1 END
    ) AS null_count,

    COUNT_BIG(
        CASE WHEN DATALENGTH(c.raw_value) = 0 THEN 1 END
    ) AS empty_count,

    COUNT_BIG(
        CASE
            WHEN c.is_nullable = 0
                AND (
                    c.raw_value IS NULL
                    OR DATALENGTH(c.raw_value) = 0
                )
            THEN 1
        END
    ) AS unexpected_missing_count,

    MAX(
        DATALENGTH(c.raw_value) / 2
    ) AS observed_max_length,

    COUNT_BIG(
        CASE
            WHEN c.target_type = 'NVARCHAR'
                AND DATALENGTH(c.raw_value) > c.max_chars * 2
            THEN 1
        END
    ) AS text_overflow_count,

    COUNT_BIG(
        CASE
            WHEN c.raw_value IS NULL
                OR DATALENGTH(c.raw_value) = 0
            THEN NULL

            WHEN c.target_type = 'TINYINT'
                AND TRY_CONVERT(TINYINT, c.raw_value) IS NULL
            THEN 1

            WHEN c.target_type = 'INT'
                AND TRY_CONVERT(INT, c.raw_value) IS NULL
            THEN 1

            WHEN c.target_type = 'BIGINT'
                AND TRY_CONVERT(BIGINT, c.raw_value) IS NULL
            THEN 1

            WHEN c.target_type = 'FLOAT'
                AND TRY_CONVERT(FLOAT(53), c.raw_value) IS NULL
            THEN 1

            WHEN c.target_type = 'DATE'
                AND (
                    TRY_CONVERT(DATE, c.raw_value, 23) IS NULL
                    OR DATALENGTH(c.raw_value) <> 20
                    OR c.raw_value COLLATE Latin1_General_100_BIN2
                        <> CONVERT(
                            NVARCHAR(10),
                            TRY_CONVERT(DATE, c.raw_value, 23),
                            23
                        )
                )
            THEN 1

            WHEN c.target_type <> 'NVARCHAR'
                AND c.raw_value COLLATE Latin1_General_100_BIN2
                    NOT LIKE '%[0-9]%'
            THEN 1
        END
    ) AS conversion_error_count

INTO #staging_profile

FROM stg.hotel_bookings_raw AS s

CROSS APPLY
(
    VALUES
    -- Original columns
    ('hotel', s.hotel, 'NVARCHAR', 0, 30),
    ('is_canceled', s.is_canceled, 'TINYINT', 0, NULL),
    ('lead_time', s.lead_time, 'INT', 0, NULL),
    ('arrival_date_year', s.arrival_date_year, 'INT', 0, NULL),
    ('arrival_date_month', s.arrival_date_month, 'NVARCHAR', 0, 20),
    ('arrival_date_week_number', s.arrival_date_week_number, 'INT', 0, NULL),
    ('arrival_date_day_of_month', s.arrival_date_day_of_month, 'INT', 0, NULL),
    ('stays_in_weekend_nights', s.stays_in_weekend_nights, 'INT', 0, NULL),
    ('stays_in_week_nights', s.stays_in_week_nights, 'INT', 0, NULL),
    ('adults', s.adults, 'INT', 0, NULL),
    ('children', s.children, 'INT', 1, NULL),
    ('babies', s.babies, 'INT', 0, NULL),
    ('meal', s.meal, 'NVARCHAR', 0, 30),
    ('country', s.country, 'NVARCHAR', 0, 10),
    ('market_segment', s.market_segment, 'NVARCHAR', 0, 50),
    ('distribution_channel', s.distribution_channel, 'NVARCHAR', 0, 50),
    ('is_repeated_guest', s.is_repeated_guest, 'TINYINT', 0, NULL),
    ('previous_cancellations', s.previous_cancellations, 'INT', 0, NULL),
    ('previous_bookings_not_canceled', s.previous_bookings_not_canceled, 'INT', 0, NULL),
    ('reserved_room_type', s.reserved_room_type, 'NVARCHAR', 0, 10),
    ('assigned_room_type', s.assigned_room_type, 'NVARCHAR', 0, 10),
    ('booking_changes', s.booking_changes, 'INT', 0, NULL),
    ('deposit_type', s.deposit_type, 'NVARCHAR', 0, 30),
    ('agent', s.agent, 'BIGINT', 1, NULL),
    ('company', s.company, 'BIGINT', 1, NULL),
    ('days_in_waiting_list', s.days_in_waiting_list, 'INT', 0, NULL),
    ('customer_type', s.customer_type, 'NVARCHAR', 0, 30),
    ('adr', s.adr, 'FLOAT', 0, NULL),
    ('required_car_parking_spaces', s.required_car_parking_spaces, 'INT', 0, NULL),
    ('total_of_special_requests', s.total_of_special_requests, 'INT', 0, NULL),
    ('reservation_status', s.reservation_status, 'NVARCHAR', 0, 30),
    ('reservation_status_date', s.reservation_status_date, 'DATE', 0, NULL),

    -- Cleaning features
    ('company_missing', s.company_missing, 'TINYINT', 0, NULL),
    ('agent_missing', s.agent_missing, 'TINYINT', 0, NULL),
    ('children_missing', s.children_missing, 'TINYINT', 0, NULL),
    ('country_missing', s.country_missing, 'TINYINT', 0, NULL),
    ('negative_adr_flag', s.negative_adr_flag, 'TINYINT', 0, NULL),
    ('extreme_adr_flag', s.extreme_adr_flag, 'TINYINT', 0, NULL),
    ('adr_for_analysis', s.adr_for_analysis, 'FLOAT', 1, NULL),
    ('zero_guests_flag', s.zero_guests_flag, 'TINYINT', 0, NULL),
    ('zero_adults_flag', s.zero_adults_flag, 'TINYINT', 0, NULL),
    ('zero_nights_flag', s.zero_nights_flag, 'TINYINT', 0, NULL),

    -- Technical identifier
    ('source_row_id', s.source_row_id, 'BIGINT', 0, NULL),

    -- Engineered features
    ('arrival_date', s.arrival_date, 'DATE', 0, NULL),
    ('booking_date', s.booking_date, 'DATE', 0, NULL),
    ('arrival_iso_year', s.arrival_iso_year, 'INT', 0, NULL),
    ('arrival_iso_week', s.arrival_iso_week, 'INT', 0, NULL),
    ('total_guests', s.total_guests, 'INT', 1, NULL),
    ('total_nights', s.total_nights, 'INT', 0, NULL),
    ('expected_checkout_date', s.expected_checkout_date, 'DATE', 0, NULL),
    ('checkout_date_mismatch_flag', s.checkout_date_mismatch_flag, 'TINYINT', 0, NULL),
    ('lead_time_group', s.lead_time_group, 'NVARCHAR', 0, 10),
    ('booked_value_proxy', s.booked_value_proxy, 'FLOAT', 1, NULL),
    ('canceled_value_proxy', s.canceled_value_proxy, 'FLOAT', 1, NULL),
    ('stayed_value_proxy', s.stayed_value_proxy, 'FLOAT', 1, NULL)
) AS c
(
	column_name,
    raw_value,
    target_type,
    is_nullable,
    max_chars
)

GROUP BY
    c.column_name,
    c.target_type,
    c.is_nullable,
    c.max_chars;

-- Summarize staging data quality
SELECT
    COUNT(*) AS profiled_columns,
    SUM(inspected_rows) AS inspected_cells,

    SUM(
        CASE WHEN is_nullable = 1 THEN 1 ELSE 0 END
    ) AS nullable_columns,

    SUM(
        CASE WHEN is_nullable = 0 THEN 1 ELSE 0 END
    ) AS non_nullable_columns,

    SUM(null_count) AS total_null_cells,
    SUM(empty_count) AS total_empty_cells,

    SUM(null_count + empty_count) AS total_missing_cells,

    SUM(unexpected_missing_count) AS unexpected_missing_cells,
    SUM(text_overflow_count) AS text_overflow_errors,
    SUM(conversion_error_count) AS conversion_errors

FROM #staging_profile;

-- Analyze missing values by column
SELECT
    column_name,
    target_type,
    is_nullable,
    null_count,
    empty_count,
    null_count + empty_count AS missing_count,

    ROUND(
        100.0 * (null_count + empty_count)
        / NULLIF(inspected_rows, 0),
        4
    ) AS missing_percentage

FROM #staging_profile

WHERE is_nullable = 1
    OR null_count + empty_count > 0

ORDER BY
    missing_count DESC,
    column_name;

-- Compare observed and allowed text lengths
SELECT
    column_name,
    observed_max_length,
    max_chars AS allowed_max_length,

    max_chars - observed_max_length AS remaining_capacity,

    text_overflow_count

FROM #staging_profile

WHERE target_type = 'NVARCHAR'

ORDER BY column_name;

-- Report columns with detected data quality issues
SELECT
    column_name,
    target_type,
    unexpected_missing_count,
    text_overflow_count,
    conversion_error_count

FROM #staging_profile

WHERE unexpected_missing_count > 0
    OR text_overflow_count > 0
    OR conversion_error_count > 0

ORDER BY column_name;

-- Validate the technical primary key
WITH source_ids AS
(
    SELECT
        source_row_id AS raw_id,
        TRY_CONVERT(BIGINT, source_row_id) AS typed_id
    FROM stg.hotel_bookings_raw
)

SELECT
    COUNT_BIG(*) AS total_rows,

    COUNT_BIG(typed_id) AS valid_ids,

    COUNT_BIG(DISTINCT typed_id) AS unique_ids,

    COUNT_BIG(
        CASE WHEN raw_id IS NULL THEN 1 END
    ) AS null_ids,

    COUNT_BIG(
        CASE
            WHEN raw_id IS NOT NULL
                AND typed_id IS NULL
            THEN 1
        END
    ) AS invalid_ids,

    COUNT_BIG(typed_id)
        - COUNT_BIG(DISTINCT typed_id) AS duplicate_ids,

    MIN(typed_id) AS min_id,
    MAX(typed_id) AS max_id,

    MAX(typed_id) - MIN(typed_id) + 1
        - COUNT_BIG(DISTINCT typed_id) AS missing_ids

FROM source_ids;

-- Validate binary variables and quality flags
SELECT
    f.column_name,

    COUNT_BIG(*) AS total_rows,

    COUNT_BIG(
        CASE WHEN f.flag_value = 0 THEN 1 END
    ) AS zero_count,

    COUNT_BIG(
        CASE WHEN f.flag_value = 1 THEN 1 END
    ) AS one_count,

    COUNT_BIG(
        CASE
            WHEN f.flag_value IS NULL
                OR f.flag_value NOT IN (0, 1)
            THEN 1
        END
    ) AS invalid_count

FROM stg.hotel_bookings_raw AS s

CROSS APPLY
(
    VALUES
        ('is_canceled',
            TRY_CONVERT(TINYINT, s.is_canceled)),

        ('is_repeated_guest',
            TRY_CONVERT(TINYINT, s.is_repeated_guest)),

        ('company_missing',
            TRY_CONVERT(TINYINT, s.company_missing)),

        ('agent_missing',
            TRY_CONVERT(TINYINT, s.agent_missing)),

        ('children_missing',
            TRY_CONVERT(TINYINT, s.children_missing)),

        ('country_missing',
            TRY_CONVERT(TINYINT, s.country_missing)),

        ('negative_adr_flag',
            TRY_CONVERT(TINYINT, s.negative_adr_flag)),

        ('extreme_adr_flag',
            TRY_CONVERT(TINYINT, s.extreme_adr_flag)),

        ('zero_guests_flag',
            TRY_CONVERT(TINYINT, s.zero_guests_flag)),

        ('zero_adults_flag',
            TRY_CONVERT(TINYINT, s.zero_adults_flag)),

        ('zero_nights_flag',
            TRY_CONVERT(TINYINT, s.zero_nights_flag)),

        ('checkout_date_mismatch_flag',
            TRY_CONVERT(TINYINT, s.checkout_date_mismatch_flag))

) AS f (column_name, flag_value)

GROUP BY f.column_name

ORDER BY f.column_name;

-- Convert staging values for business rule validation
WITH typed_values AS
(
    SELECT
        TRY_CONVERT(INT, lead_time) AS lead_time,
        TRY_CONVERT(INT, adults) AS adults,
        TRY_CONVERT(INT, children) AS children,
        TRY_CONVERT(INT, babies) AS babies,
        TRY_CONVERT(INT, total_guests) AS total_guests,

        TRY_CONVERT(INT, stays_in_weekend_nights)
            AS weekend_nights,

        TRY_CONVERT(INT, stays_in_week_nights)
            AS week_nights,

        TRY_CONVERT(INT, total_nights) AS total_nights,

        TRY_CONVERT(INT, arrival_iso_week) AS arrival_iso_week,

        TRY_CONVERT(FLOAT(53), adr) AS adr,

        TRY_CONVERT(FLOAT(53), adr_for_analysis)
            AS adr_for_analysis,

        TRY_CONVERT(DATE, arrival_date, 23)
            AS arrival_date,

        TRY_CONVERT(DATE, booking_date, 23)
            AS booking_date,

        TRY_CONVERT(DATE, expected_checkout_date, 23)
            AS expected_checkout_date,

        lead_time_group

    FROM stg.hotel_bookings_raw
)

SELECT
    COUNT_BIG(*) AS total_rows,

    COUNT_BIG(
        CASE WHEN lead_time < 0 THEN 1 END
    ) AS negative_lead_time,

    COUNT_BIG(
        CASE
            WHEN adults < 0
                OR children < 0
                OR babies < 0
                OR total_guests < 0
            THEN 1
        END
    ) AS negative_guest_counts,

    COUNT_BIG(
        CASE
            WHEN weekend_nights < 0
                OR week_nights < 0
                OR total_nights < 0
            THEN 1
        END
    ) AS negative_night_counts,

    COUNT_BIG(
        CASE
            WHEN arrival_iso_week NOT BETWEEN 1 AND 53
            THEN 1
        END
    ) AS invalid_iso_week,

    COUNT_BIG(
        CASE WHEN adr_for_analysis < 0 THEN 1 END
    ) AS negative_analytical_adr,

    COUNT_BIG(
        CASE WHEN adr < 0 THEN 1 END
    ) AS original_negative_adr,

    COUNT_BIG(
        CASE
            WHEN total_guests = 0 THEN 1
        END
    ) AS zero_guest_records,

    COUNT_BIG(
        CASE
            WHEN total_nights = 0 THEN 1
        END
    ) AS zero_night_records,

    COUNT_BIG(
        CASE
            WHEN total_nights <> weekend_nights + week_nights
            THEN 1
        END
    ) AS night_calculation_errors,

    COUNT_BIG(
        CASE
            WHEN children IS NULL
                AND total_guests IS NOT NULL
            THEN 1

            WHEN children IS NOT NULL
                AND (
                    total_guests IS NULL
                    OR total_guests <> adults + children + babies
                )
            THEN 1
        END
    ) AS guest_calculation_errors,

    COUNT_BIG(
        CASE
            WHEN DATEDIFF(
                DAY, booking_date, arrival_date
            ) <> lead_time
            THEN 1
        END
    ) AS booking_date_errors,

    COUNT_BIG(
        CASE
            WHEN DATEDIFF(
                DAY, arrival_date, expected_checkout_date
            ) <> total_nights
            THEN 1
        END
    ) AS checkout_date_errors,

    COUNT_BIG(
        CASE
            WHEN lead_time_group COLLATE Latin1_General_100_BIN2
                <>
                CASE
                    WHEN lead_time BETWEEN 0 AND 7 THEN '0-7'
                    WHEN lead_time BETWEEN 8 AND 30 THEN '8-30'
                    WHEN lead_time BETWEEN 31 AND 90 THEN '31-90'
                    WHEN lead_time BETWEEN 91 AND 180 THEN '91-180'
                    WHEN lead_time > 180 THEN '181+'
                    ELSE 'INVALID'
                END
            THEN 1
        END
    ) AS lead_time_group_errors

FROM typed_values;
