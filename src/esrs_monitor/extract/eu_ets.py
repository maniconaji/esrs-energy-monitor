"""EEA / EUTL EU ETS extractor and PostgreSQL raw loader (2005-2025)."""

from __future__ import annotations

from pathlib import Path

import httpx
import pandas as pd

from esrs_monitor.db import DbConfig, get_connection
from esrs_monitor.sql_runner import DEFAULT_SQL_DIR, PROJECT_ROOT, run_sql_file

EU_ETS_URL = "https://datahub.io/core/eu-emissions-trading-system/r/eu-ets.csv"
DEFAULT_RAW_DIR = PROJECT_ROOT / "data" / "raw"

# Official EU-27 member state codes present in the EEA EU ETS dataset
EU27_CODES: frozenset[str] = frozenset(
    {
        "AT", "BE", "BG", "CY", "CZ", "DE", "DK", "EE", "ES",
        "FI", "FR", "GR", "HR", "HU", "IE", "IT", "LT", "LU",
        "LV", "MT", "NL", "PL", "PT", "RO", "SE", "SI", "SK",
    }
)

# Keep only verified emissions, 2025 gap-filled verified emissions, and free allowances
TARGET_CITL_CATEGORIES: frozenset[str] = frozenset(
    {
        "2. Verified emissions",
        "2.1b EU-ETS Verified Emissions (expected, gap-filled for latest year)",
        "1.1 Freely allocated allowances",
    }
)


def download_eu_ets_csv(
    raw_dir: Path | None = None,
    force: bool = False,
    url: str = EU_ETS_URL,
) -> Path:
    """Download and cache the EEA EU ETS CSV locally in data/raw/."""
    target_dir = raw_dir or DEFAULT_RAW_DIR
    target_dir.mkdir(parents=True, exist_ok=True)
    csv_path = target_dir / "eu_ets.csv"

    if csv_path.exists() and not force:
        return csv_path

    with httpx.stream("GET", url, follow_redirects=True, timeout=120.0) as resp:
        resp.raise_for_status()
        with csv_path.open("wb") as fh:
            for chunk in resp.iter_bytes():
                fh.write(chunk)
    return csv_path


def parse_eu_ets_csv(csv_path: Path) -> pd.DataFrame:
    """Validate schema, keep EU-27 numeric years (2005-2025), and clean numeric values."""
    df = pd.read_csv(csv_path, low_memory=False)

    # Step 1: Fail fast if upstream schema changes
    required = {
        "country_code",
        "main_activity_code",
        "main_activity_name",
        "citl_information",
        "year",
        "value",
    }
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"EU ETS CSV missing expected columns: {sorted(missing)}")

    # Step 2: Filter to EU-27 countries, target CITL categories, and numeric 4-digit years
    filtered = df[
        df["country_code"].isin(EU27_CODES)
        & df["citl_information"].isin(TARGET_CITL_CATEGORIES)
    ].copy()

    filtered["year_num"] = pd.to_numeric(filtered["year"], errors="coerce")
    filtered = filtered[filtered["year_num"].notna()].copy()
    filtered["year_num"] = filtered["year_num"].astype(int)
    filtered = filtered[(filtered["year_num"] >= 2005) & (filtered["year_num"] <= 2025)]

    filtered["emissions_tco2e"] = pd.to_numeric(filtered["value"], errors="coerce")
    filtered["main_activity_code"] = filtered["main_activity_code"].astype(str).str.strip()
    filtered["main_activity_name"] = filtered["main_activity_name"].astype(str).str.strip()

    # Step 3: Aggregate any duplicate natural keys cleanly before upserting
    grouped = (
        filtered.groupby(
            ["country_code", "year_num", "main_activity_code", "main_activity_name", "citl_information"],
            as_index=False,
        )["emissions_tco2e"]
        .sum(min_count=1)
        .rename(columns={"year_num": "year"})
    )
    return grouped


def _none_if_nan(val: object) -> object:
    return None if pd.isna(val) else float(val)


def load_eu_ets_to_postgres(
    csv_path: Path | None = None,
    config: DbConfig | None = None,
    force_download: bool = False,
) -> int:
    """Ensure raw.eu_ets_emissions exists and upsert all EU-27 rows idempotently."""
    run_sql_file(DEFAULT_SQL_DIR / "04_raw_ets.sql", config=config)
    source_path = csv_path or download_eu_ets_csv(force=force_download)
    df = parse_eu_ets_csv(source_path)

    rows = [
        (
            r.country_code,
            int(r.year),
            r.main_activity_code,
            r.main_activity_name,
            r.citl_information,
            _none_if_nan(r.emissions_tco2e),
        )
        for r in df.itertuples(index=False)
    ]

    upsert_sql = """
        INSERT INTO raw.eu_ets_emissions (
            country_code, year, main_activity_code, main_activity_name,
            citl_information, emissions_tco2e
        ) VALUES (%s, %s, %s, %s, %s, %s)
        ON CONFLICT (country_code, year, main_activity_code, citl_information) DO UPDATE SET
            main_activity_name = EXCLUDED.main_activity_name,
            emissions_tco2e    = EXCLUDED.emissions_tco2e,
            ingested_at        = NOW();
    """

    with get_connection(config) as conn, conn.cursor() as cur:
        cur.executemany(upsert_sql, rows)
        conn.commit()

    return len(rows)