-- Austria statutory EAG 2030 target tracker (100% renewable on national consumption balance)
SELECT
    year,
    months_available,
    is_full_year,
    renewable_generation_twh,
    demand_twh,
    weighted_intensity_gco2_kwh,
    renewable_share_of_gen_pct AS domestic_gen_renewable_pct,
    renewable_share_of_demand_pct AS eag_consumption_balance_pct,
    100.0::NUMERIC(5, 2) AS eag_2030_target_pct,
    ROUND((100.0 - renewable_share_of_demand_pct)::NUMERIC, 2) AS gap_to_2030_eag_pp
FROM {{ ref('mart_esrs_e1_country_summary') }}
WHERE country_code = 'AT'