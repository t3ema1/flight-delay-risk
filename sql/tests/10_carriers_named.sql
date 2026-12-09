-- Every carrier this month has a name in data/reference/carriers.csv.
SELECT 'carriers_named', 'warn', COUNT_BIG(*), STRING_AGG(c.iata_code, ',')
FROM core.dim_carrier c
WHERE c.carrier_type = 'Unknown'
  AND EXISTS (SELECT 1 FROM core.fact_flights f WHERE f.load_month = @load_month
              AND (f.mkt_carrier_id = c.carrier_id OR f.op_carrier_id = c.carrier_id));
