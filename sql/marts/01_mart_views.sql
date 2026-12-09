-- mart: business-ready views. Phase 3 adds the monthly KPI view; Phases 4-5 add the rest.
USE FlightRisk;
GO

-- Monthly reliability KPIs per brand (marketing carrier). Grain: year_month x marketing carrier.
CREATE OR ALTER VIEW mart.v_monthly_kpis_by_brand
AS
SELECT
    f.load_month                                                   AS year_month,
    c.iata_code                                                    AS brand_code,
    c.carrier_name                                                 AS brand_name,
    COUNT_BIG(*)                                                   AS flights,
    SUM(CAST(f.is_partner_operated AS int))                        AS partner_operated_flights,
    SUM(CASE WHEN f.flight_status = 'completed' THEN 1 ELSE 0 END) AS completed_flights,
    SUM(CAST(f.is_on_time AS int))                                 AS on_time_flights,
    SUM(CAST(f.is_cancelled AS int))                               AS cancelled_flights,
    SUM(CAST(f.is_diverted AS int))                                AS diverted_flights,
    SUM(CAST(f.is_claim AS int))                                   AS claim_flights,
    -- rates in %, on-time over completed flights (DOT convention), claim over all scheduled flights
    CAST(100.0 * SUM(CAST(f.is_on_time AS int))
         / NULLIF(SUM(CASE WHEN f.flight_status = 'completed' THEN 1 ELSE 0 END), 0) AS decimal(5,2)) AS on_time_pct,
    CAST(100.0 * SUM(CAST(f.is_cancelled AS int)) / COUNT_BIG(*) AS decimal(5,2))                  AS cancelled_pct,
    CAST(100.0 * SUM(CAST(f.is_claim AS int)) / COUNT_BIG(*) AS decimal(5,2))                      AS claim_pct,
    AVG(CAST(f.arr_delay_min AS decimal(9,2)))                                                      AS avg_arr_delay_min
FROM core.fact_flights f
JOIN core.dim_carrier c ON c.carrier_id = f.mkt_carrier_id
GROUP BY f.load_month, c.iata_code, c.carrier_name;
GO
