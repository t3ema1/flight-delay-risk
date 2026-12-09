# Data dictionary: BTS Marketing Carrier On-Time Performance (flight level)

Grain: **one row = one scheduled flight leg** (natural key: FlightDate, IATA_Code_Operating_Airline,
Flight_Number_Operating_Airline, Origin, Dest, CRSDepTime). Dest was added in Phase 3 after a re-routed flight appeared twice.
All times are **local time at that airport**, as `hhmm` integers. Delays are in minutes (negative = early).
Based on profiling September 2026. **Keep** = loaded into `core`. Dropped columns stay available in `stg`.

## When
| Column | Meaning | Keep |
|---|---|---|
| FlightDate | Scheduled flight date (local) | ✅ |
| Year, Quarter, Month, DayofMonth, DayOfWeek | Parts of the date | ❌ derived in `dim_date` |

## Who
| Column | Meaning | Keep |
|---|---|---|
| IATA_Code_Marketing_Airline | **Brand on the ticket** (e.g. DL). Used for pricing | ✅ |
| DOT_ID_Marketing_Airline | Stable DOT ID of the brand | ✅ (join key) |
| Flight_Number_Marketing_Airline | Flight number as sold | ✅ |
| Marketing_Airline_Network | Same as IATA_Code_Marketing_Airline | ❌ duplicate |
| Operated_or_Branded_Code_Share_Partners | e.g. `DL_CODESHARE` = sold as Delta, flown by a partner | ❌ derivable |
| IATA_Code_Operating_Airline | **Airline that flies the plane** (e.g. OO = SkyWest) | ✅ |
| DOT_ID_Operating_Airline | Stable DOT ID of the operator | ✅ (join key) |
| Flight_Number_Operating_Airline | Operator's flight number (part of the natural key) | ✅ |
| Operating_Airline | Same as IATA_Code_Operating_Airline | ❌ duplicate |
| Originally_Scheduled_Code_Share_* (4 cols) | Rarely filled | ❌ |
| Duplicate | Always 'N' | ❌ (checked in tests) |
| Tail_Number | Aircraft registration. NULL for some cancelled flights | ✅ (aircraft rotation) |

## Where
| Column | Meaning | Keep |
|---|---|---|
| OriginAirportID / DestAirportID | Stable airport ID; use this for joins | ✅ |
| Origin / Dest | IATA code (e.g. ATL) | ✅ |
| OriginCityMarketID / DestCityMarketID | Groups airports serving the same city (e.g. JFK/LGA/EWR) | ✅ |
| OriginCityName, OriginState (and Dest…) | Display names | ✅ in `dim_airport` |
| *AirportSeqID, StateFips, StateName, Wac | Versioned IDs and codes | ❌ |
| Distance | Route distance in miles (constant per route) | ✅ |
| DistanceGroup | 250-mile bands | ❌ derived |

## Schedule vs actual
| Column | Meaning | Keep |
|---|---|---|
| CRSDepTime / CRSArrTime | Scheduled departure / arrival (hhmm). "CRS" = the airline's reservation system | ✅ |
| DepTime / ArrTime | Actual gate departure / arrival (hhmm, can be `2400`). NULL if cancelled | ✅ |
| DepDelay / ArrDelay | Actual minus scheduled, in minutes. **NULL for cancelled and diverted** | ✅ |
| DepDel15 / ArrDel15 | 1 if delay ≥ 15 min | ✅ |
| DepDelayMinutes / ArrDelayMinutes | Delay with early flights set to 0 | ❌ derived |
| DepartureDelayGroups / ArrivalDelayGroups | 15-minute bands | ❌ derived |
| DepTimeBlk / ArrTimeBlk | Scheduled hour block (e.g. 1600-1659) | ✅ |
| TaxiOut, WheelsOff, WheelsOn, TaxiIn | Taxi minutes and wheels-off/on times | ✅ |
| CRSElapsedTime / ActualElapsedTime / AirTime | Scheduled and actual gate-to-gate time, airborne time | ✅ |

## Disruptions
| Column | Meaning | Keep |
|---|---|---|
| Cancelled | 1 = cancelled | ✅ |
| CancellationCode | A = carrier, B = weather, C = NAS (air-traffic system), D = security | ✅ |
| Diverted | 1 = landed somewhere other than planned | ✅ |
| DivAirportLandings | Number of diversion landings. **9 = returned to origin** (then either cancelled or flew later) | ✅ |
| DivReachedDest / DivArrDelay | Diverted flight eventually reached destination, and its final delay | ✅ |
| Div1Airport | First diversion airport | ✅ |
| Div1* details, Div2–Div5 (always empty) | Diversion details | ❌ |
| FirstDepTime, TotalAddGTime, LongestAddGTime | Gate return details (rare) | ❌ |
| Flights | Always 1 | ❌ |

## Delay causes (minutes; filled only when ArrDelay ≥ 15)
| Column | Meaning |
|---|---|
| CarrierDelay | Airline's fault: crew, maintenance, cleaning, baggage |
| WeatherDelay | Extreme weather |
| NASDelay | National Aviation System: air-traffic control, congestion, non-extreme weather |
| SecurityDelay | Security breach, evacuation |
| LateAircraftDelay | Plane arrived late from its previous flight |

The five usually add up to ArrDelay. In rare cases all five are 0 → "unattributed".

## Derived business fields (computed in `core`)
| Field | Rule |
|---|---|
| flight_status | completed / cancelled / diverted |
| is_on_time | completed AND ArrDelay < 15 |
| is_claim | ArrDelay ≥ CLAIM_DELAY_MINUTES (180) OR Cancelled OR Diverted |
| dep_hour | Scheduled departure hour (0–23), from CRSDepTime |
| is_partner_operated | Operating carrier ≠ marketing carrier |
| returned_to_origin | DivAirportLandings = 9 |
