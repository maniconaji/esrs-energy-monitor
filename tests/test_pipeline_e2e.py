"""End-to-end idempotency test for the unified run-all pipeline."""

from __future__ import annotations

from esrs_monitor.__main__ import run_all
from esrs_monitor.db import get_connection


def _get_mart_counts() -> dict[str, int]:
    tables = [
        "marts.fact_electricity_monthly",
        "marts.fact_electricity_country_monthly",
        "marts.fact_ets_emissions_annual",
        "marts.fact_scope2_factors",
    ]
    counts: dict[str, int] = {}
    with get_connection() as conn, conn.cursor() as cur:
        for tbl in tables:
            cur.execute(f"SELECT COUNT(*) FROM {tbl};")
            counts[tbl] = int(cur.fetchone()[0])
    return counts


def test_run_all_is_idempotent() -> None:
    """Running the full pipeline twice must produce identical mart row counts."""
    run_all(force_download=False)
    first_counts = _get_mart_counts()

    run_all(force_download=False)
    second_counts = _get_mart_counts()

    assert first_counts == second_counts
    assert all(v > 0 for v in second_counts.values())