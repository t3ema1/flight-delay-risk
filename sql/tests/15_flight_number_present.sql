-- Operating flight number missing in the BTS source (stored as 0). Seen once, 2024-08.
SELECT 'flight_number_present', 'warn', COUNT_BIG(*), 'flights with op_flight_number = 0 (missing in source)'
FROM core.fact_flights
WHERE load_month = @load_month AND op_flight_number = 0;
