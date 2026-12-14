-- mart: the views Power BI imports (Phase 5). A small star schema: one summary fact and five dimensions.
-- Column names are technical here; friendly names are set in the Power BI model.
USE FlightRisk;
GO

-- Fact. Grain: month x airline (brand) x departure airport x scheduled departure hour. About 0.5M rows instead of 28M.
CREATE OR ALTER VIEW mart.pbi_flights
AS
WITH keyed AS (
    SELECT f.*,
           CAST(f.load_month + '-01' AS date)                     AS month_start,
           CAST(RIGHT(f.load_month, 2) AS tinyint)                AS month_no,
           CAST(CASE WHEN f.crs_dep_hour BETWEEN 5 AND 8   THEN 1
                     WHEN f.crs_dep_hour BETWEEN 9 AND 11  THEN 2
                     WHEN f.crs_dep_hour BETWEEN 12 AND 14 THEN 3
                     WHEN f.crs_dep_hour BETWEEN 15 AND 17 THEN 4
                     WHEN f.crs_dep_hour BETWEEN 18 AND 20 THEN 5
                     ELSE 6 END AS tinyint)                       AS dep_band_order,
           ISNULL(g.origin_group_id, 0)                           AS origin_group_id   -- 0 = outside the top 40
    FROM mart.flight_summary f
    LEFT JOIN (SELECT DISTINCT origin_group_id FROM mart.price_list) g ON g.origin_group_id = f.origin_airport_id
)
SELECT
    k.month_start, k.mkt_carrier_id AS airline_id, k.origin_airport_id AS airport_id, k.crs_dep_hour AS dep_hour,
    ISNULL(p.tier_id, 0) AS tier_id,                              -- 0 = airline no longer flying, so not priced
    k.flights, k.completed_flights, k.on_time_flights,
    k.cancelled_flights, k.cancelled_weather, k.cancelled_airline, k.cancelled_air_traffic,
    k.diverted_flights, k.very_late_flights, k.claims,
    k.late_plane_min, k.airline_min, k.air_traffic_min, k.weather_min, k.security_min
FROM keyed k
LEFT JOIN mart.price_list p
       ON p.mkt_carrier_id = k.mkt_carrier_id
      AND p.[month]        = k.month_no
      AND p.dep_band_order = k.dep_band_order
      AND p.origin_group_id = k.origin_group_id;
GO

-- Calendar: every day of the loaded months (Power BI needs an unbroken calendar for year-over-year formulas).
CREATE OR ALTER VIEW mart.pbi_date
AS
WITH span AS (
    SELECT CAST(MIN(load_month) + '-01' AS date) AS first_month, CAST(MAX(load_month) + '-01' AS date) AS last_month
    FROM ops.load_log WHERE status = 'succeeded'
), d AS (
    SELECT d.[date], d.[year], d.[month], d.month_name, d.year_month, d.season, s.first_month, s.last_month,
           DATEDIFF(month, d.[date], s.last_month) AS months_before_latest
    FROM core.dim_date d CROSS JOIN span s
    WHERE d.[date] >= s.first_month AND d.[date] <= EOMONTH(s.last_month)
), w AS (
    SELECT d.*, d.months_before_latest / 12 AS year_window,       -- 0 = latest 12 months, 1 = the 12 before, ...
           DATEADD(month, -12 * (d.months_before_latest / 12), d.last_month)      AS window_end,
           DATEADD(month, -12 * (d.months_before_latest / 12) - 11, d.last_month) AS window_start
    FROM d
)
SELECT
    w.[date], w.[year], w.[month], LEFT(w.month_name, 3) AS month_short, w.year_month, w.season,
    DATEFROMPARTS(w.[year], w.[month], 1) AS month_start,
    12 - w.months_before_latest % 12 AS month_order_latest_year,  -- 1 = first month of the latest 12 (e.g. Oct)
    w.year_window,
    CASE WHEN w.window_start >= w.first_month                     -- e.g. 'Oct 2025 - Sep 2026'; incomplete years are named
         THEN FORMAT(w.window_start, 'MMM yyyy', 'en-US') + N' – ' + FORMAT(w.window_end, 'MMM yyyy', 'en-US')
         ELSE N'Before ' + FORMAT(DATEADD(month, 1, w.window_end), 'MMM yyyy', 'en-US') END AS period_label,
    CASE WHEN w.window_start >= w.first_month THEN 'Yes' ELSE 'No' END AS is_full_year,
    CASE WHEN w.year_month > (SELECT MAX(priced_to) FROM mart.price_tier) THEN 'Yes' ELSE 'No' END AS is_after_pricing
