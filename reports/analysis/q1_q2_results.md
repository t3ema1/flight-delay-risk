# Q1 & Q2 results (generated)

Data: 28,420,378 flights, Jan 2023 – Sep 2026. Rates: on-time over completed flights; claim, cancelled and 3h-late over all scheduled flights.

## Q1. Reliability landscape

**Overall:** on-time 78.5%, cancelled 1.55%, diverted 0.27%, 3h+ late 1.52%, **claim rate 3.33%**.

### By year (2026 = Jan–Sep only)

|   Year |   Flights |   On-time % |   Cancelled % |   Claim % |
|-------:|----------:|------------:|--------------:|----------:|
|   2023 | 7,278,739 |       79.57 |          1.29 |      2.84 |
|   2024 | 7,546,968 |       79.38 |          1.36 |      3.05 |
|   2025 | 7,736,770 |       77.82 |          1.53 |      3.43 |
|   2026 | 5,857,901 |       76.75 |          2.13 |      4.18 |

### By brand (marketing carrier)

![Claim rate by brand](../figures/q1_claim_rate_by_brand.png)

| Brand              |   Active |   Flights |   On-time % |   Cancelled % |   3h+ late % |   Claim % |
|:-------------------|---------:|----------:|------------:|--------------:|-------------:|----------:|
| Hawaiian Airlines  |        0 |   239,581 |       81.14 |          1.06 |         0.55 |      1.7  |
| Southwest Airlines |        1 | 5,288,211 |       77.81 |          0.91 |         0.74 |      1.88 |
| Alaska Airlines    |        1 | 1,597,454 |       79.74 |          1.23 |         0.63 |      2.12 |
| Delta Air Lines    |        1 | 5,898,961 |       82.24 |          1.45 |         1.36 |      3.04 |
| Allegiant Air      |        1 |   458,126 |       75.29 |          0.9  |         2.18 |      3.37 |
| United Airlines    |        1 | 5,284,645 |       79.24 |          1.63 |         1.82 |      3.77 |
| Spirit Airlines    |        0 |   766,691 |       74.26 |          2.08 |         1.79 |      4.06 |
| American Airlines  |        1 | 7,205,798 |       77.16 |          1.97 |         1.95 |      4.22 |
| Frontier Airlines  |        1 |   749,757 |       70.99 |          2.09 |         2.3  |      4.57 |
| JetBlue Airways    |        1 |   931,154 |       71.95 |          2.24 |         2.37 |      5    |

### Own aircraft vs regional partner (claim %)

| brand_name        |   Own aircraft |   Partner-operated |   Partner share of flights % |   Partner vs own (pp) |
|:------------------|---------------:|-------------------:|-----------------------------:|----------------------:|
| Alaska Airlines   |           2.23 |               1.93 |                        37.8  |                 -0.3  |
| American Airlines |           4.25 |               4.19 |                        49.39 |                 -0.06 |
| Delta Air Lines   |           2.73 |               3.62 |                        35.57 |                  0.89 |
| United Airlines   |           3.18 |               4.49 |                        44.77 |                  1.31 |

### Seasonality (all years)

|   Month |   Flights |   On-time % |   Cancelled % |   Claim % |
|--------:|----------:|------------:|--------------:|----------:|
|       1 | 2,358,268 |       78.56 |          3.43 |      5.22 |
|       2 | 2,217,286 |       81.26 |          1.57 |      2.94 |
|       3 | 2,585,452 |       78.12 |          1.57 |      3.36 |
|       4 | 2,521,354 |       79.76 |          1.02 |      2.55 |
|       5 | 2,610,852 |       77.7  |          1.04 |      2.88 |
|       6 | 2,611,336 |       73.74 |          1.71 |      4.04 |
|       7 | 2,709,605 |       71.42 |          2.69 |      5.55 |
|       8 | 2,640,182 |       76.6  |          1.64 |      3.77 |
|       9 | 2,478,142 |       81.81 |          0.81 |      2.17 |
|      10 | 1,960,153 |       83.79 |          0.62 |      1.61 |
|      11 | 1,844,599 |       83.8  |          1.08 |      2.22 |
|      12 | 1,883,149 |       78.68 |          0.93 |      2.71 |

### Time of day

