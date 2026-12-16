# Q3 & Q4 results (generated)

Training: 2023-10 to 2025-09, 14,535,758 flights, claim rate 2.99%. Test: 2025-10 to 2026-09, 7,696,738 flights, claim rate 3.95%. Active brands only; 40 busiest origins individually, the rest as 'Other'. 308,418 training cells.

## Q3. What drives claim risk?

### In plain words

To see what *really* drives risk, each factor is changed on its own while everything else about the flights stays as it was (for example: every flight moved to July, same airlines, airports and times). The average flight has a **3.0%** chance of a claim.

![What moves risk](../figures/q3_what_moves_risk.png)

| Factor                      | Safest option      | Riskiest option    |   Difference (points) |
|:----------------------------|:-------------------|:-------------------|----------------------:|
| Month of travel             | Nov 1.1%           | Jul 5.7%           |                   4.6 |
| Airline                     | Southwest 1.7%     | Frontier 4.2%      |                   2.5 |
| Departure airport           | PHX Phoenix 1.7%   | LGA New York 4.1%  |                   2.4 |
| Departure time              | Morning 09-11 2.3% | Evening 18-20 3.9% |                   1.6 |
| Day of week                 | Wednesday 2.7%     | Sunday 3.3%        |                   0.6 |
| Flight distance             | Long 2.7%          | Medium 3.1%        |                   0.3 |
| Flown by a regional partner | Own aircraft 3.0%  | Partner 3.0%       |                   0.1 |

![Risk by factor](../figures/q3_risk_by_factor.png)

![Risk by airport](../figures/q3_risk_by_airport.png)

![Partner check](../figures/q3_partner_check.png)

**Month of travel**

| Option   |   Claim chance, like-for-like % |   Claim rate in raw data % |   Flights |
|:---------|--------------------------------:|---------------------------:|----------:|
| Jan      |                            5.36 |                       5.36 | 1,130,213 |
| Feb      |                            2.44 |                       2.45 | 1,064,027 |
| Mar      |                            2.59 |                       2.6  | 1,237,739 |
| Apr      |                            2.25 |                       2.25 | 1,210,769 |
| May      |                            3.54 |                       3.55 | 1,262,335 |
| Jun      |                            3.89 |                       3.91 | 1,271,482 |
| Jul      |                            5.75 |                       5.72 | 1,316,894 |
| Aug      |                            3.49 |                       3.5  | 1,271,275 |
| Sep      |                            1.58 |                       1.58 | 1,194,915 |
| Oct      |                            1.46 |                       1.45 | 1,233,853 |
| Nov      |                            1.13 |                       1.13 | 1,158,740 |
| Dec      |                            2.03 |                       2.02 | 1,183,516 |

**Departure time**

| Option          |   Claim chance, like-for-like % |   Claim rate in raw data % |   Flights |
|:----------------|--------------------------------:|---------------------------:|----------:|
| Early 05-08     |                            2.37 |                       2.42 | 3,402,630 |
| Morning 09-11   |                            2.27 |                       2.22 | 2,644,952 |
| Midday 12-14    |                            2.85 |                       2.88 | 2,620,971 |
| Afternoon 15-17 |                            3.64 |                       3.64 | 2,598,088 |
| Evening 18-20   |                            3.88 |                       3.88 | 2,327,970 |
| Night 21-04     |                            3.68 |                       3.46 |   941,147 |

**Airline**

| Option    |   Claim chance, like-for-like % |   Claim rate in raw data % |   Flights |
|:----------|--------------------------------:|---------------------------:|----------:|
| Southwest |                            1.7  |                       1.73 | 2,836,565 |
| Alaska    |                            2.36 |                       2.07 |   815,768 |
| Delta     |                            2.63 |                       2.54 | 3,130,061 |
| Allegiant |                            2.89 |                       3.4  |   244,534 |
| JetBlue   |                            3.43 |                       3.7  |   477,661 |
| United    |                            3.46 |                       3.41 | 2,780,642 |
| American  |                            3.81 |                       3.92 | 3,845,672 |
| Frontier  |                            4.22 |                       4.25 |   404,855 |

**Day of week**

