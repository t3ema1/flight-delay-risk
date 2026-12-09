-- core dimensions. Safe to re-run.
USE FlightRisk;
GO

-- One row per airline, keyed by the stable DOT carrier ID. Covers both marketing brands and operators.
IF OBJECT_ID(N'core.dim_carrier') IS NULL
CREATE TABLE core.dim_carrier (
    carrier_id     int           NOT NULL PRIMARY KEY,   -- BTS DOT_ID
    iata_code      varchar(3)    NOT NULL,
    carrier_name   nvarchar(100) NOT NULL,
    carrier_type   varchar(20)   NOT NULL,               -- Network / Low-cost / Ultra-low-cost / Regional / Unknown
    is_brand       bit           NOT NULL DEFAULT 0,     -- appears as a marketing carrier
    is_operator    bit           NOT NULL DEFAULT 0,     -- appears as an operating carrier
    first_seen_month char(7)     NOT NULL,
    last_seen_month  char(7)     NOT NULL
);
GO

-- One row per airport, keyed by the stable BTS AirportID (IATA codes can change over time).
IF OBJECT_ID(N'core.dim_airport') IS NULL
CREATE TABLE core.dim_airport (
    airport_id       int           NOT NULL PRIMARY KEY,
    iata_code        varchar(4)    NOT NULL,
    airport_name     nvarchar(150) NULL,
    city_name        nvarchar(100) NULL,
    state_code       char(2)       NULL,
    state_name       nvarchar(60)  NULL,
    city_market_id   int           NULL,                 -- groups airports serving one city (JFK/LGA/EWR)
    region           varchar(20)   NOT NULL,             -- Contiguous US / Alaska / Hawaii / US Territories
    latitude         decimal(9,6)  NULL,
    longitude        decimal(9,6)  NULL,
    time_zone        varchar(40)   NULL,                 -- IANA name, e.g. America/New_York
    first_seen_month char(7)       NOT NULL,
    last_seen_month  char(7)       NOT NULL
);
GO

-- One row per directional route (origin -> destination).
IF OBJECT_ID(N'core.dim_route') IS NULL
CREATE TABLE core.dim_route (
    route_id           int IDENTITY(1,1) PRIMARY KEY,
    origin_airport_id  int          NOT NULL,
    dest_airport_id    int          NOT NULL,
    route_code         varchar(9)   NOT NULL,            -- e.g. ATL-MCO
    distance_miles     smallint     NULL,
    distance_band      varchar(20)  NULL,
    CONSTRAINT uq_dim_route UNIQUE (origin_airport_id, dest_airport_id)
);
GO

-- Calendar 2018-2030, built once.
IF OBJECT_ID(N'core.dim_date') IS NULL
BEGIN
    CREATE TABLE core.dim_date (
        date_key      int          NOT NULL PRIMARY KEY,  -- YYYYMMDD
        [date]        date         NOT NULL,
        [year]        smallint     NOT NULL,
        [quarter]     tinyint      NOT NULL,
        [month]       tinyint      NOT NULL,
        month_name    varchar(10)  NOT NULL,
        year_month    char(7)      NOT NULL,              -- YYYY-MM
        day_of_month  tinyint      NOT NULL,
        day_of_week   tinyint      NOT NULL,              -- 1 = Monday ... 7 = Sunday (BTS convention)
        day_name      varchar(10)  NOT NULL,
        is_weekend    bit          NOT NULL,
        season        varchar(6)   NOT NULL               -- Winter / Spring / Summer / Fall
    );

    WITH d AS (
        SELECT CAST('2018-01-01' AS date) AS dt
        UNION ALL SELECT DATEADD(day, 1, dt) FROM d WHERE dt < '2030-12-31'
    )
    INSERT core.dim_date
    SELECT
        YEAR(dt) * 10000 + MONTH(dt) * 100 + DAY(dt),
        dt, YEAR(dt), DATEPART(quarter, dt), MONTH(dt),
        DATENAME(month, dt), FORMAT(dt, 'yyyy-MM'), DAY(dt),
        (DATEDIFF(day, '19000101', dt) % 7) + 1,           -- 1900-01-01 was a Monday; independent of DATEFIRST
        DATENAME(weekday, dt),
        CASE WHEN (DATEDIFF(day, '19000101', dt) % 7) >= 5 THEN 1 ELSE 0 END,
        CASE WHEN MONTH(dt) IN (12, 1, 2) THEN 'Winter' WHEN MONTH(dt) IN (3, 4, 5) THEN 'Spring'
             WHEN MONTH(dt) IN (6, 7, 8) THEN 'Summer' ELSE 'Fall' END
    FROM d
    OPTION (MAXRECURSION 0);
END;
GO
