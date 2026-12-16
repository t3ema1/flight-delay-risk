# One real flight, from raw file to star schema

This document follows **one real flight** through the pipeline, so each design decision in
[data_model.md](data_model.md) can be seen on actual data.

**The flight:** Delta flight 5314, Atlanta (ATL) → Alexandria, Louisiana (AEX), Friday 2 January 2026.
It was scheduled for 15:15 and arrived **239 minutes late**, so it's a claim.

## In short
| Stop | What happens to the flight |
|---|---|
| 1. **Raw file** | The government's file describes it with 119 columns. Most are no use to us |
| 2. **Staging** (`stg`) | We copy the 51 columns we need, unchanged. It's a waiting room where the month is checked |
| 3. **Core** (`core`) | We clean the row, add our own answers ("is it a claim?" Yes: 239 is more than 180), and replace names with ID numbers |
| 4. **Mart** (`mart`) | We join the names back on, so the flight is easy to read and to report on |
| 5. **Price** | Our price for this flight is **$9.99**, and we would have paid the customer **$100** |

Read this file first, then [data_model.md](data_model.md), which explains the whole database.

---

## Step 1. What BTS gives us (the raw file)

Each month is a ZIP with one CSV: about **600,000 rows** (one per flight) and **119 columns**. One raw row has this many fields:

```
Year, Quarter, Month, DayofMonth, DayOfWeek, FlightDate, Marketing_Airline_Network,
Operated_or_Branded_Code_Share_Partners, DOT_ID_Marketing_Airline, IATA_Code_Marketing_Airline,
Flight_Number_Marketing_Airline, ... OriginAirportID, OriginAirportSeqID, OriginCityMarketID, Origin,
OriginCityName, OriginState, OriginStateFips, OriginStateName, OriginWac, DestAirportID, ... CRSDepTime,
DepTime, DepDelay, DepDelayMinutes, DepDel15, DepartureDelayGroups, DepTimeBlk, TaxiOut, WheelsOff, ...
Cancelled, CancellationCode, Diverted, ... CarrierDelay, WeatherDelay, NASDelay, SecurityDelay,
LateAircraftDelay, ... Div1Airport, Div1AirportID, ... Div5TailNum, Duplicate, (empty column 119)
```

Our flight, showing only the columns we keep (51 of 119):

| Group | Raw column | Value |
|---|---|---|
| When | `FlightDate` | 2026-01-02 |
| Who sold the ticket | `IATA_Code_Marketing_Airline` / `DOT_ID_Marketing_Airline` / `Flight_Number_Marketing_Airline` | DL / 19790 / 5314 |
| Who flew the plane | `IATA_Code_Operating_Airline` / `DOT_ID_Operating_Airline` / `Flight_Number_Operating_Airline` | 9E / 20363 / 5314 |
| Aircraft | `Tail_Number` | N136EV |
| From | `OriginAirportID`, `Origin`, `OriginCityName`, `OriginState`, `OriginStateName` | 10397, ATL, Atlanta, GA, GA, Georgia |
| To | `DestAirportID`, `Dest`, `DestCityName`, `DestState`, `DestStateName` | 10185, AEX, Alexandria, LA, LA, Louisiana |
| Schedule | `CRSDepTime`, `CRSArrTime`, `CRSElapsedTime`, `Distance` | 1515, 1604, 109, 500 |
| What happened | `DepTime`, `DepDelay`, `TaxiOut`, `ArrTime`, `ArrDelay` | 1822, 187, 79, 2003, **239** |
| Disruption | `Cancelled`, `CancellationCode`, `Diverted`, `DivAirportLandings` | 0, empty, 0, 0 |
| Why late (minutes) | `CarrierDelay`, `WeatherDelay`, `NASDelay`, `SecurityDelay`, `LateAircraftDelay` | **187**, 0, **52**, 0, 0 |

### What's wrong with using the raw file directly

