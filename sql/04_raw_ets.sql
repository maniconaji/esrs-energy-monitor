-- 04_raw_ets.sql
-- Raw landing table for EEA / EUTL EU Emissions Trading System (EU ETS) data (2005-2025).

CREATE TABLE IF NOT EXISTS raw.eu_ets_emissions (
    country_code       VARCHAR(4) NOT NULL,
    year               INTEGER NOT NULL,
    main_activity_code VARCHAR(16) NOT NULL,
    main_activity_name VARCHAR(128) NOT NULL,
    citl_information   VARCHAR(128) NOT NULL,
    emissions_tco2e    DOUBLE PRECISION,
    ingested_at        TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (country_code, year, main_activity_code, citl_information)
);