| Option    |   Claim chance, like-for-like % |   Claim rate in raw data % |   Flights |
|:----------|--------------------------------:|---------------------------:|----------:|
| Monday    |                            3.07 |                       3.05 | 2,182,331 |
| Tuesday   |                            2.76 |                       2.75 | 1,994,431 |
| Wednesday |                            2.74 |                       2.8  | 2,007,460 |
| Thursday  |                            3.08 |                       3.11 | 2,150,108 |
| Friday    |                            3.14 |                       3.13 | 2,163,542 |
| Saturday  |                            2.77 |                       2.75 | 1,873,675 |
| Sunday    |                            3.3  |                       3.26 | 2,164,211 |

**Flight distance**

| Option   |   Claim chance, like-for-like % |   Claim rate in raw data % |   Flights |
|:---------|--------------------------------:|---------------------------:|----------:|
| Long     |                            2.72 |                       2.53 | 1,728,522 |
| Short    |                            2.96 |                       3.02 | 5,374,197 |
| Medium   |                            3.07 |                       3.07 | 7,433,039 |

**Flown by a regional partner**

| Option       |   Claim chance, like-for-like % |   Claim rate in raw data % |   Flights |
|:-------------|--------------------------------:|---------------------------:|----------:|
| Own aircraft |                            2.96 |                       2.76 | 9,957,367 |
| Partner      |                            3.03 |                       3.47 | 4,578,391 |

**Departure airport** (40 busiest; 'Smaller airports' = all others)

| Airport               |   Claim chance, like-for-like % |   Claim rate in raw data % |   Flights |
|:----------------------|--------------------------------:|---------------------------:|----------:|
| PHX Phoenix           |                            1.71 |                       1.68 |   386,163 |
| SLC Salt Lake City    |                            1.81 |                       1.66 |   226,435 |
| SJC San Jose          |                            1.83 |                       1.25 |    94,914 |
| SMF Sacramento        |                            1.91 |                       1.42 |   110,203 |
| SEA Seattle           |                            1.98 |                       1.68 |   366,082 |
| PDX Portland          |                            2.03 |                       1.69 |   141,366 |
| LAX Los Angeles       |                            2.07 |                       1.99 |   367,352 |
| MSP Minneapolis       |                            2.13 |                       1.97 |   253,721 |
| SFO San Francisco     |                            2.26 |                       2.28 |   280,370 |
| DEN Denver            |                            2.37 |                       2.4  |   629,010 |
| CLT Charlotte         |                            2.4  |                       3.12 |   485,556 |
| DTW Detroit           |                            2.54 |                       2.39 |   248,535 |
| LAS Las Vegas         |                            2.55 |                       2.01 |   331,306 |
| ORD Chicago           |                            2.56 |                       3.1  |   638,770 |
| ATL Atlanta           |                            2.6  |                       2.4  |   669,183 |
| IND Indianapolis      |                            2.77 |                       2.7  |    93,852 |
| MIA Miami             |                            2.84 |                       3.61 |   209,782 |
| SAN San Diego         |                            2.93 |                       2.37 |   186,151 |
| IAD Washington        |                            2.94 |                       3.39 |   169,987 |
| BOS Boston            |                            2.96 |                       2.98 |   275,479 |
| PHL Philadelphia      |                            3.01 |                       3.77 |   233,947 |
| AUS Austin            |                            3.03 |                       2.59 |   172,341 |
| IAH Houston           |                            3.18 |                       3.8  |   316,968 |
| STL St. Louis         |                            3.21 |                       2.5  |   136,254 |
| BNA Nashville         |                            3.27 |                       2.67 |   199,185 |
| DFW Dallas/Fort Worth |                            3.31 |                       4.37 |   610,190 |
| Smaller airports      |                            3.33 |                       3.29 | 4,125,071 |
| RDU Raleigh/Durham    |                            3.37 |                       3.42 |   123,266 |
| MCI Kansas City       |                            3.44 |                       2.85 |   100,135 |
| MCO Orlando           |                            3.45 |                       3.3  |   277,473 |
| MDW Chicago           |                            3.45 |                       2.16 |   157,102 |
| JFK New York          |                            3.54 |                       3.6  |   248,026 |
| FLL Fort Lauderdale   |                            3.56 |                       3.53 |   130,799 |
| BWI Baltimore         |                            3.59 |                       2.46 |   183,936 |
| HOU Houston           |                            3.62 |                       2.27 |   113,362 |
| MSY New Orleans       |                            3.76 |                       3.26 |    91,143 |
| TPA Tampa             |                            3.93 |                       3.7  |   147,700 |
| EWR Newark            |                            3.94 |                       4.42 |   256,498 |
| DAL Dallas            |                            4    |                       2.36 |   145,518 |
| DCA Washington        |                            4.06 |                       4.63 |   289,388 |
| LGA New York          |                            4.14 |                       4.26 |   313,239 |

