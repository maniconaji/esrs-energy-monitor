-- 03_marts_electricity.sql
-- BI-ready star schema facts and ESRS E1 / Austria EAG 2030 views
-- built from Ember (sole cross-country source of truth).

-- Step 1: Fact table — Monthly electricity generation & emissions by fuel source
CREATE TABLE IF NOT EXISTS marts.fact_electricity_monthly (
    country_code            VARCHAR(4) NOT NULL REFERENCES marts.dim_country(country_code),
    date_key                DATE NOT NULL REFERENCES marts.dim_date(date_key),
    source_code             VARCHAR(32) NOT NULL REFERENCES marts.dim_energy_source(source_code),
    generation_twh          DOUBLE PRECISION NOT NULL,
    share_of_generation_pct DOUBLE PRECISION,
    emissions_mtco2e        DOUBLE PRECISION NOT NULL,
    PRIMARY KEY (country_code, date_key, source_code)
);

TRUNCATE TABLE marts.fact_electricity_monthly;

INSERT INTO marts.fact_electricity_monthly (
    country_code, date_key, source_code, generation_twh, share_of_generation_pct, emissions_mtco2e
)
SELECT
    s.country_code,
    s.date_key,
    s.source_code,
    s.generation_twh,
    s.share_of_generation_pct,
    s.emissions_mtco2e
FROM staging.stg_electricity_by_source AS s
INNER JOIN marts.dim_country AS c ON c.country_code = s.country_code
INNER JOIN marts.dim_date AS d ON d.date_key = s.date_key
INNER JOIN marts.dim_energy_source AS es ON es.source_code = s.source_code;

-- Step 2: Fact table — Country-month totals, demand, carbon intensity & EAG balance
CREATE TABLE IF NOT EXISTS marts.fact_electricity_country_monthly (
    country_code                      VARCHAR(4) NOT NULL REFERENCES marts.dim_country(country_code),
    date_key                          DATE NOT NULL REFERENCES marts.dim_date(date_key),
    total_generation_twh              DOUBLE PRECISION,
    renewable_generation_twh          DOUBLE PRECISION,
    fossil_generation_twh             DOUBLE PRECISION,
    clean_generation_twh              DOUBLE PRECISION,
    demand_twh                        DOUBLE PRECISION,
    net_imports_twh                   DOUBLE PRECISION,
    total_emissions_mtco2e            DOUBLE PRECISION,
    emissions_intensity_gco2_kwh      DOUBLE PRECISION,
    renewable_share_of_gen_pct        DOUBLE PRECISION,
    eag_renewable_share_of_demand_pct DOUBLE PRECISION,
    PRIMARY KEY (country_code, date_key)
);

TRUNCATE TABLE marts.fact_electricity_country_monthly;

INSERT INTO marts.fact_electricity_country_monthly (
    country_code, date_key, total_generation_twh, renewable_generation_twh,
    fossil_generation_twh, clean_generation_twh, demand_twh, net_imports_twh,
    total_emissions_mtco2e, emissions_intensity_gco2_kwh,
    renewable_share_of_gen_pct, eag_renewable_share_of_demand_pct
)
SELECT
    t.country_code,
    t.date_key,
    t.total_generation_twh,
    t.renewable_generation_twh,
    t.fossil_generation_twh,
    t.clean_generation_twh,
    t.demand_twh,
    t.net_imports_twh,
    t.total_emissions_mtco2e,
    t.emissions_intensity_gco2_kwh,
    CASE WHEN NULLIF(t.total_generation_twh, 0) IS NOT NULL
         THEN (t.renewable_generation_twh / t.total_generation_twh) * 100.0
    END AS renewable_share_of_gen_pct,
    CASE WHEN NULLIF(t.demand_twh, 0) IS NOT NULL
         THEN (t.renewable_generation_twh / t.demand_twh) * 100.0
    END AS eag_renewable_share_of_demand_pct
FROM staging.stg_electricity_totals AS t
INNER JOIN marts.dim_country AS c ON c.country_code = t.country_code
INNER JOIN marts.dim_date AS d ON d.date_key = t.date_key;