| Problem seen in the raw data | Example from this flight | Decision it led to |
|---|---|---|
| **Too many columns.** 119 columns, most of them unused (Div2–Div5 diversion details, FIPS codes, "Wac" codes, delay groups) | Our flight has empty `Div1Airport` … `Div5TailNum` | Keep only the **51 columns** the questions need |
| **The same text repeats in every row.** Airline names, city names and state names are repeated on every flight | In January 2026 alone, "Atlanta, GA / Georgia" appears in **27,223** rows and Delta in **127,122** rows. Across all months, Delta's details would repeat **5.9 million** times | Store each airline and airport **once**, in a dimension table. The flight row keeps only its ID number → **star schema** |
| **Two airlines per flight.** The ticket says Delta, but Endeavor Air (9E) flew the plane | 47,924 of Delta's 127,122 January flights (38%) were flown by partners | One airline table, linked **twice** from each flight: as the brand and as the operator (role-playing dimension) |
| **Codes can change, IDs don't.** 3-letter codes are for people; BTS also gives a stable numeric ID | ATL = `10397`, AEX = `10185`. Palm Beach changed from PBI to DJT in 2026 but kept ID `14027` | Use the **numeric IDs as keys** |
| **Times are numbers, not times.** `1515` means 15:15 local time. `2400` can appear for midnight | `CRSDepTime = 1515`, `DepTime = 1822` | Build a real date-time: 2026-01-02 15:15, and the actual departure = scheduled + 187 min = 18:22 |
| **Business rules aren't in the file.** BTS has no "claim" or "partner" column | `ArrDelay = 239`, so ≥ 180 | Compute `is_claim`, `is_on_time`, `is_partner_operated` and `flight_status` **once**, during the load |
| **Data can be broken.** A new file might have missing columns, wrong dates or bad values | (This flight is fine, but May 2023, Aug 2024 and Jan 2026 each had a surprise) | Land the file in **staging** first, run **15 tests**, and only then commit it to **core** |
| **Column names are long and inconsistent** | `Flight_Number_Operating_Airline`, `DayofMonth` vs `DayOfWeek`, `Operating_Airline ` (with a trailing space) | Rename to one consistent style: `op_flight_number`, `dep_delay_min`, … |

---

## Step 2. Staging (`stg.flights`): the same row, unchanged

The 51 kept columns are copied **with their original BTS names and values**. Nothing is cleaned yet.
This gives one place to check the file before any of it reaches the permanent tables. `stg` holds only one month:
it's emptied before each load, so it always holds the last month loaded. When January 2026 was loaded, it held that
month's 602,953 flights, including this one.

---

## Step 3. Core: the row is split into a fact plus dimensions

The single wide raw row becomes **one narrow row in `fact_flights`** that points to **rows in four dimension tables**:

```
                          dim_date  20260102
                          2026-01-02, Friday, January, Q1, Winter, weekday
                                     │ date_key
  dim_carrier 19790                  │                  dim_airport 10397
  DL Delta Air Lines, Network ◄─ mkt_carrier_id     origin_airport_id ─► ATL Hartsfield-Jackson Atlanta
                                ┌────────────────────────────┐            Atlanta, GA, America/New_York
                                │ fact_flights (one row)     │
                                │ 5314, 15:15 sched., 18:22 dep│
                                │ dep delay 187, arr delay 239│
                                │ carrier 187, NAS 52 min    │
                                │ is_claim = 1, partner = 1  │
                                └────────────────────────────┘
  dim_carrier 20363                  │                  dim_airport 10185
  9E Endeavor Air, Regional  ◄─ op_carrier_id         dest_airport_id ─► AEX Alexandria International
                                     │ route_id                           Alexandria, LA, America/Chicago
                          dim_route  297
                          ATL-AEX, 500 miles, Medium (500-1499 mi)
```

