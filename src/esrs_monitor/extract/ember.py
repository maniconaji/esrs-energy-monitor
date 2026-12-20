"""Ember monthly electricity extractor and PostgreSQL raw loader."""

from __future__ import annotations

from pathlib import Path

import httpx
import pandas as pd

from esrs_monitor.db import DbConfig, get_connection
from esrs_monitor.sql_runner import DEFAULT_SQL_DIR, PROJECT_ROOT, run_sql_file

EMBER_MONTHLY_URL = (
    "https://files.ember-energy.org/public-downloads/generation/"
    "outputs/release_generation_monthly_global.csv"
)
DEFAULT_RAW_DIR = PROJECT_ROOT / "data" / "raw"

# Map Ember's Area names to canonical ISO-2 codes used in marts.dim_country
AREA_TO_COUNTRY_CODE: dict[str, str] = {
    "Austria": "AT",
    "Germany": "DE",
    "Switzerland": "CH",
    "EU": "EU",
}


def download_ember_csv(
    raw_dir: Path | None = None,
    force: bool = False,
    url: str = EMBER_MONTHLY_URL,
) -> Path:
    """Download and cache Ember's monthly global electricity CSV locally."""
    target_dir = raw_dir or DEFAULT_RAW_DIR
    target_dir.mkdir(parents=True, exist_ok=True)
    csv_path = target_dir / "ember_monthly.csv"

    # Reuse the cached file unless force=True is requested
    if csv_path.exists() and not force:
        return csv_path

    # Stream the file in chunks to avoid holding the entire download in memory
    with httpx.stream("GET", url, follow_redirects=True, timeout=120.0) as resp:
        resp.raise_for_status()
        with csv_path.open("wb") as fh:
            for chunk in resp.iter_bytes():
                fh.write(chunk)
    return csv_path


def parse_ember_csv(csv_path: Path) -> pd.DataFrame:
    """Validate schema, filter to AT/DE/CH/EU, and standardize column types."""
    df = pd.read_csv(csv_path, low_memory=False)

    # Step 1: Fail fast if Ember changes its upstream CSV columns
    required = {
        "Area",
        "ISO 3 code",
        "Date",
        "Electricity source",
        "Is aggregated source",
        "Generation (TWh)",
        "Share of generation (%)",
        "Emissions (MtCO2e)",
        "Emissions intensity (gCO2e/kWh)",
    }
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Ember CSV missing expected columns: {sorted(missing)}")

    # Step 2: Filter to our 4 target geographies and parse ISO-2 + date_key
    filtered = df[df["Area"].isin(AREA_TO_COUNTRY_CODE)].copy()
    filtered["country_code"] = filtered["Area"].map(AREA_TO_COUNTRY_CODE)
    filtered["date_key"] = pd.to_datetime(filtered["Date"], format="%Y-%m-%d").dt.date

    # Step 3: Build a clean DataFrame aligned 1:1 with raw.ember_electricity columns
    return pd.DataFrame(
        {
            "country_code": filtered["country_code"],
            "area_name": filtered["Area"],
            "iso3_code": filtered["ISO 3 code"].where(filtered["ISO 3 code"].notna(), None),
            "date_key": filtered["date_key"],
            "electricity_source": filtered["Electricity source"],
            "is_aggregated_source": filtered["Is aggregated source"].astype(bool),
            "generation_twh": pd.to_numeric(filtered["Generation (TWh)"], errors="coerce"),
            "share_of_generation_pct": pd.to_numeric(
                filtered["Share of generation (%)"], errors="coerce"
            ),
            "emissions_mtco2e": pd.to_numeric(filtered["Emissions (MtCO2e)"], errors="coerce"),
            "emissions_intensity_gco2_kwh": pd.to_numeric(
                filtered["Emissions intensity (gCO2e/kWh)"], errors="coerce"
            ),
        }
    )


def _none_if_nan(val: object) -> object:
    """Convert pandas NaN/NA values to Python None so PostgreSQL stores SQL NULL."""
    return None if pd.isna(val) else val


def load_ember_to_postgres(
    csv_path: Path | None = None,
    config: DbConfig | None = None,
    force_download: bool = False,
) -> int:
    """Ensure raw.ember_electricity exists and upsert all parsed Ember rows."""
    # Step 1: Ensure target raw table exists
    run_sql_file(DEFAULT_SQL_DIR / "01_raw_ember.sql", config=config)

    # Step 2: Download (or reuse cache) and parse into a clean DataFrame
    source_path = csv_path or download_ember_csv(force=force_download)
    df = parse_ember_csv(source_path)

    # Step 3: Convert DataFrame rows into tuples for batch upsert
    rows = [
        (
            r.country_code,
            r.area_name,
            _none_if_nan(r.iso3_code),
            r.date_key,
            r.electricity_source,
            bool(r.is_aggregated_source),
            _none_if_nan(r.generation_twh),
            _none_if_nan(r.share_of_generation_pct),
            _none_if_nan(r.emissions_mtco2e),
            _none_if_nan(r.emissions_intensity_gco2_kwh),
        )
        for r in df.itertuples(index=False)
    ]

    upsert_sql = """
        INSERT INTO raw.ember_electricity (
            country_code, area_name, iso3_code, date_key, electricity_source,
            is_aggregated_source, generation_twh, share_of_generation_pct,
            emissions_mtco2e, emissions_intensity_gco2_kwh
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (country_code, date_key, electricity_source) DO UPDATE SET
            area_name                    = EXCLUDED.area_name,
            iso3_code                    = EXCLUDED.iso3_code,
            is_aggregated_source         = EXCLUDED.is_aggregated_source,
            generation_twh               = EXCLUDED.generation_twh,
            share_of_generation_pct      = EXCLUDED.share_of_generation_pct,
            emissions_mtco2e             = EXCLUDED.emissions_mtco2e,
            emissions_intensity_gco2_kwh = EXCLUDED.emissions_intensity_gco2_kwh,
            ingested_at                  = NOW();
    """

    # Step 4: Execute batch upsert inside a single transaction
    with get_connection(config) as conn, conn.cursor() as cur:
        cur.executemany(upsert_sql, rows)
        conn.commit()

    return len(rows)