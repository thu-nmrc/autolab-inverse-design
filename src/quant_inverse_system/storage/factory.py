from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

from quant_inverse_system.storage.base import ExperimentStore
from quant_inverse_system.storage.postgres_store import PostgresExperimentStore
from quant_inverse_system.storage.sqlite_store import SQLiteExperimentStore


def resolve_database_target(database_target: str) -> str:
    return describe_database_target(database_target)["normalized_target"]


def describe_database_target(database_target: str) -> Dict[str, Any]:
    value = str(database_target or "").strip()
    if not value:
        raise ValueError("database target must not be empty")
    if value.startswith("postgres://") or value.startswith("postgresql://"):
        normalized_target = value.replace("postgres://", "postgresql://", 1)
        return {
            "backend": "postgresql",
            "requested_target": value,
            "normalized_target": normalized_target,
            "implemented": False,
            "status": "reserved",
            "message": "PostgreSQL backend contract is prepared, but persistence methods are not implemented yet.",
        }
    if value.startswith("sqlite:///"):
        sqlite_path = value[len("sqlite://") :]
        if not sqlite_path:
            raise ValueError("sqlite URL must include a filesystem path")
        normalized_target = str(Path(sqlite_path).expanduser())
        return {
            "backend": "sqlite",
            "requested_target": value,
            "normalized_target": normalized_target,
            "implemented": True,
            "status": "ready",
            "message": "SQLite backend is ready.",
        }
    normalized_target = str(Path(value).expanduser())
    return {
        "backend": "sqlite",
        "requested_target": value,
        "normalized_target": normalized_target,
        "implemented": True,
        "status": "ready",
        "message": "SQLite backend is ready.",
    }


def create_store(database_target: str) -> ExperimentStore:
    descriptor = describe_database_target(database_target)
    if descriptor["backend"] == "postgresql":
        return PostgresExperimentStore(descriptor["normalized_target"])
    return SQLiteExperimentStore(descriptor["normalized_target"])
