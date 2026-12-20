-- Stationary EU ETS verified emissions & free allowances (20-99) for AT, DE, and aggregated EU-27
WITH base_rows AS (
    SELECT country_code, year, citl_information, emissions_tco2e
    FROM {{ source('raw', 'eu_ets_emissions') }}
    WHERE main_activity_code = '20-99' AND country_code IN ('AT', 'DE')

    UNION ALL

    SELECT 'EU'::VARCHAR(4) AS country_code, year, citl_information, SUM(emissions_tco2e) AS emissions_tco2e
    FROM {{ source('raw', 'eu_ets_emissions') }}
    WHERE main_activity_code = '20-99'
    GROUP BY year, citl_information
)
SELECT
    country_code,
    year,
    COALESCE(
        MAX(CASE WHEN year = 2025 AND citl_information = '2.1b EU-ETS Verified Emissions (expected, gap-filled for latest year)' THEN emissions_tco2e END),
        MAX(CASE WHEN citl_information = '2. Verified emissions' THEN emissions_tco2e END)
    ) / 1e6 AS verified_emissions_mtco2e,
    MAX(CASE WHEN citl_information = '1.1 Freely allocated allowances' THEN emissions_tco2e END) / 1e6 AS free_allocations_mtco2e
FROM base_rows
GROUP BY country_code, year