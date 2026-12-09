-- Airports used this month that could not be matched to the airport reference (time zone / coordinates).
SELECT 'airports_have_time_zone', 'warn', COUNT_BIG(*), STRING_AGG(a.iata_code, ',')
FROM core.dim_airport a
WHERE a.time_zone IS NULL
  AND EXISTS (SELECT 1 FROM stg.flights s WHERE s.OriginAirportID = a.airport_id OR s.DestAirportID = a.airport_id);
