-- core.usp_load_month: move the month currently in stg.flights into the core star schema.
-- Idempotent: the month is deleted from the fact table and inserted again.
-- The caller (src/pipeline/load_month.py) wraps this + data-quality tests in ONE transaction,
-- so a failed test rolls everything back and core never holds a bad month.
USE FlightRisk;
GO

CREATE OR ALTER PROCEDURE core.usp_load_month
    @load_month char(7)
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;

    -- 0. Guard: staging must contain exactly this month.
    DECLARE @month_start date = CAST(@load_month + '-01' AS date);
    IF EXISTS (SELECT 1 FROM stg.flights
               WHERE FlightDate < @month_start OR FlightDate >= DATEADD(month, 1, @month_start))
        THROW 50001, 'stg.flights contains rows outside the requested load_month.', 1;
    IF NOT EXISTS (SELECT 1 FROM stg.flights)
        THROW 50002, 'stg.flights is empty.', 1;

    DECLARE @claim_minutes   smallint = (SELECT CAST(config_value AS smallint) FROM ops.config WHERE config_key = 'claim_delay_minutes');
    DECLARE @on_time_minutes smallint = (SELECT CAST(config_value AS smallint) FROM ops.config WHERE config_key = 'on_time_minutes');

    -- 1. Carriers (brands and operators), keyed by DOT ID.
    WITH c AS (
        SELECT DOT_ID_Marketing_Airline AS carrier_id, IATA_Code_Marketing_Airline AS iata_code,
               CAST(1 AS bit) AS is_brand, CAST(0 AS bit) AS is_operator
        FROM stg.flights
        UNION
        SELECT DOT_ID_Operating_Airline, IATA_Code_Operating_Airline, 0, 1
        FROM stg.flights
    ), src AS (
        SELECT c.carrier_id, MAX(c.iata_code) AS iata_code,
               CAST(MAX(CAST(c.is_brand AS tinyint)) AS bit) AS is_brand,
               CAST(MAX(CAST(c.is_operator AS tinyint)) AS bit) AS is_operator
        FROM c GROUP BY c.carrier_id
    )
    MERGE core.dim_carrier AS t
    USING (
        SELECT s.carrier_id, s.iata_code, s.is_brand, s.is_operator,
               COALESCE(r.carrier_name, s.iata_code + N' (unknown)') AS carrier_name,
               COALESCE(r.carrier_type, 'Unknown') AS carrier_type
        FROM src s LEFT JOIN stg.carrier_ref r ON r.iata_code = s.iata_code
    ) AS s
    ON t.carrier_id = s.carrier_id
    WHEN MATCHED THEN UPDATE SET
        iata_code = s.iata_code, carrier_name = s.carrier_name, carrier_type = s.carrier_type,
        is_brand = CASE WHEN s.is_brand = 1 THEN 1 ELSE t.is_brand END,
        is_operator = CASE WHEN s.is_operator = 1 THEN 1 ELSE t.is_operator END,
        first_seen_month = CASE WHEN @load_month < t.first_seen_month THEN @load_month ELSE t.first_seen_month END,
        last_seen_month  = CASE WHEN @load_month > t.last_seen_month  THEN @load_month ELSE t.last_seen_month END
    WHEN NOT MATCHED THEN INSERT
        (carrier_id, iata_code, carrier_name, carrier_type, is_brand, is_operator, first_seen_month, last_seen_month)
        VALUES (s.carrier_id, s.iata_code, s.carrier_name, s.carrier_type, s.is_brand, s.is_operator, @load_month, @load_month);

    -- 2. Airports, keyed by stable AirportID, enriched with name / coordinates / time zone.
    WITH a AS (
        SELECT OriginAirportID AS airport_id, Origin AS iata_code, OriginCityName AS city_name, OriginState AS state_code,
               OriginStateName AS state_name, OriginCityMarketID AS city_market_id
        FROM stg.flights
        UNION
        SELECT DestAirportID, Dest, DestCityName, DestState, DestStateName, DestCityMarketID
        FROM stg.flights
    ), one AS (
        SELECT *, ROW_NUMBER() OVER (PARTITION BY airport_id ORDER BY iata_code) AS rn FROM a
    )
    MERGE core.dim_airport AS t
    USING (
        SELECT o.airport_id, o.iata_code, o.city_name, o.state_code, o.state_name, o.city_market_id,
               CASE WHEN o.state_code = 'AK' THEN 'Alaska'
                    WHEN o.state_code = 'HI' THEN 'Hawaii'
                    WHEN o.state_code IN ('PR', 'VI', 'TT') THEN 'US Territories'
                    ELSE 'Contiguous US' END AS region,
               r.airport_name, r.latitude, r.longitude, r.time_zone
        FROM one o LEFT JOIN stg.airport_ref r ON r.iata_code = o.iata_code
        WHERE o.rn = 1
    ) AS s
    ON t.airport_id = s.airport_id
    WHEN MATCHED THEN UPDATE SET
        -- keep the most recent month's attributes (a code change is recorded via last_seen_month and tests)
        iata_code    = CASE WHEN @load_month >= t.last_seen_month THEN s.iata_code ELSE t.iata_code END,
        city_name    = CASE WHEN @load_month >= t.last_seen_month THEN s.city_name ELSE t.city_name END,
        airport_name = COALESCE(s.airport_name, t.airport_name),
        latitude     = COALESCE(s.latitude, t.latitude),
        longitude    = COALESCE(s.longitude, t.longitude),
        time_zone    = COALESCE(s.time_zone, t.time_zone),
        first_seen_month = CASE WHEN @load_month < t.first_seen_month THEN @load_month ELSE t.first_seen_month END,
        last_seen_month  = CASE WHEN @load_month > t.last_seen_month  THEN @load_month ELSE t.last_seen_month END
    WHEN NOT MATCHED THEN INSERT
        (airport_id, iata_code, airport_name, city_name, state_code, state_name, city_market_id, region,
         latitude, longitude, time_zone, first_seen_month, last_seen_month)
        VALUES (s.airport_id, s.iata_code, s.airport_name, s.city_name, s.state_code, s.state_name, s.city_market_id,
                s.region, s.latitude, s.longitude, s.time_zone, @load_month, @load_month);

    -- 3. New routes.
    INSERT core.dim_route (origin_airport_id, dest_airport_id, route_code, distance_miles, distance_band)
    SELECT r.OriginAirportID, r.DestAirportID, r.Origin + '-' + r.Dest, r.Distance,
           CASE WHEN r.Distance < 500 THEN 'Short (<500 mi)'
                WHEN r.Distance < 1500 THEN 'Medium (500-1499 mi)'
                ELSE 'Long (1500+ mi)' END
    FROM (
        SELECT OriginAirportID, DestAirportID, MAX(Origin) AS Origin, MAX(Dest) AS Dest, MAX(Distance) AS Distance
        FROM stg.flights GROUP BY OriginAirportID, DestAirportID
    ) r
    WHERE NOT EXISTS (SELECT 1 FROM core.dim_route d
                      WHERE d.origin_airport_id = r.OriginAirportID AND d.dest_airport_id = r.DestAirportID);

    -- 4. Replace the month in the fact table.
    DELETE FROM core.fact_flights WHERE load_month = @load_month;

    INSERT core.fact_flights (
        load_month, date_key, flight_date, mkt_carrier_id, op_carrier_id, mkt_flight_number, op_flight_number,
        tail_number, origin_airport_id, dest_airport_id, route_id,
        crs_dep_time, crs_dep_hour, crs_dep_local, crs_arr_time, crs_elapsed_min, distance_miles,
        dep_time, actual_dep_local, arr_time, dep_delay_min, arr_delay_min, taxi_out_min, taxi_in_min,
        actual_elapsed_min, air_time_min,
        is_cancelled, cancellation_code, is_diverted, returned_to_origin, div_reached_dest, div_arr_delay_min,
        carrier_delay_min, weather_delay_min, nas_delay_min, security_delay_min, late_aircraft_delay_min,
        flight_status, is_on_time, is_dep_delayed_15, is_partner_operated, is_claim)
    SELECT
        @load_month,
        YEAR(f.FlightDate) * 10000 + MONTH(f.FlightDate) * 100 + DAY(f.FlightDate),
        f.FlightDate, f.DOT_ID_Marketing_Airline, f.DOT_ID_Operating_Airline,
        f.Flight_Number_Marketing_Airline,
        ISNULL(f.Flight_Number_Operating_Airline, 0),   -- 0 = flight number missing in the BTS source
        f.Tail_Number,
        f.OriginAirportID, f.DestAirportID, r.route_id,
        f.CRSDepTime, (f.CRSDepTime / 100) % 24, x.crs_dep_local, f.CRSArrTime, f.CRSElapsedTime, f.Distance,
        f.DepTime, DATEADD(minute, f.DepDelay, x.crs_dep_local), f.ArrTime, f.DepDelay, f.ArrDelay,
        f.TaxiOut, f.TaxiIn, f.ActualElapsedTime, f.AirTime,
        f.Cancelled, f.CancellationCode, f.Diverted,
        CASE WHEN f.DivAirportLandings = 9 THEN 1 ELSE 0 END,
        f.DivReachedDest, f.DivArrDelay,
        f.CarrierDelay, f.WeatherDelay, f.NASDelay, f.SecurityDelay, f.LateAircraftDelay,
        -- 'unknown' = BTS record with no outcome (not cancelled, not diverted, but no arrival). Found in 2023-05.
        CASE WHEN f.Cancelled = 1 THEN 'cancelled' WHEN f.Diverted = 1 THEN 'diverted'
             WHEN f.ArrDelay IS NULL THEN 'unknown' ELSE 'completed' END,
        CASE WHEN f.Cancelled = 0 AND f.Diverted = 0 AND f.ArrDelay < @on_time_minutes THEN 1 ELSE 0 END,
        ISNULL(f.DepDel15, 0),
        CASE WHEN f.DOT_ID_Operating_Airline <> f.DOT_ID_Marketing_Airline THEN 1 ELSE 0 END,
        CASE WHEN f.Cancelled = 1 OR f.Diverted = 1 OR f.ArrDelay >= @claim_minutes THEN 1 ELSE 0 END
    FROM stg.flights f
    CROSS APPLY (SELECT DATEADD(minute, (f.CRSDepTime / 100) * 60 + f.CRSDepTime % 100,
                                CAST(f.FlightDate AS datetime2(0))) AS crs_dep_local) x
    JOIN core.dim_route r ON r.origin_airport_id = f.OriginAirportID AND r.dest_airport_id = f.DestAirportID;
END;
GO

-- Re-apply the claim rule to every row after changing ops.config 'claim_delay_minutes'.
CREATE OR ALTER PROCEDURE core.usp_refresh_claim_flag
AS
BEGIN
    SET NOCOUNT ON;
    DECLARE @claim_minutes smallint = (SELECT CAST(config_value AS smallint) FROM ops.config WHERE config_key = 'claim_delay_minutes');
    UPDATE core.fact_flights
    SET is_claim = CASE WHEN is_cancelled = 1 OR is_diverted = 1 OR arr_delay_min >= @claim_minutes THEN 1 ELSE 0 END;
END;
GO
