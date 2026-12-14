-- mart.flight_summary: the 28M flights summed up once, so Power BI can refresh in seconds. Safe to re-run.
-- Grain: month x airline (brand) x departure airport x scheduled departure hour. About 0.5M rows.
-- A table, not a view: grouping all 28M rows on every Power BI refresh took more than 6 minutes.
USE FlightRisk;
GO

IF OBJECT_ID(N'mart.flight_summary') IS NULL
CREATE TABLE mart.flight_summary (
    load_month            char(7)  NOT NULL,   -- YYYY-MM
    mkt_carrier_id        int      NOT NULL,   -- -> core.dim_carrier (brand on the ticket)
    origin_airport_id     int      NOT NULL,   -- -> core.dim_airport
    crs_dep_hour          tinyint  NOT NULL,   -- 0-23
    flights               int      NOT NULL,
    completed_flights     int      NOT NULL,
    on_time_flights       int      NOT NULL,
    cancelled_flights     int      NOT NULL,
    cancelled_weather     int      NOT NULL,
    cancelled_airline     int      NOT NULL,
    cancelled_air_traffic int      NOT NULL,
    diverted_flights      int      NOT NULL,
    very_late_flights     int      NOT NULL,   -- arrived, but later than the claim threshold (3 hours)
    claims                int      NOT NULL,   -- cancelled + diverted + very late
    late_plane_min        int      NOT NULL,   -- delay minutes by cause
    airline_min           int      NOT NULL,
    air_traffic_min       int      NOT NULL,
    weather_min           int      NOT NULL,
    security_min          int      NOT NULL,
    CONSTRAINT pk_flight_summary PRIMARY KEY (load_month, mkt_carrier_id, origin_airport_id, crs_dep_hour)
);
GO

-- Replace one month (called by every monthly load), or every month when @load_month is NULL.
-- Also run it with NULL after core.usp_refresh_claim_flag, because that changes the claim counts.
CREATE OR ALTER PROCEDURE mart.usp_refresh_flight_summary
    @load_month char(7) = NULL
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;

    DECLARE @months TABLE (m char(7) PRIMARY KEY);
    IF @load_month IS NULL
        INSERT @months SELECT DISTINCT load_month FROM core.fact_flights;
    ELSE
        INSERT @months VALUES (@load_month);

    DECLARE @m char(7) = (SELECT MIN(m) FROM @months);
    WHILE @m IS NOT NULL
    BEGIN
        BEGIN TRANSACTION;
        DELETE mart.flight_summary WHERE load_month = @m;
        INSERT mart.flight_summary
        SELECT
            f.load_month, f.mkt_carrier_id, f.origin_airport_id, f.crs_dep_hour,
            COUNT(*),
            SUM(CASE WHEN f.flight_status = 'completed' THEN 1 ELSE 0 END),
            SUM(CAST(f.is_on_time AS int)),
            SUM(CAST(f.is_cancelled AS int)),
            SUM(CASE WHEN f.is_cancelled = 1 AND f.cancellation_code = 'B' THEN 1 ELSE 0 END),
            SUM(CASE WHEN f.is_cancelled = 1 AND f.cancellation_code = 'A' THEN 1 ELSE 0 END),
            SUM(CASE WHEN f.is_cancelled = 1 AND f.cancellation_code = 'C' THEN 1 ELSE 0 END),
            SUM(CAST(f.is_diverted AS int)),
            SUM(CASE WHEN f.is_claim = 1 AND f.flight_status = 'completed' THEN 1 ELSE 0 END),
            SUM(CAST(f.is_claim AS int)),
            SUM(CAST(ISNULL(f.late_aircraft_delay_min, 0) AS int)),
            SUM(CAST(ISNULL(f.carrier_delay_min, 0) AS int)),
            SUM(CAST(ISNULL(f.nas_delay_min, 0) AS int)),
            SUM(CAST(ISNULL(f.weather_delay_min, 0) AS int)),
            SUM(CAST(ISNULL(f.security_delay_min, 0) AS int))
        FROM core.fact_flights f
        WHERE f.load_month = @m
        GROUP BY f.load_month, f.mkt_carrier_id, f.origin_airport_id, f.crs_dep_hour
        OPTION (HASH GROUP, RECOMPILE);                          -- avoids sorting every flight
        COMMIT;
        SET @m = (SELECT MIN(m) FROM @months WHERE m > @m);
    END;
END;
GO
