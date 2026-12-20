-- 06_marts_scope2.sql
-- Official Austrian Scope 2 emission factors (Umweltbundesamt + E-Control)
-- and ESRS E1-6 corporate scenario view for Power BI Page 3.

-- Step 1: Fact table — Annual official Austrian Scope 2 emission factors
CREATE TABLE IF NOT EXISTS marts.fact_scope2_factors (
    country_code                 VARCHAR(4) NOT NULL REFERENCES marts.dim_country(country_code),
    date_key                     DATE NOT NULL REFERENCES marts.dim_date(date_key),
    year                         INTEGER NOT NULL,
    location_direct_gco2e_kwh    DOUBLE PRECISION NOT NULL,
    location_upstream_gco2e_kwh  DOUBLE PRECISION NOT NULL,
    location_total_gco2e_kwh     DOUBLE PRECISION NOT NULL,
    market_supplier_mix_gco2_kwh DOUBLE PRECISION NOT NULL,
    market_go_renewable_gco2_kwh DOUBLE PRECISION NOT NULL,
    location_source              VARCHAR(128) NOT NULL,
    market_source                VARCHAR(128) NOT NULL,
    notes                        TEXT,
    PRIMARY KEY (country_code, date_key)
);

-- Step 2: View — Baseline 1,000 MWh Austrian facility Scope 2 scenarios (ESRS E1-6)
-- Note: 1,000 MWh * (gCO2e/kWh) / 1,000 = tCO2e
CREATE OR REPLACE VIEW marts.vw_scope2_scenarios AS
SELECT
    f.country_code,
    f.year,
    f.location_direct_gco2e_kwh,
    f.location_total_gco2e_kwh,
    f.market_supplier_mix_gco2_kwh,
    -- Emissions (tCO2e) for a reference 1,000 MWh/year Austrian corporate facility
    ROUND(f.location_direct_gco2e_kwh::NUMERIC, 2) AS loc_direct_tco2e_per_1000mwh,
    ROUND(f.location_total_gco2e_kwh::NUMERIC, 2) AS loc_wtt_total_tco2e_per_1000mwh,
    ROUND(f.market_supplier_mix_gco2_kwh::NUMERIC, 2) AS mkt_supplier_tco2e_per_1000mwh,
    ROUND(f.market_go_renewable_gco2_kwh::NUMERIC, 2) AS mkt_100pct_go_tco2e_per_1000mwh,
    -- Avoided Scope 2 emissions (direct) when moving from location-based to 100% GO/PPA
    ROUND((f.location_direct_gco2e_kwh - f.market_go_renewable_gco2_kwh)::NUMERIC, 2) AS avoided_vs_loc_tco2e_per_1000mwh,
    f.location_source,
    f.market_source
FROM marts.fact_scope2_factors AS f
ORDER BY f.year;