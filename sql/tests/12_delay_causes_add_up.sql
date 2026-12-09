-- For late flights the five cause columns should add up to the arrival delay (known exception: return to origin).
SELECT 'delay_causes_add_up', 'warn', COUNT_BIG(*), 'late flights where causes <> arr_delay (excl. returned to origin)'
FROM core.fact_flights
WHERE load_month = @load_month AND arr_delay_min >= 15 AND returned_to_origin = 0
  AND ISNULL(carrier_delay_min,0) + ISNULL(weather_delay_min,0) + ISNULL(nas_delay_min,0)
      + ISNULL(security_delay_min,0) + ISNULL(late_aircraft_delay_min,0) <> arr_delay_min;
