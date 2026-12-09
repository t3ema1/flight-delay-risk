-- BTS marks duplicate records with Duplicate = 'Y'.
SELECT 'no_bts_duplicate_flag', 'warn', COUNT_BIG(*), 'rows with Duplicate <> N'
FROM stg.flights WHERE ISNULL([Duplicate], 'N') <> 'N';
