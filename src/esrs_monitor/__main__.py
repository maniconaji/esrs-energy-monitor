"""Unified CLI entrypoint for the Austria & EU Decarbonization & ESRS E1 Monitor."""

from __future__ import annotations

import argparse
import sys
import uuid

import psycopg

from esrs_monitor.db import check_db_connection, get_connection
from esrs_monitor.extract.ember import load_ember_to_postgres
from esrs_monitor.extract.energy_charts import load_energy_charts_to_postgres
from esrs_monitor.extract.eu_ets import load_eu_ets_to_postgres
from esrs_monitor.extract.scope2 import load_scope2_to_postgres
from esrs_monitor.sql_runner import DEFAULT_SQL_DIR, init_schemas, run_sql_file


def _log_step(run_id: uuid.UUID, step_name: str, rows_loaded: int | None, status: str) -> None:
    """Insert an audit row into staging.pipeline_run_log."""
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO staging.pipeline_run_log (run_id, step_name, rows_loaded, status)
            VALUES (%s, %s, %s, %s);
            """,
            (run_id, step_name, rows_loaded, status),
        )
        conn.commit()


def run_all(force_download: bool = False) -> dict[str, int]:
    """Execute all 3 vertical slices end-to-end and log every step to PostgreSQL."""
    run_id = uuid.uuid4()

    # Step 1: Initialize schemas, core dimensions, and the pipeline audit log table
    init_schemas()
    run_sql_file(DEFAULT_SQL_DIR / "07_pipeline_run_log.sql")
    _log_step(run_id, "init_schemas", None, "SUCCESS")

    # Step 2: Slice 1 — Electricity (Ember + Fraunhofer Energy-Charts QA + EAG marts)
    ember_rows = load_ember_to_postgres(force_download=force_download)
    _log_step(run_id, "load_ember", ember_rows, "SUCCESS")

    ec_rows = load_energy_charts_to_postgres(force_download=force_download)
    _log_step(run_id, "load_energy_charts_qa", ec_rows, "SUCCESS")

    run_sql_file(DEFAULT_SQL_DIR / "03_marts_electricity.sql")
    _log_step(run_id, "build_marts_electricity", None, "SUCCESS")

    # Step 3: Slice 2 — Industrial Emissions (EU ETS + Fit-for-55 marts)
    ets_rows = load_eu_ets_to_postgres(force_download=force_download)
    _log_step(run_id, "load_eu_ets", ets_rows, "SUCCESS")

    run_sql_file(DEFAULT_SQL_DIR / "05_marts_ets.sql")
    _log_step(run_id, "build_marts_ets", None, "SUCCESS")

    # Step 4: Slice 3 — Official Austrian Scope 2 factors (UBA + E-Control)
    scope2_rows = load_scope2_to_postgres()
    _log_step(run_id, "load_scope2", scope2_rows, "SUCCESS")

    return {
        "ember_rows": ember_rows,
        "energy_charts_months": ec_rows,
        "eu_ets_rows": ets_rows,
        "scope2_years": scope2_rows,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="esrs_monitor",
        description="Austria & EU Decarbonization & ESRS E1 Monitor CLI",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("check-db", help="Verify connection to local PostgreSQL")
    subparsers.add_parser("init-db", help="Initialize raw/staging/marts schemas and core dims")
    run_cmd = subparsers.add_parser("run-all", help="Run the full 3-slice ETL pipeline")
    run_cmd.add_argument(
        "--force-download",
        action="store_true",
        help="Re-download raw files instead of using local data/raw/ cache",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "check-db":
            info = check_db_connection()
            print(f"[OK] Connected to {info['database']} ({info['version']})")
        elif args.command == "init-db":
            init_schemas()
            print("[OK] Schemas and core dimensions initialized.")
        elif args.command == "run-all":
            summary = run_all(force_download=args.force_download)
            print(f"[OK] Full pipeline completed: {summary}")
    except (psycopg.Error, ValueError, OSError) as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())