FROM w;
GO

CREATE OR ALTER VIEW mart.pbi_airline
AS
SELECT carrier_id AS airline_id, iata_code AS airline_code, carrier_name AS airline_name,
       REPLACE(REPLACE(REPLACE(carrier_name, ' Airlines', ''), ' Air Lines', ''), ' Airways', '') AS airline_short,
       carrier_type AS airline_type,
       CASE WHEN last_seen_month = (SELECT MAX(load_month) FROM ops.load_log WHERE status = 'succeeded')
            THEN 'Yes' ELSE 'No' END AS is_still_flying
FROM core.dim_carrier
WHERE is_brand = 1;
GO

CREATE OR ALTER VIEW mart.pbi_airport
AS
WITH yearly AS (                                                  -- departures in the latest 12 months, to rank airports
    SELECT f.origin_airport_id, SUM(f.flights) AS departures
    FROM mart.flight_summary f
    WHERE f.load_month > (SELECT FORMAT(DATEADD(month, -12, CAST(MAX(load_month) + '-01' AS date)), 'yyyy-MM')
                          FROM ops.load_log WHERE status = 'succeeded')
    GROUP BY f.origin_airport_id
)
SELECT a.airport_id, a.iata_code AS airport_code, a.airport_name,
       LEFT(a.city_name, CHARINDEX(',', a.city_name + ',') - 1) AS city,
       a.state_name, a.region, a.latitude, a.longitude,
       a.iata_code + ' ' + LEFT(a.city_name, CHARINDEX(',', a.city_name + ',') - 1) AS airport_label,
       ISNULL(y.departures, 0) AS departures_latest_year,
       RANK() OVER (ORDER BY ISNULL(y.departures, 0) DESC) AS busiest_rank
FROM core.dim_airport a
LEFT JOIN yearly y ON y.origin_airport_id = a.airport_id;
GO

-- Departure hour 0-23 with the six time bands used for pricing.
CREATE OR ALTER VIEW mart.pbi_departure_time
AS
SELECT h.dep_hour,
       RIGHT('0' + CAST(h.dep_hour AS varchar(2)), 2) + ':00' AS hour_label,
       (h.dep_hour + 19) % 24 AS hour_order,                      -- the flying day starts at 05:00
       b.band_order, b.band_name
FROM (VALUES (0),(1),(2),(3),(4),(5),(6),(7),(8),(9),(10),(11),(12),(13),(14),(15),(16),(17),(18),(19),(20),(21),(22),(23))
     AS h(dep_hour)
JOIN (VALUES (1, 'Early 05-08', 5, 8), (2, 'Morning 09-11', 9, 11), (3, 'Midday 12-14', 12, 14),
             (4, 'Afternoon 15-17', 15, 17), (5, 'Evening 18-20', 18, 20), (6, 'Night 21-04', 21, 28))
     AS b(band_order, band_name, from_hour, to_hour)
  ON CASE WHEN h.dep_hour < 5 THEN h.dep_hour + 24 ELSE h.dep_hour END BETWEEN b.from_hour AND b.to_hour;
GO

CREATE OR ALTER VIEW mart.pbi_price_tier
AS
SELECT tier_id, tier_name, price_usd, expected_claim_rate, payout_usd, target_loss_ratio, priced_from, priced_to
FROM mart.price_tier
UNION ALL                                                         -- airlines that stopped flying have no price
SELECT 0, 'Not priced', NULL, NULL, NULL, NULL, NULL, NULL;
GO
