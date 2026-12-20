-- Multi-source QA reconciliation comparing Ember (gross) vs. Fraunhofer Energy-Charts (public net) for Austria
WITH ember_at AS (
    SELECT
        year,
        SUM(total_generation_twh) AS ember_total_gen_twh,
        SUM(renewable_generation_twh) AS ember_renewable_gen_twh
    FROM {{ ref('stg_dbt_electricity_totals') }}
    WHERE country_code = 'AT'
    GROUP BY year
),
ec_at AS (
    SELECT
        EXTRACT(YEAR FROM date_key)::INTEGER AS year,
        SUM(total_net_gen_twh) AS ec_net_gen_twh,
        SUM(renewable_total_twh) AS ec_renewable_gen_twh
    FROM {{ source('raw', 'energy_charts_at_monthly') }}
    WHERE country_code = 'AT'
    GROUP BY EXTRACT(YEAR FROM date_key)
    HAVING COUNT(*) = 12
)
SELECT
    ec.year,
    ROUND(em.ember_total_gen_twh::NUMERIC, 3) AS ember_total_gen_twh,
    ROUND(ec.ec_net_gen_twh::NUMERIC, 3) AS ec_net_gen_twh,
    ROUND(((em.ember_renewable_gen_twh - ec.ec_renewable_gen_twh) / NULLIF(em.ember_renewable_gen_twh, 0) * 100.0)::NUMERIC, 2) AS renewable_diff_pct,
    CASE
        WHEN ABS((em.ember_renewable_gen_twh - ec.ec_renewable_gen_twh) / NULLIF(em.ember_renewable_gen_twh, 0)) <= 0.15
            THEN 'PASS'
        ELSE 'REVIEW'
    END AS qa_status
FROM ec_at AS ec
INNER JOIN ember_at AS em ON em.year = ec.year