|   Departure hour |   Flights |   Claim % |
|-----------------:|----------:|----------:|
|                5 |   780,743 |      3.03 |
|                6 | 1,959,312 |      2.91 |
|                7 | 1,993,009 |      2.56 |
|                8 | 1,924,250 |      2.38 |
|                9 | 1,617,720 |      2.33 |
|               10 | 1,789,067 |      2.53 |
|               11 | 1,762,476 |      2.61 |
|               12 | 1,736,689 |      3    |
|               13 | 1,691,803 |      3.1  |
|               14 | 1,675,549 |      3.56 |
|               15 | 1,632,813 |      3.81 |
|               16 | 1,637,840 |      4.04 |
|               17 | 1,798,377 |      4.43 |
|               18 | 1,715,506 |      4.34 |
|               19 | 1,537,595 |      4.42 |
|               20 | 1,268,425 |      4.19 |
|               21 |   939,754 |      4.01 |
|               22 |   664,988 |      4.05 |
|               23 |   228,207 |      2.96 |

| Departure band   |   Flights |   On-time % |   Claim % |
|:-----------------|----------:|------------:|----------:|
| Early 05-08      | 6,657,314 |       88.13 |      2.67 |
| Morning 09-11    | 5,169,263 |       82.92 |      2.49 |
| Midday 12-14     | 5,104,041 |       77.74 |      3.22 |
| Afternoon 15-17  | 5,069,030 |       72.03 |      4.1  |
| Evening 18-20    | 4,521,526 |       69.37 |      4.32 |
| Night 21-04      | 1,899,204 |       72.89 |      3.86 |

### Day of week

| Day       |   Flights |   On-time % |   Claim % |
|:----------|----------:|------------:|----------:|
| Monday    | 4,252,868 |       77.88 |      3.69 |
| Tuesday   | 3,891,666 |       81.81 |      3.01 |
| Wednesday | 3,946,169 |       80.84 |      2.85 |
| Thursday  | 4,208,387 |       77.36 |      3.13 |
| Friday    | 4,236,275 |       76.7  |      3.37 |
| Saturday  | 3,677,643 |       79.44 |      3.21 |
| Sunday    | 4,207,370 |       75.75 |      4    |

### Departure airports (56 airports with 100k+ departures)

**Lowest claim rate**

| Airport   | Region        |   Flights |   On-time % |   Cancelled % |   Claim % |
|:----------|:--------------|----------:|------------:|--------------:|----------:|
| OAK       | Contiguous US |   148,856 |       81.3  |          0.71 |      1.32 |
| SJC       | Contiguous US |   185,301 |       83.75 |          0.69 |      1.38 |
| SMF       | Contiguous US |   213,048 |       82.98 |          0.71 |      1.6  |
| BOI       | Contiguous US |   103,036 |       83.72 |          0.53 |      1.62 |
| HNL       | Hawaii        |   226,001 |       83.79 |          1.03 |      1.68 |
| OGG       | Hawaii        |   101,562 |       83.85 |          1.05 |      1.74 |
| SEA       | Contiguous US |   690,384 |       79.64 |          0.84 |      1.77 |
| PDX       | Contiguous US |   272,466 |       83.82 |          0.87 |      1.81 |
| SLC       | Contiguous US |   429,365 |       83.31 |          0.65 |      1.87 |
| PHX       | Contiguous US |   720,079 |       80.11 |          0.69 |      1.88 |

**Highest claim rate**

| Airport   | Region        |   Flights |   On-time % |   Cancelled % |   Claim % |
|:----------|:--------------|----------:|------------:|--------------:|----------:|
| LGA       | Contiguous US |   620,410 |       77.85 |          3.43 |      5.49 |
| EWR       | Contiguous US |   526,007 |       76.82 |          3.01 |      5.29 |
| DCA       | Contiguous US |   545,132 |       76.91 |          2.88 |      5.05 |
| JFK       | Contiguous US |   474,478 |       76.68 |          2.71 |      4.8  |
| DJT       | Contiguous US |   110,998 |       75.54 |          1.91 |      4.54 |
| DFW       | Contiguous US | 1,158,397 |       73.11 |          2.21 |      4.39 |
| PHL       | Contiguous US |   453,699 |       77.56 |          2.03 |      4.28 |
| FLL       | Contiguous US |   337,477 |       71.78 |          1.82 |      4.16 |
| ORD       | Contiguous US | 1,270,339 |       74.4  |          1.8  |      4    |
| BOS       | Contiguous US |   540,632 |       77    |          2.05 |      3.99 |

![Busiest airports](../figures/q1_claim_rate_busiest_airports.png)

## Q2. Delay causes

### Share of all delay minutes (flights arriving 15+ min late)

|                          |   Share % |
|:-------------------------|----------:|
| Late incoming plane      |      40.5 |
| Airline issues           |      33.5 |
| Air traffic & congestion |      19.8 |
| Extreme weather          |       6.1 |
| Security                 |       0.2 |

![Causes by hour](../figures/q2_delay_causes_by_hour.png)

Delay minutes per flight by cause, selected hours:

