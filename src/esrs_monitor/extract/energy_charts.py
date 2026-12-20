"""Fraunhofer ISE Energy-Charts API extractor for Austrian QA cross-validation."""

from __future__ import annotations

from datetime import datetime
import json
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import httpx
import pandas as pd

from esrs_monitor.db import DbConfig, get_connection
from esrs_monitor.sql_runner import DEFAULT_SQL_DIR, PROJECT_ROOT, run_sql_file

ENERGY_CHARTS_PUBLIC_POWER_URL = "https://api.energy-charts.info/public_power"
DEFAULT_RAW_DIR = PROJECT_ROOT / "data" / "raw"
DEFAULT_QA_YEARS = (2023, 2024, 2025)

# Use Vienna local timezone so Dec 31 23:00 UTC (Jan 1 00:00 CET) maps to the right year
VIENNA_TZ = ZoneInfo("Europe/Vienna")

# Map Energy-Charts Austrian production series to canonical fuel buckets
PRODUCTION_BUCKET_MAP: dict[str, str] = {
    "Hydro Run-of-River": "hydro",
    "Hydro water reservoir": "hydro",
    "Hydro pumped storage": "hydro",
    "Wind onshore": "wind",
    "Solar": "solar",
    "Biomass": "bioenergy",
    "Geothermal": "other",
    "Fossil gas": "gas",
    "Waste": "other",
    "Others": "other",
}


def fetch_energy_charts_year(
    year: int,
    raw_dir: Path | None = None,
    force: bool = False,
) -> dict[str, Any]:
    """Fetch and cache one full calendar year of Austrian public_power data."""
    target_dir = raw_dir or DEFAULT_RAW_DIR
    target_dir.mkdir(parents=True, exist_ok=True)
    cache_path = target_dir / f"energy_charts_at_{year}.json"

    # Reuse cached JSON to avoid unnecessary API calls during development
    if cache_path.exists() and not force:
        return json.loads(cache_path.read_text(encoding="utf-8"))

    params = {"country": "at", "start": f"{year}-01-01", "end": f"{year}-12-31"}
    resp = httpx.get(ENERGY_CHARTS_PUBLIC_POWER_URL, params=params, timeout=60.0)
    resp.raise_for_status()
    payload = resp.json()
    cache_path.write_text(json.dumps(payload), encoding="utf-8")
    return payload


def aggregate_energy_charts_monthly(
    payload: dict[str, Any], target_year: int | None = None
) -> pd.DataFrame:
    """Integrate 15-min/hourly MW series from Energy-Charts into monthly TWh totals."""
    timestamps = payload.get("unix_seconds") or []
    production_types = payload.get("production_types") or []
    if len(timestamps) < 2:
        raise ValueError("Energy-Charts payload has fewer than 2 timestamps.")

    # Step 1: Compute time step in hours and convert MW -> TWh (MW * hours / 1e6)
    step_hours = (timestamps[1] - timestamps[0]) / 3600.0
    mw_to_twh = step_hours / 1_000_000.0

    # Step 2: Convert UNIX timestamps to first-of-month dates in Europe/Vienna time
    months = [
        datetime.fromtimestamp(ts, tz=VIENNA_TZ).replace(day=1).date() for ts in timestamps
    ]
    frame_data: dict[str, list[float]] = {
        "hydro_twh": [0.0] * len(timestamps),
        "wind_twh": [0.0] * len(timestamps),
        "solar_twh": [0.0] * len(timestamps),
        "bioenergy_twh": [0.0] * len(timestamps),
        "gas_twh": [0.0] * len(timestamps),
        "other_twh": [0.0] * len(timestamps),
        "load_twh": [0.0] * len(timestamps),
    }

    # Step 3: Accumulate each production series into its canonical bucket
    for series in production_types:
        name = series.get("name", "")
        values = series.get("data") or []
        if len(values) != len(timestamps):
            continue

        if name == "Load":
            col = "load_twh"
        elif name in PRODUCTION_BUCKET_MAP:
            col = f"{PRODUCTION_BUCKET_MAP[name]}_twh"
        else:
            continue

        target = frame_data[col]
        for idx, val in enumerate(values):
            if val is not None:
                target[idx] += float(val) * mw_to_twh

    # Step 4: Group by month and compute renewable & total net generation
    df = pd.DataFrame(frame_data)
    df["date_key"] = months
    if target_year is not None:
        df = df[df["date_key"].apply(lambda d: d.year == target_year)]

    monthly = df.groupby("date_key", as_index=False).sum(numeric_only=True)
    monthly["country_code"] = "AT"
    monthly["renewable_total_twh"] = (
        monthly["hydro_twh"]
        + monthly["wind_twh"]
        + monthly["solar_twh"]
        + monthly["bioenergy_twh"]
    )
    monthly["total_net_gen_twh"] = (
        monthly["renewable_total_twh"] + monthly["gas_twh"] + monthly["other_twh"]
    )
    return monthly


def load_energy_charts_to_postgres(
    years: tuple[int, ...] = DEFAULT_QA_YEARS,
    config: DbConfig | None = None,
    force_download: bool = False,
) -> int:
    """Fetch Austrian Energy-Charts QA years, load raw table, and rebuild staging QA."""
    # Step 1: Ensure raw table exists before truncating/loading
    run_sql_file(DEFAULT_SQL_DIR / "02_staging_electricity.sql", config=config)

    # Step 2: Fetch and aggregate each QA year into monthly TWh
    frames = [
        aggregate_energy_charts_monthly(
            fetch_energy_charts_year(y, force=force_download), target_year=y
        )
        for y in years
    ]
    combined = pd.concat(frames, ignore_index=True)

    rows = [
        (
            r.country_code,
            r.date_key,
            float(r.hydro_twh),
            float(r.wind_twh),
            float(r.solar_twh),
            float(r.bioenergy_twh),
            float(r.gas_twh),
            float(r.other_twh),
            float(r.renewable_total_twh),
            float(r.total_net_gen_twh),
            float(r.load_twh),
        )
        for r in combined.itertuples(index=False)
    ]

    insert_sql = """
        INSERT INTO raw.energy_charts_at_monthly (
            country_code, date_key, hydro_twh, wind_twh, solar_twh, bioenergy_twh,
            gas_twh, other_twh, renewable_total_twh, total_net_gen_twh, load_twh
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s);
    """

    # Step 3: Replace raw table cleanly inside a transaction
    with get_connection(config) as conn, conn.cursor() as cur:
        cur.execute("TRUNCATE TABLE raw.energy_charts_at_monthly;")
        cur.executemany(insert_sql, rows)
        conn.commit()

    # Step 4: Rebuild staging views and QA reconciliation table with fresh data
    run_sql_file(DEFAULT_SQL_DIR / "02_staging_electricity.sql", config=config)
    return len(rows)