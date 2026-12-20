"""PostgreSQL configuration and connection helpers."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
import os

from dotenv import load_dotenv
import psycopg


@dataclass(frozen=True)
class DbConfig:
    """Immutable container holding local PostgreSQL connection settings."""

    host: str = "localhost"
    port: int = 5432
    database: str = "esrs_energy_monitor"
    user: str = "postgres"
    password: str = ""

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> DbConfig:
        """Load and validate connection settings from .env (or a custom dict in tests)."""
        # Step 1: Load variables from .env into os.environ unless a test dict is passed
        if env is None:
            load_dotenv()
            source: Mapping[str, str] = os.environ
        else:
            source = env

        # Step 2: Parse and validate the port number
        port_raw = source.get("PGPORT", "5432").strip()
        try:
            port = int(port_raw)
        except ValueError as exc:
            raise ValueError(f"Invalid PGPORT value: {port_raw!r}") from exc

        # Step 3: Read connection parameters with sensible local defaults
        host = source.get("PGHOST", "localhost").strip()
        database = source.get("PGDATABASE", "esrs_energy_monitor").strip()
        user = source.get("PGUSER", "postgres").strip()
        password = source.get("PGPASSWORD", "")

        # Step 4: Fail fast if required connection fields are empty
        if not host or not database or not user:
            raise ValueError("PGHOST, PGDATABASE, and PGUSER must be non-empty.")

        return cls(host=host, port=port, database=database, user=user, password=password)

    def to_conninfo(self) -> str:
        """Format settings as a PostgreSQL libpq key=value connection string."""
        return (
            f"host={self.host} port={self.port} dbname={self.database} "
            f"user={self.user} password={self.password}"
        )


def get_connection(config: DbConfig | None = None) -> psycopg.Connection:
    """Open and return a live psycopg PostgreSQL connection."""
    # Fall back to .env configuration if no explicit DbConfig was provided
    cfg = config or DbConfig.from_env()
    return psycopg.connect(cfg.to_conninfo())


def check_db_connection(config: DbConfig | None = None) -> dict[str, str]:
    """Run a lightweight query to confirm database connectivity and server version."""
    # Context managers automatically close the cursor and connection on exit
    with get_connection(config) as conn, conn.cursor() as cur:
        cur.execute("SELECT current_database(), current_user, version();")
        db_name, db_user, version = cur.fetchone()

    return {
        "database": str(db_name),
        "user": str(db_user),
        "version": str(version).splitlines()[0],
    }