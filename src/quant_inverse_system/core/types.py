from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class ProjectRecord:
    project_id: str
    project_name: str
    description: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class ProjectSummary:
    project_id: str
    project_name: str
    description: Optional[str]
    task_count: int
    active_task_count: int
    succeeded_task_count: int
    stopped_task_count: int
    total_completed_experiments: int
    total_open_proposals: int
    total_experiment_cost: float
    best_task_id: Optional[str] = None
    best_task_name: Optional[str] = None
    best_error: Optional[float] = None
    updated_at: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class ProjectReport:
    summary: ProjectSummary
    tasks: List["TaskSummary"] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "summary": self.summary.to_dict(),
            "tasks": [item.to_dict() for item in self.tasks],
        }


@dataclass
class CandidateProposal:
    proposal_id: str
    task_id: str
    run_id: Optional[str]
    iteration_index: int
    candidate_index: int
    x: List[float]
    predicted_y: Optional[float]
    uncertainty: Optional[float]
    acquisition_score: Optional[float]
    source_models: List[str] = field(default_factory=list)
    status: str = "proposed"
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class CompletedExperiment:
    proposal_id: str
    task_id: str
    iteration_index: int
    x: List[float]
    y_real: float
    error_to_target: float
    task_name: Optional[str] = None
    project_id: Optional[str] = None
    project_name: Optional[str] = None
    batch_no: Optional[str] = None
    equipment_id: Optional[str] = None
    operator: Optional[str] = None
    fidelity_level: Optional[str] = None
    experiment_cost: Optional[float] = None
    duration_seconds: Optional[float] = None
    tags: List[str] = field(default_factory=list)
    conditions: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)
    observed_at: Optional[str] = None
    project_id: Optional[str] = None
    project_name: Optional[str] = None
    task_name: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class ModelMetric:
    model_name: str
    mae: float
    rmse: float
    calibration_error: float
    weight: float
    mean_predicted_std: Optional[float] = None
    calibration_ratio: Optional[float] = None
    std_scale: Optional[float] = None
    calibration_status: Optional[str] = None
    interval_coverage_1sigma: Optional[float] = None
    interval_coverage_2sigma: Optional[float] = None
    reliability_score: Optional[float] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class TaskSummary:
    project_id: str
    project_name: str
    task_id: str
    task_name: str
    status: str
    stop_reason: Optional[str]
    target_y: float
    tolerance: float
    total_proposals: int
    open_proposals: int
    completed_experiments: int
    remaining_budget: int
    total_experiment_cost: float
    best_y: Optional[float]
    best_error: Optional[float]
    best_x: Optional[List[float]]
    latest_iteration_index: int
    latest_metrics: List[ModelMetric] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "project_id": self.project_id,
            "project_name": self.project_name,
            "task_id": self.task_id,
            "task_name": self.task_name,
            "status": self.status,
            "stop_reason": self.stop_reason,
            "target_y": self.target_y,
            "tolerance": self.tolerance,
            "total_proposals": self.total_proposals,
            "open_proposals": self.open_proposals,
            "completed_experiments": self.completed_experiments,
            "remaining_budget": self.remaining_budget,
            "total_experiment_cost": self.total_experiment_cost,
            "best_y": self.best_y,
            "best_error": self.best_error,
            "best_x": self.best_x,
            "latest_iteration_index": self.latest_iteration_index,
            "latest_metrics": [metric.to_dict() for metric in self.latest_metrics],
        }


@dataclass
class ProposalExecutionRecord:
    proposal_id: str
    candidate_index: int
    status: str
    x: List[float]
    predicted_y: Optional[float]
    uncertainty: Optional[float]
    acquisition_score: Optional[float]
    source_models: List[str] = field(default_factory=list)
    proposal_metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: Optional[str] = None
    y_real: Optional[float] = None
    error_to_target: Optional[float] = None
    batch_no: Optional[str] = None
    equipment_id: Optional[str] = None
    operator: Optional[str] = None
    fidelity_level: Optional[str] = None
    experiment_cost: Optional[float] = None
    duration_seconds: Optional[float] = None
    tags: List[str] = field(default_factory=list)
    conditions: Dict[str, Any] = field(default_factory=dict)
    observation_metadata: Dict[str, Any] = field(default_factory=dict)
    observed_at: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class IterationReport:
    iteration_index: int
    proposal_count: int
    observed_count: int
    pending_count: int
    average_predicted_y: Optional[float]
    average_real_y: Optional[float]
    best_real_y: Optional[float]
    best_error: Optional[float]
    total_cost: float
    average_duration_seconds: Optional[float]
    model_zoo_strategy: Optional[Dict[str, Any]] = None
    objective_summary: Optional[Dict[str, Any]] = None
    forecast_vs_realized: Optional[Dict[str, Any]] = None
    optimizer_health: Optional[Dict[str, Any]] = None
    calibration_summary: Optional[Dict[str, Any]] = None
    top_models: List[ModelMetric] = field(default_factory=list)
    records: List[ProposalExecutionRecord] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "iteration_index": self.iteration_index,
            "proposal_count": self.proposal_count,
            "observed_count": self.observed_count,
            "pending_count": self.pending_count,
            "average_predicted_y": self.average_predicted_y,
            "average_real_y": self.average_real_y,
            "best_real_y": self.best_real_y,
            "best_error": self.best_error,
            "total_cost": self.total_cost,
            "average_duration_seconds": self.average_duration_seconds,
            "model_zoo_strategy": dict(self.model_zoo_strategy or {}) if self.model_zoo_strategy else None,
            "objective_summary": dict(self.objective_summary or {}) if self.objective_summary else None,
            "forecast_vs_realized": dict(self.forecast_vs_realized or {}) if self.forecast_vs_realized else None,
            "optimizer_health": dict(self.optimizer_health or {}) if self.optimizer_health else None,
            "calibration_summary": dict(self.calibration_summary or {}) if self.calibration_summary else None,
            "top_models": [metric.to_dict() for metric in self.top_models],
            "records": [record.to_dict() for record in self.records],
        }


@dataclass
class TaskReport:
    summary: TaskSummary
    iterations: List[IterationReport] = field(default_factory=list)
    runs: List[RunSession] = field(default_factory=list)
    events: List[EventLog] = field(default_factory=list)
    diagnostics_summary: Optional[Dict[str, Any]] = None
    objective_summary: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "summary": self.summary.to_dict(),
            "iterations": [iteration.to_dict() for iteration in self.iterations],
            "runs": [run.to_dict() for run in self.runs],
            "events": [event.to_dict() for event in self.events],
            "diagnostics_summary": dict(self.diagnostics_summary or {}) if self.diagnostics_summary else None,
            "objective_summary": dict(self.objective_summary or {}) if self.objective_summary else None,
        }


@dataclass
class RunSession:
    run_id: str
    task_id: str
    run_kind: str
    iteration_index: int
    status: str
    proposal_count: int
    observed_count: int
    metadata: Dict[str, Any] = field(default_factory=dict)
    started_at: Optional[str] = None
    updated_at: Optional[str] = None
    ended_at: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class EventLog:
    event_id: str
    task_id: str
    event_type: str
    message: str
    run_id: Optional[str] = None
    iteration_index: Optional[int] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class TaskConfigSnapshot:
    snapshot_id: str
    task_id: str
    version_no: int
    source: str
    validation_status: str
    config: Dict[str, Any] = field(default_factory=dict)
    notes: Optional[str] = None
    created_at: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
