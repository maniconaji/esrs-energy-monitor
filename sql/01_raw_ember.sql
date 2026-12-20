-- 01_raw_ember.sql
-- Raw landing table for Ember monthly electricity data (AT, DE, CH, EU).

CREATE TABLE IF NOT EXISTS raw.ember_electricity (
    country_code                 VARCHAR(4) NOT NULL,
    area_name                    VARCHAR(64) NOT NULL,
    iso3_code                    VARCHAR(8),
    date_key                     DATE NOT NULL,
    electricity_source           VARCHAR(64) NOT NULL,
    is_aggregated_source         BOOLEAN NOT NULL,
    generation_twh               DOUBLE PRECISION,
    share_of_generation_pct      DOUBLE PRECISION,
    emissions_mtco2e             DOUBLE PRECISION,
    emissions_intensity_gco2_kwh DOUBLE PRECISION,
    ingested_at                  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (country_code, date_key, electricity_source)
);