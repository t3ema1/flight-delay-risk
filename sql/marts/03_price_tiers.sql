-- mart: price tiers, filled by `python -m src.analysis.price_tiers`. Safe to re-run.
USE FlightRisk;
GO

-- One row per price tier (A-D).
IF OBJECT_ID(N'mart.price_tier') IS NULL
CREATE TABLE mart.price_tier (
    tier_id             tinyint      NOT NULL PRIMARY KEY,  -- 1 = A (low risk) ... 4 = D (high risk)
    tier_name           varchar(20)  NOT NULL,
    price_usd           decimal(9,2) NOT NULL,              -- price of one policy, rounded up to .99
    exact_price_usd     decimal(9,4) NOT NULL,              -- before rounding
    expected_claim_rate decimal(9,6) NOT NULL,              -- claim rate in the months the price is based on
    payout_usd          decimal(9,2) NOT NULL,
    target_loss_ratio   decimal(5,4) NOT NULL,
    priced_from         char(7)      NOT NULL,              -- first and last month the prices are based on
    priced_to           char(7)      NOT NULL,
    updated_at          datetime2(0) NOT NULL DEFAULT SYSDATETIME()
);
GO

-- The price list: which tier does a flight belong to?
-- Grain: airline x departure airport group x calendar month x departure time band.
IF OBJECT_ID(N'mart.price_list') IS NULL
CREATE TABLE mart.price_list (
    mkt_carrier_id        int          NOT NULL,            -- -> core.dim_carrier (brand on the ticket)
    origin_group_id       int          NOT NULL,            -- -> core.dim_airport; 0 = every airport outside the top 40
    [month]               tinyint      NOT NULL,
    dep_band_order        tinyint      NOT NULL,            -- 1 = Early 05-08 ... 6 = Night 21-04
    predicted_claim_rate  decimal(9,6) NOT NULL,
    tier_id               tinyint      NOT NULL,            -- -> mart.price_tier
    CONSTRAINT pk_price_list PRIMARY KEY (mkt_carrier_id, origin_group_id, [month], dep_band_order)
);
GO
