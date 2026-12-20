-- Annual ESRS E1 grid decarbonization summary across AT, DE, CH, and EU
WITH annual AS (
    SELECT
        s.country_code,
        c.country_name,
        s.year,
        COUNT(*) AS months_available,
        SUM(s.total_generation_twh) AS total_generation_twh,
        SUM(s.renewable_generation_twh) AS renewable_generation_twh,
        SUM(s.demand_twh) AS demand_twh,
        SUM(s.total_emissions_mtco2e) AS total_emissions_mtco2e
    FROM {{ ref('stg_dbt_electricity_totals') }} AS s
    INNER JOIN {{ source('reference_marts', 'dim_country') }} AS c
        ON c.country_code = s.country_code
    GROUP BY s.country_code, c.country_name, s.year
)
SELECT
    country_code,
    country_name,
    year,
    months_available,
    (months_available = 12) AS is_full_year,
    ROUND(total_generation_twh::NUMERIC, 3) AS total_generation_twh,
    ROUND(renewable_generation_twh::NUMERIC, 3) AS renewable_generation_twh,
    ROUND(demand_twh::NUMERIC, 3) AS demand_twh,
    ROUND((total_emissions_mtco2e / NULLIF(total_generation_twh, 0) * 1000.0)::NUMERIC, 2) AS weighted_intensity_gco2_kwh,
    ROUND((renewable_generation_twh / NULLIF(total_generation_twh, 0) * 100.0)::NUMERIC, 2) AS renewable_share_of_gen_pct,
    ROUND((renewable_generation_twh / NULLIF(demand_twh, 0) * 100.0)::NUMERIC, 2) AS renewable_share_of_demand_pct
FROM annual