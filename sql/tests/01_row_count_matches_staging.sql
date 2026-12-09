-- Every staged flight reaches core: nothing dropped (cancelled/diverted rows included), nothing duplicated.
DECLARE @stg bigint = (SELECT COUNT_BIG(*) FROM stg.flights);
DECLARE @core bigint = (SELECT COUNT_BIG(*) FROM core.fact_flights WHERE load_month = @load_month);
SELECT 'row_count_matches_staging', 'error', ABS(@stg - @core), CONCAT('stg=', @stg, ' core=', @core);
