-- Stationary EU ETS verified emissions vs. Fit-for-55 (-62% by 2030 vs. 2005)
WITH base AS (
    SELECT
        s.country_code,
        c.country_name,
        s.year,
        s.verified_emissions_mtco2e,
        s.free_allocations_mtco2e,
        (s.verified_emissions_mtco2e - s.free_allocations_mtco2e) AS compliance_gap_mtco2e,
        FIRST_VALUE(s.verified_emissions_mtco2e) OVER (
            PARTITION BY s.country_code ORDER BY s.year
        ) AS baseline_2005_mtco2e
    FROM {{ ref('stg_dbt_ets_stationary') }} AS s
    INNER JOIN {{ source('reference_marts', 'dim_country') }} AS c
        ON c.country_code = s.country_code
)
SELECT
    country_code,
    country_name,
    year,
    ROUND(verified_emissions_mtco2e::NUMERIC, 2) AS verified_emissions_mtco2e,
    ROUND(free_allocations_mtco2e::NUMERIC, 2) AS free_allocations_mtco2e,
    ROUND(compliance_gap_mtco2e::NUMERIC, 2) AS compliance_gap_mtco2e,
    ROUND(((verified_emissions_mtco2e / NULLIF(baseline_2005_mtco2e, 0) - 1.0) * 100.0)::NUMERIC, 1) AS change_vs_2005_pct,
    ROUND((baseline_2005_mtco2e * 0.38)::NUMERIC, 2) AS fit_for_55_2030_target_mtco2e
FROM base