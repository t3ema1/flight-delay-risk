-- Grain: one row per (date, operating carrier, operating flight number, origin, destination, scheduled departure).
-- Destination is part of the key: BTS can hold the same flight number/origin/time twice with different
-- destinations when a flight was re-routed (seen 2026-01, see test 14).
SELECT 'natural_key_unique', 'error', COUNT_BIG(*), 'duplicate key groups'
FROM (
    SELECT 1 AS x FROM core.fact_flights WHERE load_month = @load_month
    GROUP BY flight_date, op_carrier_id, op_flight_number, origin_airport_id, dest_airport_id, crs_dep_time
    HAVING COUNT(*) > 1
) d;
