-- Every fact row joins to its dimensions.
SELECT 'no_orphan_keys', 'error', COUNT_BIG(*), 'fact rows missing a carrier, airport, route or date'
FROM core.fact_flights f
WHERE f.load_month = @load_month AND (
       NOT EXISTS (SELECT 1 FROM core.dim_carrier c WHERE c.carrier_id = f.mkt_carrier_id)
    OR NOT EXISTS (SELECT 1 FROM core.dim_carrier c WHERE c.carrier_id = f.op_carrier_id)
    OR NOT EXISTS (SELECT 1 FROM core.dim_airport a WHERE a.airport_id = f.origin_airport_id)
    OR NOT EXISTS (SELECT 1 FROM core.dim_airport a WHERE a.airport_id = f.dest_airport_id)
    OR NOT EXISTS (SELECT 1 FROM core.dim_route r WHERE r.route_id = f.route_id)
    OR NOT EXISTS (SELECT 1 FROM core.dim_date d WHERE d.date_key = f.date_key));