### Technical detail (for analysts)

Factor importance: increase in model deviance when each factor is removed and the model refitted.

| Factor           |   Deviance increase if removed |   Levels |   Share % |
|:-----------------|-------------------------------:|---------:|----------:|
| Month            |                        99519.5 |       12 |      60.7 |
| Brand            |                        23568   |        8 |      14.4 |
| Departure time   |                        20800.6 |        6 |      12.7 |
| Origin airport   |                        17332.6 |       41 |      10.6 |
| Day of week      |                         2110.6 |        7 |       1.3 |
| Distance         |                          538.8 |        3 |       0.3 |
| Partner-operated |                           30.6 |        2 |       0   |

Relative risk (odds ratio vs baseline: Southwest, own aircraft, Wednesday, October, 09-11 departure, 'Other' airport, medium distance), other factors held constant:

**Departure time** (baseline = 1.00)

| Level           |   Odds ratio |   95% CI low |   95% CI high |
|:----------------|-------------:|-------------:|--------------:|
| Early 05-08     |         1.04 |         1.03 |          1.06 |
| Midday 12-14    |         1.26 |         1.25 |          1.28 |
| Afternoon 15-17 |         1.64 |         1.62 |          1.65 |
| Night 21-04     |         1.66 |         1.63 |          1.68 |
| Evening 18-20   |         1.75 |         1.73 |          1.77 |

**Month** (baseline = 1.00)

|   Level |   Odds ratio |   95% CI low |   95% CI high |
|--------:|-------------:|-------------:|--------------:|
|      11 |         0.77 |         0.76 |          0.79 |
|       9 |         1.08 |         1.06 |          1.1  |
|      12 |         1.4  |         1.37 |          1.43 |
|       4 |         1.56 |         1.53 |          1.59 |
|       2 |         1.69 |         1.66 |          1.72 |
|       3 |         1.8  |         1.76 |          1.83 |
|       8 |         2.45 |         2.41 |          2.49 |
|       5 |         2.49 |         2.44 |          2.53 |
|       6 |         2.75 |         2.7  |          2.8  |
|       1 |         3.85 |         3.78 |          3.91 |
|       7 |         4.15 |         4.08 |          4.22 |

**Brand** (baseline = 1.00)

| Level   |   Odds ratio |   95% CI low |   95% CI high |
|:--------|-------------:|-------------:|--------------:|
| AS      |         1.4  |         1.38 |          1.43 |
| DL      |         1.57 |         1.55 |          1.59 |
| G4      |         1.73 |         1.69 |          1.77 |
| B6      |         2.07 |         2.03 |          2.11 |
| UA      |         2.09 |         2.06 |          2.12 |
| AA      |         2.31 |         2.28 |          2.34 |
| F9      |         2.57 |         2.52 |          2.62 |

**Day of week** (baseline = 1.00)

| Level    |   Odds ratio |   95% CI low |   95% CI high |
|:---------|-------------:|-------------:|--------------:|
| Tuesday  |         1.01 |         0.99 |          1.02 |
| Saturday |         1.01 |         1    |          1.02 |
| Monday   |         1.12 |         1.11 |          1.14 |
| Thursday |         1.13 |         1.12 |          1.14 |
| Friday   |         1.15 |         1.14 |          1.16 |
| Sunday   |         1.21 |         1.2  |          1.23 |

**Distance** (baseline = 1.00)

| Level           |   Odds ratio |   95% CI low |   95% CI high |
|:----------------|-------------:|-------------:|--------------:|
| Long (1500+ mi) |         0.88 |         0.87 |          0.89 |
| Short (<500 mi) |         0.96 |         0.96 |          0.97 |

**Partner-operated** (baseline = 1.00)

|   Level |   Odds ratio |   95% CI low |   95% CI high |
|--------:|-------------:|-------------:|--------------:|
|       1 |         1.02 |         1.01 |          1.03 |

**Origin airport** (vs all other airports), 5 lowest and 5 highest:

