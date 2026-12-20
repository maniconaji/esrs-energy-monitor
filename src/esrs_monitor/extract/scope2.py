"""Loader for curated official Austrian Scope 2 emission factors (UBA + E-Control)."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pandas as pd

from esrs_monitor.db import DbConfig, get_connection
from esrs_monitor.sql_runner import DEFAULT_SQL_DIR, PROJECT_ROOT, run_sql_file

DEFAULT_SCOPE2_CSV = PROJECT_ROOT / "data" / "reference" / "austria_scope2_factors.csv"


def load_scope2_to_postgres(
    csv_path: Path | None = None,
    config: DbConfig | None = None,
) -> int:
    """Create marts.fact_scope2_factors and upsert curated Austrian Scope 2 factors."""
    # Step 1: Ensure target mart table and scenario view exist
    run_sql_file(DEFAULT_SQL_DIR / "06_marts_scope2.sql", config=config)

    # Step 2: Read and validate curated reference CSV
    source_path = csv_path or DEFAULT_SCOPE2_CSV
    df = pd.read_csv(source_path)

    rows = [
        (
            str(r.country_code),
            date(int(r.year), 1, 1),
            int(r.year),
            float(r.location_direct_gco2e_kwh),
            float(r.location_upstream_gco2e_kwh),
            float(r.location_total_gco2e_kwh),
            float(r.market_supplier_mix_gco2_kwh),
            float(r.market_go_renewable_gco2_kwh),
            str(r.location_source),
            str(r.market_source),
            str(r.notes),
        )
        for r in df.itertuples(index=False)
    ]

    upsert_sql = """
        INSERT INTO marts.fact_scope2_factors (
            country_code, date_key, year,
            location_direct_gco2e_kwh, location_upstream_gco2e_kwh, location_total_gco2e_kwh,
            market_supplier_mix_gco2_kwh, market_go_renewable_gco2_kwh,
            location_source, market_source, notes
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (country_code, date_key) DO UPDATE SET
            location_direct_gco2e_kwh    = EXCLUDED.location_direct_gco2e_kwh,
            location_upstream_gco2e_kwh  = EXCLUDED.location_upstream_gco2e_kwh,
            location_total_gco2e_kwh     = EXCLUDED.location_total_gco2e_kwh,
            market_supplier_mix_gco2_kwh = EXCLUDED.market_supplier_mix_gco2_kwh,
            market_go_renewable_gco2_kwh = EXCLUDED.market_go_renewable_gco2_kwh,
            location_source              = EXCLUDED.location_source,
            market_source                = EXCLUDED.market_source,
            notes                        = EXCLUDED.notes;
    """

    # Step 3: Upsert idempotently inside a single transaction
    with get_connection(config) as conn, conn.cursor() as cur:
        cur.executemany(upsert_sql, rows)
        conn.commit()

    return len(rows)