-- Official Austrian Scope 2 corporate scenarios per 1,000 MWh/year (UBA + E-Control, ESRS E1-6)
SELECT
    f.country_code,
    c.country_name,
    f.year,
    f.location_direct_gco2e_kwh,
    f.location_total_gco2e_kwh,
    f.market_supplier_mix_gco2_kwh,
    ROUND(f.location_direct_gco2e_kwh::NUMERIC, 2) AS loc_direct_tco2e_per_1000mwh,
    ROUND(f.market_supplier_mix_gco2_kwh::NUMERIC, 2) AS mkt_supplier_tco2e_per_1000mwh,
    ROUND(f.market_go_renewable_gco2_kwh::NUMERIC, 2) AS mkt_100pct_go_tco2e_per_1000mwh,
    f.location_source,
    f.market_source
FROM {{ source('reference_marts', 'fact_scope2_factors') }} AS f
INNER JOIN {{ source('reference_marts', 'dim_country') }} AS c
    ON c.country_code = f.country_code