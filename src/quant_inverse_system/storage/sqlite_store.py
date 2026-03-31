from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

from quant_inverse_system.config import TaskConfig
from quant_inverse_system.core.types import (
    CandidateProposal,
    CompletedExperiment,
    EventLog,
    IterationReport,
    ModelMetric,
    ProjectRecord,
    ProposalExecutionRecord,
    RunSession,
    TaskConfigSnapshot,
    TaskReport,
    TaskSummary,
)


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class SQLiteExperimentStore:
    def __init__(self, db_path: str) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(str(self.db_path))
        connection.row_factory = sqlite3.Row
        return connection

    def initialize(self) -> None:
        with self._connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS projects (
                    project_id TEXT PRIMARY KEY,
                    project_name TEXT NOT NULL,
                    description TEXT,
                    metadata_json TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS tasks (
                    task_id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL DEFAULT 'default',
                    task_name TEXT NOT NULL,
                    config_json TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'created',
                    stop_reason TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    FOREIGN KEY(project_id) REFERENCES projects(project_id)
                );

                CREATE TABLE IF NOT EXISTS proposals (
                    proposal_id TEXT PRIMARY KEY,
                    task_id TEXT NOT NULL,
                    run_id TEXT,
                    iteration_index INTEGER NOT NULL,
                    candidate_index INTEGER NOT NULL,
                    x_json TEXT NOT NULL,
                    predicted_y REAL,
                    uncertainty REAL,
                    acquisition_score REAL,
                    source_models_json TEXT NOT NULL,
                    status TEXT NOT NULL,
                    metadata_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(task_id) REFERENCES tasks(task_id)
                );

                CREATE TABLE IF NOT EXISTS runs (
                    run_id TEXT PRIMARY KEY,
                    task_id TEXT NOT NULL,
                    run_kind TEXT NOT NULL,
                    iteration_index INTEGER NOT NULL,
                    status TEXT NOT NULL,
                    proposal_count INTEGER NOT NULL DEFAULT 0,
                    observed_count INTEGER NOT NULL DEFAULT 0,
                    metadata_json TEXT NOT NULL,
                    started_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    ended_at TEXT,
                    FOREIGN KEY(task_id) REFERENCES tasks(task_id)
                );

                CREATE TABLE IF NOT EXISTS observations (
                    observation_id TEXT PRIMARY KEY,
                    proposal_id TEXT NOT NULL UNIQUE,
                    task_id TEXT NOT NULL,
                    y_real REAL NOT NULL,
                    error_to_target REAL NOT NULL,
                    batch_no TEXT,
                    equipment_id TEXT,
                    operator TEXT,
                    fidelity_level TEXT,
                    experiment_cost REAL,
                    duration_seconds REAL,
                    tags_json TEXT NOT NULL DEFAULT '[]',
                    conditions_json TEXT NOT NULL DEFAULT '{}',
                    metadata_json TEXT NOT NULL,
                    observed_at TEXT NOT NULL,
                    FOREIGN KEY(proposal_id) REFERENCES proposals(proposal_id),
                    FOREIGN KEY(task_id) REFERENCES tasks(task_id)
                );

                CREATE TABLE IF NOT EXISTS model_metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    task_id TEXT NOT NULL,
                    iteration_index INTEGER NOT NULL,
                    model_name TEXT NOT NULL,
                    mae REAL NOT NULL,
                    rmse REAL NOT NULL,
                    calibration_error REAL NOT NULL,
                    mean_predicted_std REAL,
                    calibration_ratio REAL,
                    std_scale REAL,
                    calibration_status REAL,
                    interval_coverage_1sigma REAL,
                    interval_coverage_2sigma REAL,
                    reliability_score REAL,
                    weight REAL NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(task_id) REFERENCES tasks(task_id)
                );

                CREATE TABLE IF NOT EXISTS events (
                    event_id TEXT PRIMARY KEY,
                    task_id TEXT NOT NULL,
                    run_id TEXT,
                    iteration_index INTEGER,
                    event_type TEXT NOT NULL,
                    message TEXT NOT NULL,
                    metadata_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(task_id) REFERENCES tasks(task_id)
                );

                CREATE TABLE IF NOT EXISTS task_config_versions (
                    snapshot_id TEXT PRIMARY KEY,
                    task_id TEXT NOT NULL,
                    version_no INTEGER NOT NULL,
                    source TEXT NOT NULL,
                    validation_status TEXT NOT NULL,
                    config_json TEXT NOT NULL,
                    notes TEXT,
                    created_at TEXT NOT NULL
                );
                """
            )
            self._ensure_column(connection, "tasks", "project_id", "TEXT NOT NULL DEFAULT 'default'")
            self._ensure_column(connection, "tasks", "status", "TEXT NOT NULL DEFAULT 'created'")
            self._ensure_column(connection, "tasks", "stop_reason", "TEXT")
            self._ensure_column(connection, "tasks", "updated_at", "TEXT NOT NULL DEFAULT ''")
            self._ensure_column(connection, "proposals", "run_id", "TEXT")
            self._ensure_column(connection, "observations", "batch_no", "TEXT")
            self._ensure_column(connection, "observations", "equipment_id", "TEXT")
            self._ensure_column(connection, "observations", "operator", "TEXT")
            self._ensure_column(connection, "observations", "fidelity_level", "TEXT")
            self._ensure_column(connection, "observations", "experiment_cost", "REAL")
            self._ensure_column(connection, "observations", "duration_seconds", "REAL")
            self._ensure_column(connection, "observations", "tags_json", "TEXT NOT NULL DEFAULT '[]'")
            self._ensure_column(connection, "observations", "conditions_json", "TEXT NOT NULL DEFAULT '{}'")
            self._ensure_column(connection, "model_metrics", "mean_predicted_std", "REAL")
            self._ensure_column(connection, "model_metrics", "calibration_ratio", "REAL")
            self._ensure_column(connection, "model_metrics", "std_scale", "REAL")
            self._ensure_column(connection, "model_metrics", "calibration_status", "TEXT")
            self._ensure_column(connection, "model_metrics", "interval_coverage_1sigma", "REAL")
            self._ensure_column(connection, "model_metrics", "interval_coverage_2sigma", "REAL")
            self._ensure_column(connection, "model_metrics", "reliability_score", "REAL")
            self._ensure_default_project(connection)
            connection.commit()

    def _ensure_default_project(self, connection: sqlite3.Connection) -> None:
        timestamp = utc_now()
        connection.execute(
            """
            INSERT OR IGNORE INTO projects(project_id, project_name, description, metadata_json, created_at, updated_at)
            VALUES(?, ?, ?, ?, ?, ?)
            """,
            ("default", "Default Workspace", "System default workspace", "{}", timestamp, timestamp),
        )
        connection.execute(
            """
            UPDATE tasks
            SET project_id = 'default'
            WHERE project_id IS NULL OR project_id = ''
            """
        )

    def _ensure_project_exists(self, connection: sqlite3.Connection, project_id: str, project_name: Optional[str] = None) -> None:
        timestamp = utc_now()
        connection.execute(
            """
            INSERT OR IGNORE INTO projects(project_id, project_name, description, metadata_json, created_at, updated_at)
            VALUES(?, ?, ?, ?, ?, ?)
            """,
            (
                project_id,
                project_name or project_id,
                None,
                "{}",
                timestamp,
                timestamp,
            ),
        )

    def create_project(
        self,
        project_id: str,
        project_name: str,
        description: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> ProjectRecord:
        project = ProjectRecord(
            project_id=project_id,
            project_name=project_name,
            description=description,
            metadata=dict(metadata or {}),
            created_at=utc_now(),
            updated_at=utc_now(),
        )
        with self._connect() as connection:
            connection.execute(
                """
                INSERT OR REPLACE INTO projects(project_id, project_name, description, metadata_json, created_at, updated_at)
                VALUES(?, ?, ?, ?, COALESCE((SELECT created_at FROM projects WHERE project_id = ?), ?), ?)
                """,
                (
                    project.project_id,
                    project.project_name,
                    project.description,
                    json.dumps(project.metadata),
                    project.project_id,
                    project.created_at,
                    project.updated_at,
                ),
            )
            connection.commit()
        return self.get_project(project_id)

    def get_project(self, project_id: str) -> ProjectRecord:
        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT project_id, project_name, description, metadata_json, created_at, updated_at
                FROM projects
                WHERE project_id = ?
                """,
                (project_id,),
            ).fetchone()
        if not row:
            raise KeyError("project not found: %s" % project_id)
        return ProjectRecord(
            project_id=row["project_id"],
            project_name=row["project_name"],
            description=row["description"],
            metadata=json.loads(row["metadata_json"]) if row["metadata_json"] else {},
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    def list_projects(self) -> List[ProjectRecord]:
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT project_id, project_name, description, metadata_json, created_at, updated_at
                FROM projects
                ORDER BY updated_at DESC, created_at DESC
                """
            ).fetchall()
        return [
            ProjectRecord(
                project_id=row["project_id"],
                project_name=row["project_name"],
                description=row["description"],
                metadata=json.loads(row["metadata_json"]) if row["metadata_json"] else {},
                created_at=row["created_at"],
                updated_at=row["updated_at"],
            )
            for row in rows
        ]

    def create_event(
        self,
        task_id: str,
        event_type: str,
        message: str,
        run_id: Optional[str] = None,
        iteration_index: Optional[int] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> EventLog:
        event = EventLog(
            event_id=str(uuid.uuid4()),
            task_id=task_id,
            event_type=event_type,
            message=message,
            run_id=run_id,
            iteration_index=iteration_index,
            metadata=dict(metadata or {}),
            created_at=utc_now(),
        )
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO events(
                    event_id, task_id, run_id, iteration_index, event_type,
                    message, metadata_json, created_at
                ) VALUES(?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    event.event_id,
                    event.task_id,
                    event.run_id,
                    event.iteration_index,
                    event.event_type,
                    event.message,
                    json.dumps(event.metadata),
                    event.created_at,
                ),
            )
            connection.commit()
        return event

    def list_events(self, task_id: str, run_id: Optional[str] = None, limit: Optional[int] = None) -> List[EventLog]:
        query = """
            SELECT event_id, task_id, run_id, iteration_index, event_type, message, metadata_json, created_at
            FROM events
            WHERE task_id = ?
        """
        params: List[Any] = [task_id]
        if run_id is not None:
            query += " AND run_id = ?"
            params.append(run_id)
        query += " ORDER BY created_at DESC"
        if limit is not None:
            query += " LIMIT ?"
            params.append(int(limit))
        with self._connect() as connection:
            rows = connection.execute(query, tuple(params)).fetchall()
        return [
            EventLog(
                event_id=row["event_id"],
                task_id=row["task_id"],
                event_type=row["event_type"],
                message=row["message"],
                run_id=row["run_id"],
                iteration_index=int(row["iteration_index"]) if row["iteration_index"] is not None else None,
                metadata=json.loads(row["metadata_json"]) if row["metadata_json"] else {},
                created_at=row["created_at"],
            )
            for row in rows
        ]

    def _ensure_column(self, connection: sqlite3.Connection, table_name: str, column_name: str, spec: str) -> None:
        rows = connection.execute("PRAGMA table_info(%s)" % table_name).fetchall()
        columns = {row["name"] for row in rows}
        if column_name not in columns:
            connection.execute("ALTER TABLE %s ADD COLUMN %s %s" % (table_name, column_name, spec))

    def create_task(self, config: TaskConfig) -> None:
        config.validate()
        timestamp = utc_now()
        with self._connect() as connection:
            self._ensure_default_project(connection)
            self._ensure_project_exists(connection, config.project_id, config.project_id)
            connection.execute(
                """
                INSERT OR REPLACE INTO tasks(project_id, task_id, task_name, config_json, status, stop_reason, created_at, updated_at)
                VALUES(?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    config.project_id,
                    config.task_id,
                    config.task_name,
                    json.dumps(config.to_dict()),
                    "created",
                    None,
                    timestamp,
                    timestamp,
                ),
            )
            connection.commit()

    def update_task_config(self, config: TaskConfig) -> None:
        config.validate()
        timestamp = utc_now()
        with self._connect() as connection:
            self._ensure_default_project(connection)
            self._ensure_project_exists(connection, config.project_id, config.project_id)
            if self.task_exists(config.task_id):
                connection.execute(
                    """
                    UPDATE tasks
                    SET project_id = ?, task_name = ?, config_json = ?, updated_at = ?
                    WHERE task_id = ?
                    """,
                    (
                        config.project_id,
                        config.task_name,
                        json.dumps(config.to_dict()),
                        timestamp,
                        config.task_id,
                    ),
                )
            else:
                connection.execute(
                    """
                    INSERT INTO tasks(project_id, task_id, task_name, config_json, status, stop_reason, created_at, updated_at)
                    VALUES(?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        config.project_id,
                        config.task_id,
                        config.task_name,
                        json.dumps(config.to_dict()),
                        "created",
                        None,
                        timestamp,
                        timestamp,
                    ),
                )
            connection.commit()

    def create_task_config_snapshot(
        self,
        task_id: str,
        config_payload: Dict[str, Any],
        source: str,
        validation_status: str,
        notes: Optional[str] = None,
    ) -> TaskConfigSnapshot:
        snapshot = TaskConfigSnapshot(
            snapshot_id=str(uuid.uuid4()),
            task_id=task_id,
            version_no=1,
            source=source,
            validation_status=validation_status,
            config=dict(config_payload),
            notes=notes,
            created_at=utc_now(),
        )
        with self._connect() as connection:
            row = connection.execute(
                "SELECT COALESCE(MAX(version_no), 0) AS value FROM task_config_versions WHERE task_id = ?",
                (task_id,),
            ).fetchone()
            snapshot.version_no = (int(row["value"]) if row else 0) + 1
            connection.execute(
                """
                INSERT INTO task_config_versions(
                    snapshot_id, task_id, version_no, source, validation_status, config_json, notes, created_at
                ) VALUES(?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    snapshot.snapshot_id,
                    snapshot.task_id,
                    snapshot.version_no,
                    snapshot.source,
                    snapshot.validation_status,
                    json.dumps(snapshot.config),
                    snapshot.notes,
                    snapshot.created_at,
                ),
            )
            connection.commit()
        return snapshot

    def list_task_config_snapshots(self, task_id: str, limit: Optional[int] = 20) -> List[TaskConfigSnapshot]:
        query = """
            SELECT snapshot_id, task_id, version_no, source, validation_status, config_json, notes, created_at
            FROM task_config_versions
            WHERE task_id = ?
            ORDER BY version_no DESC
        """
        params: List[Any] = [task_id]
        if limit is not None:
            query += " LIMIT ?"
            params.append(int(limit))
        with self._connect() as connection:
            rows = connection.execute(query, tuple(params)).fetchall()
        return [
            TaskConfigSnapshot(
                snapshot_id=row["snapshot_id"],
                task_id=row["task_id"],
                version_no=int(row["version_no"]),
                source=row["source"],
                validation_status=row["validation_status"],
                config=json.loads(row["config_json"]) if row["config_json"] else {},
                notes=row["notes"],
                created_at=row["created_at"],
            )
            for row in rows
        ]

    def get_task_config_snapshot(self, snapshot_id: str) -> TaskConfigSnapshot:
        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT snapshot_id, task_id, version_no, source, validation_status, config_json, notes, created_at
                FROM task_config_versions
                WHERE snapshot_id = ?
                """,
                (snapshot_id,),
            ).fetchone()
        if not row:
            raise KeyError("config snapshot not found: %s" % snapshot_id)
        return TaskConfigSnapshot(
            snapshot_id=row["snapshot_id"],
            task_id=row["task_id"],
            version_no=int(row["version_no"]),
            source=row["source"],
            validation_status=row["validation_status"],
            config=json.loads(row["config_json"]) if row["config_json"] else {},
            notes=row["notes"],
            created_at=row["created_at"],
        )

    def create_run(
        self,
        task_id: str,
        run_kind: str,
        iteration_index: int,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> RunSession:
        timestamp = utc_now()
        run = RunSession(
            run_id=str(uuid.uuid4()),
            task_id=task_id,
            run_kind=run_kind,
            iteration_index=iteration_index,
            status="running",
            proposal_count=0,
            observed_count=0,
            metadata=dict(metadata or {}),
            started_at=timestamp,
            updated_at=timestamp,
            ended_at=None,
        )
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO runs(
                    run_id, task_id, run_kind, iteration_index, status, proposal_count,
                    observed_count, metadata_json, started_at, updated_at, ended_at
                ) VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    run.run_id,
                    run.task_id,
                    run.run_kind,
                    run.iteration_index,
                    run.status,
                    run.proposal_count,
                    run.observed_count,
                    json.dumps(run.metadata),
                    run.started_at,
                    run.updated_at,
                    run.ended_at,
                ),
            )
            connection.commit()
        return run

    def list_runs(self, task_id: str) -> List[RunSession]:
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT run_id, task_id, run_kind, iteration_index, status, proposal_count,
                       observed_count, metadata_json, started_at, updated_at, ended_at
                FROM runs
                WHERE task_id = ?
                ORDER BY started_at DESC
                """,
                (task_id,),
            ).fetchall()
        return [
            RunSession(
                run_id=row["run_id"],
                task_id=row["task_id"],
                run_kind=row["run_kind"],
                iteration_index=int(row["iteration_index"]),
                status=row["status"],
                proposal_count=int(row["proposal_count"]),
                observed_count=int(row["observed_count"]),
                metadata=json.loads(row["metadata_json"]) if row["metadata_json"] else {},
                started_at=row["started_at"],
                updated_at=row["updated_at"],
                ended_at=row["ended_at"],
            )
            for row in rows
        ]

    def get_run(self, task_id: str, run_id: str) -> RunSession:
        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT run_id, task_id, run_kind, iteration_index, status, proposal_count,
                       observed_count, metadata_json, started_at, updated_at, ended_at
                FROM runs
                WHERE task_id = ? AND run_id = ?
                """,
                (task_id, run_id),
            ).fetchone()
        if not row:
            raise KeyError("run not found: %s" % run_id)
        return RunSession(
            run_id=row["run_id"],
            task_id=row["task_id"],
            run_kind=row["run_kind"],
            iteration_index=int(row["iteration_index"]),
            status=row["status"],
            proposal_count=int(row["proposal_count"]),
            observed_count=int(row["observed_count"]),
            metadata=json.loads(row["metadata_json"]) if row["metadata_json"] else {},
            started_at=row["started_at"],
            updated_at=row["updated_at"],
            ended_at=row["ended_at"],
        )

    def update_run_metadata(self, task_id: str, run_id: str, metadata: Dict[str, Any]) -> RunSession:
        timestamp = utc_now()
        with self._connect() as connection:
            connection.execute(
                """
                UPDATE runs
                SET metadata_json = ?, updated_at = ?
                WHERE task_id = ? AND run_id = ?
                """,
                (json.dumps(metadata), timestamp, task_id, run_id),
            )
            connection.commit()
        return self.get_run(task_id, run_id)

    def get_run_ids_for_proposals(self, proposal_ids: List[str]) -> List[str]:
        if not proposal_ids:
            return []
        placeholders = ",".join(["?"] * len(proposal_ids))
        with self._connect() as connection:
            rows = connection.execute(
                f"SELECT DISTINCT run_id FROM proposals WHERE proposal_id IN ({placeholders}) AND run_id IS NOT NULL",
                tuple(proposal_ids),
            ).fetchall()
        return [row["run_id"] for row in rows if row["run_id"]]

    def get_proposal_records(self, proposal_ids: List[str]) -> Dict[str, Dict[str, Any]]:
        if not proposal_ids:
            return {}
        placeholders = ",".join(["?"] * len(proposal_ids))
        with self._connect() as connection:
            rows = connection.execute(
                f"""
                SELECT proposal_id, task_id, run_id, iteration_index, candidate_index, status, x_json
                FROM proposals
                WHERE proposal_id IN ({placeholders})
                """,
                tuple(proposal_ids),
            ).fetchall()
        return {
            row["proposal_id"]: {
                "proposal_id": row["proposal_id"],
                "task_id": row["task_id"],
                "run_id": row["run_id"],
                "iteration_index": int(row["iteration_index"]),
                "candidate_index": int(row["candidate_index"]),
                "status": row["status"],
                "x": json.loads(row["x_json"]) if row["x_json"] else [],
            }
            for row in rows
        }

    def get_execution_records_for_run(self, task_id: str, run_id: str) -> List[ProposalExecutionRecord]:
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT p.proposal_id, p.task_id, p.iteration_index, p.candidate_index, p.x_json,
                       p.predicted_y, p.uncertainty, p.acquisition_score, p.source_models_json,
                       p.status, p.metadata_json AS proposal_metadata_json, p.created_at,
                       o.y_real, o.error_to_target, o.batch_no, o.equipment_id, o.operator,
                       o.fidelity_level, o.experiment_cost, o.duration_seconds, o.tags_json,
                       o.conditions_json, o.metadata_json AS observation_metadata_json, o.observed_at
                FROM proposals p
                LEFT JOIN observations o ON p.proposal_id = o.proposal_id
                WHERE p.task_id = ? AND p.run_id = ?
                ORDER BY p.candidate_index ASC
                """,
                (task_id, run_id),
            ).fetchall()
        return [
            ProposalExecutionRecord(
                proposal_id=row["proposal_id"],
                candidate_index=int(row["candidate_index"]),
                status=row["status"],
                x=json.loads(row["x_json"]),
                predicted_y=float(row["predicted_y"]) if row["predicted_y"] is not None else None,
                uncertainty=float(row["uncertainty"]) if row["uncertainty"] is not None else None,
                acquisition_score=float(row["acquisition_score"]) if row["acquisition_score"] is not None else None,
                source_models=json.loads(row["source_models_json"]),
                proposal_metadata=json.loads(row["proposal_metadata_json"]) if row["proposal_metadata_json"] else {},
                created_at=row["created_at"],
                y_real=float(row["y_real"]) if row["y_real"] is not None else None,
                error_to_target=float(row["error_to_target"]) if row["error_to_target"] is not None else None,
                batch_no=row["batch_no"],
                equipment_id=row["equipment_id"],
                operator=row["operator"],
                fidelity_level=row["fidelity_level"],
                experiment_cost=float(row["experiment_cost"]) if row["experiment_cost"] is not None else None,
                duration_seconds=float(row["duration_seconds"]) if row["duration_seconds"] is not None else None,
                tags=json.loads(row["tags_json"]) if row["tags_json"] else [],
                conditions=json.loads(row["conditions_json"]) if row["conditions_json"] else {},
                observation_metadata=json.loads(row["observation_metadata_json"])
                if row["observation_metadata_json"]
                else {},
                observed_at=row["observed_at"],
            )
            for row in rows
        ]

    def _update_run_counters(self, connection: sqlite3.Connection, run_id: str) -> None:
        proposal_row = connection.execute(
            "SELECT COUNT(*) AS value FROM proposals WHERE run_id = ?",
            (run_id,),
        ).fetchone()
        observed_row = connection.execute(
            """
            SELECT COUNT(*) AS value
            FROM observations o
            JOIN proposals p ON p.proposal_id = o.proposal_id
            WHERE p.run_id = ?
            """,
            (run_id,),
        ).fetchone()
        proposal_count = int(proposal_row["value"]) if proposal_row else 0
        observed_count = int(observed_row["value"]) if observed_row else 0
        status = "completed" if proposal_count > 0 and observed_count >= proposal_count else "running"
        connection.execute(
            """
            UPDATE runs
            SET proposal_count = ?, observed_count = ?, status = ?, updated_at = ?, ended_at = ?
            WHERE run_id = ?
            """,
            (
                proposal_count,
                observed_count,
                status,
                utc_now(),
                utc_now() if status == "completed" else None,
                run_id,
            ),
        )

    def load_task_config(self, task_id: str) -> TaskConfig:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT project_id, config_json FROM tasks WHERE task_id = ?",
                (task_id,),
            ).fetchone()
        if not row:
            raise KeyError("task not found: %s" % task_id)
        payload = json.loads(row["config_json"])
        payload.setdefault("project_id", row["project_id"] or "default")
        return TaskConfig.from_dict(payload)

    def task_exists(self, task_id: str) -> bool:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT 1 FROM tasks WHERE task_id = ?",
                (task_id,),
            ).fetchone()
        return bool(row)

    def list_tasks(self, project_id: Optional[str] = None) -> List[Dict[str, Any]]:
        query = """
            SELECT t.project_id, p.project_name, t.task_id, t.task_name, t.status, t.stop_reason, t.created_at, t.updated_at
            FROM tasks t
            LEFT JOIN projects p ON p.project_id = t.project_id
        """
        params: List[Any] = []
        if project_id:
            query += " WHERE t.project_id = ?"
            params.append(project_id)
        query += " ORDER BY t.updated_at DESC, t.created_at DESC"
        with self._connect() as connection:
            rows = connection.execute(query, tuple(params)).fetchall()
        tasks = []
        for row in rows:
            tasks.append(
                {
                    "project_id": row["project_id"],
                    "project_name": row["project_name"] or row["project_id"],
                    "task_id": row["task_id"],
                    "task_name": row["task_name"],
                    "status": row["status"],
                    "stop_reason": row["stop_reason"],
                    "created_at": row["created_at"],
                    "updated_at": row["updated_at"],
                }
            )
        return tasks

    def update_task_status(self, task_id: str, status: str, stop_reason: Optional[str] = None) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                UPDATE tasks
                SET status = ?, stop_reason = ?, updated_at = ?
                WHERE task_id = ?
                """,
                (status, stop_reason, utc_now(), task_id),
            )
            connection.commit()

    def get_task_status(self, task_id: str) -> Dict[str, Optional[str]]:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT status, stop_reason FROM tasks WHERE task_id = ?",
                (task_id,),
            ).fetchone()
        if not row:
            raise KeyError("task not found: %s" % task_id)
        return {"status": row["status"], "stop_reason": row["stop_reason"]}

    def list_open_proposals(self, task_id: str) -> List[CandidateProposal]:
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT *
                FROM proposals
                WHERE task_id = ? AND status = 'proposed'
                ORDER BY iteration_index, candidate_index
                """,
                (task_id,),
            ).fetchall()
        return [self._row_to_proposal(row) for row in rows]

    def get_latest_iteration_index(self, task_id: str) -> int:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT COALESCE(MAX(iteration_index), -1) AS value FROM proposals WHERE task_id = ?",
                (task_id,),
            ).fetchone()
        return int(row["value"]) if row else -1

    def create_proposals(self, proposals: Iterable[CandidateProposal]) -> List[CandidateProposal]:
        proposal_list = list(proposals)
        if not proposal_list:
            return []
        with self._connect() as connection:
            for proposal in proposal_list:
                proposal.created_at = proposal.created_at or utc_now()
                connection.execute(
                    """
                    INSERT INTO proposals(
                        proposal_id, task_id, run_id, iteration_index, candidate_index, x_json,
                        predicted_y, uncertainty, acquisition_score, source_models_json,
                        status, metadata_json, created_at
                    ) VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        proposal.proposal_id,
                        proposal.task_id,
                        proposal.run_id,
                        proposal.iteration_index,
                        proposal.candidate_index,
                        json.dumps(proposal.x),
                        proposal.predicted_y,
                        proposal.uncertainty,
                        proposal.acquisition_score,
                        json.dumps(proposal.source_models),
                        proposal.status,
                        json.dumps(proposal.metadata),
                        proposal.created_at,
                    ),
                )
            for run_id in sorted({item.run_id for item in proposal_list if item.run_id}):
                self._update_run_counters(connection, run_id)
            connection.execute(
                """
                UPDATE tasks
                SET status = 'waiting_observation', stop_reason = NULL, updated_at = ?
                WHERE task_id = ?
                """,
                (utc_now(), proposal_list[0].task_id),
            )
            connection.commit()
        return proposal_list

    def record_observations(
        self,
        task_id: str,
        observations: List[Dict[str, Any]],
    ) -> List[CompletedExperiment]:
        config = self.load_task_config(task_id)
        created: List[CompletedExperiment] = []
        with self._connect() as connection:
            for item in observations:
                proposal = connection.execute(
                    """
                    SELECT proposal_id, iteration_index, x_json, status
                    FROM proposals
                    WHERE proposal_id = ? AND task_id = ?
                    """,
                    (item["proposal_id"], task_id),
                ).fetchone()
                if not proposal:
                    raise KeyError("proposal not found: %s" % item["proposal_id"])
                if proposal["status"] == "observed":
                    raise ValueError("proposal already observed: %s" % item["proposal_id"])

                observed_at = utc_now()
                y_real = float(item["y_real"])
                tags = [str(value) for value in item.get("tags", [])]
                conditions = dict(item.get("conditions", {}))
                experiment = CompletedExperiment(
                    proposal_id=proposal["proposal_id"],
                    task_id=task_id,
                    iteration_index=int(proposal["iteration_index"]),
                    x=json.loads(proposal["x_json"]),
                    y_real=y_real,
                    error_to_target=abs(y_real - config.target_y),
                    batch_no=item.get("batch_no"),
                    equipment_id=item.get("equipment_id"),
                    operator=item.get("operator"),
                    fidelity_level=item.get("fidelity_level"),
                    experiment_cost=float(item["experiment_cost"]) if item.get("experiment_cost") is not None else None,
                    duration_seconds=float(item["duration_seconds"]) if item.get("duration_seconds") is not None else None,
                    tags=tags,
                    conditions=conditions,
                    metadata=dict(item.get("metadata", {})),
                    observed_at=observed_at,
                )
                created.append(experiment)
                connection.execute(
                    """
                    INSERT INTO observations(
                        observation_id, proposal_id, task_id, y_real, error_to_target,
                        batch_no, equipment_id, operator, fidelity_level,
                        experiment_cost, duration_seconds, tags_json, conditions_json,
                        metadata_json, observed_at
                    ) VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        str(uuid.uuid4()),
                        experiment.proposal_id,
                        task_id,
                        experiment.y_real,
                        experiment.error_to_target,
                        experiment.batch_no,
                        experiment.equipment_id,
                        experiment.operator,
                        experiment.fidelity_level,
                        experiment.experiment_cost,
                        experiment.duration_seconds,
                        json.dumps(experiment.tags),
                        json.dumps(experiment.conditions),
                        json.dumps(experiment.metadata),
                        experiment.observed_at,
                    ),
                )
                connection.execute(
                    """
                    UPDATE proposals
                    SET status = 'observed'
                    WHERE proposal_id = ?
                    """,
                    (experiment.proposal_id,),
                )
                run_row = connection.execute(
                    "SELECT run_id FROM proposals WHERE proposal_id = ?",
                    (experiment.proposal_id,),
                ).fetchone()
                if run_row and run_row["run_id"]:
                    self._update_run_counters(connection, run_row["run_id"])
            connection.commit()
        return created

    def list_completed_experiments(self, task_id: str) -> List[CompletedExperiment]:
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT p.proposal_id, p.task_id, t.task_name, t.project_id, pr.project_name, p.iteration_index, p.x_json,
                       o.y_real, o.error_to_target, o.batch_no, o.equipment_id, o.operator,
                       o.fidelity_level, o.experiment_cost, o.duration_seconds,
                       o.tags_json, o.conditions_json, o.metadata_json, o.observed_at
                FROM proposals p
                JOIN tasks t ON p.task_id = t.task_id
                LEFT JOIN projects pr ON t.project_id = pr.project_id
                JOIN observations o ON p.proposal_id = o.proposal_id
                WHERE p.task_id = ?
                ORDER BY p.iteration_index, p.candidate_index
                """,
                (task_id,),
            ).fetchall()
        return self._hydrate_completed_experiments(rows)

    def _hydrate_completed_experiments(
        self,
        rows: List[sqlite3.Row],
        *,
        tag: Optional[str] = None,
        limit: Optional[int] = None,
    ) -> List[CompletedExperiment]:
        experiments: List[CompletedExperiment] = []
        for row in rows:
            item = CompletedExperiment(
                proposal_id=row["proposal_id"],
                task_id=row["task_id"],
                iteration_index=int(row["iteration_index"]),
                x=json.loads(row["x_json"]),
                y_real=float(row["y_real"]),
                error_to_target=float(row["error_to_target"]),
                batch_no=row["batch_no"],
                equipment_id=row["equipment_id"],
                operator=row["operator"],
                fidelity_level=row["fidelity_level"],
                experiment_cost=float(row["experiment_cost"]) if row["experiment_cost"] is not None else None,
                duration_seconds=float(row["duration_seconds"]) if row["duration_seconds"] is not None else None,
                tags=json.loads(row["tags_json"]) if row["tags_json"] else [],
                conditions=json.loads(row["conditions_json"]) if row["conditions_json"] else {},
                metadata=json.loads(row["metadata_json"]),
                observed_at=row["observed_at"],
                project_id=row["project_id"] if "project_id" in row.keys() else None,
                project_name=row["project_name"] if "project_name" in row.keys() else None,
                task_name=row["task_name"] if "task_name" in row.keys() else None,
            )
            if tag is None or tag in item.tags:
                experiments.append(item)
                if limit is not None and len(experiments) >= int(limit):
                    break
        return experiments

    def query_completed_experiments(
        self,
        task_id: str,
        *,
        batch_no: Optional[str] = None,
        equipment_id: Optional[str] = None,
        operator: Optional[str] = None,
        fidelity_level: Optional[str] = None,
        tag: Optional[str] = None,
        min_y: Optional[float] = None,
        max_y: Optional[float] = None,
        limit: Optional[int] = None,
    ) -> List[CompletedExperiment]:
        query = """
            SELECT p.proposal_id, p.task_id, t.task_name, t.project_id, pr.project_name, p.iteration_index, p.x_json,
                   o.y_real, o.error_to_target, o.batch_no, o.equipment_id, o.operator,
                   o.fidelity_level, o.experiment_cost, o.duration_seconds,
                   o.tags_json, o.conditions_json, o.metadata_json, o.observed_at
            FROM proposals p
            JOIN tasks t ON p.task_id = t.task_id
            LEFT JOIN projects pr ON t.project_id = pr.project_id
            JOIN observations o ON p.proposal_id = o.proposal_id
            WHERE p.task_id = ?
        """
        params: List[Any] = [task_id]
        if batch_no is not None:
            query += " AND o.batch_no = ?"
            params.append(batch_no)
        if equipment_id is not None:
            query += " AND o.equipment_id = ?"
            params.append(equipment_id)
        if operator is not None:
            query += " AND o.operator = ?"
            params.append(operator)
        if fidelity_level is not None:
            query += " AND o.fidelity_level = ?"
            params.append(fidelity_level)
        if min_y is not None:
            query += " AND o.y_real >= ?"
            params.append(float(min_y))
        if max_y is not None:
            query += " AND o.y_real <= ?"
            params.append(float(max_y))
        query += " ORDER BY o.observed_at DESC"

        with self._connect() as connection:
            rows = connection.execute(query, tuple(params)).fetchall()

        return self._hydrate_completed_experiments(rows, tag=tag, limit=limit)

    def query_completed_experiments_for_project(
        self,
        project_id: str,
        *,
        batch_no: Optional[str] = None,
        equipment_id: Optional[str] = None,
        operator: Optional[str] = None,
        fidelity_level: Optional[str] = None,
        tag: Optional[str] = None,
        min_y: Optional[float] = None,
        max_y: Optional[float] = None,
        limit: Optional[int] = None,
    ) -> List[CompletedExperiment]:
        query = """
            SELECT p.proposal_id, p.task_id, t.task_name, t.project_id, pr.project_name, p.iteration_index, p.x_json,
                   o.y_real, o.error_to_target, o.batch_no, o.equipment_id, o.operator,
                   o.fidelity_level, o.experiment_cost, o.duration_seconds,
                   o.tags_json, o.conditions_json, o.metadata_json, o.observed_at
            FROM proposals p
            JOIN tasks t ON p.task_id = t.task_id
            LEFT JOIN projects pr ON t.project_id = pr.project_id
            JOIN observations o ON p.proposal_id = o.proposal_id
            WHERE t.project_id = ?
        """
        params: List[Any] = [project_id]
        if batch_no is not None:
            query += " AND o.batch_no = ?"
            params.append(batch_no)
        if equipment_id is not None:
            query += " AND o.equipment_id = ?"
            params.append(equipment_id)
        if operator is not None:
            query += " AND o.operator = ?"
            params.append(operator)
        if fidelity_level is not None:
            query += " AND o.fidelity_level = ?"
            params.append(fidelity_level)
        if min_y is not None:
            query += " AND o.y_real >= ?"
            params.append(float(min_y))
        if max_y is not None:
            query += " AND o.y_real <= ?"
            params.append(float(max_y))
        query += " ORDER BY o.observed_at DESC"

        with self._connect() as connection:
            rows = connection.execute(query, tuple(params)).fetchall()

        return self._hydrate_completed_experiments(rows, tag=tag, limit=limit)

    def save_model_metrics(
        self,
        task_id: str,
        iteration_index: int,
        metrics: List[ModelMetric],
    ) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                DELETE FROM model_metrics
                WHERE task_id = ? AND iteration_index = ?
                """,
                (task_id, iteration_index),
            )
            for metric in metrics:
                connection.execute(
                    """
                    INSERT INTO model_metrics(
                        task_id, iteration_index, model_name, mae, rmse,
                        calibration_error, mean_predicted_std, calibration_ratio, std_scale, calibration_status,
                        interval_coverage_1sigma, interval_coverage_2sigma, reliability_score,
                        weight, created_at
                    ) VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        task_id,
                        iteration_index,
                        metric.model_name,
                        metric.mae,
                        metric.rmse,
                        metric.calibration_error,
                        metric.mean_predicted_std,
                        metric.calibration_ratio,
                        metric.std_scale,
                        metric.calibration_status,
                        metric.interval_coverage_1sigma,
                        metric.interval_coverage_2sigma,
                        metric.reliability_score,
                        metric.weight,
                        utc_now(),
                    ),
                )
            connection.commit()

    def get_latest_model_metrics(self, task_id: str) -> List[ModelMetric]:
        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT COALESCE(MAX(iteration_index), -1) AS value
                FROM model_metrics
                WHERE task_id = ?
                """,
                (task_id,),
            ).fetchone()
            latest_iteration = int(row["value"]) if row else -1
            if latest_iteration < 0:
                return []
            rows = connection.execute(
                """
                SELECT model_name, mae, rmse, calibration_error,
                       mean_predicted_std, calibration_ratio, std_scale, calibration_status,
                       interval_coverage_1sigma, interval_coverage_2sigma,
                       reliability_score, weight
                FROM model_metrics
                WHERE task_id = ? AND iteration_index = ?
                ORDER BY weight DESC, mae ASC
                """,
                (task_id, latest_iteration),
            ).fetchall()
        return [
            ModelMetric(
                model_name=row["model_name"],
                mae=float(row["mae"]),
                rmse=float(row["rmse"]),
                calibration_error=float(row["calibration_error"]),
                mean_predicted_std=float(row["mean_predicted_std"]) if row["mean_predicted_std"] is not None else None,
                calibration_ratio=float(row["calibration_ratio"]) if row["calibration_ratio"] is not None else None,
                std_scale=float(row["std_scale"]) if row["std_scale"] is not None else None,
                calibration_status=row["calibration_status"],
                interval_coverage_1sigma=float(row["interval_coverage_1sigma"]) if row["interval_coverage_1sigma"] is not None else None,
                interval_coverage_2sigma=float(row["interval_coverage_2sigma"]) if row["interval_coverage_2sigma"] is not None else None,
                reliability_score=float(row["reliability_score"]) if row["reliability_score"] is not None else None,
                weight=float(row["weight"]),
            )
            for row in rows
        ]

    def get_model_metrics_for_iteration(self, task_id: str, iteration_index: int) -> List[ModelMetric]:
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT model_name, mae, rmse, calibration_error,
                       mean_predicted_std, calibration_ratio, std_scale, calibration_status,
                       interval_coverage_1sigma, interval_coverage_2sigma,
                       reliability_score, weight
                FROM model_metrics
                WHERE task_id = ? AND iteration_index = ?
                ORDER BY weight DESC, mae ASC
                """,
                (task_id, iteration_index),
            ).fetchall()
        return [
            ModelMetric(
                model_name=row["model_name"],
                mae=float(row["mae"]),
                rmse=float(row["rmse"]),
                calibration_error=float(row["calibration_error"]),
                mean_predicted_std=float(row["mean_predicted_std"]) if row["mean_predicted_std"] is not None else None,
                calibration_ratio=float(row["calibration_ratio"]) if row["calibration_ratio"] is not None else None,
                std_scale=float(row["std_scale"]) if row["std_scale"] is not None else None,
                calibration_status=row["calibration_status"],
                interval_coverage_1sigma=float(row["interval_coverage_1sigma"]) if row["interval_coverage_1sigma"] is not None else None,
                interval_coverage_2sigma=float(row["interval_coverage_2sigma"]) if row["interval_coverage_2sigma"] is not None else None,
                reliability_score=float(row["reliability_score"]) if row["reliability_score"] is not None else None,
                weight=float(row["weight"]),
            )
            for row in rows
        ]

    def get_summary(self, task_id: str) -> TaskSummary:
        config = self.load_task_config(task_id)
        experiments = self.list_completed_experiments(task_id)
        open_or_done_iteration = self.get_latest_iteration_index(task_id)
        best = None
        if experiments:
            best = min(experiments, key=lambda item: item.error_to_target)
        with self._connect() as connection:
            count_row = connection.execute(
                "SELECT COUNT(*) AS value FROM proposals WHERE task_id = ?",
                (task_id,),
            ).fetchone()
            open_row = connection.execute(
                "SELECT COUNT(*) AS value FROM proposals WHERE task_id = ? AND status = 'proposed'",
                (task_id,),
            ).fetchone()
            task_row = connection.execute(
                """
                SELECT t.project_id, p.project_name, t.status, t.stop_reason
                FROM tasks t
                LEFT JOIN projects p ON p.project_id = t.project_id
                WHERE t.task_id = ?
                """,
                (task_id,),
            ).fetchone()
        total_budget = config.initial_samples + config.max_iterations * config.batch_size
        completed_count = len(experiments)
        total_experiment_cost = float(
            sum(item.experiment_cost for item in experiments if item.experiment_cost is not None)
        )
        return TaskSummary(
            project_id=task_row["project_id"] if task_row and task_row["project_id"] else config.project_id,
            project_name=(
                task_row["project_name"]
                if task_row and task_row["project_name"]
                else config.project_id
            ),
            task_id=config.task_id,
            task_name=config.task_name,
            status=task_row["status"] if task_row else "created",
            stop_reason=task_row["stop_reason"] if task_row else None,
            target_y=config.target_y,
            tolerance=config.tolerance,
            total_proposals=int(count_row["value"]) if count_row else 0,
            open_proposals=int(open_row["value"]) if open_row else 0,
            completed_experiments=completed_count,
            remaining_budget=max(total_budget - completed_count, 0),
            total_experiment_cost=total_experiment_cost,
            best_y=best.y_real if best else None,
            best_error=best.error_to_target if best else None,
            best_x=best.x if best else None,
            latest_iteration_index=open_or_done_iteration,
            latest_metrics=self.get_latest_model_metrics(task_id),
        )

    def get_task_report(self, task_id: str, iteration_index: Optional[int] = None) -> TaskReport:
        summary = self.get_summary(task_id)
        query = """
            SELECT p.proposal_id, p.task_id, p.iteration_index, p.candidate_index, p.x_json,
                   p.predicted_y, p.uncertainty, p.acquisition_score, p.source_models_json,
                   p.status, p.metadata_json AS proposal_metadata_json, p.created_at,
                   o.y_real, o.error_to_target, o.batch_no, o.equipment_id, o.operator,
                   o.fidelity_level, o.experiment_cost, o.duration_seconds, o.tags_json,
                   o.conditions_json, o.metadata_json AS observation_metadata_json, o.observed_at
            FROM proposals p
            LEFT JOIN observations o ON p.proposal_id = o.proposal_id
            WHERE p.task_id = ?
        """
        params: List[Any] = [task_id]
        if iteration_index is not None:
            query += " AND p.iteration_index = ?"
            params.append(int(iteration_index))
        query += " ORDER BY p.iteration_index ASC, p.candidate_index ASC"

        with self._connect() as connection:
            rows = connection.execute(query, tuple(params)).fetchall()

        grouped: Dict[int, List[ProposalExecutionRecord]] = {}
        for row in rows:
            record = ProposalExecutionRecord(
                proposal_id=row["proposal_id"],
                candidate_index=int(row["candidate_index"]),
                status=row["status"],
                x=json.loads(row["x_json"]),
                predicted_y=float(row["predicted_y"]) if row["predicted_y"] is not None else None,
                uncertainty=float(row["uncertainty"]) if row["uncertainty"] is not None else None,
                acquisition_score=float(row["acquisition_score"]) if row["acquisition_score"] is not None else None,
                source_models=json.loads(row["source_models_json"]),
                proposal_metadata=json.loads(row["proposal_metadata_json"]) if row["proposal_metadata_json"] else {},
                created_at=row["created_at"],
                y_real=float(row["y_real"]) if row["y_real"] is not None else None,
                error_to_target=float(row["error_to_target"]) if row["error_to_target"] is not None else None,
                batch_no=row["batch_no"],
                equipment_id=row["equipment_id"],
                operator=row["operator"],
                fidelity_level=row["fidelity_level"],
                experiment_cost=float(row["experiment_cost"]) if row["experiment_cost"] is not None else None,
                duration_seconds=float(row["duration_seconds"]) if row["duration_seconds"] is not None else None,
                tags=json.loads(row["tags_json"]) if row["tags_json"] else [],
                conditions=json.loads(row["conditions_json"]) if row["conditions_json"] else {},
                observation_metadata=json.loads(row["observation_metadata_json"])
                if row["observation_metadata_json"]
                else {},
                observed_at=row["observed_at"],
            )
            grouped.setdefault(int(row["iteration_index"]), []).append(record)

        iterations: List[IterationReport] = []
        task_health_counts: Dict[str, int] = {}
        task_search_mode_counts: Dict[str, int] = {}
        task_batch_quality_counts: Dict[str, int] = {}
        task_batch_efficiency_counts: Dict[str, int] = {}
        task_role_balance_counts: Dict[str, int] = {}
        task_role_target_profile_counts: Dict[str, int] = {}
        task_reliability_values: List[float] = []
        task_feasible_ratios: List[float] = []
        task_selection_ratios: List[float] = []
        for current_iteration, records in sorted(grouped.items(), key=lambda item: item[0]):
            predicted_values = [item.predicted_y for item in records if item.predicted_y is not None]
            real_values = [item.y_real for item in records if item.y_real is not None]
            observed_errors = [item.error_to_target for item in records if item.error_to_target is not None]
            durations = [item.duration_seconds for item in records if item.duration_seconds is not None]
            total_cost = float(sum(item.experiment_cost for item in records if item.experiment_cost is not None))
            top_models = self.get_model_metrics_for_iteration(task_id, current_iteration)[:3]
            calibration_summary = None
            if top_models:
                calibration_status_counts: Dict[str, int] = {}
                reliability_values = [
                    float(metric.reliability_score)
                    for metric in top_models
                    if metric.reliability_score is not None
                ]
                calibration_ratios = [
                    float(metric.calibration_ratio)
                    for metric in top_models
                    if metric.calibration_ratio is not None
                ]
                for metric in top_models:
                    status = str(metric.calibration_status or "mixed")
                    calibration_status_counts[status] = calibration_status_counts.get(status, 0) + 1
                dominant_status = max(
                    calibration_status_counts.items(),
                    key=lambda item: (item[1], item[0]),
                )[0]
                calibration_summary = {
                    "dominant_status": dominant_status,
                    "status_counts": calibration_status_counts,
                    "mean_reliability_score": (
                        float(sum(reliability_values) / len(reliability_values))
                        if reliability_values
                        else None
                    ),
                    "mean_calibration_ratio": (
                        float(sum(calibration_ratios) / len(calibration_ratios))
                        if calibration_ratios
                        else None
                    ),
                }
                task_reliability_values.extend(reliability_values)
            model_zoo_strategy = None
            optimizer_health = None
            for item in records:
                candidate_strategy = item.proposal_metadata.get("model_zoo_strategy")
                if isinstance(candidate_strategy, dict) and candidate_strategy:
                    model_zoo_strategy = dict(candidate_strategy)
                candidate_health = (
                    item.proposal_metadata.get("search_diagnostics")
                    if isinstance(item.proposal_metadata.get("search_diagnostics"), dict)
                    else (
                        item.proposal_metadata.get("optimizer_adapter_diagnostics", {}).get("search_diagnostics")
                        if isinstance(item.proposal_metadata.get("optimizer_adapter_diagnostics"), dict)
                        else None
                    )
                )
                if isinstance(candidate_health, dict) and candidate_health and optimizer_health is None:
                    optimizer_health = {
                        "health_status": candidate_health.get("health_status"),
                        "recommended_action": candidate_health.get("recommended_action"),
                        "feasible_ratio": candidate_health.get("feasible_ratio"),
                        "selection_ratio": candidate_health.get("selection_ratio"),
                        "search_mode": candidate_health.get("search_mode"),
                        "batch_quality": candidate_health.get("batch_quality"),
                        "batch_efficiency_score": candidate_health.get("batch_efficiency_score"),
                        "batch_efficiency_status": candidate_health.get("batch_efficiency_status"),
                        "batch_efficiency_reason": candidate_health.get("batch_efficiency_reason"),
                        "role_balance_status": candidate_health.get("role_balance_status"),
                        "role_target_profile": candidate_health.get("role_target_profile"),
                        "role_target_profile_reason": candidate_health.get("role_target_profile_reason"),
                        "role_targets": dict(candidate_health.get("role_targets") or {}),
                        "role_balance_gap": dict(candidate_health.get("role_balance_gap") or {}),
                        "missing_roles": list(candidate_health.get("missing_roles") or []),
                        "selected_role_counts": dict(candidate_health.get("selected_role_counts") or {}),
                        "selected_risk_flag_counts": dict(candidate_health.get("selected_risk_flag_counts") or {}),
                        "selected_mean_target_hit_probability": candidate_health.get("selected_mean_target_hit_probability"),
                        "selected_mean_expected_target_gap": candidate_health.get("selected_mean_expected_target_gap"),
                        "selected_mean_novelty": candidate_health.get("selected_mean_novelty"),
                        "selected_diversity_mean": candidate_health.get("selected_diversity_mean"),
                        "selected_diversity_min": candidate_health.get("selected_diversity_min"),
                        "selected_high_uncertainty_count": candidate_health.get("selected_high_uncertainty_count"),
                        "selected_high_epistemic_count": candidate_health.get("selected_high_epistemic_count"),
                        "selected_far_from_train_count": candidate_health.get("selected_far_from_train_count"),
                        "selected_low_hit_probability_count": candidate_health.get("selected_low_hit_probability_count"),
                        "degeneration_flags": list(candidate_health.get("degeneration_flags") or []),
                    }
                if model_zoo_strategy and optimizer_health:
                    break
            if optimizer_health:
                health_status = str(optimizer_health.get("health_status") or "unknown")
                task_health_counts[health_status] = task_health_counts.get(health_status, 0) + 1
                search_mode = str(optimizer_health.get("search_mode") or "balanced")
                batch_quality = str(optimizer_health.get("batch_quality") or "acceptable")
                batch_efficiency_status = str(optimizer_health.get("batch_efficiency_status") or "unknown")
                role_balance_status = str(optimizer_health.get("role_balance_status") or "mixed")
                role_target_profile = str(optimizer_health.get("role_target_profile") or "balanced")
                task_search_mode_counts[search_mode] = task_search_mode_counts.get(search_mode, 0) + 1
                task_batch_quality_counts[batch_quality] = task_batch_quality_counts.get(batch_quality, 0) + 1
                task_batch_efficiency_counts[batch_efficiency_status] = task_batch_efficiency_counts.get(batch_efficiency_status, 0) + 1
                task_role_balance_counts[role_balance_status] = task_role_balance_counts.get(role_balance_status, 0) + 1
                task_role_target_profile_counts[role_target_profile] = (
                    task_role_target_profile_counts.get(role_target_profile, 0) + 1
                )
                if optimizer_health.get("feasible_ratio") is not None:
                    task_feasible_ratios.append(float(optimizer_health["feasible_ratio"]))
                if optimizer_health.get("selection_ratio") is not None:
                    task_selection_ratios.append(float(optimizer_health["selection_ratio"]))
            realized_records = [item for item in records if item.y_real is not None and item.predicted_y is not None]
            predicted_hit_probabilities = [
                float(item.proposal_metadata.get("target_hit_probability"))
                for item in records
                if item.proposal_metadata.get("target_hit_probability") is not None
            ]
            forecast_vs_realized = None
            if predicted_values or realized_records:
                prediction_biases = [
                    float(item.y_real - item.predicted_y)
                    for item in realized_records
                ]
                absolute_prediction_errors = [abs(value) for value in prediction_biases]
                actual_hit_count = sum(
                    1
                    for item in records
                    if item.error_to_target is not None and float(item.error_to_target) <= summary.tolerance
                )
                forecast_vs_realized = {
                    "predicted_best_target_gap": min(
                        (abs(float(value) - summary.target_y) for value in predicted_values),
                        default=None,
                    ),
                    "predicted_mean_target_hit_probability": (
                        float(sum(predicted_hit_probabilities) / len(predicted_hit_probabilities))
                        if predicted_hit_probabilities
                        else None
                    ),
                    "actual_hit_count": int(actual_hit_count),
                    "mean_prediction_bias": (
                        float(sum(prediction_biases) / len(prediction_biases))
                        if prediction_biases
                        else None
                    ),
                    "mean_abs_prediction_error": (
                        float(sum(absolute_prediction_errors) / len(absolute_prediction_errors))
                        if absolute_prediction_errors
                        else None
                    ),
                }
            iterations.append(
                IterationReport(
                    iteration_index=current_iteration,
                    proposal_count=len(records),
                    observed_count=sum(1 for item in records if item.y_real is not None),
                    pending_count=sum(1 for item in records if item.y_real is None),
                    average_predicted_y=float(sum(predicted_values) / len(predicted_values)) if predicted_values else None,
                    average_real_y=float(sum(real_values) / len(real_values)) if real_values else None,
                    best_real_y=min(real_values, key=lambda value: abs(value - summary.target_y)) if real_values else None,
                    best_error=min(observed_errors) if observed_errors else None,
                    total_cost=total_cost,
                    average_duration_seconds=float(sum(durations) / len(durations)) if durations else None,
                    model_zoo_strategy=model_zoo_strategy,
                    forecast_vs_realized=forecast_vs_realized,
                    optimizer_health=optimizer_health,
                    calibration_summary=calibration_summary,
                    top_models=top_models,
                    records=records,
                )
            )
        diagnostics_summary = None
        if iterations:
            latest_iteration = iterations[-1]
            previous_iteration = iterations[-2] if len(iterations) >= 2 else None
            latest_optimizer_health = dict(latest_iteration.optimizer_health or {})
            latest_calibration_summary = dict(latest_iteration.calibration_summary or {})
            search_statuses = [
                str(item.optimizer_health.get("health_status") or "unknown")
                for item in iterations
                if item.optimizer_health and item.optimizer_health.get("health_status") is not None
            ]
            calibration_statuses = [
                str(item.calibration_summary.get("dominant_status") or "mixed")
                for item in iterations
                if item.calibration_summary and item.calibration_summary.get("dominant_status") is not None
            ]
            iteration_reliability_values = [
                float(item.calibration_summary["mean_reliability_score"])
                for item in iterations
                if item.calibration_summary and item.calibration_summary.get("mean_reliability_score") is not None
            ]
            search_severity = {
                "healthy": 0,
                "thin_pool": 1,
                "selection_limited": 2,
                "constraint_bottleneck": 2,
                "failed": 3,
                "unknown": 1,
            }
            calibration_severity = {
                "well_calibrated": 0,
                "mixed": 1,
                "underconfident": 2,
                "overconfident": 2,
                "unknown": 1,
            }
            batch_quality_severity = {
                "strong": 0,
                "acceptable": 1,
                "fragile": 2,
                "unknown": 1,
            }

            search_previous = search_statuses[-2] if len(search_statuses) >= 2 else None
            search_latest = search_statuses[-1] if search_statuses else None
            search_direction = "stable"
            if search_previous is not None and search_latest is not None:
                previous_score = search_severity.get(search_previous, 1)
                latest_score = search_severity.get(search_latest, 1)
                if latest_score < previous_score:
                    search_direction = "improving"
                elif latest_score > previous_score:
                    search_direction = "worsening"
            unhealthy_streak = 0
            for status in reversed(search_statuses):
                if status == "healthy":
                    break
                unhealthy_streak += 1

            calibration_previous = calibration_statuses[-2] if len(calibration_statuses) >= 2 else None
            calibration_latest = calibration_statuses[-1] if calibration_statuses else None
            calibration_direction = "stable"
            if calibration_previous is not None and calibration_latest is not None:
                previous_score = calibration_severity.get(calibration_previous, 1)
                latest_score = calibration_severity.get(calibration_latest, 1)
                if latest_score < previous_score:
                    calibration_direction = "improving"
                elif latest_score > previous_score:
                    calibration_direction = "worsening"
            reliability_delta = None
            if len(iteration_reliability_values) >= 2:
                reliability_delta = float(iteration_reliability_values[-1] - iteration_reliability_values[-2])
                if calibration_direction == "stable":
                    if reliability_delta > 0.025:
                        calibration_direction = "improving"
                    elif reliability_delta < -0.025:
                        calibration_direction = "worsening"

            search_modes = [
                str(item.optimizer_health.get("search_mode") or "balanced")
                for item in iterations
                if item.optimizer_health and item.optimizer_health.get("search_mode") is not None
            ]
            latest_search_mode = search_modes[-1] if search_modes else None
            previous_search_mode = search_modes[-2] if len(search_modes) >= 2 else None

            batch_qualities = [
                str(item.optimizer_health.get("batch_quality") or "acceptable")
                for item in iterations
                if item.optimizer_health and item.optimizer_health.get("batch_quality") is not None
            ]
            batch_efficiency_statuses = [
                str(item.optimizer_health.get("batch_efficiency_status") or "unknown")
                for item in iterations
                if item.optimizer_health and item.optimizer_health.get("batch_efficiency_status") is not None
            ]
            role_balance_statuses = [
                str(item.optimizer_health.get("role_balance_status") or "mixed")
                for item in iterations
                if item.optimizer_health and item.optimizer_health.get("role_balance_status") is not None
            ]
            role_target_profiles = [
                str(item.optimizer_health.get("role_target_profile") or "balanced")
                for item in iterations
                if item.optimizer_health and item.optimizer_health.get("role_target_profile") is not None
            ]
            batch_quality_latest = batch_qualities[-1] if batch_qualities else None
            batch_quality_previous = batch_qualities[-2] if len(batch_qualities) >= 2 else None
            batch_efficiency_latest = batch_efficiency_statuses[-1] if batch_efficiency_statuses else None
            batch_efficiency_previous = batch_efficiency_statuses[-2] if len(batch_efficiency_statuses) >= 2 else None
            role_balance_latest = role_balance_statuses[-1] if role_balance_statuses else None
            role_balance_previous = role_balance_statuses[-2] if len(role_balance_statuses) >= 2 else None
            role_target_profile_latest = role_target_profiles[-1] if role_target_profiles else None
            role_target_profile_previous = role_target_profiles[-2] if len(role_target_profiles) >= 2 else None
            batch_quality_direction = "stable"
            if batch_quality_previous is not None and batch_quality_latest is not None:
                previous_score = batch_quality_severity.get(batch_quality_previous, 1)
                latest_score = batch_quality_severity.get(batch_quality_latest, 1)
                if latest_score < previous_score:
                    batch_quality_direction = "improving"
                elif latest_score > previous_score:
                    batch_quality_direction = "worsening"
            batch_efficiency_direction = "stable"
            batch_efficiency_severity = {
                "strong": 0,
                "acceptable": 1,
                "fragile": 2,
                "unknown": 1,
            }
            if batch_efficiency_previous is not None and batch_efficiency_latest is not None:
                previous_score = batch_efficiency_severity.get(batch_efficiency_previous, 1)
                latest_score = batch_efficiency_severity.get(batch_efficiency_latest, 1)
                if latest_score < previous_score:
                    batch_efficiency_direction = "improving"
                elif latest_score > previous_score:
                    batch_efficiency_direction = "worsening"
            role_balance_order = {
                "well_balanced": 0,
                "mixed": 1,
                "monolithic": 2,
            }
            role_balance_direction = "stable"
            if role_balance_previous is not None and role_balance_latest is not None:
                previous_score = role_balance_order.get(role_balance_previous, 1)
                latest_score = role_balance_order.get(role_balance_latest, 1)
                if latest_score < previous_score:
                    role_balance_direction = "improving"
                elif latest_score > previous_score:
                    role_balance_direction = "worsening"
            def _missing_role_targets_for_iteration(iteration_record: IterationReport) -> List[str]:
                optimizer_health = dict(iteration_record.optimizer_health or {})
                missing_roles = [str(role) for role in optimizer_health.get("missing_roles") or [] if role]
                if missing_roles:
                    return missing_roles
                return [
                    str(role)
                    for role, gap in (optimizer_health.get("role_balance_gap") or {}).items()
                    if gap
                ]

            missing_role_counts: Dict[str, int] = {}
            for item in iterations:
                for role_name in _missing_role_targets_for_iteration(item):
                    key = str(role_name)
                    missing_role_counts[key] = int(missing_role_counts.get(key, 0)) + 1
            latest_missing_role_targets = _missing_role_targets_for_iteration(latest_iteration)
            latest_missing_role_count = len(latest_missing_role_targets)
            previous_missing_role_targets = (
                _missing_role_targets_for_iteration(previous_iteration)
                if previous_iteration is not None
                else []
            )
            previous_missing_role_count = len(previous_missing_role_targets) if previous_missing_role_targets else None
            role_target_streak = 0
            for iteration_record in reversed(iterations):
                if _missing_role_targets_for_iteration(iteration_record):
                    role_target_streak += 1
                else:
                    break
            missing_role_streak = role_target_streak
            role_target_direction = "stable"
            if role_target_streak >= 2:
                role_target_direction = "stable"
            elif previous_missing_role_count is not None:
                if latest_missing_role_count < previous_missing_role_count:
                    role_target_direction = "improving"
                elif latest_missing_role_count > previous_missing_role_count:
                    role_target_direction = "worsening"

            diagnostics_timeline = []
            for item in iterations:
                optimizer_health = dict(item.optimizer_health or {})
                calibration_summary = dict(item.calibration_summary or {})
                diagnostics_timeline.append(
                    {
                        "iteration_index": item.iteration_index,
                        "health_status": optimizer_health.get("health_status"),
                        "recommended_action": optimizer_health.get("recommended_action"),
                        "search_mode": optimizer_health.get("search_mode"),
                        "batch_quality": optimizer_health.get("batch_quality"),
                        "batch_efficiency_score": optimizer_health.get("batch_efficiency_score"),
                        "batch_efficiency_status": optimizer_health.get("batch_efficiency_status"),
                        "batch_efficiency_reason": optimizer_health.get("batch_efficiency_reason"),
                        "role_balance_status": optimizer_health.get("role_balance_status"),
                        "role_target_profile": optimizer_health.get("role_target_profile"),
                        "role_target_profile_reason": optimizer_health.get("role_target_profile_reason"),
                        "role_targets": dict(optimizer_health.get("role_targets") or {}),
                        "role_balance_gap": dict(optimizer_health.get("role_balance_gap") or {}),
                        "missing_roles": list(optimizer_health.get("missing_roles") or []),
                        "selected_role_counts": dict(optimizer_health.get("selected_role_counts") or {}),
                        "selected_risk_flag_counts": dict(optimizer_health.get("selected_risk_flag_counts") or {}),
                        "mean_target_hit_probability": optimizer_health.get("selected_mean_target_hit_probability"),
                        "mean_expected_target_gap": optimizer_health.get("selected_mean_expected_target_gap"),
                        "mean_novelty": optimizer_health.get("selected_mean_novelty"),
                        "diversity_mean": optimizer_health.get("selected_diversity_mean"),
                        "calibration_status": calibration_summary.get("dominant_status"),
                        "mean_reliability_score": calibration_summary.get("mean_reliability_score"),
                    }
                )

            latest_batch_profile = {
                "iteration_index": latest_iteration.iteration_index,
                "health_status": latest_optimizer_health.get("health_status"),
                "recommended_action": latest_optimizer_health.get("recommended_action"),
                "search_mode": latest_optimizer_health.get("search_mode"),
                "batch_quality": latest_optimizer_health.get("batch_quality"),
                "batch_efficiency_status": latest_optimizer_health.get("batch_efficiency_status"),
                "role_balance_status": latest_optimizer_health.get("role_balance_status"),
                "role_target_profile": latest_optimizer_health.get("role_target_profile"),
                "role_target_profile_reason": latest_optimizer_health.get("role_target_profile_reason"),
                "role_targets": dict(latest_optimizer_health.get("role_targets") or {}),
                "role_balance_gap": dict(latest_optimizer_health.get("role_balance_gap") or {}),
                "missing_roles": list(latest_optimizer_health.get("missing_roles") or []),
                "selected_role_counts": dict(latest_optimizer_health.get("selected_role_counts") or {}),
                "selected_risk_flag_counts": dict(latest_optimizer_health.get("selected_risk_flag_counts") or {}),
                "mean_target_hit_probability": latest_optimizer_health.get("selected_mean_target_hit_probability"),
                "mean_expected_target_gap": latest_optimizer_health.get("selected_mean_expected_target_gap"),
                "mean_novelty": latest_optimizer_health.get("selected_mean_novelty"),
                "diversity_mean": latest_optimizer_health.get("selected_diversity_mean"),
                "batch_efficiency_score": latest_optimizer_health.get("batch_efficiency_score"),
                "batch_efficiency_reason": latest_optimizer_health.get("batch_efficiency_reason"),
                "calibration_status": latest_calibration_summary.get("dominant_status"),
                "mean_reliability_score": latest_calibration_summary.get("mean_reliability_score"),
            }

            diagnostics_summary = {
                "search_health_counts": task_health_counts,
                "search_mode_counts": task_search_mode_counts,
                "batch_quality_counts": task_batch_quality_counts,
                "batch_efficiency_counts": task_batch_efficiency_counts,
                "role_balance_counts": task_role_balance_counts,
                "role_target_profile_counts": task_role_target_profile_counts,
                "missing_role_counts": missing_role_counts,
                "latest_search_health": latest_optimizer_health or None,
                "latest_batch_profile": latest_batch_profile,
                "diagnostics_timeline": diagnostics_timeline,
                "average_feasible_ratio": (
                    float(sum(task_feasible_ratios) / len(task_feasible_ratios))
                    if task_feasible_ratios
                    else None
                ),
                "average_selection_ratio": (
                    float(sum(task_selection_ratios) / len(task_selection_ratios))
                    if task_selection_ratios
                    else None
                ),
                "latest_calibration_summary": latest_calibration_summary or None,
                "average_reliability_score": (
                    float(sum(task_reliability_values) / len(task_reliability_values))
                    if task_reliability_values
                    else None
                ),
                "search_health_trend": {
                    "latest_status": search_latest,
                    "previous_status": search_previous,
                    "direction": search_direction,
                    "unhealthy_streak": unhealthy_streak,
                },
                "search_mode_trend": {
                    "latest_mode": latest_search_mode,
                    "previous_mode": previous_search_mode,
                },
                "batch_quality_trend": {
                    "latest_quality": batch_quality_latest,
                    "previous_quality": batch_quality_previous,
                    "direction": batch_quality_direction,
                },
                "batch_efficiency_trend": {
                    "latest_status": batch_efficiency_latest,
                    "previous_status": batch_efficiency_previous,
                    "direction": batch_efficiency_direction,
                },
                "role_balance_trend": {
                    "latest_status": role_balance_latest,
                    "previous_status": role_balance_previous,
                    "direction": role_balance_direction,
                },
                "role_target_profile_trend": {
                    "latest_profile": role_target_profile_latest,
                    "previous_profile": role_target_profile_previous,
                },
                "role_target_trend": {
                    "latest_missing_count": latest_missing_role_count,
                    "previous_missing_count": previous_missing_role_count,
                    "direction": role_target_direction,
                    "missing_role_streak": missing_role_streak,
                },
                "calibration_trend": {
                    "latest_status": calibration_latest,
                    "previous_status": calibration_previous,
                    "direction": calibration_direction,
                    "reliability_delta": reliability_delta,
                },
            }
            latest_health_payload = dict(latest_iteration.optimizer_health or {}) if latest_iteration.optimizer_health else {}
            latest_calibration_payload = (
                dict(latest_iteration.calibration_summary or {}) if latest_iteration.calibration_summary else {}
            )
            latest_missing_roles = list(latest_batch_profile.get("missing_roles") or [])
            latest_missing_role_targets = latest_missing_roles or [
                role for role, gap in (latest_batch_profile.get("role_balance_gap") or {}).items() if gap
            ]
            recommended_recovery = {
                "action_id": "continue_current_strategy",
                "label": "continue_current_strategy",
                "reason": "current search and calibration signals are stable enough to continue",
                "signal": "stable",
            }
            if search_latest and search_latest != "healthy":
                recommended_recovery = {
                    "action_id": "review_search_strategy",
                    "label": str(latest_health_payload.get("recommended_action") or "review_search_strategy"),
                    "reason": "latest search health is %s with trend %s"
                    % (search_latest, search_direction),
                    "signal": "search_health",
                }
            elif batch_quality_latest == "fragile" and batch_quality_direction in {"stable", "worsening"}:
                recommended_recovery = {
                    "action_id": "review_search_strategy",
                    "label": "review_search_strategy",
                    "reason": "latest batch quality is %s with trend %s"
                    % (batch_quality_latest, batch_quality_direction),
                    "signal": "batch_quality",
                }
            elif batch_efficiency_latest == "fragile" and batch_efficiency_direction in {"stable", "worsening"}:
                recommended_recovery = {
                    "action_id": "review_search_strategy",
                    "label": "review_search_strategy",
                    "reason": "latest batch efficiency is %s with trend %s"
                    % (batch_efficiency_latest, batch_efficiency_direction),
                    "signal": "batch_efficiency",
                }
            elif latest_search_mode == "exploit_heavy" and batch_quality_direction != "improving":
                recommended_recovery = {
                    "action_id": "review_search_strategy",
                    "label": "review_search_strategy",
                    "reason": "search mode is persistently exploit-heavy with batch trend %s"
                    % batch_quality_direction,
                    "signal": "search_mode",
                }
            elif (latest_missing_role_targets or missing_role_counts) and (
                role_target_streak >= 2
                or role_target_direction == "worsening"
                or role_balance_direction != "improving"
            ):
                recommended_recovery = {
                    "action_id": "review_search_strategy",
                    "label": "review_search_strategy",
                    "reason": "latest batch is still missing role targets: %s (streak=%s, trend=%s)"
                    % (
                        ", ".join(latest_missing_role_targets),
                        role_target_streak,
                        role_target_direction,
                    ),
                    "signal": "role_targets",
                }
            elif role_balance_latest == "monolithic" and role_balance_direction != "improving":
                recommended_recovery = {
                    "action_id": "review_search_strategy",
                    "label": "review_search_strategy",
                    "reason": "batch role balance is %s with trend %s"
                    % (role_balance_latest, role_balance_direction),
                    "signal": "role_balance",
                }
            elif calibration_latest in {"underconfident", "overconfident"} and (
                calibration_direction == "worsening"
                or (diagnostics_summary.get("average_reliability_score") or 0.0) < 0.55
            ):
                recommended_recovery = {
                    "action_id": "review_model_calibration",
                    "label": "review_model_calibration",
                    "reason": "latest calibration is %s with trend %s"
                    % (calibration_latest, calibration_direction),
                    "signal": "calibration",
                }
            elif unhealthy_streak >= 2:
                recommended_recovery = {
                    "action_id": "review_search_strategy",
                    "label": "review_search_strategy",
                    "reason": "search has remained unhealthy across multiple recent iterations",
                    "signal": "search_health",
                }
            elif calibration_direction == "worsening" and reliability_delta is not None and reliability_delta < -0.05:
                recommended_recovery = {
                    "action_id": "review_model_calibration",
                    "label": "review_model_calibration",
                    "reason": "model reliability is deteriorating across recent iterations",
                    "signal": "calibration",
                }
            recommended_recovery["context"] = {
                "latest_search_health": search_latest,
                "search_health_trend": search_direction,
                "latest_search_mode": latest_search_mode,
                "latest_batch_quality": batch_quality_latest,
                "batch_quality_trend": batch_quality_direction,
                "latest_batch_efficiency_status": batch_efficiency_latest,
                "batch_efficiency_trend": batch_efficiency_direction,
                "latest_role_balance_status": role_balance_latest,
                "role_balance_trend": role_balance_direction,
                "latest_role_target_profile": role_target_profile_latest,
                "role_target_profile_trend": {
                    "latest_profile": role_target_profile_latest,
                    "previous_profile": role_target_profile_previous,
                },
                "latest_missing_roles": latest_missing_role_targets,
                "latest_missing_role_targets": latest_missing_role_targets,
                "missing_role_counts": missing_role_counts,
                "missing_role_streak": role_target_streak,
                "role_target_trend": role_target_direction,
                "latest_calibration_status": calibration_latest,
                "calibration_trend": calibration_direction,
            }
            diagnostics_summary["recommended_recovery"] = recommended_recovery
        return TaskReport(
            summary=summary,
            iterations=iterations,
            runs=self.list_runs(task_id),
            events=self.list_events(task_id, limit=50),
            diagnostics_summary=diagnostics_summary,
        )

    def _row_to_proposal(self, row: sqlite3.Row) -> CandidateProposal:
        return CandidateProposal(
            proposal_id=row["proposal_id"],
            task_id=row["task_id"],
            run_id=row["run_id"],
            iteration_index=int(row["iteration_index"]),
            candidate_index=int(row["candidate_index"]),
            x=json.loads(row["x_json"]),
            predicted_y=float(row["predicted_y"]) if row["predicted_y"] is not None else None,
            uncertainty=float(row["uncertainty"]) if row["uncertainty"] is not None else None,
            acquisition_score=float(row["acquisition_score"]) if row["acquisition_score"] is not None else None,
            source_models=json.loads(row["source_models_json"]),
            status=row["status"],
            metadata=json.loads(row["metadata_json"]),
            created_at=row["created_at"],
        )
