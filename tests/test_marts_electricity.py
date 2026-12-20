"""Data-quality integration tests for electricity marts and Austria EAG 2030 views."""

from __future__ import annotations

from esrs_monitor.db import get_connection


def test_electricity_marts_populated_and_pass_quality_checks() -> None:
    """Assert star-schema facts, country coverage, EAG bounds, and QA reconciliation."""
    with get_connection() as conn, conn.cursor() as cur:
        # Step 1: Verify non-empty fact tables
        cur.execute("SELECT COUNT(*) FROM marts.fact_electricity_monthly;")
        assert cur.fetchone()[0] > 1000

        cur.execute("SELECT COUNT(*) FROM marts.fact_electricity_country_monthly;")
        assert cur.fetchone()[0] > 400

        # Step 2: Verify all 4 target geographies are present
        cur.execute("SELECT DISTINCT country_code FROM marts.fact_electricity_country_monthly;")
        assert {r[0] for r in cur.fetchall()} == {"AT", "DE", "CH", "EU"}

        # Step 3: Verify plausible Austrian demand and EAG renewable shares (2020+)
        cur.execute(
            """
            SELECT year, demand_twh, domestic_gen_renewable_pct, eag_consumption_balance_pct
            FROM marts.vw_austria_decarbonization_targets
            WHERE is_full_year = TRUE AND year >= 2020;
            """
        )
        rows = cur.fetchall()
        assert len(rows) >= 5
        for _year, demand, dom_pct, eag_pct in rows:
            assert demand > 50
            assert 65 <= float(dom_pct) <= 100
            assert 65 <= float(eag_pct) <= 115

        # Step 4: Verify multi-source QA reconciliation has 3 full PASS years
        cur.execute(
            "SELECT COUNT(*) FROM staging.qa_at_generation_reconciliation WHERE qa_status = 'PASS';"
        )
        assert cur.fetchone()[0] >= 3