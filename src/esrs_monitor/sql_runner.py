"""SQL file execution helpers for PostgreSQL schema and mart builds."""

from __future__ import annotations

from pathlib import Path

from esrs_monitor.db import DbConfig, get_connection

# Resolve the repository root (.../006_esrs-energy-monitor) from this file's location
PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SQL_DIR = PROJECT_ROOT / "sql"


def run_sql_file(sql_path: Path, config: DbConfig | None = None) -> None:
    """Read a .sql file and execute it inside a single PostgreSQL transaction."""
    sql_text = sql_path.read_text(encoding="utf-8")
    with get_connection(config) as conn, conn.cursor() as cur:
        cur.execute(sql_text)
        # Commit explicitly only after all statements in the script succeed
        conn.commit()


def init_schemas(sql_dir: Path | None = None, config: DbConfig | None = None) -> Path:
    """Run 00_init_schemas.sql idempotently and return the executed script path."""
    target = (sql_dir or DEFAULT_SQL_DIR) / "00_init_schemas.sql"
    run_sql_file(target, config=config)
    return target