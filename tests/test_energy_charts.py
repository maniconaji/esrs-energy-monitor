"""Unit tests for Fraunhofer ISE Energy-Charts MW -> TWh integration."""

from __future__ import annotations

from datetime import date

import pytest

from esrs_monitor.extract.energy_charts import aggregate_energy_charts_monthly


def test_aggregate_energy_charts_monthly_integrates_mw_to_twh() -> None:
    """Verify hourly MW readings integrate cleanly into monthly TWh buckets."""
    # Two hourly steps on 2025-01-01 (step_hours = 1.0)
    payload = {
        "unix_seconds": [1735689600, 1735693200],
        "production_types": [
            {"name": "Hydro Run-of-River", "data": [2000.0, 2000.0]},
            {"name": "Wind onshore", "data": [1000.0, None]},
            {"name": "Fossil gas", "data": [500.0, 500.0]},
            {"name": "Load", "data": [4000.0, 4000.0]},
        ],
    }

    df = aggregate_energy_charts_monthly(payload, target_year=2025)
    assert len(df) == 1
    row = df.iloc[0]
    assert row["date_key"] == date(2025, 1, 1)
    assert row["hydro_twh"] == pytest.approx(0.004)
    assert row["wind_twh"] == pytest.approx(0.001)
    assert row["gas_twh"] == pytest.approx(0.001)
    assert row["renewable_total_twh"] == pytest.approx(0.005)
    assert row["total_net_gen_twh"] == pytest.approx(0.006)
    assert row["load_twh"] == pytest.approx(0.008)