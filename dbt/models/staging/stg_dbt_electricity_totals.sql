-- Harmonized monthly electricity totals per country from Ember
SELECT
    country_code,
    date_key,
    EXTRACT(YEAR FROM date_key)::INTEGER AS year,
    MAX(CASE WHEN electricity_source = 'Total generation' THEN generation_twh END) AS total_generation_twh,
    MAX(CASE WHEN electricity_source = 'Renewables'       THEN generation_twh END) AS renewable_generation_twh,
    MAX(CASE WHEN electricity_source = 'Fossil'           THEN generation_twh END) AS fossil_generation_twh,
    MAX(CASE WHEN electricity_source = 'Demand'           THEN generation_twh END) AS demand_twh,
    MAX(CASE WHEN electricity_source = 'Net imports'      THEN generation_twh END) AS net_imports_twh,
    MAX(CASE WHEN electricity_source = 'Total generation' THEN emissions_mtco2e END) AS total_emissions_mtco2e
FROM {{ source('raw', 'ember_electricity') }}
WHERE electricity_source IN ('Total generation', 'Renewables', 'Fossil', 'Demand', 'Net imports')
GROUP BY country_code, date_key