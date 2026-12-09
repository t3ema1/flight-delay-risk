-- stg: one BTS month at a time, loaded as-is (selected columns, original names). Safe to re-run.
USE FlightRisk;
GO

IF OBJECT_ID(N'stg.flights') IS NULL
CREATE TABLE stg.flights (
    FlightDate                       date         NOT NULL,
    IATA_Code_Marketing_Airline      varchar(3)   NOT NULL,
    DOT_ID_Marketing_Airline         int          NOT NULL,
    Flight_Number_Marketing_Airline  int          NULL,
    IATA_Code_Operating_Airline      varchar(3)   NOT NULL,
    DOT_ID_Operating_Airline         int          NOT NULL,
    Flight_Number_Operating_Airline  int          NULL,      -- NULL seen once (2024-08); stored as 0 in core
    Tail_Number                      varchar(10)  NULL,
    OriginAirportID                  int          NOT NULL,
    Origin                           varchar(4)   NOT NULL,
    OriginCityMarketID               int          NULL,
    OriginCityName                   nvarchar(100) NULL,
    OriginState                      char(2)      NULL,
    OriginStateName                  nvarchar(60) NULL,
    DestAirportID                    int          NOT NULL,
    Dest                             varchar(4)   NOT NULL,
    DestCityMarketID                 int          NULL,
    DestCityName                     nvarchar(100) NULL,
    DestState                        char(2)      NULL,
    DestStateName                    nvarchar(60) NULL,
    CRSDepTime                       smallint     NOT NULL,
    DepTime                          smallint     NULL,
    DepDelay                         smallint     NULL,
    DepDel15                         tinyint      NULL,
    DepTimeBlk                       char(9)      NULL,
    TaxiOut                          smallint     NULL,
    WheelsOff                        smallint     NULL,
    WheelsOn                         smallint     NULL,
    TaxiIn                           smallint     NULL,
    CRSArrTime                       smallint     NULL,
    ArrTime                          smallint     NULL,
    ArrDelay                         smallint     NULL,
    ArrDel15                         tinyint      NULL,
    ArrTimeBlk                       char(9)      NULL,
    Cancelled                        tinyint      NOT NULL,
    CancellationCode                 char(1)      NULL,
    Diverted                         tinyint      NOT NULL,
    CRSElapsedTime                   smallint     NULL,
    ActualElapsedTime                smallint     NULL,
    AirTime                          smallint     NULL,
    Distance                         smallint     NULL,
    CarrierDelay                     smallint     NULL,
    WeatherDelay                     smallint     NULL,
    NASDelay                         smallint     NULL,
    SecurityDelay                    smallint     NULL,
    LateAircraftDelay                smallint     NULL,
    DivAirportLandings               tinyint      NULL,
    DivReachedDest                   tinyint      NULL,
    DivArrDelay                      smallint     NULL,
    Div1Airport                      varchar(4)   NULL,
    [Duplicate]                      char(1)      NULL
);
GO

-- Migration for databases created before the column became nullable.
IF EXISTS (SELECT 1 FROM sys.columns WHERE object_id = OBJECT_ID(N'stg.flights')
           AND name = 'Flight_Number_Operating_Airline' AND is_nullable = 0)
    ALTER TABLE stg.flights ALTER COLUMN Flight_Number_Operating_Airline int NULL;
GO

-- Reference data, refreshed by the loader on every run.
IF OBJECT_ID(N'stg.carrier_ref') IS NULL
CREATE TABLE stg.carrier_ref (
    iata_code    varchar(3)    NOT NULL,
    carrier_name nvarchar(100) NOT NULL,
    carrier_type varchar(20)   NOT NULL
);
GO

IF OBJECT_ID(N'stg.airport_ref') IS NULL
CREATE TABLE stg.airport_ref (
    iata_code    varchar(4)    NOT NULL,
    airport_name nvarchar(150) NULL,
    latitude     decimal(9,6)  NULL,
    longitude    decimal(9,6)  NULL,
    time_zone    varchar(40)   NULL
);
GO
