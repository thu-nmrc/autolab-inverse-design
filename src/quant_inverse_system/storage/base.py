from __future__ import annotations

from typing import Any, Dict, Iterable, List, Optional, Protocol, runtime_checkable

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


@runtime_checkable
class ExperimentStore(Protocol):
    def create_project(
        self,
        project_id: str,
        project_name: str,
        description: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> ProjectRecord: ...

    def get_project(self, project_id: str) -> ProjectRecord: ...

    def list_projects(self) -> List[ProjectRecord]: ...

    def create_event(
        self,
        task_id: str,
        event_type: str,
        message: str,
        run_id: Optional[str] = None,
        iteration_index: Optional[int] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> EventLog: ...

    def list_events(self, task_id: str, run_id: Optional[str] = None, limit: Optional[int] = None) -> List[EventLog]: ...

    def create_task(self, config: TaskConfig) -> None: ...

    def update_task_config(self, config: TaskConfig) -> None: ...

    def create_task_config_snapshot(
        self,
        task_id: str,
        config_payload: Dict[str, Any],
        source: str,
        validation_status: str,
        notes: Optional[str] = None,
    ) -> TaskConfigSnapshot: ...

    def list_task_config_snapshots(self, task_id: str, limit: Optional[int] = 20) -> List[TaskConfigSnapshot]: ...

    def get_task_config_snapshot(self, snapshot_id: str) -> TaskConfigSnapshot: ...

    def create_run(
        self,
        task_id: str,
        iteration_index: int,
        run_type: str,
        proposal_ids: List[str],
        metadata: Optional[Dict[str, Any]] = None,
    ) -> RunSession: ...

    def list_runs(self, task_id: str) -> List[RunSession]: ...

    def get_run(self, task_id: str, run_id: str) -> RunSession: ...

    def update_run_metadata(self, task_id: str, run_id: str, metadata: Dict[str, Any]) -> RunSession: ...

    def get_run_ids_for_proposals(self, proposal_ids: List[str]) -> List[str]: ...

    def get_proposal_records(self, proposal_ids: List[str]) -> Dict[str, Dict[str, Any]]: ...

    def get_execution_records_for_run(self, task_id: str, run_id: str) -> List[ProposalExecutionRecord]: ...

    def load_task_config(self, task_id: str) -> TaskConfig: ...

    def list_tasks(self, project_id: Optional[str] = None) -> List[Dict[str, Any]]: ...

    def update_task_status(self, task_id: str, status: str, stop_reason: Optional[str] = None) -> None: ...

    def list_open_proposals(self, task_id: str) -> List[CandidateProposal]: ...

    def get_latest_iteration_index(self, task_id: str) -> int: ...

    def create_proposals(self, proposals: Iterable[CandidateProposal]) -> List[CandidateProposal]: ...

    def record_observations(
        self,
        task_id: str,
        observations: List[Dict[str, Any]],
        target_y: float,
    ) -> List[CompletedExperiment]: ...

    def list_completed_experiments(self, task_id: str) -> List[CompletedExperiment]: ...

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
    ) -> List[CompletedExperiment]: ...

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
    ) -> List[CompletedExperiment]: ...

    def save_model_metrics(self, task_id: str, iteration_index: int, metrics: List[ModelMetric]) -> None: ...

    def get_summary(self, task_id: str) -> TaskSummary: ...

    def get_task_report(self, task_id: str, iteration_index: Optional[int] = None) -> TaskReport: ...