| Airport   |   Odds ratio |   95% CI low |   95% CI high |
|:----------|-------------:|-------------:|--------------:|
| PHX       |         0.5  |         0.49 |          0.52 |
| SLC       |         0.53 |         0.51 |          0.55 |
| SJC       |         0.54 |         0.51 |          0.57 |
| SMF       |         0.56 |         0.53 |          0.59 |
| SEA       |         0.58 |         0.57 |          0.6  |
| TPA       |         1.19 |         1.15 |          1.22 |
| EWR       |         1.19 |         1.17 |          1.22 |
| DAL       |         1.21 |         1.17 |          1.26 |
| DCA       |         1.23 |         1.21 |          1.25 |
| LGA       |         1.26 |         1.23 |          1.28 |

### Model quality

All prices use the **pricing model**: month, departure time, airline and departure airport. Day of week, distance and partner airline were tested above and left out.

- AUC (ability to rank risky flights above safe ones; 0.5 = random, 1 = perfect): training 0.681, **test 0.623**. With all seven factors it would be 0.628.
- Test year: predicted claim rate 3.00% vs actual **3.95%** (actual/predicted = 1.32). The model ranks well, but the overall level of risk rose after the training window, see Q4.

## Q4. Pricing tiers and back-test

Assumptions: payout $100 per claim, target loss ratio 60% (60 cents of every premium dollar paid back as claims). Tier cut-offs set on training data at 50/30/15/5% of flights.

| Tier     |   Share of flights % |   Claim % (train) | Premium   |   Claim % (test year) |   Loss ratio % (test year) |
|:---------|---------------------:|------------------:|:----------|----------------------:|---------------------------:|
| A (low)  |                50    |              1.53 | $2.99     |                  2.71 |                      90.65 |
| B        |                30.01 |              3.15 | $5.99     |                  3.94 |                      65.79 |
| C        |                15.03 |              5.7  | $9.99     |                  6.15 |                      61.58 |
| D (high) |                 4.97 |              8.45 | $14.99    |                  9.72 |                      64.87 |

- **Tiered pricing, test year:** loss ratio **71.2%** (target 60%).
- **One flat price** ($4.99 for every flight), test year: loss ratio **79.2%**.
- **The gap between these two totals comes from rounding prices up to .99, not from the tiers.** With exact (unrounded) prices: tiers 79.2%, flat 79.3%. The benefit of tiers is that each risk group pays for its own claims (table below).
- Claim rate by 12-month window: Oct23-Sep24 2.88%, Oct24-Sep25 3.09%, Oct25-Sep26 3.95%. The last year was 28% riskier than the year before.

### Which flights get which price?

Same airline and airport, four different prices:

| Tier     | Example                                           | Price   |   Flights in training |
|:---------|:--------------------------------------------------|:--------|----------------------:|
| A (low)  | American from Dallas (DFW), October, Midday 12-14 | $2.99   |                 8,745 |
| B        | American from Dallas (DFW), March, Midday 12-14   | $5.99   |                 8,342 |
| C        | American from Dallas (DFW), January, Early 05-08  | $9.99   |                 6,979 |
| D (high) | American from Dallas (DFW), July, Evening 18-20   | $14.99  |                 9,654 |

![Tiers by month](../figures/q4_tiers_by_month.png)

|   Month |   A (low) |    B |    C |   D (high) |
|--------:|----------:|-----:|-----:|-----------:|
|       1 |       7.1 | 31.1 | 39.3 |       22.6 |
|       2 |      55.5 | 39.5 |  5   |        0   |
|       3 |      50.8 | 40.6 |  8.6 |        0   |
|       4 |      63.3 | 34.6 |  2.1 |        0   |
|       5 |      25.6 | 48.1 | 24.5 |        1.9 |
|       6 |      21.2 | 42.7 | 31.2 |        4.9 |
|       7 |       5.1 | 26.1 | 41.2 |       27.6 |
|       8 |      26.9 | 48.3 | 23.4 |        1.4 |
|       9 |      87.9 | 12.1 |  0   |        0   |
|      10 |      91.5 |  8.5 |  0   |        0   |
|      11 |      99.3 |  0.7 |  0   |        0   |
|      12 |      73.5 | 25.7 |  0.9 |        0   |

### Would we have made money?

If every flight in the test year had one policy: collected **$42.7M**, paid out **$30.4M**, kept **$12.3M** (29% of the money collected; planned 40%), before running costs.

