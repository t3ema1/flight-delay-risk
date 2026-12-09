-- Claim rate outside 0.5%-15% would signal a data or logic problem (or an extreme month worth a look).
DECLARE @rate decimal(6,3) = (SELECT 100.0 * AVG(CAST(is_claim AS decimal(9,6))) FROM core.fact_flights WHERE load_month = @load_month);
SELECT 'claim_rate_plausible', 'warn', CASE WHEN @rate BETWEEN 0.5 AND 15 THEN 0 ELSE 1 END, CONCAT('claim rate=', @rate, '%');
