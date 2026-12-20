"""Unit tests for Ember CSV parsing and country filtering."""

from __future__ import annotations

from datetime import date
from pathlib import Path

from esrs_monitor.extract.ember import parse_ember_csv


def test_parse_ember_csv_filters_target_countries(tmp_path: Path) -> None:
    """Verify non-target countries are dropped and columns map cleanly."""
    # Step 1: Create a tiny fixture CSV with 2 target rows (Austria, EU) and 1 ignored row (France)
    sample = tmp_path / "ember_sample.csv"
    sample.write_text(
        "Area,ISO 3 code,Date,Area type,Electricity source,Is aggregated source,"
        "Generation (TWh),Generation YoY change (TWh),Generation YoY change (%),"
        "Share of generation (%),Share of generation YoY change (% points),"
        "Emissions (MtCO2e),Emissions YoY change (MtCO2e),Emissions YoY change (%),"
        "Share of emissions (%),Emissions intensity (gCO2e/kWh)\n"
        "Austria,AUT,2024-01-01,Country,Hydro,False,3.5,0.2,6.0,55.0,1.0,0.08,0,0,5.0,24.0\n"
        "France,FRA,2024-01-01,Country,Nuclear,False,30.0,1.0,3.4,70.0,1.0,0.3,0,0,10.0,10.0\n"
        "EU,,2024-01-01,Region,Total generation,True,240.0,2.0,0.8,100.0,0.0,50.0,-2,-3,100,208.3\n",
        encoding="utf-8",
    )

    # Step 2: Parse and verify filtering + types
    df = parse_ember_csv(sample)
    assert len(df) == 2
    assert list(df["country_code"]) == ["AT", "EU"]
    assert df.iloc[0]["date_key"] == date(2024, 1, 1)
    assert df.iloc[0]["generation_twh"] == 3.5
    assert df.iloc[1]["emissions_intensity_gco2_kwh"] == 208.3