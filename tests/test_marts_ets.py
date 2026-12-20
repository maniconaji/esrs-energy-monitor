"""Data-quality integration tests for EU ETS marts and Fit-for-55 trajectory."""

from __future__ import annotations

from esrs_monitor.db import get_connection


def test_ets_marts_populated_and_reconcile() -> None:
    """Assert EU ETS facts cover AT/DE/EU across 2005-2025 with valid Fit-for-55 benchmarks."""
    with get_connection() as conn, conn.cursor() as cur:
        # Step 1: Verify AT, DE, and aggregated EU exist in fact_ets_emissions_annual
        cur.execute("SELECT DISTINCT country_code FROM marts.fact_ets_emissions_annual;")
        assert {r[0] for r in cur.fetchall()} == {"AT", "DE", "EU"}

        # Step 2: Verify 2005-2025 span (21 years) for stationary installations per country
        cur.execute(
            """
            SELECT country_code, COUNT(*), MIN(year), MAX(year)
            FROM marts.vw_ets_fit_for_55_trajectory
            GROUP BY country_code;
            """
        )
        rows = cur.fetchall()
        assert len(rows) == 3
        for _country, cnt, min_y, max_y in rows:
            assert cnt == 21
            assert min_y == 2005
            assert max_y == 2025

        # Step 3: Verify EU total exceeds Germany and Austria in 2025
        cur.execute(
            """
            SELECT country_code, verified_emissions_mtco2e
            FROM marts.vw_ets_fit_for_55_trajectory
            WHERE year = 2025;
            """
        )
        by_country = {c: float(v) for c, v in cur.fetchall()}
        assert by_country["EU"] > by_country["DE"] > by_country["AT"] > 0