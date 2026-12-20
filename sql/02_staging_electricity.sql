-- 02_staging_electricity.sql
-- Raw landing table for Fraunhofer ISE Energy-Charts (Austria QA),
-- standardized staging views for Ember, and multi-source QA reconciliation.

-- Step 1: Raw table for Austrian monthly net generation from Energy-Charts
CREATE TABLE IF NOT EXISTS raw.energy_charts_at_monthly (
    country_code        VARCHAR(4) NOT NULL DEFAULT 'AT',
    date_key            DATE NOT NULL,
    hydro_twh           DOUBLE PRECISION,
    wind_twh            DOUBLE PRECISION,
    solar_twh           DOUBLE PRECISION,
    bioenergy_twh       DOUBLE PRECISION,
    gas_twh             DOUBLE PRECISION,
    other_twh           DOUBLE PRECISION,
    renewable_total_twh DOUBLE PRECISION,
    total_net_gen_twh   DOUBLE PRECISION,
    load_twh            DOUBLE PRECISION,
    ingested_at         TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (country_code, date_key)
);

-- Step 2: Staging view mapping Ember fuel names to canonical dim_energy_source codes
CREATE OR REPLACE VIEW staging.stg_electricity_by_source AS
SELECT
    e.country_code,
    e.date_key,
    CASE e.electricity_source
        WHEN 'Hydro'            THEN 'hydro'
        WHEN 'Wind'             THEN 'wind'
        WHEN 'Solar'            THEN 'solar'
        WHEN 'Bioenergy'        THEN 'bioenergy'
        WHEN 'Other renewables' THEN 'other_renewables'
        WHEN 'Nuclear'          THEN 'nuclear'
        WHEN 'Gas'              THEN 'gas'
        WHEN 'Coal'             THEN 'coal'
        WHEN 'Other fossil'     THEN 'other_fossil'
    END AS source_code,
    COALESCE(e.generation_twh, 0.0) AS generation_twh,
    e.share_of_generation_pct,
    COALESCE(e.emissions_mtco2e, 0.0) AS emissions_mtco2e
FROM raw.ember_electricity AS e
WHERE e.is_aggregated_source = FALSE
  AND e.electricity_source IN (
      'Hydro', 'Wind', 'Solar', 'Bioenergy', 'Other renewables',
      'Nuclear', 'Gas', 'Coal', 'Other fossil'
  );

-- Step 3: Staging view pivoting Ember country-month totals into one row per country/month
CREATE OR REPLACE VIEW staging.stg_electricity_totals AS
SELECT
    country_code,
    date_key,
    MAX(CASE WHEN electricity_source = 'Total generation' THEN generation_twh END) AS total_generation_twh,
    MAX(CASE WHEN electricity_source = 'Renewables'       THEN generation_twh END) AS renewable_generation_twh,
    MAX(CASE WHEN electricity_source = 'Fossil'           THEN generation_twh END) AS fossil_generation_twh,
    MAX(CASE WHEN electricity_source = 'Clean'            THEN generation_twh END) AS clean_generation_twh,
    MAX(CASE WHEN electricity_source = 'Demand'           THEN generation_twh END) AS demand_twh,
    MAX(CASE WHEN electricity_source = 'Net imports'      THEN generation_twh END) AS net_imports_twh,
    MAX(CASE WHEN electricity_source = 'Total generation' THEN emissions_mtco2e END) AS total_emissions_mtco2e,
    MAX(CASE WHEN electricity_source = 'Total generation' THEN emissions_intensity_gco2_kwh END) AS emissions_intensity_gco2_kwh
FROM raw.ember_electricity
WHERE electricity_source IN (
    'Total generation', 'Renewables', 'Fossil', 'Clean', 'Demand', 'Net imports'
)
GROUP BY country_code, date_key;

-- Step 4: Multi-source QA reconciliation table (Ember vs. Energy-Charts for Austria)
DROP TABLE IF EXISTS staging.qa_at_generation_reconciliation;
CREATE TABLE staging.qa_at_generation_reconciliation AS
WITH ember_at AS (
    SELECT
        EXTRACT(YEAR FROM date_key)::INTEGER AS year,
        COUNT(*) AS ember_months,
        SUM(total_generation_twh) AS ember_total_gen_twh,
        SUM(renewable_generation_twh) AS ember_renewable_gen_twh
    FROM staging.stg_electricity_totals
    WHERE country_code = 'AT'
    GROUP BY EXTRACT(YEAR FROM date_key)
),
ec_at AS (
    SELECT
        EXTRACT(YEAR FROM date_key)::INTEGER AS year,
        COUNT(*) AS ec_months,
        SUM(total_net_gen_twh) AS ec_net_gen_twh,
        SUM(renewable_total_twh) AS ec_renewable_gen_twh
    FROM raw.energy_charts_at_monthly
    WHERE country_code = 'AT'
    GROUP BY EXTRACT(YEAR FROM date_key)
    HAVING COUNT(*) = 12
)
SELECT
    ec.year,
    em.ember_months,
    ec.ec_months,
    ROUND(em.ember_total_gen_twh::NUMERIC, 3) AS ember_total_gen_twh,
    ROUND(ec.ec_net_gen_twh::NUMERIC, 3) AS ec_net_gen_twh,
    ROUND((em.ember_total_gen_twh - ec.ec_net_gen_twh)::NUMERIC, 3) AS gen_diff_twh,
    ROUND(
        ((em.ember_total_gen_twh - ec.ec_net_gen_twh) / NULLIF(em.ember_total_gen_twh, 0) * 100.0)::NUMERIC,
        2
    ) AS gen_diff_pct,
    ROUND(em.ember_renewable_gen_twh::NUMERIC, 3) AS ember_renewable_gen_twh,
    ROUND(ec.ec_renewable_gen_twh::NUMERIC, 3) AS ec_renewable_gen_twh,
    ROUND(
        ((em.ember_renewable_gen_twh - ec.ec_renewable_gen_twh) / NULLIF(em.ember_renewable_gen_twh, 0) * 100.0)::NUMERIC,
        2
    ) AS renewable_diff_pct,
    CASE
        -- Up to 15% gap is expected between gross total generation (Ember) and public net generation (Energy-Charts)
        WHEN ABS((em.ember_renewable_gen_twh - ec.ec_renewable_gen_twh) / NULLIF(em.ember_renewable_gen_twh, 0)) <= 0.15
            THEN 'PASS'
        ELSE 'REVIEW'
    END AS qa_status,
    NOW() AS checked_at
FROM ec_at AS ec
INNER JOIN ember_at AS em ON em.year = ec.year
ORDER BY ec.year;