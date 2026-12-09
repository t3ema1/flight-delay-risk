-- A normal month has roughly 450k-800k flights; outside that range something is likely wrong with the file.
DECLARE @n bigint = (SELECT COUNT_BIG(*) FROM core.fact_flights WHERE load_month = @load_month);
SELECT 'row_count_plausible', 'warn', CASE WHEN @n BETWEEN 450000 AND 800000 THEN 0 ELSE 1 END, CONCAT('rows=', @n);
