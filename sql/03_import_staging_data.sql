USE HotelBookingDemand;
GO

SET XACT_ABORT ON;

BEGIN TRY
	BEGIN TRANSACTION;

	-- Prevent duplicate imports
	IF EXISTS (SELECT 1 FROM stg.hotel_bookings_raw)
    BEGIN
        THROW 50001, 'Staging table is not empty.', 1;
    END;

	-- Import the processed CSV into the staging table
	BULK INSERT stg.hotel_bookings_raw
	FROM '$(CleanCsvPath)'
	(
		FORMAT = 'CSV',
        CODEPAGE = '65001',
        FIRSTROW = 2,
        FIELDTERMINATOR = ',',
        FIELDQUOTE = '"',
        ROWTERMINATOR = '\n',
        KEEPNULLS,
        MAXERRORS = 1,
        TABLOCK
    );

    -- Validate the imported row count
    DECLARE @row_count BIGINT;

    SELECT @row_count = COUNT_BIG(*)
    FROM stg.hotel_bookings_raw;

    IF @row_count <> 119390
    BEGIN
        THROW 50002, 'Imported row count does not match the expected count.', 1;
    END;

    COMMIT TRANSACTION;

    SELECT
        @row_count AS imported_rows,
        'Import completed' AS import_status;
END TRY

BEGIN CATCH

    IF XACT_STATE() <> 0
    BEGIN
        ROLLBACK TRANSACTION;
    END;

    THROW;

END CATCH;
GO

-- Verify the imported row count
SELECT
    COUNT_BIG(*) AS staging_row_count
FROM stg.hotel_bookings_raw;

-- Preview the imported records
SELECT TOP (10)
    source_row_id,
    hotel,
    is_canceled,
    lead_time,
    children,
    agent,
    company,
    adr,
    adr_for_analysis,
    arrival_date,
    booking_date,
    total_nights,
    booked_value_proxy
FROM stg.hotel_bookings_raw
ORDER BY TRY_CONVERT(BIGINT, source_row_id);
