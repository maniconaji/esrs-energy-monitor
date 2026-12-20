-- 00_init_schemas.sql
-- Idempotent initialization of layered schemas and core dimensions
-- for the Austria & EU Decarbonization & ESRS E1 Monitor.

-- Step 1: Create the 3 medallion/layered schemas
CREATE SCHEMA IF NOT EXISTS raw;
CREATE SCHEMA IF NOT EXISTS staging;
CREATE SCHEMA IF NOT EXISTS marts;

-- Step 2: Core Dimension — Countries & EU Benchmark
CREATE TABLE IF NOT EXISTS marts.dim_country (
    country_code     VARCHAR(4) PRIMARY KEY,
    country_name     VARCHAR(64) NOT NULL,
    iso3_code        VARCHAR(4) NOT NULL,
    region_group     VARCHAR(32) NOT NULL,
    is_eu_member     BOOLEAN NOT NULL,
    is_primary_focus BOOLEAN NOT NULL DEFAULT FALSE
);

-- Seed the 4 target geographies idempotently (upsert on country_code)
INSERT INTO marts.dim_country (
    country_code, country_name, iso3_code, region_group, is_eu_member, is_primary_focus
) VALUES
    ('AT', 'Austria',        'AUT', 'DACH', TRUE,  TRUE),
    ('DE', 'Germany',        'DEU', 'DACH', TRUE,  FALSE),
    ('CH', 'Switzerland',    'CHE', 'DACH', FALSE, FALSE),
    ('EU', 'European Union', 'EU',  'EU',   TRUE,  FALSE)
ON CONFLICT (country_code) DO UPDATE SET
    country_name     = EXCLUDED.country_name,
    iso3_code        = EXCLUDED.iso3_code,
    region_group     = EXCLUDED.region_group,
    is_eu_member     = EXCLUDED.is_eu_member,
    is_primary_focus = EXCLUDED.is_primary_focus;

-- Step 3: Core Dimension — Monthly Calendar (2005-01 to 2030-12 = 312 months)
CREATE TABLE IF NOT EXISTS marts.dim_date (
    date_key          DATE PRIMARY KEY,
    year              INTEGER NOT NULL,
    quarter           SMALLINT NOT NULL,
    month             SMALLINT NOT NULL,
    month_name        VARCHAR(16) NOT NULL,
    year_month        CHAR(7) NOT NULL,
    is_target_horizon BOOLEAN NOT NULL
);

-- Generate one row per month using PostgreSQL generate_series()
INSERT INTO marts.dim_date (
    date_key, year, quarter, month, month_name, year_month, is_target_horizon
)
SELECT
    d::DATE AS date_key,
    EXTRACT(YEAR FROM d)::INTEGER AS year,
    EXTRACT(QUARTER FROM d)::SMALLINT AS quarter,
    EXTRACT(MONTH FROM d)::SMALLINT AS month,
    TRIM(TO_CHAR(d, 'Month')) AS month_name,
    TO_CHAR(d, 'YYYY-MM') AS year_month,
    (EXTRACT(YEAR FROM d) >= 2026) AS is_target_horizon
FROM generate_series('2005-01-01'::DATE, '2030-12-01'::DATE, INTERVAL '1 month') AS d
ON CONFLICT (date_key) DO NOTHING;

-- Step 4: Core Dimension — Electricity Generation Sources
CREATE TABLE IF NOT EXISTS marts.dim_energy_source (
    source_code   VARCHAR(32) PRIMARY KEY,
    source_name   VARCHAR(64) NOT NULL,
    energy_group  VARCHAR(32) NOT NULL,
    is_renewable  BOOLEAN NOT NULL,
    display_order SMALLINT NOT NULL
);

-- Seed canonical generation sources used across Ember and Power BI
INSERT INTO marts.dim_energy_source (
    source_code, source_name, energy_group, is_renewable, display_order
) VALUES
    ('hydro',            'Hydro',            'Renewable',                TRUE,  1),
    ('wind',             'Wind',             'Renewable',                TRUE,  2),
    ('solar',            'Solar',            'Renewable',                TRUE,  3),
    ('bioenergy',        'Bioenergy',        'Renewable',                TRUE,  4),
    ('other_renewables', 'Other Renewables', 'Renewable',                TRUE,  5),
    ('nuclear',          'Nuclear',          'Low-Carbon Non-Renewable', FALSE, 6),
    ('gas',              'Natural Gas',      'Fossil',                   FALSE, 7),
    ('coal',             'Coal',             'Fossil',                   FALSE, 8),
    ('other_fossil',     'Other Fossil',     'Fossil',                   FALSE, 9)
ON CONFLICT (source_code) DO UPDATE SET
    source_name   = EXCLUDED.source_name,
    energy_group  = EXCLUDED.energy_group,
    is_renewable  = EXCLUDED.is_renewable,
    display_order = EXCLUDED.display_order;