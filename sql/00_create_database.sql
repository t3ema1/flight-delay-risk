-- Creates the project database and its three layers. Safe to re-run.
IF DB_ID(N'FlightRisk') IS NULL
BEGIN
    CREATE DATABASE FlightRisk;
END;
GO

-- SIMPLE recovery: no point-in-time restore needed (data is reproducible from BTS),
-- and it keeps the log file small during monthly bulk loads.
ALTER DATABASE FlightRisk SET RECOVERY SIMPLE;
GO

USE FlightRisk;
GO

IF SCHEMA_ID(N'stg')  IS NULL EXEC (N'CREATE SCHEMA stg');   -- raw monthly loads
IF SCHEMA_ID(N'core') IS NULL EXEC (N'CREATE SCHEMA core');  -- cleaned star schema
IF SCHEMA_ID(N'mart') IS NULL EXEC (N'CREATE SCHEMA mart');  -- business-ready views
IF SCHEMA_ID(N'ops')  IS NULL EXEC (N'CREATE SCHEMA ops');   -- pipeline run log, data-quality results
GO
