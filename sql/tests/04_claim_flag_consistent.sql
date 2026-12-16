-- is_claim follows the business rule exactly (docs/project_brief.md, "Key definitions").
DECLARE @claim smallint = (SELECT CAST(config_value AS smallint) FROM ops.config WHERE config_key = 'claim_delay_minutes');
SELECT 'claim_flag_consistent', 'error', COUNT_BIG(*), CONCAT('threshold=', @claim, ' min')
FROM core.fact_flights
WHERE load_month = @load_month
  AND is_claim <> CASE WHEN is_cancelled = 1 OR is_diverted = 1 OR arr_delay_min >= @claim THEN 1 ELSE 0 END;
