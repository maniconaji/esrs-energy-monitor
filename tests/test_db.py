"""Unit tests for PostgreSQL configuration loading."""

from __future__ import annotations

import pytest

from esrs_monitor.db import DbConfig


def test_db_config_defaults() -> None:
    """Verify local default values when no environment variables are set."""
    cfg = DbConfig.from_env(env={})
    assert cfg.host == "localhost"
    assert cfg.port == 5432
    assert cfg.database == "esrs_energy_monitor"
    assert cfg.user == "postgres"
    assert cfg.password == ""


def test_db_config_custom_env() -> None:
    """Verify custom environment values override defaults cleanly."""
    cfg = DbConfig.from_env(
        env={
            "PGHOST": "127.0.0.1",
            "PGPORT": "5433",
            "PGDATABASE": "custom_db",
            "PGUSER": "analyst",
            "PGPASSWORD": "secret",
        }
    )
    assert cfg.host == "127.0.0.1"
    assert cfg.port == 5433
    assert cfg.database == "custom_db"
    assert cfg.user == "analyst"


def test_db_config_invalid_port() -> None:
    """Verify non-numeric PGPORT raises a clear ValueError."""
    with pytest.raises(ValueError, match="Invalid PGPORT"):
        DbConfig.from_env(env={"PGPORT": "not-a-number"})


def test_db_config_empty_database_rejected() -> None:
    """Verify blank PGDATABASE is rejected early."""
    with pytest.raises(ValueError, match="must be non-empty"):
        DbConfig.from_env(env={"PGDATABASE": "   "})