-- Step 3: View — Annual ESRS E1 country summary (AT, DE, CH, EU) with YoY delta via LAG()
CREATE OR REPLACE VIEW marts.vw_esrs_e1_country_summary AS
WITH annual AS (
    SELECT
        f.country_code,
        c.country_name,
        d.year,
        COUNT(*) AS months_available,
        SUM(f.total_generation_twh) AS total_generation_twh,
        SUM(f.renewable_generation_twh) AS renewable_generation_twh,
        SUM(f.fossil_generation_twh) AS fossil_generation_twh,
        SUM(f.demand_twh) AS demand_twh,
        SUM(f.net_imports_twh) AS net_imports_twh,
        SUM(f.total_emissions_mtco2e) AS total_emissions_mtco2e,
        -- Weighted annual grid carbon intensity: MtCO2e / TWh * 1000 = gCO2e/kWh
        CASE WHEN NULLIF(SUM(f.total_generation_twh), 0) IS NOT NULL
             THEN (SUM(f.total_emissions_mtco2e) / SUM(f.total_generation_twh)) * 1000.0
        END AS weighted_intensity_gco2_kwh,
        CASE WHEN NULLIF(SUM(f.total_generation_twh), 0) IS NOT NULL
             THEN (SUM(f.renewable_generation_twh) / SUM(f.total_generation_twh)) * 100.0
        END AS renewable_share_of_gen_pct,
        CASE WHEN NULLIF(SUM(f.demand_twh), 0) IS NOT NULL
             THEN (SUM(f.renewable_generation_twh) / SUM(f.demand_twh)) * 100.0
        END AS renewable_share_of_demand_pct
    FROM marts.fact_electricity_country_monthly AS f
    INNER JOIN marts.dim_country AS c ON c.country_code = f.country_code
    INNER JOIN marts.dim_date AS d ON d.date_key = f.date_key
    GROUP BY f.country_code, c.country_name, d.year
)
SELECT
    country_code,
    country_name,
    year,
    months_available,
    (months_available = 12) AS is_full_year,
    ROUND(total_generation_twh::NUMERIC, 3) AS total_generation_twh,
    ROUND(renewable_generation_twh::NUMERIC, 3) AS renewable_generation_twh,
    ROUND(fossil_generation_twh::NUMERIC, 3) AS fossil_generation_twh,
    ROUND(demand_twh::NUMERIC, 3) AS demand_twh,
    ROUND(net_imports_twh::NUMERIC, 3) AS net_imports_twh,
    ROUND(total_emissions_mtco2e::NUMERIC, 3) AS total_emissions_mtco2e,
    ROUND(weighted_intensity_gco2_kwh::NUMERIC, 2) AS weighted_intensity_gco2_kwh,
    ROUND(
        (weighted_intensity_gco2_kwh - LAG(weighted_intensity_gco2_kwh) OVER (
            PARTITION BY country_code ORDER BY year
        ))::NUMERIC,
        2
    ) AS yoy_intensity_change_gco2_kwh,
    ROUND(renewable_share_of_gen_pct::NUMERIC, 2) AS renewable_share_of_gen_pct,
    ROUND(renewable_share_of_demand_pct::NUMERIC, 2) AS renewable_share_of_demand_pct
FROM annual
ORDER BY country_code, year;

-- Step 4: View — Austria statutory EAG 2030 target (bilanziell 100% renewable by 2030)
CREATE OR REPLACE VIEW marts.vw_austria_decarbonization_targets AS
SELECT
    year,
    months_available,
    is_full_year,
    total_generation_twh,
    renewable_generation_twh,
    demand_twh,
    net_imports_twh,
    weighted_intensity_gco2_kwh,
    renewable_share_of_gen_pct AS domestic_gen_renewable_pct,
    renewable_share_of_demand_pct AS eag_consumption_balance_pct,
    100.0::NUMERIC(5, 2) AS eag_2030_target_pct,
    ROUND((100.0 - renewable_share_of_demand_pct)::NUMERIC, 2) AS gap_to_2030_eag_pp
FROM marts.vw_esrs_e1_country_summary
WHERE country_code = 'AT'
ORDER BY year;