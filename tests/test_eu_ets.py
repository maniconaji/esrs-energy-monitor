"""Unit tests for EU ETS CSV parsing and filtering."""

from __future__ import annotations

from pathlib import Path

from esrs_monitor.extract.eu_ets import parse_eu_ets_csv


def test_parse_eu_ets_csv_filters_eu27_and_numeric_years(tmp_path: Path) -> None:
    """Verify non-EU countries and trading-period summary rows are excluded."""
    sample = tmp_path / "eu_ets_sample.csv"
    sample.write_text(
        "country_code,main_activity_code,main_activity_name,citl_information,year,value\n"
        "AT,20-99,20-99 All stationary installations,2. Verified emissions,2024,23920000\n"
        "AT,20-99,20-99 All stationary installations,2. Verified emissions,Total 4th trading period (21-30),999\n"
        "GB,20-99,20-99 All stationary installations,2. Verified emissions,2024,1000000\n",
        encoding="utf-8",
    )

    df = parse_eu_ets_csv(sample)
    assert len(df) == 1
    assert df.iloc[0]["country_code"] == "AT"
    assert df.iloc[0]["year"] == 2024
    assert df.iloc[0]["emissions_tco2e"] == 23920000.0