![Money per policy](../figures/q4_money_per_policy.png)

| Tier        |   Price |   Policies |   Collected $M |   Paid out $M |   Kept $M |   Paid out per policy |   Kept per policy |   Kept % |
|:------------|--------:|-----------:|---------------:|--------------:|----------:|----------------------:|------------------:|---------:|
| A (low)     |    2.99 |  3,814,682 |          11.41 |         10.34 |      1.07 |                  2.71 |              0.28 |     9.35 |
| B           |    5.99 |  2,342,587 |          14.03 |          9.23 |      4.8  |                  3.94 |              2.05 |    34.21 |
| C           |    9.99 |  1,158,683 |          11.58 |          7.13 |      4.45 |                  6.15 |              3.84 |    38.42 |
| D (high)    |   14.99 |    380,786 |           5.71 |          3.7  |      2.01 |                  9.72 |              5.27 |    35.13 |
| All flights |    5.55 |  7,696,738 |          42.72 |         30.4  |     12.32 |                  3.95 |              1.6  |    28.83 |

By month ($M). Months that lost money: **November, December, March**.

| Month   |   Collected |   Paid out |   Kept |
|:--------|------------:|-----------:|-------:|
| Oct     |        2.1  |       1.18 |   0.92 |
| Nov     |        1.84 |       2.65 |  -0.8  |
| Dec     |        2.4  |       2.53 |  -0.13 |
| Jan     |        5.57 |       3.91 |   1.66 |
| Feb     |        2.52 |       2.05 |   0.46 |
| Mar     |        3.2  |       3.44 |  -0.24 |
| Apr     |        2.72 |       1.45 |   1.27 |
| May     |        4.32 |       1.71 |   2.62 |
| Jun     |        4.75 |       2.66 |   2.09 |
| Jul     |        6.98 |       3.94 |   3.04 |
| Aug     |        4.2  |       3.16 |   1.04 |
| Sep     |        2.12 |       1.73 |   0.38 |

**How much of this is rounding?** Prices are rounded up to .99. At exact prices the insurer would have kept **$21** of every $100 instead of $29, and tier A would have lost money:

| Tier     |   Exact price |   Price |   Kept % at exact price |   Kept % at .99 price |
|:---------|--------------:|--------:|------------------------:|----------------------:|
| A (low)  |          2.55 |    2.99 |                   -6.3  |                  9.35 |
| B        |          5.25 |    5.99 |                   24.95 |                 34.21 |
| C        |          9.51 |    9.99 |                   35.28 |                 38.42 |
| D (high) |         14.09 |   14.99 |                   30.97 |                 35.13 |

**Were the other three factors worth adding?** No: with seven factors the insurer would have kept 28.9% instead of 28.8%.

### Expected vs actual claims

![Tier back-test](../figures/q4_tier_backtest.png)

### What is in each tier (training flights)

| Tier     | Top departure bands                                      | Top months            | Top origins                |
|:---------|:---------------------------------------------------------|:----------------------|:---------------------------|
| A (low)  | Early 05-08 28%, Morning 09-11 24%, Midday 12-14 18%     | 11 16%, 10 16%, 9 14% | Other 24%, ATL 6%, DEN 5%  |
| B        | Early 05-08 22%, Afternoon 15-17 20%, Midday 12-14 18%   | 8 14%, 5 14%, 6 12%   | Other 33%, DFW 5%, ORD 5%  |
| C        | Afternoon 15-17 25%, Evening 18-20 24%, Early 05-08 17%  | 7 25%, 1 20%, 6 18%   | Other 35%, DFW 8%, ORD 5%  |
| D (high) | Evening 18-20 38%, Afternoon 15-17 32%, Midday 12-14 16% | 7 50%, 1 35%, 6 9%    | Other 31%, DFW 11%, DCA 8% |

### Why not one flat price?

![Loss ratio by risk group, flat price vs tiers](../figures/q4_loss_ratio.png)

| Tier     |   Loss ratio % at flat price |   Loss ratio % at tier price |   Loss ratio % at exact tier price |
|:---------|-----------------------------:|-----------------------------:|-----------------------------------:|
| A (low)  |                         54.3 |                         90.7 |                              106.3 |
| B        |                         79   |                         65.8 |                               75   |
| C        |                        123.3 |                         61.6 |                               64.7 |
| D (high) |                        194.9 |                         64.9 |                               69   |