### The fact row (`core.fact_flights`), real values
| Column | Value | Came from |
|---|---|---|
| `date_key` | 20260102 | `FlightDate` → key into `dim_date` |
| `mkt_carrier_id` | 19790 | `DOT_ID_Marketing_Airline` → `dim_carrier` (as **brand**) |
| `op_carrier_id` | 20363 | `DOT_ID_Operating_Airline` → `dim_carrier` (as **operator**) |
| `origin_airport_id` / `dest_airport_id` | 10397 / 10185 | `OriginAirportID` / `DestAirportID` → `dim_airport` |
| `route_id` | 297 | looked up from origin + destination → `dim_route` |
| `op_flight_number`, `tail_number` | 5314, N136EV | copied |
| `crs_dep_time`, `crs_dep_hour`, `crs_dep_local` | 1515, 15, 2026-01-02 15:15 | `CRSDepTime`, converted |
| `actual_dep_local` | 2026-01-02 18:22 | scheduled time + `DepDelay` |
| `dep_delay_min`, `arr_delay_min` | 187, 239 | `DepDelay`, `ArrDelay` |
| `taxi_out_min`, `air_time_min` | 79, 78 | `TaxiOut`, `AirTime` |
| `carrier_delay_min`, `nas_delay_min` (others 0) | 187, 52 | `CarrierDelay`, `NASDelay` |
| `is_cancelled`, `is_diverted` | 0, 0 | `Cancelled`, `Diverted` |
| **`flight_status`** | completed | *computed*: not cancelled, not diverted, has an arrival delay |
| **`is_on_time`** | 0 | *computed*: completed **and** arrival delay < 15 |
| **`is_partner_operated`** | 1 | *computed*: operator (9E) ≠ brand (DL) |
| **`is_claim`** | **1** | *computed*: 239 ≥ 180 (or cancelled, or diverted) |
| `load_month`, `loaded_at` | 2026-01, 2026-12-09 07:12 | added by the pipeline, for auditing |

The fact row has **no names or cities**, only numbers, IDs and 0/1 flags. That's why all 28.4M of them, plus everything else, fit in a 1.8 GB database.

### The dimension rows it points to, real values
**`dim_carrier`** (21 rows in total)
| carrier_id | iata_code | carrier_name | carrier_type | is_brand | is_operator | first_seen | last_seen |
|---|---|---|---|---|---|---|---|
| 19790 | DL | Delta Air Lines | Network | 1 | 1 | 2023-01 | 2026-09 |
| 20363 | 9E | Endeavor Air | Regional | 0 | 1 | 2023-01 | 2026-09 |

**`dim_airport`** (375 rows)
| airport_id | iata_code | airport_name | city | state | region | time_zone |
|---|---|---|---|---|---|---|
| 10397 | ATL | Hartsfield/Jackson Atlanta International Airport | Atlanta, GA | Georgia | Contiguous US | America/New_York |
| 10185 | AEX | Alexandria International Airport | Alexandria, LA | Louisiana | Contiguous US | America/Chicago |

`carrier_type`, `region`, `time_zone` and coordinates **aren't in the BTS file**. They're added from
`data/reference/carriers.csv` and the `airportsdata` package. A dimension is the natural place to add descriptive
details like these.

**`dim_route`** (7,993 rows)
| route_id | route_code | distance_miles | distance_band |
|---|---|---|---|
| 297 | ATL-AEX | 500 | Medium (500-1499 mi) |

**`dim_date`** (4,748 rows, one per day 2018–2030)
| date_key | date | year | quarter | month_name | day_name | is_weekend | season |
|---|---|---|---|---|---|---|---|
| 20260102 | 2026-01-02 | 2026 | 1 | January | Friday | 0 | Winter |

---

## Step 4. Mart: joining it back together for readers

Analysts and Power BI don't want to write joins every time, so `mart.v_flights_enriched` rejoins the star into
one readable row:

| brand_name | operator_name | is_partner_operated | origin | dest | flight_date | day_name | season | dep_band | distance_band | arr_delay_min | is_claim |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Delta Air Lines | Endeavor Air | 1 | ATL | AEX | 2026-01-02 | Friday | Winter | Afternoon 15-17 | Medium (500-1499 mi) | 239 | 1 |

This looks like the raw file again, but now it's **clean, consistently named, and has the business flags**. It's a
view, so nothing is stored twice.

---

## Step 5. The price: what this flight would have cost and paid

Four facts about the flight decide its price, and all four are known before it departs:

| Airline (brand) | Departure airport | Month | Departure time |
|---|---|---|---|
| Delta | Atlanta | January | Afternoon 15-17 |

For this combination, we expect about **5 claims per 100 flights**. That puts it in tier **C**, which costs **$9.99**
(`mart.price_list` and `mart.price_tier`). The flight arrived 239 minutes late, so the customer would have received **$100**.

---

## How this one flight shows up in the analysis
- Q1 counts it as a **Delta** claim (the brand), not an Endeavor claim, because customers buy from Delta.
- Q2 attributes its delay to the **carrier** (187 min) and the **air-traffic system** (52 min).
- Q3 compares seven facts about each flight, including the day of the week and the distance. Q4 showed that four are enough
  for pricing, so the dashboard's prices use the four in step 5.
