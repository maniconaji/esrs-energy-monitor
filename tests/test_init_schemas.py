"""Integration test verifying idempotent schema and core dimension setup."""

from __future__ import annotations

from esrs_monitor.db import get_connection
from esrs_monitor.sql_runner import init_schemas


def test_init_schemas_is_idempotent_and_populates_core_dims() -> None:
    """Running 00_init_schemas.sql twice must succeed with exact expected row counts."""
    # Step 1: Execute twice to prove re-running never fails or duplicates rows
    init_schemas()
    init_schemas()

    # Step 2: Assert schemas and seeded dimension row counts in PostgreSQL
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT schema_name
            FROM information_schema.schemata
            WHERE schema_name IN ('raw', 'staging', 'marts')
            ORDER BY schema_name;
            """
        )
        schemas = [row[0] for row in cur.fetchall()]
        assert schemas == ["marts", "raw", "staging"]

        cur.execute("SELECT COUNT(*) FROM marts.dim_country;")
        assert cur.fetchone()[0] == 4

        cur.execute("SELECT COUNT(*) FROM marts.dim_date;")
        assert cur.fetchone()[0] == 312  # 26 years (2005-2030) * 12 months

        cur.execute("SELECT COUNT(*) FROM marts.dim_energy_source;")
        assert cur.fetchone()[0] == 9