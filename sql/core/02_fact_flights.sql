-- core.fact_flights: one row per scheduled flight leg. Safe to re-run.
-- Clustered columnstore = compressed (~10x) and fast for the aggregations Power BI and analysis need.
USE FlightRisk;
GO

IF OBJECT_ID(N'core.fact_flights') IS NULL
CREATE TABLE core.fact_flights (
    load_month            char(7)      NOT NULL,   -- YYYY-MM; unit of (re)loading
    date_key              int          NOT NULL,   -- -> dim_date
    flight_date           date         NOT NULL,
    mkt_carrier_id        int          NOT NULL,   -- -> dim_carrier (brand on the ticket, used for pricing)
    op_carrier_id         int          NOT NULL,   -- -> dim_carrier (airline flying the plane)
    mkt_flight_number     smallint     NULL,
    op_flight_number      smallint     NOT NULL,
    tail_number           varchar(10)  NULL,
    origin_airport_id     int          NOT NULL,   -- -> dim_airport
    dest_airport_id       int          NOT NULL,   -- -> dim_airport
    route_id              int          NOT NULL,   -- -> dim_route
    -- schedule (local time at the airport)
    crs_dep_time          smallint     NOT NULL,   -- hhmm
    crs_dep_hour          tinyint      NOT NULL,   -- 0-23
    crs_dep_local         datetime2(0) NOT NULL,
    crs_arr_time          smallint     NULL,       -- hhmm
    crs_elapsed_min       smallint     NULL,
    distance_miles        smallint     NULL,
    -- actuals
    dep_time              smallint     NULL,       -- hhmm, may be 2400
    actual_dep_local      datetime2(0) NULL,       -- crs_dep_local + dep_delay (handles midnight and 2400 correctly)
    arr_time              smallint     NULL,
    dep_delay_min         smallint     NULL,       -- negative = early
    arr_delay_min         smallint     NULL,       -- NULL when cancelled or diverted
    taxi_out_min          smallint     NULL,
    taxi_in_min           smallint     NULL,
    actual_elapsed_min    smallint     NULL,
    air_time_min          smallint     NULL,
    -- disruptions
    is_cancelled          bit          NOT NULL,
    cancellation_code     char(1)      NULL,       -- A carrier, B weather, C NAS, D security
    is_diverted           bit          NOT NULL,
    returned_to_origin    bit          NOT NULL,   -- DivAirportLandings = 9
    div_reached_dest      bit          NULL,
    div_arr_delay_min     smallint     NULL,
    -- delay causes (minutes; only when arr_delay_min >= 15)
    carrier_delay_min     smallint     NULL,
    weather_delay_min     smallint     NULL,
    nas_delay_min         smallint     NULL,
    security_delay_min    smallint     NULL,
    late_aircraft_delay_min smallint   NULL,
    -- derived business flags (definitions in docs/project_brief.md)
    flight_status         varchar(9)   NOT NULL,   -- completed / cancelled / diverted / unknown (no recorded outcome)
    is_on_time            bit          NOT NULL,   -- completed and arr_delay < 15
    is_dep_delayed_15     bit          NOT NULL,
    is_partner_operated   bit          NOT NULL,   -- op carrier <> marketing carrier
    is_claim              bit          NOT NULL,   -- arr_delay >= claim threshold OR cancelled OR diverted
    loaded_at             datetime2(0) NOT NULL DEFAULT SYSDATETIME(),
    INDEX cci_fact_flights CLUSTERED COLUMNSTORE
);
GO
