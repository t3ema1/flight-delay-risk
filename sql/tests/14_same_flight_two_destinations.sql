-- Same flight number, origin and departure time recorded with two different destinations (likely a re-route).
-- Both rows are kept; this warns so the cases stay visible.
SELECT 'same_flight_two_destinations', 'warn', COUNT_BIG(*), 'flight number/origin/time groups with more than one destination'
FROM (
    SELECT 1 AS x FROM core.fact_flights WHERE load_month = @load_month
    GROUP BY flight_date, op_carrier_id, op_flight_number, origin_airport_id, crs_dep_time
    HAVING COUNT(DISTINCT dest_airport_id) > 1
) d;
