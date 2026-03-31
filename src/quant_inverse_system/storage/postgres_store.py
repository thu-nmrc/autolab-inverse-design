from __future__ import annotations

from typing import Any, Dict, Iterable, List, Optional

from quant_inverse_system.config import TaskConfig
from quant_inverse_system.core.types import (
    CandidateProposal,
    CompletedExperiment,
    EventLog,
    ModelMetric,
    ProjectRecord,
    ProposalExecutionRecord,
    RunSession,
    TaskConfigSnapshot,
    TaskReport,
    TaskSummary,
)


class PostgresExperimentStore:
    def __init__(self, dsn: str) -> None:
        self.dsn = str(dsn).strip()
        if not self.dsn:
            raise ValueError("PostgreSQL DSN must not be empty")

    def describe(self) -> Dict[str, Any]:
        return {
            "backend": "postgresql",
            "target": self.dsn,
            "implemented": False,
            "status": "reserved",
            "message": "PostgreSQL backend contract is prepared, but persistence methods are not implemented yet.",
        }

    def _not_implemented(self) -> None:
        raise NotImplementedError(
            "PostgreSQL backend contract is prepared, but persistence methods are not implemented yet."
        )

    def create_project(
        self,
        project_id: str,
        project_name: str,
        description: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> ProjectRecord:
        self._not_implemented()

    def get_project(self, project_id: str) -> ProjectRecord:
        self._not_implemented()

    def list_projects(self) -> List[ProjectRecord]:
        self._not_implemented()

    def create_event(
        self,
        task_id: str,
        event_type: str,
        message: str,
        run_id: Optional[str] = None,
        iteration_index: Optional[int] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> EventLog:
        self._not_implemented()

    def list_events(self, task_id: str, run_id: Optional[str] = None, limit: Optional[int] = None) -> List[EventLog]:
        self._not_implemented()

    def create_task(self, config: TaskConfig) -> None:
        self._not_implemented()

    def update_task_config(self, config: TaskConfig) -> None:
        self._not_implemented()

    def create_task_config_snapshot(
        self,
        task_id: str,
        config_payload: Dict[str, Any],
        source: str,
        validation_status: str,
        notes: Optional[str] = None,
    ) -> TaskConfigSnapshot:
        self._not_implemented()

    def list_task_config_snapshots(self, task_id: str, limit: Optional[int] = 20) -> List[TaskConfigSnapshot]:
        self._not_implemented()

    def get_task_config_snapshot(self, snapshot_id: str) -> TaskConfigSnapshot:
        self._not_implemented()

    def create_run(
        self,
        task_id: str,
        iteration_index: int,
        run_type: str,
        proposal_ids: List[str],
        metadata: Optional[Dict[str, Any]] = None,
    ) -> RunSession:
        self._not_implemented()

    def list_runs(self, task_id: str) -> List[RunSession]:
        self._not_implemented()

    def get_run(self, task_id: str, run_id: str) -> RunSession:
        self._not_implemented()

    def update_run_metadata(self, task_id: str, run_id: str, metadata: Dict[str, Any]) -> RunSession:
        self._not_implemented()

    def get_run_ids_for_proposals(self, proposal_ids: List[str]) -> List[str]:
        self._not_implemented()

    def get_proposal_records(self, proposal_ids: List[str]) -> Dict[str, Dict[str, Any]]:
        self._not_implemented()

    def get_execution_records_for_run(self, task_id: str, run_id: str) -> List[ProposalExecutionRecord]:
        self._not_implemented()

    def load_task_config(self, task_id: str) -> TaskConfig:
        self._not_implemented()

    def list_tasks(self, project_id: Optional[str] = None) -> List[Dict[str, Any]]:
        self._not_implemented()

    def update_task_status(self, task_id: str, status: str, stop_reason: Optional[str] = None) -> None:
        self._not_implemented()

    def list_open_proposals(self, task_id: str) -> List[CandidateProposal]:
        self._not_implemented()

    def get_latest_iteration_index(self, task_id: str) -> int:
        self._not_implemented()

    def create_proposals(self, proposals: Iterable[CandidateProposal]) -> List[CandidateProposal]:
        self._not_implemented()

    def record_observations(
        self,
        task_id: str,
        observations: List[Dict[str, Any]],
        target_y: float,
    ) -> List[CompletedExperiment]:
        self._not_implemented()

    def list_completed_experiments(self, task_id: str) -> List[CompletedExperiment]:
        self._not_implemented()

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
        self._not_implemented()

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
        self._not_implemented()

    def save_model_metrics(self, task_id: str, iteration_index: int, metrics: List[ModelMetric]) -> None:
        self._not_implemented()

    def get_summary(self, task_id: str) -> TaskSummary:
        self._not_implemented()

    def get_task_report(self, task_id: str, iteration_index: Optional[int] = None) -> TaskReport:
        self._not_implemented()
