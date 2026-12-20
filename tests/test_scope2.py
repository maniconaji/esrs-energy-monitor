"""Data-quality tests for official Austrian Scope 2 factors and scenarios."""

from __future__ import annotations

from esrs_monitor.db import get_connection


def test_scope2_factors_loaded_and_valid() -> None:
    """Assert 2020-2024 official Austrian Scope 2 factors are non-negative and consistent."""
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT year, location_direct_gco2e_kwh, location_upstream_gco2e_kwh,
                   location_total_gco2e_kwh, market_supplier_mix_gco2_kwh, market_go_renewable_gco2_kwh
            FROM marts.fact_scope2_factors
            WHERE country_code = 'AT'
            ORDER BY year;
            """
        )
        rows = cur.fetchall()
        assert len(rows) >= 4
        for _year, loc_dir, loc_up, loc_tot, mkt_sup, mkt_go in rows:
            assert loc_dir > 0 and loc_up >= 0
            assert abs((loc_dir + loc_up) - loc_tot) < 0.01
            assert mkt_sup >= 0
            assert mkt_go == 0.0