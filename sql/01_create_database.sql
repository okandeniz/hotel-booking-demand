-- Create the project database
USE master;
GO

CREATE DATABASE HotelBookingDemand;
GO

-- Verify the project database
SELECT
	name AS database_name,
	database_id,
	state_desc,
	recovery_model_desc,
	compatibility_level,
	collation_name,
	create_date
FROM sys.databases
WHERE name = N'HotelBookingDemand';
GO
