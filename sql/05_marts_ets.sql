-- 05_marts_ets.sql
-- Staging harmonization, sector dimension, annual EU ETS fact table,
-- and Fit-for-55 (-62% by 2030 vs. 2005) benchmark view for AT, DE, and EU-27.

-- Step 1: Staging view unifying AT, DE, and aggregated EU-27 totals in MtCO2e
CREATE OR REPLACE VIEW staging.stg_ets_annual AS
WITH base_rows AS (
    SELECT
        country_code,
        year,
        main_activity_code,
        main_activity_name,
        citl_information,
        emissions_tco2e
    FROM raw.eu_ets_emissions
    WHERE country_code IN ('AT', 'DE')

    UNION ALL

    -- Aggregate all 27 EU member states into canonical 'EU' benchmark
    SELECT
        'EU'::VARCHAR(4) AS country_code,
        year,
        main_activity_code,
        MAX(main_activity_name) AS main_activity_name,
        citl_information,
        SUM(emissions_tco2e) AS emissions_tco2e
    FROM raw.eu_ets_emissions
    GROUP BY year, main_activity_code, citl_information
)
SELECT
    country_code,
    year,
    MAKE_DATE(year, 1, 1) AS date_key,
    main_activity_code AS sector_code,
    MAX(main_activity_name) AS sector_name,
    -- Use gap-filled verified emissions for latest year (2025) when present, else reported verified
    COALESCE(
        MAX(CASE WHEN year = 2025
                  AND citl_information = '2.1b EU-ETS Verified Emissions (expected, gap-filled for latest year)'
                 THEN emissions_tco2e END),
        MAX(CASE WHEN citl_information = '2. Verified emissions'
                 THEN emissions_tco2e END)
    ) / 1e6 AS verified_emissions_mtco2e,
    MAX(CASE WHEN citl_information = '1.1 Freely allocated allowances'
             THEN emissions_tco2e END) / 1e6 AS free_allocations_mtco2e
FROM base_rows
GROUP BY country_code, year, main_activity_code;

-- Step 2: Dimension table — EU ETS Activity Sectors
CREATE TABLE IF NOT EXISTS marts.dim_ets_sector (
    sector_code         VARCHAR(16) PRIMARY KEY,
    sector_name         VARCHAR(128) NOT NULL,
    is_aggregate_sector BOOLEAN NOT NULL
);

INSERT INTO marts.dim_ets_sector (sector_code, sector_name, is_aggregate_sector)
SELECT DISTINCT
    sector_code,
    sector_name,
    (sector_code IN ('20-99', '21-99')) AS is_aggregate_sector
FROM staging.stg_ets_annual
ON CONFLICT (sector_code) DO UPDATE SET
    sector_name         = EXCLUDED.sector_name,
    is_aggregate_sector = EXCLUDED.is_aggregate_sector;

-- Step 3: Fact table — Annual EU ETS emissions & free-allowance compliance gap
CREATE TABLE IF NOT EXISTS marts.fact_ets_emissions_annual (
    country_code              VARCHAR(4) NOT NULL REFERENCES marts.dim_country(country_code),
    date_key                  DATE NOT NULL REFERENCES marts.dim_date(date_key),
    sector_code               VARCHAR(16) NOT NULL REFERENCES marts.dim_ets_sector(sector_code),
    year                      INTEGER NOT NULL,
    verified_emissions_mtco2e DOUBLE PRECISION,
    free_allocations_mtco2e   DOUBLE PRECISION,
    compliance_gap_mtco2e     DOUBLE PRECISION,
    PRIMARY KEY (country_code, date_key, sector_code)
);

TRUNCATE TABLE marts.fact_ets_emissions_annual;

INSERT INTO marts.fact_ets_emissions_annual (
    country_code, date_key, sector_code, year,
    verified_emissions_mtco2e, free_allocations_mtco2e, compliance_gap_mtco2e
)
SELECT
    s.country_code,
    s.date_key,
    s.sector_code,
    s.year,
    s.verified_emissions_mtco2e,
    s.free_allocations_mtco2e,
    CASE
        WHEN s.verified_emissions_mtco2e IS NOT NULL AND s.free_allocations_mtco2e IS NOT NULL
        THEN s.verified_emissions_mtco2e - s.free_allocations_mtco2e
    END AS compliance_gap_mtco2e
FROM staging.stg_ets_annual AS s
INNER JOIN marts.dim_country AS c ON c.country_code = s.country_code
INNER JOIN marts.dim_date AS d ON d.date_key = s.date_key
INNER JOIN marts.dim_ets_sector AS sec ON sec.sector_code = s.sector_code;

-- Step 4: Executive view — Stationary installations (20-99) vs. Fit-for-55 (-62% by 2030 vs. 2005)
CREATE OR REPLACE VIEW marts.vw_ets_fit_for_55_trajectory AS
WITH stationary AS (
    SELECT
        f.country_code,
        c.country_name,
        f.year,
        f.verified_emissions_mtco2e,
        f.free_allocations_mtco2e,
        f.compliance_gap_mtco2e,
        FIRST_VALUE(f.verified_emissions_mtco2e) OVER (
            PARTITION BY f.country_code ORDER BY f.year
        ) AS baseline_2005_mtco2e
    FROM marts.fact_ets_emissions_annual AS f
    INNER JOIN marts.dim_country AS c ON c.country_code = f.country_code
    WHERE f.sector_code = '20-99'
)
SELECT
    country_code,
    country_name,
    year,
    ROUND(verified_emissions_mtco2e::NUMERIC, 2) AS verified_emissions_mtco2e,
    ROUND(free_allocations_mtco2e::NUMERIC, 2) AS free_allocations_mtco2e,
    ROUND(compliance_gap_mtco2e::NUMERIC, 2) AS compliance_gap_mtco2e,
    ROUND(baseline_2005_mtco2e::NUMERIC, 2) AS baseline_2005_mtco2e,
    ROUND((verified_emissions_mtco2e / NULLIF(baseline_2005_mtco2e, 0) * 100.0)::NUMERIC, 1) AS indexed_vs_2005_pct,
    ROUND(((verified_emissions_mtco2e / NULLIF(baseline_2005_mtco2e, 0) - 1.0) * 100.0)::NUMERIC, 1) AS change_vs_2005_pct,
    -- Fit-for-55 target: -62% by 2030 vs. 2005 baseline (= 38% of 2005 level)
    ROUND((baseline_2005_mtco2e * 0.38)::NUMERIC, 2) AS fit_for_55_2030_target_mtco2e,
    ROUND(
        (baseline_2005_mtco2e * (1.0 - 0.62 * ((year - 2005)::DOUBLE PRECISION / 25.0)))::NUMERIC,
        2
    ) AS linear_target_mtco2e
FROM stationary
ORDER BY country_code, year;