|   crs_dep_hour |   Late incoming plane |   Airline issues |   Air traffic & congestion |   Extreme weather |   Security |
|---------------:|----------------------:|-----------------:|---------------------------:|------------------:|-----------:|
|              6 |                   1.3 |              5.2 |                        1.6 |               0.6 |          0 |
|              9 |                   3.3 |              3.9 |                        2.3 |               0.5 |          0 |
|             12 |                   5.8 |              4.4 |                        3   |               0.8 |          0 |
|             15 |                   7.8 |              5.3 |                        4.3 |               1.2 |          0 |
|             18 |                  10.5 |              5.9 |                        4.2 |               1.3 |          0 |
|             21 |                   9.7 |              7.1 |                        2.5 |               1.4 |          0 |

### Cause mix by month (share of delay minutes, %): barely changes through the year

|   month |   Late incoming plane |   Airline issues |   Air traffic & congestion |   Extreme weather |   Security |
|--------:|----------------------:|-----------------:|---------------------------:|------------------:|-----------:|
|       1 |                  37.5 |             34.5 |                       18.9 |               8.9 |        0.2 |
|       2 |                  37.9 |             36   |                       19.8 |               6.1 |        0.2 |
|       3 |                  40.5 |             33.1 |                       20.9 |               5.3 |        0.2 |
|       4 |                  40.8 |             33.3 |                       20.5 |               5.3 |        0.2 |
|       5 |                  41   |             31.6 |                       20.7 |               6.4 |        0.1 |
|       6 |                  41.8 |             32.5 |                       19.1 |               6.4 |        0.2 |
|       7 |                  42.3 |             32.8 |                       18.6 |               6.2 |        0.1 |
|       8 |                  41.5 |             32.5 |                       19.7 |               6.1 |        0.1 |
|       9 |                  39.5 |             33.8 |                       21.5 |               5   |        0.1 |
|      10 |                  39.9 |             38   |                       18.5 |               3.4 |        0.2 |
|      11 |                  38.2 |             34.6 |                       22.4 |               4.6 |        0.2 |
|      12 |                  41.4 |             33.6 |                       18   |               6.8 |        0.2 |

### Cause mix by brand (share of each brand's delay minutes)

| brand_name         |   Carrier-caused % |   Late aircraft % |   NAS % |   Weather % |
|:-------------------|-------------------:|------------------:|--------:|------------:|
| Delta Air Lines    |               46   |              26.9 |    19.3 |         7.7 |
| JetBlue Airways    |               34.8 |              41.1 |    21.4 |         2.6 |
| American Airlines  |               31.7 |              45.1 |    15.4 |         7.7 |
| Allegiant Air      |               31.6 |              38.3 |    18.9 |        10.9 |
| United Airlines    |               31.5 |              37.7 |    24.2 |         6.6 |
| Alaska Airlines    |               29.2 |              40.7 |    25.6 |         4.1 |
| Southwest Airlines |               27.6 |              51.5 |    18.1 |         2.5 |
| Frontier Airlines  |               27.3 |              51.7 |    18.4 |         2.6 |

### Cancellation reasons

| reason   |   flights |   share % |
|:---------|----------:|----------:|
| Carrier  |    106826 |      24.3 |
| Weather  |    261892 |      59.6 |
| NAS      |     70511 |      16   |
| Security |       348 |       0.1 |

![Cancellation reasons by month](../figures/q2_cancellation_reasons_by_month.png)

Cancellation rate by reason (% of scheduled flights) and weather's share of cancellations:

|     |   Weather |   Airline issues |   Air traffic & congestion |   Weather share of cancellations % |
|:----|----------:|-----------------:|---------------------------:|-----------------------------------:|
| Jan |      2.63 |             0.61 |                       0.17 |                              76.78 |
| Feb |      1.25 |             0.26 |                       0.07 |                              79.36 |
| Mar |      0.97 |             0.4  |                       0.21 |                              61.45 |
| Apr |      0.61 |             0.26 |                       0.15 |                              59.96 |
| May |      0.66 |             0.25 |                       0.12 |                              63.66 |
| Jun |      0.91 |             0.45 |                       0.35 |                              53.43 |
| Jul |      1.24 |             0.89 |                       0.56 |                              46.16 |
| Aug |      0.88 |             0.41 |                       0.34 |                              53.85 |
| Sep |      0.35 |             0.19 |                       0.27 |                              42.99 |
| Oct |      0.37 |             0.16 |                       0.1  |                              58.74 |
| Nov |      0.38 |             0.21 |                       0.49 |                              35.03 |
| Dec |      0.58 |             0.25 |                       0.09 |                              62.62 |
