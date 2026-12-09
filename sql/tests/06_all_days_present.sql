-- A complete month has flights on every calendar day.
DECLARE @days int = DAY(EOMONTH(CAST(@load_month + '-01' AS date)));
DECLARE @have int = (SELECT COUNT(DISTINCT flight_date) FROM core.fact_flights WHERE load_month = @load_month);
SELECT 'all_days_present', 'error', @days - @have, CONCAT(@have, ' of ', @days, ' days have flights');
