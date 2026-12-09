-- Records with no outcome (not cancelled, not diverted, no arrival) are kept as flight_status = 'unknown'.
-- They are neither on-time nor claims. Warn if any appear; investigate if they become common.
SELECT 'unknown_outcome_rare', 'warn', COUNT_BIG(*), 'flights with flight_status = unknown'
FROM core.fact_flights
WHERE load_month = @load_month AND flight_status = 'unknown';
