-- mart.v_flights_enriched: one row per flight with readable attributes, for analysis (Phase 4).
-- A view, not a copy: queries aggregate straight from the columnstore fact table.
USE FlightRisk;
GO

CREATE OR ALTER VIEW mart.v_flights_enriched
AS
SELECT
    f.load_month                         AS year_month,
    d.[year], d.[month], d.month_name, d.day_of_week, d.day_name, d.is_weekend, d.season,
    f.flight_date,
    b.iata_code                          AS brand_code,
    b.carrier_name                       AS brand_name,
    CASE WHEN b.last_seen_month = (SELECT MAX(load_month) FROM ops.load_log WHERE status = 'succeeded')
         THEN 1 ELSE 0 END               AS is_active_brand,       -- brand still flying in the latest month
    o.iata_code                          AS operator_code,
    o.carrier_name                       AS operator_name,
    o.carrier_type                       AS operator_type,
    f.is_partner_operated,
    oa.iata_code                         AS origin,
    oa.state_code                        AS origin_state,
    oa.region                            AS origin_region,
    da.iata_code                         AS dest,
    r.route_code,
    r.distance_band,
    f.distance_miles,
    f.crs_dep_hour,
    CASE WHEN f.crs_dep_hour BETWEEN 5 AND 8   THEN 1
         WHEN f.crs_dep_hour BETWEEN 9 AND 11  THEN 2
         WHEN f.crs_dep_hour BETWEEN 12 AND 14 THEN 3
         WHEN f.crs_dep_hour BETWEEN 15 AND 17 THEN 4
         WHEN f.crs_dep_hour BETWEEN 18 AND 20 THEN 5
         ELSE 6 END                      AS dep_band_order,
    CASE WHEN f.crs_dep_hour BETWEEN 5 AND 8   THEN 'Early 05-08'
         WHEN f.crs_dep_hour BETWEEN 9 AND 11  THEN 'Morning 09-11'
         WHEN f.crs_dep_hour BETWEEN 12 AND 14 THEN 'Midday 12-14'
         WHEN f.crs_dep_hour BETWEEN 15 AND 17 THEN 'Afternoon 15-17'
         WHEN f.crs_dep_hour BETWEEN 18 AND 20 THEN 'Evening 18-20'
         ELSE 'Night 21-04' END          AS dep_band,
    f.flight_status,
    f.is_cancelled, f.cancellation_code, f.is_diverted, f.returned_to_origin,
    f.is_on_time, f.is_claim,
    f.arr_delay_min, f.dep_delay_min,
    f.carrier_delay_min, f.weather_delay_min, f.nas_delay_min, f.security_delay_min, f.late_aircraft_delay_min
FROM core.fact_flights f
JOIN core.dim_date    d  ON d.date_key    = f.date_key
JOIN core.dim_carrier b  ON b.carrier_id  = f.mkt_carrier_id
JOIN core.dim_carrier o  ON o.carrier_id  = f.op_carrier_id
JOIN core.dim_airport oa ON oa.airport_id = f.origin_airport_id
JOIN core.dim_airport da ON da.airport_id = f.dest_airport_id
JOIN core.dim_route   r  ON r.route_id    = f.route_id;
GO
