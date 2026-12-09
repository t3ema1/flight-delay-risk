-- Only cancelled/diverted flights may have a NULL arrival delay.
SELECT 'completed_have_arrival_delay', 'error', COUNT_BIG(*), 'completed flights with NULL arr_delay_min'
FROM core.fact_flights
WHERE load_month = @load_month AND flight_status = 'completed' AND arr_delay_min IS NULL;
