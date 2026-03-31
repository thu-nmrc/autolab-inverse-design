from __future__ import annotations

import io
import json
import uuid
import zipfile
from typing import Any, Dict, List, Optional, Tuple, Union

import numpy as np

from quant_inverse_system.config import TaskConfig
from quant_inverse_system.core.exchange import csv_to_observations, parse_observation_csv, records_to_csv
from quant_inverse_system.core.templates import get_task_template, instantiate_task_template, list_task_templates
from quant_inverse_system.core.types import (
    CandidateProposal,
    ProjectReport,
    ProjectSummary,
    RunSession,
    TaskReport,
    TaskSummary,
)
from quant_inverse_system.integrations.factory import create_delivery_connector, describe_delivery_target
from quant_inverse_system.modeling.baselines import (
    annotate_model_catalog,
    build_default_model_zoo,
    build_model_zoo_advice,
    describe_recommended_model_zoo,
    list_model_catalog,
    resolve_model_zoo_names,
)
from quant_inverse_system.modeling.ensemble import ModelEnsemble
from quant_inverse_system.optimization.sampling import sample_task_space
from quant_inverse_system.optimization.solver import GoalOrientedBatchSolver
from quant_inverse_system.storage.base import ExperimentStore
from quant_inverse_system.storage.sqlite_store import utc_now


class OptimizationEngine:
    def __init__(self, store: ExperimentStore) -> None:
        self.store = store

    def _build_objective_summary(self, config: TaskConfig) -> Dict[str, Any]:
        if not config.objectives:
            return {
                "mode": "single_target",
                "objective_count": 1,
                "objectives": [
                    {
                        "name": "primary_target",
                        "target_y": float(config.target_y),
                        "tolerance": float(config.tolerance),
                        "weight": 1.0,
                    }
                ],
            }
        return {
            "mode": "multi_objective_shell",
            "objective_count": len(config.objectives),
            "objectives": [item.to_dict() for item in config.objectives],
        }

    def _summarize_history_profile(self, history: List[Any]) -> Dict[str, Any]:
        if len(history) < 4:
            return {"response_profile": "unknown", "roughness_score": None, "outlier_score": None}
        x = np.asarray([item.x for item in history], dtype=float)
        y = np.asarray([item.y_real for item in history], dtype=float)
        y_std = float(np.std(y))
        if y_std < 1e-9:
            return {"response_profile": "smooth", "roughness_score": 0.0, "outlier_score": 0.0}

        x_std = x.std(axis=0)
        x_std[x_std < 1e-8] = 1.0
        x_scaled = (x - x.mean(axis=0)) / x_std
        distances = np.linalg.norm(x_scaled[:, None, :] - x_scaled[None, :, :], axis=2)
        np.fill_diagonal(distances, np.inf)
        nearest_idx = np.argmin(distances, axis=1)
        roughness_score = float(np.median(np.abs(y - y[nearest_idx])) / (y_std + 1e-9))

        median_y = float(np.median(y))
        mad = float(np.median(np.abs(y - median_y)))
        robust_scale = max(1.4826 * mad, 1e-9)
        outlier_score = float(np.max(np.abs(y - median_y)) / robust_scale)

        if roughness_score <= 0.4 and outlier_score <= 3.5:
            response_profile = "smooth"
        elif roughness_score >= 0.95 or outlier_score >= 6.0:
            response_profile = "rough_noisy"
        else:
            response_profile = "mixed"
        return {
            "response_profile": response_profile,
            "roughness_score": roughness_score,
            "outlier_score": outlier_score,
        }

    def create_project(
        self,
        project_id: str,
        project_name: str,
        description: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        project = self.store.create_project(project_id, project_name, description=description, metadata=metadata)
        return project.to_dict()

    def _build_project_summary(self, project_id: str, task_summaries: Optional[List[TaskSummary]] = None) -> ProjectSummary:
        project = self.store.get_project(project_id)
        summaries = task_summaries if task_summaries is not None else [
            self._refresh_task_state(item["task_id"]) for item in self.store.list_tasks(project_id=project_id)
        ]
        best_task = None
        if summaries:
            valid = [item for item in summaries if item.best_error is not None]
            if valid:
                best_task = min(valid, key=lambda item: float(item.best_error))
        return ProjectSummary(
            project_id=project.project_id,
            project_name=project.project_name,
            description=project.description,
            task_count=len(summaries),
            active_task_count=sum(1 for item in summaries if item.status in {"created", "running", "waiting_observation"}),
            succeeded_task_count=sum(1 for item in summaries if item.status == "succeeded"),
            stopped_task_count=sum(1 for item in summaries if item.status == "stopped_budget"),
            total_completed_experiments=sum(item.completed_experiments for item in summaries),
            total_open_proposals=sum(item.open_proposals for item in summaries),
            total_experiment_cost=float(sum(item.total_experiment_cost for item in summaries)),
            best_task_id=best_task.task_id if best_task else None,
            best_task_name=best_task.task_name if best_task else None,
            best_error=best_task.best_error if best_task else None,
            updated_at=project.updated_at,
        )

    def list_projects(self) -> List[Dict[str, Any]]:
        projects = []
        for item in self.store.list_projects():
            task_summaries = [self._refresh_task_state(row["task_id"]) for row in self.store.list_tasks(project_id=item.project_id)]
            summary = self._build_project_summary(item.project_id, task_summaries=task_summaries)
            row = item.to_dict()
            row.update(summary.to_dict())
            projects.append(row)
        return projects

    def get_project(self, project_id: str) -> Dict[str, Any]:
        project = self.store.get_project(project_id).to_dict()
        project["tasks"] = self.list_tasks(project_id=project_id)
        return project

    def get_project_summary(self, project_id: str) -> Dict[str, Any]:
        return self._build_project_summary(project_id).to_dict()

    def get_project_report(self, project_id: str) -> Dict[str, Any]:
        task_summaries = [self._refresh_task_state(row["task_id"]) for row in self.store.list_tasks(project_id=project_id)]
        report = ProjectReport(
            summary=self._build_project_summary(project_id, task_summaries=task_summaries),
            tasks=task_summaries,
        )
        return report.to_dict()

    def create_task(self, config: TaskConfig) -> None:
        resolve_model_zoo_names(
            config.model_zoo or None,
            dimension=config.dimension,
            history_size=0,
            response_profile="unknown",
        )
        self.store.create_task(config)
        self.store.create_task_config_snapshot(
            task_id=config.task_id,
            config_payload=config.to_dict(),
            source="create_task",
            validation_status="valid",
            notes="Initial task creation",
        )
        self.store.create_event(
            task_id=config.task_id,
            event_type="task_created",
            message="Task created",
            metadata={"task_name": config.task_name, "project_id": config.project_id},
        )
        self._refresh_task_state(config.task_id)

    def get_task_config(self, task_id: str) -> Dict[str, Any]:
        return self.store.load_task_config(task_id).to_dict()

    def list_model_catalog(self) -> List[Dict[str, Any]]:
        return list_model_catalog()

    def describe_model_catalog(
        self,
        task_id: Optional[str] = None,
        history_size: Optional[int] = None,
    ) -> Dict[str, Any]:
        if task_id is None:
            return {
                "models": self.list_model_catalog(),
                "summary": None,
            }

        config = self.store.load_task_config(task_id)
        completed_history = self.store.list_completed_experiments(task_id)
        completed_history_size = len(completed_history)
        effective_history_size = completed_history_size if history_size is None else max(int(history_size), 0)
        history_profile = self._summarize_history_profile(
            completed_history[:effective_history_size] if history_size is not None else completed_history
        )
        model_zoo_strategy = self.recommend_model_zoo(task_id, history_size=effective_history_size)
        current_selection = list(config.model_zoo) if config.model_zoo else list(model_zoo_strategy["model_zoo"])
        advice = build_model_zoo_advice(
            selected_names=current_selection,
            dimension=config.dimension,
            history_size=effective_history_size,
            response_profile=history_profile["response_profile"],
        )
        catalog = annotate_model_catalog(
            self.list_model_catalog(),
            recommended_names=list(advice["recommended_names"]),
            selected_names=current_selection,
        )
        summary = {
            "task_id": task_id,
            "dimension": config.dimension,
            "history_size": effective_history_size,
            "completed_history_size": completed_history_size,
            "dimension_band": model_zoo_strategy["dimension_band"],
            "response_profile": history_profile["response_profile"],
            "stage": model_zoo_strategy["strategy"]["stage"],
            "selected_model_zoo": current_selection,
            "selected_model_count": len(current_selection),
            "recommended_model_zoo": advice["recommended_names"],
            "recommended_model_count": len(advice["recommended_names"]),
            "recommended_now_count": advice["recommended_now_count"],
            "available_booster_upgrade_count": advice["available_booster_upgrade_count"],
            "available_booster_upgrade_names": advice["available_booster_upgrade_names"],
            "booster_bundle_names": advice["booster_bundle_names"],
            "missing_optional_dependencies": advice["missing_optional_dependencies"],
            "unknown_names": advice["unknown_names"],
            "install_hints": advice["install_hints"],
            "strategy": model_zoo_strategy["strategy"],
        }
        return {
            "task_id": task_id,
            "models": catalog,
            "summary": summary,
        }

    def recommend_model_zoo(self, task_id: str, history_size: Optional[int] = None) -> Dict[str, Any]:
        config = self.store.load_task_config(task_id)
        completed_history = self.store.list_completed_experiments(task_id)
        completed_history_size = len(completed_history)
        effective_history_size = completed_history_size if history_size is None else max(int(history_size), 0)
        history_profile = self._summarize_history_profile(completed_history[:effective_history_size] if history_size is not None else completed_history)
        if config.model_zoo:
            selected = resolve_model_zoo_names(
                config.model_zoo,
                dimension=config.dimension,
                history_size=effective_history_size,
                response_profile=history_profile["response_profile"],
            )
            selected_catalog = [
                item
                for item in list_model_catalog()
                if item["name"] in selected
            ]
            advice = build_model_zoo_advice(
                selected_names=list(config.model_zoo),
                dimension=config.dimension,
                history_size=effective_history_size,
                response_profile=history_profile["response_profile"],
            )
            strategy = {
                "stage": "explicit_selection",
                "families": sorted(
                    {
                        item["family"]
                        for item in selected_catalog
                    }
                ),
                "rationale": ["task configuration explicitly pins the model_zoo"],
                "diagnostics": {
                    "family_counts": {
                        family: sum(1 for item in selected_catalog if item["family"] == family)
                        for family in sorted({item["family"] for item in selected_catalog})
                    },
                    "suppressed_groups": [],
                    "unavailable_optional_dependencies": advice["missing_optional_dependencies"],
                    "available_booster_upgrades": advice["available_booster_upgrades"],
                    "available_booster_upgrade_names": advice["available_booster_upgrade_names"],
                    "booster_bundle_names": advice["booster_bundle_names"],
                    "recommended_now_count": advice["recommended_now_count"],
                    "selection_state_counts": advice["selection_state_counts"],
                    "install_hints": advice["install_hints"],
                },
            }
            dimension_band = "low" if config.dimension <= 6 else "medium" if config.dimension < 10 else "high" if config.dimension < 16 else "very_high"
        else:
            adaptive = describe_recommended_model_zoo(
                dimension=config.dimension,
                history_size=effective_history_size,
                response_profile=history_profile["response_profile"],
            )
            selected = adaptive["model_zoo"]
            dimension_band = adaptive["dimension_band"]
            strategy = {
                "stage": adaptive["stage"],
                "families": adaptive["families"],
                "rationale": adaptive["rationale"],
                "diagnostics": adaptive["diagnostics"],
            }
            advice = build_model_zoo_advice(
                selected_names=list(selected),
                dimension=config.dimension,
                history_size=effective_history_size,
                response_profile=history_profile["response_profile"],
            )
        return {
            "task_id": task_id,
            "dimension": config.dimension,
            "history_size": effective_history_size,
            "explicit_model_zoo": bool(config.model_zoo),
            "model_zoo": selected,
            "model_count": len(selected),
            "completed_history_size": completed_history_size,
            "dimension_band": dimension_band,
            "response_profile": history_profile["response_profile"],
            "roughness_score": history_profile["roughness_score"],
            "outlier_score": history_profile["outlier_score"],
            "available_booster_upgrades": advice["available_booster_upgrades"],
            "available_booster_upgrade_names": advice["available_booster_upgrade_names"],
            "booster_bundle_names": advice["booster_bundle_names"],
            "missing_optional_dependencies": advice["missing_optional_dependencies"],
            "install_hints": advice["install_hints"],
            "strategy": strategy,
        }

    def describe_optimizer_backend(self, task_id: str) -> Dict[str, Any]:
        summary = self._refresh_task_state(task_id)
        config = self.store.load_task_config(task_id)
        history = self.store.list_completed_experiments(task_id)
        open_proposals = self.store.list_open_proposals(task_id)
        solver = GoalOrientedBatchSolver(config)
        history_threshold = max(3, config.initial_samples)
        contract = solver.describe_backend(history_size=len(history))
        return {
            "task_id": task_id,
            "summary": summary.to_dict(),
            "history_size": len(history),
            "history_threshold": history_threshold,
            "ready_for_model_guided": len(history) >= history_threshold,
            "open_proposal_count": len(open_proposals),
            "contract": contract,
            "backend_capabilities": dict(contract.get("capabilities") or {}),
        }

    def preview_optimizer_plan(self, task_id: str) -> Dict[str, Any]:
        summary = self._refresh_task_state(task_id)
        description = self.describe_optimizer_backend(task_id)
        config = self.store.load_task_config(task_id)
        objective_summary = self._build_objective_summary(config)
        if summary.status == "succeeded":
            return {
                "task_id": task_id,
                "preview": True,
                "proposals": [],
                "metrics": [],
                "optimizer_summary": {},
                "message": "task already reached target tolerance",
                "summary": summary.to_dict(),
                "optimizer_backend": description,
                "objective_summary": objective_summary,
            }
        if summary.status == "stopped_budget":
            return {
                "task_id": task_id,
                "preview": True,
                "proposals": [],
                "metrics": [],
                "optimizer_summary": {},
                "message": "task stopped because iteration budget is exhausted",
                "summary": summary.to_dict(),
                "optimizer_backend": description,
                "objective_summary": objective_summary,
            }
        open_proposals = self.store.list_open_proposals(task_id)
        if open_proposals:
            return {
                "task_id": task_id,
                "preview": True,
                "proposals": [],
                "metrics": [],
                "optimizer_summary": {},
                "message": "open proposals exist; complete current experiments first",
                "summary": summary.to_dict(),
                "optimizer_backend": description,
                "objective_summary": objective_summary,
            }

        history = self.store.list_completed_experiments(task_id)
        if len(history) < max(3, config.initial_samples):
            return {
                "task_id": task_id,
                "preview": True,
                "proposals": [],
                "metrics": [],
                "optimizer_summary": {},
                "message": "not enough observations for model-guided preview",
                "summary": summary.to_dict(),
                "optimizer_backend": description,
                "objective_summary": objective_summary,
            }

        next_iteration = self.store.get_latest_iteration_index(task_id) + 1
        if next_iteration > config.max_iterations:
            return {
                "task_id": task_id,
                "preview": True,
                "proposals": [],
                "metrics": [],
                "optimizer_summary": {},
                "message": "task stopped because iteration budget is exhausted",
                "summary": summary.to_dict(),
                "optimizer_backend": description,
                "objective_summary": objective_summary,
            }

        x = np.asarray([item.x for item in history], dtype=float)
        y = np.asarray([item.y_real for item in history], dtype=float)
        history_profile = self._summarize_history_profile(history)
        model_zoo_strategy = self.recommend_model_zoo(task_id, history_size=len(history))
        ensemble = ModelEnsemble(
            build_default_model_zoo(
                config.model_zoo or None,
                dimension=config.dimension,
                history_size=len(history),
                response_profile=history_profile["response_profile"],
            )
        ).fit(x, y)
        solver = GoalOrientedBatchSolver(config)
        rng = np.random.default_rng(config.random_seed + next_iteration)
        plan = solver.plan_batch(
            task_id=task_id,
            run_id="preview-%s" % uuid.uuid4().hex[:12],
            iteration_index=next_iteration,
            ensemble=ensemble,
            history=history,
            rng=rng,
            preview=True,
        )
        optimizer_summary = dict(plan["optimizer_summary"] or {})
        optimizer_summary["model_zoo_strategy"] = model_zoo_strategy
        optimizer_summary["objective_summary"] = dict(optimizer_summary.get("objective_summary") or objective_summary)
        for proposal in plan["proposals"]:
            proposal.metadata["model_zoo_strategy"] = model_zoo_strategy
        return {
            "task_id": task_id,
            "preview": True,
            "proposals": [item.to_dict() for item in plan["proposals"]],
            "metrics": [item.to_dict() for item in ensemble.metrics],
            "optimizer_summary": optimizer_summary,
            "model_zoo_strategy": model_zoo_strategy,
            "objective_summary": dict(optimizer_summary.get("objective_summary") or objective_summary),
            "message": "model-guided optimizer preview generated",
            "summary": summary.to_dict(),
            "optimizer_backend": description,
        }

    def list_runs(self, task_id: str) -> List[Dict[str, Any]]:
        return [item.to_dict() for item in self.store.list_runs(task_id)]

    def list_events(self, task_id: str, run_id: Optional[str] = None, limit: Optional[int] = None) -> List[Dict[str, Any]]:
        return [item.to_dict() for item in self.store.list_events(task_id, run_id=run_id, limit=limit)]

    def list_task_config_snapshots(self, task_id: str, limit: Optional[int] = 20) -> List[Dict[str, Any]]:
        return [item.to_dict() for item in self.store.list_task_config_snapshots(task_id, limit=limit)]

    def rollback_task_config(self, task_id: str, snapshot_id: str) -> Dict[str, Any]:
        snapshot = self.store.get_task_config_snapshot(snapshot_id)
        if snapshot.task_id != task_id:
            raise ValueError("snapshot does not belong to task: %s" % task_id)
        config = TaskConfig.from_dict(snapshot.config)
        self.store.update_task_config(config)
        restored_snapshot = self.store.create_task_config_snapshot(
            task_id=task_id,
            config_payload=config.to_dict(),
            source="rollback_task_config",
            validation_status="valid",
            notes="Restored from version %s" % snapshot.version_no,
        )
        self.store.create_event(
            task_id=task_id,
            event_type="task_config_rolled_back",
            message="Task config rolled back",
            metadata={"from_snapshot_id": snapshot_id, "restored_snapshot_id": restored_snapshot.snapshot_id},
        )
        self._refresh_task_state(task_id)
        return {"task_id": task_id, "snapshot": restored_snapshot.to_dict(), "config": config.to_dict()}

    def list_task_templates(self) -> List[Dict[str, Any]]:
        return list_task_templates()

    def get_task_template(self, template_id: str) -> Dict[str, Any]:
        return get_task_template(template_id)

    def instantiate_task_template(self, template_id: str, overrides: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        return instantiate_task_template(template_id, overrides=overrides)

    def validate_task_payload(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        errors = self._collect_payload_errors(payload)
        if errors:
            result = {
                "valid": False,
                "warnings": [],
                "errors": errors,
                "normalized": None,
                "summary": {},
            }
            self._store_validation_snapshot(payload, result)
            return result
        try:
            config = TaskConfig.from_dict(payload)
        except Exception as exc:
            result = {
                "valid": False,
                "warnings": [],
                "errors": [self._classify_validation_error(str(exc), payload)],
                "normalized": None,
                "summary": {},
            }
            self._store_validation_snapshot(payload, result)
            return result
        warnings: List[str] = []
        objective_summary = self._build_objective_summary(config)
        model_zoo_advice = build_model_zoo_advice(
            selected_names=list(config.model_zoo) if config.model_zoo else None,
            dimension=config.dimension,
            history_size=0,
            response_profile="unknown",
        )
        try:
            selected_model_names = resolve_model_zoo_names(
                config.model_zoo or None,
                dimension=config.dimension,
                history_size=0,
                response_profile="unknown",
            )
        except Exception as exc:
            result = {
                "valid": False,
                "warnings": [],
                "errors": [self._classify_validation_error(str(exc), payload)],
                "normalized": None,
                "summary": {},
                "model_zoo_advice": model_zoo_advice,
            }
            self._store_validation_snapshot(payload, result)
            return result
        if config.initial_samples < config.dimension * 2:
            warnings.append("initial_samples is low relative to variable dimension")
        if config.candidate_pool_size < config.batch_size * 12:
            warnings.append("candidate_pool_size may be too small for diverse batch proposals")
        if not config.constraints:
            warnings.append("no constraints configured; proposals may span the full search space")
        if len(selected_model_names) < 5:
            warnings.append("model_zoo is small; ensemble robustness may be limited")
        result = {
            "valid": True,
            "warnings": warnings,
            "errors": [],
            "normalized": config.to_dict(),
            "model_zoo_advice": model_zoo_advice,
            "summary": {
                "dimension": config.dimension,
                "project_id": config.project_id,
                "variable_names": config.variable_names,
                "constraint_count": len(config.constraints),
                "batch_size": config.batch_size,
                "initial_samples": config.initial_samples,
                "candidate_pool_size": config.candidate_pool_size,
                "optimizer_backend": config.optimizer_backend,
                "acquisition_strategy": config.acquisition_strategy,
                "candidate_generator": config.candidate_generator,
                "optimizer_strategy": config.optimizer_strategy,
                "model_zoo": selected_model_names,
                "model_count": len(selected_model_names),
                "model_zoo_source": "explicit" if config.model_zoo else "adaptive_default",
                "objective_summary": objective_summary,
            },
        }
        self._store_validation_snapshot(payload, result)
        return result

    def _store_validation_snapshot(self, payload: Dict[str, Any], validation_result: Dict[str, Any]) -> None:
        task_id = str(payload.get("task_id") or "").strip()
        if not task_id:
            return
        notes = None
        if validation_result.get("errors"):
            notes = validation_result["errors"][0].get("message")
        elif validation_result.get("warnings"):
            notes = "; ".join(validation_result["warnings"][:2])
        self.store.create_task_config_snapshot(
            task_id=task_id,
            config_payload=dict(payload),
            source="validate_task",
            validation_status="valid" if validation_result.get("valid") else "invalid",
            notes=notes,
        )

    def _collect_payload_errors(self, payload: Dict[str, Any]) -> List[Dict[str, Any]]:
        errors: List[Dict[str, Any]] = []

        def push(section: str, field: Optional[str], message: str, index: Optional[int] = None) -> None:
            item: Dict[str, Any] = {
                "section": section,
                "field": field,
                "message": message,
                "task_id": payload.get("task_id"),
            }
            if index is not None:
                item["index"] = index
            errors.append(item)

        if not payload.get("task_id"):
            push("basic", "task_id", "task_id is required")
        try:
            if payload.get("tolerance") is not None and float(payload.get("tolerance", 0.0)) <= 0:
                push("basic", "tolerance", "tolerance must be positive")
        except Exception:
            push("basic", "tolerance", "tolerance must be numeric")
        try:
            if payload.get("batch_size") is not None and int(payload.get("batch_size", 0)) <= 0:
                push("basic", "batch_size", "batch_size must be positive")
        except Exception:
            push("basic", "batch_size", "batch_size must be integer")
        try:
            if payload.get("initial_samples") is not None and int(payload.get("initial_samples", 0)) <= 0:
                push("basic", "initial_samples", "initial_samples must be positive")
        except Exception:
            push("basic", "initial_samples", "initial_samples must be integer")
        try:
            if payload.get("candidate_pool_size") is not None and payload.get("batch_size") is not None:
                if int(payload.get("candidate_pool_size", 0)) < int(payload.get("batch_size", 0)):
                    push("basic", "candidate_pool_size", "candidate_pool_size must be >= batch_size")
        except Exception:
            push("basic", "candidate_pool_size", "candidate_pool_size must be integer")

        raw_variables = payload.get("variables")
        if not isinstance(raw_variables, list) or not raw_variables:
            push("variables", "variables", "at least one variable is required")
            return errors

        variable_names: List[str] = []
        for index, item in enumerate(raw_variables):
            name = str(item.get("name") or "")
            if not name:
                push("variables", "name", "variable name is required", index=index)
            if name and name in variable_names:
                push("variables", "name", "variable names must be unique", index=index)
            variable_names.append(name)

            kind = str(item.get("kind", "continuous"))
            if kind not in {"continuous", "integer", "categorical_numeric"}:
                push("variables", "kind", "kind must be continuous, integer, or categorical_numeric", index=index)
            lower_bound = item.get("lower_bound")
            upper_bound = item.get("upper_bound")
            try:
                if lower_bound is None or upper_bound is None:
                    raise ValueError("missing variable bounds")
                if float(lower_bound) > float(upper_bound):
                    push("variables", "lower_bound", "lower_bound must be <= upper_bound", index=index)
            except Exception:
                push("variables", "lower_bound", "variable bounds must be numeric", index=index)

            if kind == "categorical_numeric":
                choices = item.get("choices")
                if not isinstance(choices, list) or not choices:
                    push("variables", "choices", "categorical_numeric variables must provide choices", index=index)

        raw_constraints = payload.get("constraints", [])
        if isinstance(raw_constraints, list):
            for index, item in enumerate(raw_constraints):
                name = str(item.get("name") or "")
                if not name:
                    push("constraints", "name", "constraint name is required", index=index)
                coefficients = item.get("coefficients", {})
                if not isinstance(coefficients, dict) or not coefficients:
                    push("constraints", "coefficients", "constraint coefficients cannot be empty", index=index)
                else:
                    unknown = [key for key in coefficients if key not in variable_names]
                    if unknown:
                        push(
                            "constraints",
                            "coefficients",
                            "constraint references unknown variables: %s" % sorted(unknown),
                            index=index,
                        )
                lower_bound = item.get("lower_bound")
                upper_bound = item.get("upper_bound")
                if lower_bound is None and upper_bound is None:
                    push("constraints", "lower_bound", "constraint must define lower_bound or upper_bound", index=index)
                if lower_bound is not None and upper_bound is not None:
                    try:
                        if float(lower_bound) > float(upper_bound):
                            push("constraints", "lower_bound", "constraint lower_bound must be <= upper_bound", index=index)
                    except Exception:
                        push("constraints", "lower_bound", "constraint bounds must be numeric", index=index)
        return errors

    def _classify_validation_error(self, message: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        lower_message = message.lower()
        section = "basic"
        field = None
        if "variable" in lower_message or "lower_bound" in lower_message or "upper_bound" in lower_message:
            section = "variables"
            field = "variables"
        if "constraint" in lower_message or "coefficients" in lower_message:
            section = "constraints"
            field = "constraints"
        if "task_id" in lower_message:
            field = "task_id"
        if "batch_size" in lower_message:
            field = "batch_size"
        if "initial_samples" in lower_message:
            field = "initial_samples"
        if "candidate_pool_size" in lower_message:
            field = "candidate_pool_size"
        if "tolerance" in lower_message:
            field = "tolerance"
        return {
            "section": section,
            "field": field,
            "message": message,
            "task_id": payload.get("task_id"),
        }

    def export_open_proposals(self, task_id: str, file_format: str = "json") -> Union[str, List[Dict[str, Any]]]:
        items = self.list_open_proposals(task_id)
        self.store.create_event(
            task_id=task_id,
            event_type="export_open_proposals",
            message="Exported open proposals",
            metadata={"count": len(items), "format": file_format},
        )
        if file_format == "json":
            return items
        if file_format == "csv":
            return records_to_csv(
                items,
                [
                    "proposal_id",
                    "task_id",
                    "iteration_index",
                    "candidate_index",
                    "x",
                    "predicted_y",
                    "uncertainty",
                    "acquisition_score",
                    "source_models",
                    "status",
                    "metadata",
                    "created_at",
                ],
            )
        raise ValueError("unsupported export format: %s" % file_format)

    def export_experiments(self, task_id: str, file_format: str = "json") -> Union[str, List[Dict[str, Any]]]:
        items = self.query_experiments(task_id, limit=None)
        self.store.create_event(
            task_id=task_id,
            event_type="export_experiments",
            message="Exported experiments",
            metadata={"count": len(items), "format": file_format},
        )
        if file_format == "json":
            return items
        if file_format == "csv":
            return records_to_csv(
                items,
                [
                    "proposal_id",
                    "task_id",
                    "iteration_index",
                    "x",
                    "y_real",
                    "error_to_target",
                    "batch_no",
                    "equipment_id",
                    "operator",
                    "fidelity_level",
                    "experiment_cost",
                    "duration_seconds",
                    "tags",
                    "conditions",
                    "metadata",
                    "observed_at",
                ],
            )
        raise ValueError("unsupported export format: %s" % file_format)

    def export_project_experiments(
        self,
        project_id: str,
        file_format: str = "json",
        **filters: Any,
    ) -> Union[str, List[Dict[str, Any]]]:
        items = self.query_project_experiments(project_id, **filters)
        if file_format == "json":
            return items
        if file_format == "csv":
            return records_to_csv(
                items,
                [
                    "project_id",
                    "project_name",
                    "task_id",
                    "task_name",
                    "proposal_id",
                    "iteration_index",
                    "x",
                    "y_real",
                    "error_to_target",
                    "batch_no",
                    "equipment_id",
                    "operator",
                    "fidelity_level",
                    "experiment_cost",
                    "duration_seconds",
                    "tags",
                    "conditions",
                    "metadata",
                    "observed_at",
                ],
            )
        raise ValueError("unsupported export format: %s" % file_format)

    def export_project_task_ledger(
        self,
        project_id: str,
        file_format: str = "json",
    ) -> Union[str, List[Dict[str, Any]]]:
        report = self.get_project_report(project_id)
        items = report["tasks"]
        if file_format == "json":
            return items
        if file_format == "csv":
            return records_to_csv(
                items,
                [
                    "project_id",
                    "project_name",
                    "task_id",
                    "task_name",
                    "status",
                    "stop_reason",
                    "target_y",
                    "tolerance",
                    "completed_experiments",
                    "open_proposals",
                    "best_real_y",
                    "best_error",
                    "remaining_budget",
                    "latest_iteration_index",
                    "total_experiment_cost",
                    "updated_at",
                ],
            )
        raise ValueError("unsupported export format: %s" % file_format)

    def build_execution_checklist(
        self,
        task_id: str,
        file_format: str = "json",
        batch_template_name: Optional[str] = None,
    ) -> Union[str, Dict[str, Any]]:
        config = self.store.load_task_config(task_id)
        observation_defaults = self._resolve_observation_defaults(config, batch_template_name=batch_template_name)
        batch_prefix = observation_defaults.get("batch_no_prefix", "BATCH")
        items = self.store.list_open_proposals(task_id)
        checklist_rows: List[Dict[str, Any]] = []
        for proposal in items:
            variable_map = config.vector_to_map(proposal.x)
            checklist_rows.append(
                {
                    "proposal_id": proposal.proposal_id,
                    "run_id": proposal.run_id,
                    "iteration_index": proposal.iteration_index,
                    "candidate_index": proposal.candidate_index,
                    "status": proposal.status,
                    "batch_no": "%s-%s" % (batch_prefix, proposal.iteration_index),
                    "equipment_id": observation_defaults.get("equipment_id"),
                    "operator": observation_defaults.get("operator"),
                    "fidelity_level": observation_defaults.get("fidelity_level", "lab"),
                    "predicted_y": proposal.predicted_y,
                    "uncertainty": proposal.uncertainty,
                    "acquisition_score": proposal.acquisition_score,
                    "source_models": list(proposal.source_models),
                    "x": list(proposal.x),
                    "x_map": variable_map,
                    "tags": list(observation_defaults.get("tags", [])),
                    "conditions": dict(observation_defaults.get("conditions", {})),
                    "observation_metadata": dict(observation_defaults.get("metadata", {})),
                    "constraint_violations": config.constraint_violations(proposal.x),
                }
            )

        payload = {
            "task_id": task_id,
            "task_name": config.task_name,
            "target_y": config.target_y,
            "tolerance": config.tolerance,
            "batch_template": batch_template_name,
            "open_proposal_count": len(checklist_rows),
            "rows": checklist_rows,
        }
        self.store.create_event(
            task_id=task_id,
            event_type="export_execution_checklist",
            message="Exported execution checklist",
            metadata={
                "count": len(checklist_rows),
                "format": file_format,
                "batch_template": batch_template_name,
            },
        )
        if file_format == "json":
            return payload
        if file_format == "csv":
            return records_to_csv(
                checklist_rows,
                [
                    "proposal_id",
                    "run_id",
                    "iteration_index",
                    "candidate_index",
                    "status",
                    "batch_no",
                    "equipment_id",
                    "operator",
                    "fidelity_level",
                    "predicted_y",
                    "uncertainty",
                    "acquisition_score",
                    "source_models",
                    "x",
                    "x_map",
                    "tags",
                    "conditions",
                    "observation_metadata",
                    "constraint_violations",
                ],
            )
        raise ValueError("unsupported export format: %s" % file_format)

    def build_run_execution_bundle(
        self,
        task_id: str,
        run_id: str,
        batch_template_name: Optional[str] = None,
    ) -> Dict[str, Any]:
        config = self.store.load_task_config(task_id)
        run = self.store.get_run(task_id, run_id)
        acknowledgment = self._extract_run_acknowledgment(run)
        handoff = self._extract_run_handoff(run)
        package_export = self._extract_run_package_export(run)
        delivery_receipt_probe = self._probe_run_delivery_receipt(task_id, run_id, package_export)
        observation_defaults = self._resolve_observation_defaults(config, batch_template_name=batch_template_name)
        batch_prefix = observation_defaults.get("batch_no_prefix", "BATCH")
        records = self.store.get_execution_records_for_run(task_id, run_id)
        checklist_rows: List[Dict[str, Any]] = []
        observation_template: List[Dict[str, Any]] = []
        for record in records:
            x_map = config.vector_to_map(record.x)
            checklist_row = {
                "proposal_id": record.proposal_id,
                "run_id": run.run_id,
                "iteration_index": run.iteration_index,
                "candidate_index": record.candidate_index,
                "status": record.status,
                "batch_no": record.batch_no or "%s-%s" % (batch_prefix, run.iteration_index),
                "equipment_id": record.equipment_id or observation_defaults.get("equipment_id"),
                "operator": record.operator or observation_defaults.get("operator"),
                "fidelity_level": record.fidelity_level or observation_defaults.get("fidelity_level", "lab"),
                "predicted_y": record.predicted_y,
                "uncertainty": record.uncertainty,
                "acquisition_score": record.acquisition_score,
                "source_models": list(record.source_models),
                "x": list(record.x),
                "x_map": x_map,
                "y_real": record.y_real,
                "error_to_target": record.error_to_target,
                "experiment_cost": record.experiment_cost,
                "duration_seconds": record.duration_seconds,
                "tags": list(record.tags or observation_defaults.get("tags", [])),
                "conditions": dict(record.conditions or observation_defaults.get("conditions", {})),
                "observation_metadata": dict(record.observation_metadata or observation_defaults.get("metadata", {})),
                "constraint_violations": config.constraint_violations(record.x),
                "observed_at": record.observed_at,
            }
            checklist_rows.append(checklist_row)
            if record.y_real is None:
                observation_template.append(
                    {
                        "proposal_id": record.proposal_id,
                        "y_real": None,
                        "batch_no": checklist_row["batch_no"],
                        "equipment_id": checklist_row["equipment_id"],
                        "operator": checklist_row["operator"],
                        "fidelity_level": checklist_row["fidelity_level"],
                        "experiment_cost": None,
                        "duration_seconds": None,
                        "tags": list(checklist_row["tags"]),
                        "conditions": dict(checklist_row["conditions"]),
                        "metadata": dict(checklist_row["observation_metadata"]),
                    }
                )
        bundle = {
            "task_id": task_id,
            "task_name": config.task_name,
            "target_y": config.target_y,
            "tolerance": config.tolerance,
            "batch_template": batch_template_name,
            "run": run.to_dict(),
            "acknowledgment": acknowledgment,
            "handoff": handoff,
            "package_export": package_export,
            "delivery_receipt_probe": delivery_receipt_probe,
            "optimizer_summary": self._extract_run_optimizer_summary(run),
            "pending_count": sum(1 for item in records if item.y_real is None),
            "observed_count": sum(1 for item in records if item.y_real is not None),
            "checklist": checklist_rows,
            "observation_template": observation_template,
            "playbook_trace": self._extract_run_playbook_trace(run),
            "events": self.list_events(task_id, run_id=run_id, limit=50),
        }
        task_report = self.report(task_id).to_dict()
        bundle["objective_summary"] = dict(task_report.get("objective_summary") or self._build_objective_summary(config))
        bundle["task_diagnostics_summary"] = dict(task_report.get("diagnostics_summary") or {})
        iterations = list(task_report.get("iterations") or [])
        bundle["task_latest_iteration"] = dict(iterations[-1]) if iterations else None
        bundle["dashboard"] = self._build_run_dashboard(bundle)
        bundle["quality_report"] = self._build_run_quality_report(bundle)
        bundle["auto_strategy"] = self._build_run_auto_strategy(task_id, bundle)
        bundle["next_actions"] = self._build_run_next_actions(task_id, bundle)
        self.store.create_event(
            task_id=task_id,
            run_id=run_id,
            iteration_index=run.iteration_index,
            event_type="export_run_bundle",
            message="Exported run execution bundle",
            metadata={
                "pending_count": bundle["pending_count"],
                "observed_count": bundle["observed_count"],
                "batch_template": batch_template_name,
            },
        )
        return bundle

    def _extract_run_acknowledgment(self, run: RunSession) -> Dict[str, Any]:
        metadata = dict(run.metadata or {})
        return {
            "acknowledged": bool(metadata.get("acknowledged", False)),
            "acknowledged_at": metadata.get("acknowledged_at"),
            "acknowledged_by": metadata.get("acknowledged_by"),
            "acknowledgment_note": metadata.get("acknowledgment_note"),
        }

    def _extract_run_handoff(self, run: RunSession) -> Dict[str, Any]:
        metadata = dict(run.metadata or {})
        return {
            "handed_off": bool(metadata.get("handed_off", False)),
            "handed_off_at": metadata.get("handed_off_at"),
            "handed_off_by": metadata.get("handed_off_by"),
            "handoff_note": metadata.get("handoff_note"),
        }

    def _extract_run_package_export(self, run: RunSession) -> Dict[str, Any]:
        metadata = dict(run.metadata or {})
        return {
            "exported": bool(metadata.get("package_exported_at")),
            "exported_at": metadata.get("package_exported_at"),
            "export_count": int(metadata.get("package_export_count", 0) or 0),
            "delivered": bool(metadata.get("package_delivered_at")),
            "delivered_at": metadata.get("package_delivered_at"),
            "delivery_target": metadata.get("package_delivery_target"),
            "delivery_connector": metadata.get("package_delivery_connector"),
            "delivery_receipt": dict(metadata.get("package_delivery_receipt") or {}),
            "receipt_synced": bool(metadata.get("package_receipt_synced_at")),
            "receipt_synced_at": metadata.get("package_receipt_synced_at"),
            "receipt_received": bool(metadata.get("package_received_at")),
            "receipt_received_at": metadata.get("package_received_at"),
            "receipt_received_by": metadata.get("package_received_by"),
            "receipt_payload": dict(metadata.get("package_receipt_payload") or {}),
        }

    def _probe_run_delivery_receipt(
        self,
        task_id: str,
        run_id: str,
        package_export: Dict[str, Any],
    ) -> Dict[str, Any]:
        delivery_target = package_export.get("delivery_target")
        if not package_export.get("delivered") or not delivery_target:
            return {"available": False}
        try:
            connector = create_delivery_connector(str(delivery_target))
            receipt = connector.fetch_delivery_receipt(task_id=task_id, run_id=run_id)
            if isinstance(receipt, dict):
                return dict(receipt)
            return {"available": False}
        except Exception as exc:
            return {"available": False, "error": str(exc)}

    def _extract_run_optimizer_summary(self, run: RunSession) -> Dict[str, Any]:
        metadata = dict(run.metadata or {})
        summary = metadata.get("optimizer_summary") or {}
        if not isinstance(summary, dict):
            return {}
        return dict(summary)

    def _extract_run_playbook_trace(self, run: RunSession) -> List[Dict[str, Any]]:
        metadata = dict(run.metadata or {})
        history = metadata.get("playbook_history") or []
        if not isinstance(history, list):
            return []
        normalized: List[Dict[str, Any]] = []
        for item in history[-10:]:
            if not isinstance(item, dict):
                continue
            steps = item.get("steps") if isinstance(item.get("steps"), list) else []
            normalized.append(
                {
                    "playbook_id": item.get("playbook_id"),
                    "executed_at": item.get("executed_at"),
                    "actor": item.get("actor"),
                    "note": item.get("note"),
                    "step_count": int(item.get("step_count", len(steps)) or 0),
                    "stop_reason": item.get("stop_reason"),
                    "steps": [
                        {
                            "decision": step.get("decision"),
                            "action_id": step.get("action_id"),
                            "label": step.get("label"),
                            "executed_at": step.get("executed_at"),
                            "input_summary": dict(step.get("input_summary") or {}),
                            "output_summary": dict(step.get("output_summary") or {}),
                        }
                        for step in steps
                        if isinstance(step, dict)
                    ],
                }
            )
        return normalized

    def _build_playbook_input_summary(
        self,
        action_id: str,
        actor: Optional[str],
        note: Optional[str],
        batch_template_name: Optional[str],
        bundle: Dict[str, Any],
        delivery_target: Optional[str] = None,
    ) -> Dict[str, Any]:
        dashboard = dict(bundle.get("dashboard") or {})
        task_diagnostics = dict(bundle.get("task_diagnostics_summary") or {})
        optimizer_summary = dict(bundle.get("optimizer_summary") or {})
        search_diagnostics = dict(optimizer_summary.get("search_diagnostics") or {})
        task_recovery = dict(task_diagnostics.get("recommended_recovery") or {})
        latest_batch_profile = dict(task_diagnostics.get("latest_batch_profile") or {})
        objective_summary = dict(bundle.get("objective_summary") or {})
        return {
            "action_id": action_id,
            "actor": actor or "system",
            "has_note": bool(note),
            "batch_template": batch_template_name,
            "delivery_target": delivery_target,
            "run_stage": dashboard.get("stage"),
            "observed_count": dashboard.get("observed_count"),
            "pending_count": dashboard.get("pending_count"),
            "search_mode": search_diagnostics.get("search_mode"),
            "batch_quality": search_diagnostics.get("batch_quality"),
            "role_balance_status": search_diagnostics.get("role_balance_status"),
            "role_target_profile": search_diagnostics.get("role_target_profile"),
            "role_target_profile_reason": search_diagnostics.get("role_target_profile_reason"),
            "task_latest_batch_profile": latest_batch_profile,
            "task_recovery_signal": task_recovery.get("signal"),
            "task_recommended_recovery": task_recovery,
            "objective_mode": objective_summary.get("mode"),
            "objective_count": objective_summary.get("objective_count"),
        }

    def _build_playbook_output_summary(
        self,
        action_id: str,
        result_payload: Dict[str, Any],
        updated_bundle: Dict[str, Any],
    ) -> Dict[str, Any]:
        task_recommended_recovery = dict(updated_bundle.get("task_diagnostics_summary", {}).get("recommended_recovery") or {})
        latest_batch_profile = dict(updated_bundle.get("task_diagnostics_summary", {}).get("latest_batch_profile") or {})
        optimizer_summary = dict(updated_bundle.get("optimizer_summary") or {})
        search_diagnostics = dict(optimizer_summary.get("search_diagnostics") or {})
        objective_summary = dict(updated_bundle.get("objective_summary") or {})

        def base_summary() -> Dict[str, Any]:
            return {
                "search_mode": search_diagnostics.get("search_mode"),
                "batch_quality": search_diagnostics.get("batch_quality"),
                "role_balance_status": search_diagnostics.get("role_balance_status"),
                "role_target_profile": search_diagnostics.get("role_target_profile"),
                "role_target_profile_reason": search_diagnostics.get("role_target_profile_reason"),
                "task_latest_batch_profile": latest_batch_profile,
                "task_recovery_signal": task_recommended_recovery.get("signal"),
                "task_recovery_reason": task_recommended_recovery.get("reason"),
                "task_recommended_recovery": task_recommended_recovery,
                "objective_mode": objective_summary.get("mode"),
                "objective_count": objective_summary.get("objective_count"),
            }

        if action_id == "acknowledge_run":
            acknowledgment = dict(updated_bundle.get("acknowledgment") or {})
            summary = base_summary()
            summary.update(
                {
                "acknowledged": bool(acknowledgment.get("acknowledged")),
                "acknowledged_by": acknowledgment.get("acknowledged_by"),
                }
            )
            return summary
        if action_id == "export_run_package":
            package_export = dict(updated_bundle.get("package_export") or {})
            summary = base_summary()
            summary.update(
                {
                "download_ready": bool(result_payload.get("download_ready")),
                "package_size_bytes": result_payload.get("package_size_bytes"),
                "export_count": package_export.get("export_count"),
                }
            )
            return summary
        if action_id == "deliver_run_package":
            package_export = dict(updated_bundle.get("package_export") or {})
            delivery = dict(result_payload.get("delivery") or {})
            summary = base_summary()
            summary.update(
                {
                "delivered": bool(package_export.get("delivered")),
                "delivery_target": package_export.get("delivery_target"),
                "delivery_dir": delivery.get("delivery_dir"),
                }
            )
            return summary
        if action_id == "sync_run_delivery_receipt":
            package_export = dict(updated_bundle.get("package_export") or {})
            summary = base_summary()
            summary.update(
                {
                "receipt_received": bool(package_export.get("receipt_received")),
                "receipt_received_by": package_export.get("receipt_received_by"),
                "receipt_received_at": package_export.get("receipt_received_at"),
                }
            )
            return summary
        if action_id == "handoff_run":
            handoff = dict(updated_bundle.get("handoff") or {})
            summary = base_summary()
            summary.update(
                {
                "handed_off": bool(handoff.get("handed_off")),
                "handed_off_by": handoff.get("handed_off_by"),
                }
            )
            return summary
        if action_id == "propose_next_batch":
            proposals = result_payload.get("proposals") or []
            summary = dict(result_payload.get("summary") or {})
            output = base_summary()
            output.update(
                {
                "proposal_count": len(proposals),
                "status": summary.get("status"),
                "latest_iteration_index": summary.get("latest_iteration_index"),
                "objective_mode": objective_summary.get("mode"),
                "objective_count": objective_summary.get("objective_count"),
                }
            )
            return output
        return {}

    def _build_run_dashboard(self, bundle: Dict[str, Any]) -> Dict[str, Any]:
        run = dict(bundle.get("run") or {})
        proposal_count = int(run.get("proposal_count", 0) or 0)
        observed_count = int(bundle.get("observed_count", 0) or 0)
        pending_count = int(bundle.get("pending_count", 0) or 0)
        ack = dict(bundle.get("acknowledgment") or {})
        handoff = dict(bundle.get("handoff") or {})
        package_export = dict(bundle.get("package_export") or {})
        receipt_probe = dict(bundle.get("delivery_receipt_probe") or {})
        progress_percent = 0.0
        if proposal_count > 0:
            progress_percent = float(observed_count / proposal_count * 100.0)

        stage = "draft"
        label = "待准备"
        if proposal_count > 0 and observed_count >= proposal_count:
            stage = "completed"
            label = "已完成"
        elif handoff.get("handed_off"):
            stage = "collecting_results"
            label = "执行中"
        elif (
            ack.get("acknowledged")
            and package_export.get("exported")
            and package_export.get("delivered")
            and package_export.get("receipt_received")
        ):
            stage = "ready_for_handoff"
            label = "待交接"
        elif ack.get("acknowledged") and package_export.get("exported") and package_export.get("delivered"):
            stage = "awaiting_receipt"
            label = "待回执"
        elif ack.get("acknowledged") and package_export.get("exported"):
            stage = "delivery_pending"
            label = "待投递"
        elif ack.get("acknowledged"):
            stage = "acknowledged"
            label = "已签收"

        return {
            "stage": stage,
            "label": label,
            "proposal_count": proposal_count,
            "observed_count": observed_count,
            "pending_count": pending_count,
            "progress_percent": progress_percent,
            "ready_for_handoff": bool(
                ack.get("acknowledged")
                and package_export.get("exported")
                and package_export.get("delivered")
                and package_export.get("receipt_received")
                and not handoff.get("handed_off")
            ),
            "receipt_available": bool(receipt_probe.get("available")),
            "ready_for_completion": bool(proposal_count > 0 and observed_count >= proposal_count),
        }

    def _build_run_quality_report(self, bundle: Dict[str, Any]) -> Dict[str, Any]:
        checklist = list(bundle.get("checklist") or [])
        observed_rows = [item for item in checklist if item.get("y_real") is not None]
        pending_rows = [item for item in checklist if item.get("y_real") is None]

        def count_missing(field: str) -> int:
            return sum(1 for item in observed_rows if not item.get(field))

        missing_batch_no = count_missing("batch_no")
        missing_equipment = count_missing("equipment_id")
        missing_operator = count_missing("operator")
        missing_fidelity = count_missing("fidelity_level")
        missing_cost = sum(1 for item in observed_rows if item.get("experiment_cost") is None)
        missing_duration = sum(1 for item in observed_rows if item.get("duration_seconds") is None)
        violation_count = sum(1 for item in checklist if item.get("constraint_violations"))

        checks: List[Dict[str, Any]] = []

        def push(code: str, status: str, count: int, message: str) -> None:
            checks.append(
                {
                    "code": code,
                    "status": status,
                    "severity": status,
                    "count": count,
                    "message": message,
                    "blocking": bool(status == "fail" and count > 0),
                }
            )

        push(
            "observation_coverage",
            "pass" if not pending_rows else "warn",
            len(pending_rows),
            "all proposals observed" if not pending_rows else "pending observations remain",
        )
        push(
            "batch_metadata",
            "pass" if missing_batch_no == 0 else "warn",
            missing_batch_no,
            "batch_no complete" if missing_batch_no == 0 else "observed rows missing batch_no",
        )
        push(
            "equipment_metadata",
            "pass" if missing_equipment == 0 else "warn",
            missing_equipment,
            "equipment_id complete" if missing_equipment == 0 else "observed rows missing equipment_id",
        )
        push(
            "operator_metadata",
            "pass" if missing_operator == 0 else "warn",
            missing_operator,
            "operator complete" if missing_operator == 0 else "observed rows missing operator",
        )
        push(
            "fidelity_metadata",
            "pass" if missing_fidelity == 0 else "warn",
            missing_fidelity,
            "fidelity_level complete" if missing_fidelity == 0 else "observed rows missing fidelity_level",
        )
        push(
            "cost_metadata",
            "pass" if missing_cost == 0 else "warn",
            missing_cost,
            "experiment_cost complete" if missing_cost == 0 else "observed rows missing experiment_cost",
        )
        push(
            "duration_metadata",
            "pass" if missing_duration == 0 else "warn",
            missing_duration,
            "duration_seconds complete" if missing_duration == 0 else "observed rows missing duration_seconds",
        )
        push(
            "constraint_consistency",
            "pass" if violation_count == 0 else "fail",
            violation_count,
            "all candidates feasible" if violation_count == 0 else "constraint violations detected in checklist",
        )

        fail_count = sum(1 for item in checks if item["status"] == "fail" and item["count"] > 0)
        warn_count = sum(1 for item in checks if item["status"] == "warn" and item["count"] > 0)
        overall_status = "pass"
        if fail_count:
            overall_status = "fail"
        elif warn_count:
            overall_status = "warn"

        metadata_slot_count = len(observed_rows) * 6
        missing_metadata_count = (
            missing_batch_no + missing_equipment + missing_operator + missing_fidelity + missing_cost + missing_duration
        )
        metadata_completion_ratio = (
            1.0 if metadata_slot_count == 0 else max(0.0, (metadata_slot_count - missing_metadata_count) / metadata_slot_count)
        )
        severity_counts = {"warn": warn_count, "fail": fail_count}
        issue_items = [item for item in checks if item["count"] > 0]
        anomaly_tags: List[Dict[str, Any]] = []

        def push_tag(code: str, severity: str, count: int, label: str) -> None:
            anomaly_tags.append(
                {
                    "code": code,
                    "severity": severity,
                    "count": count,
                    "label": label,
                }
            )

        if pending_rows:
            push_tag("pending_observations", "warn", len(pending_rows), "存在待回传观测")
        if missing_batch_no:
            push_tag("missing_batch_metadata", "warn", missing_batch_no, "批次号缺失")
        if missing_equipment:
            push_tag("missing_equipment_metadata", "warn", missing_equipment, "设备信息缺失")
        if missing_operator:
            push_tag("missing_operator_metadata", "warn", missing_operator, "操作者缺失")
        if missing_fidelity:
            push_tag("missing_fidelity_metadata", "warn", missing_fidelity, "保真度缺失")
        if missing_cost:
            push_tag("missing_cost_metadata", "warn", missing_cost, "实验成本缺失")
        if missing_duration:
            push_tag("missing_duration_metadata", "warn", missing_duration, "实验时长缺失")
        if violation_count:
            push_tag("constraint_violation", "fail", violation_count, "候选违反约束")
        if missing_metadata_count >= max(1, len(observed_rows) * 2):
            push_tag("metadata_incomplete", "warn", missing_metadata_count, "回传元数据完整度偏低")
        return {
            "overall_status": overall_status,
            "summary": {
                "label": "通过" if overall_status == "pass" else ("警告" if overall_status == "warn" else "阻断"),
                "message": "run return quality is healthy"
                if overall_status == "pass"
                else ("run return quality has warnings" if overall_status == "warn" else "run return quality has blocking issues"),
            },
            "observed_row_count": len(observed_rows),
            "pending_row_count": len(pending_rows),
            "warning_count": warn_count,
            "failure_count": fail_count,
            "severity_counts": severity_counts,
            "is_blocking": bool(fail_count > 0),
            "metadata_completion_ratio": metadata_completion_ratio,
            "checks": checks,
            "issues": issue_items,
            "anomaly_tags": anomaly_tags,
        }

    def _build_run_auto_strategy(self, task_id: str, bundle: Dict[str, Any]) -> Dict[str, Any]:
        summary = self.summary(task_id).to_dict()
        dashboard = dict(bundle.get("dashboard") or {})
        quality = dict(bundle.get("quality_report") or {})
        optimizer_summary = dict(bundle.get("optimizer_summary") or {})
        search_diagnostics = dict(optimizer_summary.get("search_diagnostics") or {})
        task_diagnostics_summary = dict(bundle.get("task_diagnostics_summary") or {})
        task_recovery = dict(task_diagnostics_summary.get("recommended_recovery") or {})
        latest_batch_profile = dict(task_diagnostics_summary.get("latest_batch_profile") or {})
        task_recovery_context = dict(task_recovery.get("context") or {})
        batch_efficiency_status = str(latest_batch_profile.get("batch_efficiency_status") or "unknown")
        batch_efficiency_score = latest_batch_profile.get("batch_efficiency_score")
        batch_efficiency_reason = latest_batch_profile.get("batch_efficiency_reason")
        objective_summary = dict(bundle.get("objective_summary") or {})
        ack = dict(bundle.get("acknowledgment") or {})
        handoff = dict(bundle.get("handoff") or {})
        package_export = dict(bundle.get("package_export") or {})
        receipt_probe = dict(bundle.get("delivery_receipt_probe") or {})
        anomaly_tags = [item.get("code") for item in quality.get("anomaly_tags") or [] if item.get("code")]
        search_health = str(search_diagnostics.get("health_status") or "healthy")
        search_recovery = search_diagnostics.get("recommended_action")
        search_mode = str(search_diagnostics.get("search_mode") or "balanced")
        batch_quality = str(search_diagnostics.get("batch_quality") or "acceptable")
        search_flags = [str(item) for item in search_diagnostics.get("degeneration_flags") or [] if item]

        decision = "monitor_progress"
        label = "继续监控"
        reason = "当前 run 处于中间状态，建议继续跟踪执行与回传进度"
        recommended_action_id: Optional[str] = None
        blocking = False

        if task_recovery.get("signal") == "role_targets" and str(task_recovery.get("action_id") or "") == "review_search_strategy":
            missing_roles = ", ".join(task_recovery_context.get("latest_missing_roles") or []) or "目标角色"
            missing_role_streak = int(task_recovery_context.get("missing_role_streak") or 0)
            decision = "stabilize_batch_role_targets"
            label = "先补齐候选构成"
            reason = (
                "任务级诊断提示当前批次仍缺少目标候选角色（%s），且该问题已持续 %s 轮，建议先修复 batch 构成策略"
                % (missing_roles, missing_role_streak or 1)
            )
            recommended_action_id = "review_task_diagnostics"
        elif quality.get("is_blocking"):
            decision = "blocked_by_quality"
            label = "质量阻断"
            reason = "存在阻断级质量问题，必须先修复数据或候选约束问题"
            recommended_action_id = "review_quality"
            blocking = True
        elif quality.get("overall_status") == "warn" and dashboard.get("observed_count", 0) > 0 and not ack.get("acknowledged"):
            decision = "review_before_ack"
            label = "先审查后签收"
            reason = "当前 run 有告警，建议先补齐回传质量再签收"
            recommended_action_id = "review_quality"
        elif not ack.get("acknowledged"):
            decision = "await_acknowledgment"
            label = "等待签收"
            reason = "run 已生成但尚未签收"
            recommended_action_id = "acknowledge_run"
        elif ack.get("acknowledged") and not package_export.get("exported"):
            decision = "prepare_delivery_package"
            label = "生成交付包"
            reason = "run 已签收，下一步应导出 package.zip"
            recommended_action_id = "export_run_package"
        elif ack.get("acknowledged") and package_export.get("exported") and not package_export.get("delivered"):
            decision = "deliver_to_execution_system"
            label = "投递执行包"
            reason = "交付包已生成，建议先投递到外部执行目录或系统"
            recommended_action_id = "deliver_run_package"
        elif (
            ack.get("acknowledged")
            and package_export.get("exported")
            and package_export.get("delivered")
            and not package_export.get("receipt_received")
            and receipt_probe.get("available")
        ):
            decision = "sync_delivery_receipt"
            label = "同步交付回执"
            reason = "外部执行侧已写入回执文件，建议同步 receipt 后再交接"
            recommended_action_id = "sync_run_delivery_receipt"
        elif (
            ack.get("acknowledged")
            and package_export.get("exported")
            and package_export.get("delivered")
            and not package_export.get("receipt_received")
        ):
            decision = "await_delivery_receipt"
            label = "等待交付回执"
            reason = "package 已投递，等待外部执行侧返回接收回执"
            recommended_action_id = None
        elif ack.get("acknowledged") and package_export.get("exported") and package_export.get("delivered") and not handoff.get("handed_off"):
            decision = "ready_for_handoff"
            label = "待交接执行"
            reason = "交付包已收到回执，可以标记交接给实验执行侧"
            recommended_action_id = "handoff_run"
        elif handoff.get("handed_off") and dashboard.get("pending_count", 0) > 0:
            decision = "collect_results"
            label = "等待结果回传"
            reason = "run 已交接，仍有观测待回收"
            recommended_action_id = "collect_observations"
        elif dashboard.get("ready_for_completion") and summary.get("status") == "succeeded":
            decision = "task_succeeded"
            label = "任务达标"
            reason = "当前任务已达到目标容差，建议复核最佳实验并沉淀知识"
            recommended_action_id = "review_success"
        elif (
            dashboard.get("ready_for_completion")
            and str(task_recovery.get("signal") or "") == "batch_quality"
            and str(task_recovery.get("action_id") or "continue_current_strategy") == "review_search_strategy"
        ):
            decision = "stabilize_task_batch_quality_trend"
            label = "先复核任务级批次质量"
            reason = "任务级诊断提示近期批次质量在恶化或持续脆弱，建议先修复搜索/多样性策略"
            recommended_action_id = "review_task_diagnostics"
        elif (
            dashboard.get("ready_for_completion")
            and str(task_recovery.get("signal") or "") == "batch_efficiency"
            and str(task_recovery.get("action_id") or "continue_current_strategy") == "review_search_strategy"
        ):
            decision = "stabilize_task_batch_efficiency"
            label = "先复核任务级批次效率"
            reason = "任务级诊断提示近期批次效率在下降，建议先修复 batch 搜索/探索平衡"
            recommended_action_id = "review_task_diagnostics"
        elif (
            dashboard.get("ready_for_completion")
            and str(task_recovery.get("action_id") or "continue_current_strategy") == "review_model_calibration"
        ):
            decision = "stabilize_model_calibration"
            label = "先复核模型校准"
            reason = "任务级诊断建议先处理模型校准趋势，再进入下一轮 proposal"
            recommended_action_id = "review_task_diagnostics"
        elif dashboard.get("ready_for_completion") and search_health != "healthy":
            decision = "stabilize_search_before_next_batch"
            label = "先修复搜索策略"
            reason = "当前搜索健康度为 %s，建议先处理搜索退化信号再进入下一轮" % search_health
            recommended_action_id = "review_search_strategy"
        elif (
            dashboard.get("ready_for_completion")
            and str(task_recovery.get("action_id") or "continue_current_strategy") == "review_search_strategy"
        ):
            decision = "review_task_search_trend"
            label = "先复核任务级搜索趋势"
            reason = "任务级诊断建议先处理近期搜索趋势，再进入下一轮 proposal"
            recommended_action_id = "review_task_diagnostics"
        elif dashboard.get("ready_for_completion") and batch_quality == "fragile":
            decision = "stabilize_batch_before_next_batch"
            label = "先修复批次质量"
            reason = "当前 proposal 批次质量为 fragile，建议先修复搜索/探索平衡再进入下一轮"
            recommended_action_id = "review_search_strategy"
        elif dashboard.get("ready_for_completion"):
            decision = "advance_next_batch"
            label = "进入下一轮"
            reason = "当前 run 已完成，可进入下一轮模型更新与 proposal"
            recommended_action_id = "propose_next_batch"

        return {
            "decision": decision,
            "label": label,
            "reason": reason,
            "recommended_action_id": recommended_action_id,
            "blocking": blocking,
            "allow_handoff": bool(
                not quality.get("is_blocking")
                and ack.get("acknowledged")
                and package_export.get("exported")
                and package_export.get("delivered")
                and package_export.get("receipt_received")
            ),
            "allow_next_batch": bool(
                not quality.get("is_blocking")
                and dashboard.get("ready_for_completion")
                and summary.get("status") not in {"succeeded", "stopped_budget"}
            ),
            "completion_ready": bool(dashboard.get("ready_for_completion")),
            "anomaly_codes": anomaly_tags + search_flags,
            "search_health_status": search_health,
            "search_recovery_action": search_recovery,
            "search_mode": search_mode,
            "batch_quality": batch_quality,
            "role_target_profile": search_diagnostics.get("role_target_profile"),
            "role_target_profile_reason": search_diagnostics.get("role_target_profile_reason"),
            "batch_efficiency_status": batch_efficiency_status,
            "task_latest_batch_profile": latest_batch_profile,
            "task_recommended_recovery": task_recovery,
            "batch_efficiency_score": batch_efficiency_score,
            "batch_efficiency_reason": batch_efficiency_reason,
            "objective_mode": objective_summary.get("mode"),
            "objective_count": objective_summary.get("objective_count"),
        }

    def _build_run_next_actions(self, task_id: str, bundle: Dict[str, Any]) -> List[Dict[str, Any]]:
        summary = self.summary(task_id).to_dict()
        dashboard = dict(bundle.get("dashboard") or {})
        optimizer_summary = dict(bundle.get("optimizer_summary") or {})
        search_diagnostics = dict(optimizer_summary.get("search_diagnostics") or {})
        task_diagnostics_summary = dict(bundle.get("task_diagnostics_summary") or {})
        task_recovery = dict(task_diagnostics_summary.get("recommended_recovery") or {})
        latest_batch_profile = dict(task_diagnostics_summary.get("latest_batch_profile") or {})
        ack = dict(bundle.get("acknowledgment") or {})
        handoff = dict(bundle.get("handoff") or {})
        package_export = dict(bundle.get("package_export") or {})
        receipt_probe = dict(bundle.get("delivery_receipt_probe") or {})
        quality = dict(bundle.get("quality_report") or {})
        run = dict(bundle.get("run") or {})
        run_id = run.get("run_id")
        actions: List[Dict[str, Any]] = []

        def push(
            action_id: str,
            label: str,
            reason: str,
            endpoint: Optional[str] = None,
            command: Optional[str] = None,
            priority: int = 100,
            executable: bool = True,
        ) -> None:
            actions.append(
                {
                    "action_id": action_id,
                    "action_type": action_id,
                    "label": label,
                    "reason": reason,
                    "endpoint": endpoint,
                    "command": command,
                    "priority": priority,
                    "executable": executable,
                }
            )

        if quality.get("is_blocking"):
            push(
                "review_quality",
                "检查回传质量",
                "当前 run 存在阻断项，建议先修复数据或重新回传，再继续后续动作",
                priority=10,
                executable=False,
            )
            return actions

        if quality.get("overall_status") in {"warn", "fail"} and dashboard.get("observed_count", 0) > 0:
            push(
                "review_quality",
                "检查回传质量",
                "部分观测记录缺少关键元数据或存在一致性问题",
                priority=15,
                executable=False,
            )
        if not ack.get("acknowledged"):
            push(
                "acknowledge_run",
                "签收 run",
                "run 尚未签收，建议先确认执行责任人和备注",
                endpoint=f"/tasks/{task_id}/runs/{run_id}/acknowledge" if run_id else None,
                command=f"acknowledge-run --task-id {task_id} --run-id {run_id}" if run_id else None,
                priority=20,
            )
        if ack.get("acknowledged") and not package_export.get("exported"):
            push(
                "export_run_package",
                "导出交付包",
                "run 已签收但尚未生成 package.zip",
                endpoint=f"/tasks/{task_id}/runs/{run_id}/package.zip" if run_id else None,
                command=f"export-run-package --task-id {task_id} --run-id {run_id}" if run_id else None,
                priority=30,
            )
        if ack.get("acknowledged") and package_export.get("exported") and not package_export.get("delivered"):
            push(
                "deliver_run_package",
                "投递交付包",
                "package 已生成，建议先投递到外部执行目录或系统",
                endpoint=f"/tasks/{task_id}/runs/{run_id}/deliver" if run_id else None,
                command=f"deliver-run-package --task-id {task_id} --run-id {run_id} --destination <path>" if run_id else None,
                priority=35,
            )
        if (
            ack.get("acknowledged")
            and package_export.get("exported")
            and package_export.get("delivered")
            and not package_export.get("receipt_received")
            and receipt_probe.get("available")
        ):
            push(
                "sync_run_delivery_receipt",
                "同步交付回执",
                "检测到外部回执文件，建议先同步 receipt 再交接",
                endpoint=f"/tasks/{task_id}/runs/{run_id}/sync-delivery-receipt" if run_id else None,
                command=f"sync-run-delivery-receipt --task-id {task_id} --run-id {run_id}" if run_id else None,
                priority=38,
            )
        if (
            ack.get("acknowledged")
            and package_export.get("exported")
            and package_export.get("delivered")
            and not package_export.get("receipt_received")
            and not receipt_probe.get("available")
        ):
            push(
                "await_delivery_receipt",
                "等待交付回执",
                "package 已投递，但外部执行侧尚未返回 receipt",
                priority=39,
                executable=False,
            )
        if (
            ack.get("acknowledged")
            and package_export.get("exported")
            and package_export.get("delivered")
            and package_export.get("receipt_received")
            and not handoff.get("handed_off")
        ):
            push(
                "handoff_run",
                "标记已交接",
                "package 已投递且收到回执，可交接给实验执行侧",
                endpoint=f"/tasks/{task_id}/runs/{run_id}/handoff" if run_id else None,
                command=f"handoff-run --task-id {task_id} --run-id {run_id}" if run_id else None,
                priority=40,
            )
        if handoff.get("handed_off") and dashboard.get("pending_count", 0) > 0:
            push(
                "collect_observations",
                "回收实验结果",
                "run 已交接且仍有待观测项，建议导入 observations",
                endpoint=f"/tasks/{task_id}/observations/import-csv",
                command=f"import-observations-csv --task-id {task_id} --csv-file <file>",
                priority=50,
                executable=False,
            )
        if dashboard.get("ready_for_completion") and summary.get("status") not in {"succeeded", "stopped_budget"}:
            if str(task_recovery.get("action_id") or "continue_current_strategy") != "continue_current_strategy":
                push(
                    "review_task_diagnostics",
                    "检查任务级诊断",
                    str(task_recovery.get("reason") or "")
                    or "当前任务级诊断建议优先执行 %s"
                    % str(task_recovery.get("action_id") or "diagnostics review"),
                    priority=62,
                    executable=False,
                )
            elif str(task_recovery.get("signal") or "") == "batch_efficiency":
                push(
                    "review_task_diagnostics",
                    "复核任务批次效率",
                    str(task_recovery.get("reason") or "")
                    or "当前任务级诊断建议优先复核 batch 效率与搜索策略",
                    priority=62,
                    executable=False,
                )
            if str(search_diagnostics.get("batch_quality") or "acceptable") == "fragile":
                push(
                    "review_search_strategy",
                    "修复批次质量",
                    "当前批次质量为 fragile，建议先调整探索/利用平衡与候选多样性",
                    priority=64,
                    executable=False,
                )
            if str(search_diagnostics.get("health_status") or "healthy") != "healthy":
                push(
                    "review_search_strategy",
                    "检查搜索策略",
                    "当前搜索健康度为 %s，建议先执行 %s 再进入下一轮 proposal"
                    % (
                        str(search_diagnostics.get("health_status") or "unknown"),
                        str(search_diagnostics.get("recommended_action") or "strategy review"),
                    ),
                    priority=65,
                    executable=False,
                )
            push(
                "propose_next_batch",
                "生成下一轮 proposal",
                "当前 run 已完成，可继续进入下一轮优化",
                endpoint=f"/tasks/{task_id}/proposals",
                command=f"propose --task-id {task_id}",
                priority=70,
            )
        if summary.get("status") == "succeeded":
            push(
                "review_success",
                "复核达标结果",
                "任务已达到目标容差，建议复核最佳实验和知识沉淀",
                priority=80,
                executable=False,
            )
        return sorted(actions, key=lambda item: (int(item.get("priority", 999)), item["action_id"]))

    def acknowledge_run(
        self,
        task_id: str,
        run_id: str,
        actor: Optional[str] = None,
        note: Optional[str] = None,
    ) -> Dict[str, Any]:
        run = self.store.get_run(task_id, run_id)
        metadata = dict(run.metadata or {})
        acknowledged_at = metadata.get("acknowledged_at") or utc_now()
        metadata.update(
            {
                "acknowledged": True,
                "acknowledged_at": acknowledged_at,
                "acknowledged_by": actor or metadata.get("acknowledged_by") or "system",
                "acknowledgment_note": note if note is not None else metadata.get("acknowledgment_note"),
            }
        )
        updated_run = self.store.update_run_metadata(task_id, run_id, metadata)
        ack = self._extract_run_acknowledgment(updated_run)
        self.store.create_event(
            task_id=task_id,
            run_id=run_id,
            iteration_index=updated_run.iteration_index,
            event_type="run_acknowledged",
            message="Run acknowledged",
            metadata=ack,
        )
        return {"task_id": task_id, "run": updated_run.to_dict(), "acknowledgment": ack}

    def _resolve_run_recommended_action(
        self,
        task_id: str,
        run_id: str,
        batch_template_name: Optional[str] = None,
    ) -> Tuple[Dict[str, Any], Dict[str, Any], str, Dict[str, Any]]:
        bundle = self.build_run_execution_bundle(task_id, run_id, batch_template_name=batch_template_name)
        auto_strategy = dict(bundle.get("auto_strategy") or {})
        action_id = auto_strategy.get("recommended_action_id")
        if not action_id:
            raise ValueError("current run has no recommended action to execute")
        executable_actions = {
            str(item.get("action_id")): item for item in bundle.get("next_actions") or [] if item.get("executable")
        }
        selected_action = executable_actions.get(str(action_id))
        if selected_action is None:
            raise ValueError("recommended action is not executable: %s" % action_id)
        return bundle, auto_strategy, str(action_id), selected_action

    def execute_run_recommended_action(
        self,
        task_id: str,
        run_id: str,
        actor: Optional[str] = None,
        note: Optional[str] = None,
        batch_template_name: Optional[str] = None,
        delivery_target: Optional[str] = None,
    ) -> Dict[str, Any]:
        bundle, auto_strategy, action_id, selected_action = self._resolve_run_recommended_action(
            task_id, run_id, batch_template_name=batch_template_name
        )
        input_summary = self._build_playbook_input_summary(
            action_id,
            actor=actor,
            note=note,
            batch_template_name=batch_template_name,
            bundle=bundle,
            delivery_target=delivery_target,
        )

        result_payload: Dict[str, Any]
        if action_id == "acknowledge_run":
            result_payload = self.acknowledge_run(task_id, run_id, actor=actor, note=note)
        elif action_id == "export_run_package":
            package_bytes = self.export_run_package(task_id, run_id, batch_template_name=batch_template_name)
            result_payload = {
                "task_id": task_id,
                "run_id": run_id,
                "package_size_bytes": len(package_bytes),
                "download_ready": True,
                "download_name": "%s-%s-run-package.zip" % (task_id, run_id[:8]),
            }
        elif action_id == "deliver_run_package":
            result_payload = self.deliver_run_package(
                task_id,
                run_id,
                destination=delivery_target or "./data/drop",
                batch_template_name=batch_template_name,
            )
        elif action_id == "sync_run_delivery_receipt":
            result_payload = self.sync_run_delivery_receipt(
                task_id,
                run_id,
                destination=delivery_target,
            )
        elif action_id == "handoff_run":
            result_payload = self.handoff_run(task_id, run_id, actor=actor, note=note)
        elif action_id == "propose_next_batch":
            result_payload = self.propose_next_batch(task_id)
        else:
            raise ValueError("unsupported recommended action: %s" % action_id)

        run = self.store.get_run(task_id, run_id)
        self.store.create_event(
            task_id=task_id,
            run_id=run_id,
            iteration_index=run.iteration_index,
            event_type="run_recommended_action_executed",
            message="Executed recommended run action",
            metadata={
                "action_id": action_id,
                "decision": auto_strategy.get("decision"),
                "actor": actor,
                "batch_template": batch_template_name,
                "delivery_target": delivery_target,
            },
        )
        updated_bundle = self.build_run_execution_bundle(task_id, run_id, batch_template_name=batch_template_name)
        output_summary = self._build_playbook_output_summary(action_id, result_payload, updated_bundle)
        return {
            "task_id": task_id,
            "run_id": run_id,
            "decision": auto_strategy.get("decision"),
            "action": selected_action,
            "input_summary": input_summary,
            "output_summary": output_summary,
            "result": result_payload,
            "bundle": updated_bundle,
        }

    def execute_run_playbook(
        self,
        task_id: str,
        run_id: str,
        actor: Optional[str] = None,
        note: Optional[str] = None,
        batch_template_name: Optional[str] = None,
        delivery_target: Optional[str] = None,
        max_steps: int = 5,
    ) -> Dict[str, Any]:
        if max_steps <= 0:
            raise ValueError("max_steps must be positive")

        playbook_id = "playbook-%s" % uuid.uuid4().hex[:10]
        executed_at = utc_now()
        steps: List[Dict[str, Any]] = []
        stop_reason = "no_executable_action"
        terminal_actions = {"propose_next_batch"}
        final_bundle = self.build_run_execution_bundle(task_id, run_id, batch_template_name=batch_template_name)

        for _ in range(max_steps):
            try:
                _, auto_strategy, action_id, selected_action = self._resolve_run_recommended_action(
                    task_id, run_id, batch_template_name=batch_template_name
                )
            except ValueError as exc:
                stop_reason = str(exc)
                break

            executed = self.execute_run_recommended_action(
                task_id,
                run_id,
                actor=actor,
                note=note,
                batch_template_name=batch_template_name,
                delivery_target=delivery_target,
            )
            steps.append(
                {
                    "decision": auto_strategy.get("decision"),
                    "action": dict(selected_action),
                    "input_summary": dict(executed.get("input_summary") or {}),
                    "output_summary": dict(executed.get("output_summary") or {}),
                    "result": executed.get("result"),
                    "executed_at": utc_now(),
                }
            )
            final_bundle = executed["bundle"]
            if action_id in terminal_actions:
                stop_reason = "terminal_task_action"
                break

        if len(steps) >= max_steps and stop_reason == "no_executable_action":
            stop_reason = "max_steps_reached"

        run = self.store.get_run(task_id, run_id)
        metadata = dict(run.metadata or {})
        history = metadata.get("playbook_history") if isinstance(metadata.get("playbook_history"), list) else []
        history.append(
            {
                "playbook_id": playbook_id,
                "executed_at": executed_at,
                "actor": actor,
                "note": note,
                "step_count": len(steps),
                "stop_reason": stop_reason,
                "steps": [
                    {
                        "decision": item.get("decision"),
                        "action_id": item.get("action", {}).get("action_id"),
                        "label": item.get("action", {}).get("label"),
                        "executed_at": item.get("executed_at"),
                        "input_summary": dict(item.get("input_summary") or {}),
                        "output_summary": dict(item.get("output_summary") or {}),
                    }
                    for item in steps
                ],
            }
        )
        metadata["playbook_history"] = history[-10:]
        run = self.store.update_run_metadata(task_id, run_id, metadata)
        self.store.create_event(
            task_id=task_id,
            run_id=run_id,
            iteration_index=run.iteration_index,
            event_type="run_playbook_executed",
            message="Executed run playbook",
            metadata={
                "playbook_id": playbook_id,
                "step_count": len(steps),
                "stop_reason": stop_reason,
                "actor": actor,
                "batch_template": batch_template_name,
                "delivery_target": delivery_target,
            },
        )
        final_bundle = self.build_run_execution_bundle(task_id, run_id, batch_template_name=batch_template_name)
        return {
            "task_id": task_id,
            "run_id": run_id,
            "playbook_id": playbook_id,
            "executed_at": executed_at,
            "step_count": len(steps),
            "stop_reason": stop_reason,
            "steps": steps,
            "bundle": final_bundle,
        }

    def handoff_run(
        self,
        task_id: str,
        run_id: str,
        actor: Optional[str] = None,
        note: Optional[str] = None,
    ) -> Dict[str, Any]:
        run = self.store.get_run(task_id, run_id)
        metadata = dict(run.metadata or {})
        metadata.update(
            {
                "handed_off": True,
                "handed_off_at": metadata.get("handed_off_at") or utc_now(),
                "handed_off_by": actor or metadata.get("handed_off_by") or "system",
                "handoff_note": note if note is not None else metadata.get("handoff_note"),
            }
        )
        updated_run = self.store.update_run_metadata(task_id, run_id, metadata)
        handoff = self._extract_run_handoff(updated_run)
        self.store.create_event(
            task_id=task_id,
            run_id=run_id,
            iteration_index=updated_run.iteration_index,
            event_type="run_handed_off",
            message="Run handed off",
            metadata=handoff,
        )
        return {"task_id": task_id, "run": updated_run.to_dict(), "handoff": handoff}

    def export_run_package(
        self,
        task_id: str,
        run_id: str,
        batch_template_name: Optional[str] = None,
    ) -> bytes:
        run = self.store.get_run(task_id, run_id)
        metadata = dict(run.metadata or {})
        metadata["package_exported_at"] = utc_now()
        metadata["package_export_count"] = int(metadata.get("package_export_count", 0) or 0) + 1
        self.store.update_run_metadata(task_id, run_id, metadata)
        bundle = self.build_run_execution_bundle(task_id, run_id, batch_template_name=batch_template_name)
        manifest = {
            "task_id": bundle["task_id"],
            "task_name": bundle["task_name"],
            "target_y": bundle["target_y"],
            "tolerance": bundle["tolerance"],
            "batch_template": bundle["batch_template"],
            "run": bundle["run"],
            "acknowledgment": bundle["acknowledgment"],
            "handoff": bundle["handoff"],
            "package_export": bundle["package_export"],
            "dashboard": bundle["dashboard"],
            "playbook_trace": bundle["playbook_trace"],
            "pending_count": bundle["pending_count"],
            "observed_count": bundle["observed_count"],
            "exported_at": utc_now(),
        }
        checklist_rows = list(bundle["checklist"])
        template_rows = list(bundle["observation_template"])
        playbook_trace = list(bundle["playbook_trace"])
        events = list(bundle["events"])

        archive = io.BytesIO()
        with zipfile.ZipFile(archive, mode="w", compression=zipfile.ZIP_DEFLATED) as package:
            package.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2))
            package.writestr(
                "checklist.csv",
                records_to_csv(
                    checklist_rows,
                    [
                        "proposal_id",
                        "run_id",
                        "iteration_index",
                        "candidate_index",
                        "status",
                        "batch_no",
                        "equipment_id",
                        "operator",
                        "fidelity_level",
                        "predicted_y",
                        "uncertainty",
                        "acquisition_score",
                        "source_models",
                        "x",
                        "x_map",
                        "y_real",
                        "error_to_target",
                        "tags",
                        "conditions",
                        "observation_metadata",
                        "constraint_violations",
                        "observed_at",
                    ],
                ),
            )
            package.writestr(
                "observation_template.csv",
                records_to_csv(
                    template_rows,
                    [
                        "proposal_id",
                        "y_real",
                        "batch_no",
                        "equipment_id",
                        "operator",
                        "fidelity_level",
                        "experiment_cost",
                        "duration_seconds",
                        "tags",
                        "conditions",
                        "metadata",
                    ],
                ),
            )
            package.writestr("events.json", json.dumps(events, ensure_ascii=False, indent=2))
            package.writestr("playbook_trace.json", json.dumps(playbook_trace, ensure_ascii=False, indent=2))
            package.writestr("bundle.json", json.dumps(bundle, ensure_ascii=False, indent=2))
        self.store.create_event(
            task_id=task_id,
            run_id=run_id,
            iteration_index=int(bundle["run"]["iteration_index"]),
            event_type="export_run_package",
            message="Exported run package",
            metadata={
                "batch_template": batch_template_name,
                "pending_count": bundle["pending_count"],
                "observed_count": bundle["observed_count"],
            },
        )
        return archive.getvalue()

    def deliver_run_package(
        self,
        task_id: str,
        run_id: str,
        *,
        destination: str,
        batch_template_name: Optional[str] = None,
    ) -> Dict[str, Any]:
        connector = create_delivery_connector(destination)
        connector_descriptor = describe_delivery_target(destination)
        package_bytes = self.export_run_package(task_id, run_id, batch_template_name=batch_template_name)
        bundle = self.build_run_execution_bundle(task_id, run_id, batch_template_name=batch_template_name)
        manifest = {
            "task_id": task_id,
            "run_id": run_id,
            "batch_template_name": batch_template_name,
            "connector": connector_descriptor,
            "package_export": bundle.get("package_export"),
            "dashboard": bundle.get("dashboard"),
        }
        receipt = connector.deliver_run_package(
            task_id=task_id,
            run_id=run_id,
            package_bytes=package_bytes,
            manifest=manifest,
        )
        run = self.store.get_run(task_id, run_id)
        metadata = dict(run.metadata or {})
        metadata["package_delivered_at"] = utc_now()
        metadata["package_delivery_target"] = connector_descriptor["normalized_target"]
        metadata["package_delivery_connector"] = connector_descriptor["connector_type"]
        metadata["package_delivery_receipt"] = receipt
        updated_run = self.store.update_run_metadata(task_id, run_id, metadata)
        package_export = self._extract_run_package_export(updated_run)
        self.store.create_event(
            task_id=task_id,
            run_id=run_id,
            iteration_index=updated_run.iteration_index,
            event_type="run_package_delivered",
            message="Delivered run package",
            metadata={
                "delivery_target": connector_descriptor["normalized_target"],
                "delivery_connector": connector_descriptor["connector_type"],
                "package_size_bytes": receipt.get("package_size_bytes"),
            },
        )
        return {
            "task_id": task_id,
            "run_id": run_id,
            "delivery": receipt,
            "package_export": package_export,
        }

    def sync_run_delivery_receipt(
        self,
        task_id: str,
        run_id: str,
        *,
        destination: Optional[str] = None,
    ) -> Dict[str, Any]:
        run = self.store.get_run(task_id, run_id)
        metadata = dict(run.metadata or {})
        delivery_target = destination or metadata.get("package_delivery_target")
        if not delivery_target:
            raise ValueError("run has no delivery target; deliver package first or pass destination")
        connector = create_delivery_connector(str(delivery_target))
        receipt = connector.fetch_delivery_receipt(task_id=task_id, run_id=run_id)
        if not receipt.get("available"):
            raise ValueError("delivery receipt not found")
        payload = dict(receipt.get("payload") or {})
        metadata["package_receipt_synced_at"] = utc_now()
        metadata["package_receipt_payload"] = payload
        metadata["package_delivery_receipt"] = receipt
        metadata["package_received_at"] = payload.get("received_at") or metadata.get("package_received_at") or utc_now()
        metadata["package_received_by"] = payload.get("received_by") or metadata.get("package_received_by")
        updated_run = self.store.update_run_metadata(task_id, run_id, metadata)
        package_export = self._extract_run_package_export(updated_run)
        self.store.create_event(
            task_id=task_id,
            run_id=run_id,
            iteration_index=updated_run.iteration_index,
            event_type="run_delivery_receipt_synced",
            message="Synced delivery receipt",
            metadata={
                "delivery_target": delivery_target,
                "received_at": package_export.get("receipt_received_at"),
                "received_by": package_export.get("receipt_received_by"),
            },
        )
        return {
            "task_id": task_id,
            "run_id": run_id,
            "receipt": receipt,
            "package_export": package_export,
        }

    def _build_preview_error(
        self,
        *,
        code: str,
        row_no: int,
        field: str,
        message: str,
        raw: Dict[str, Any],
    ) -> Dict[str, Any]:
        return {
            "code": code,
            "row_no": row_no,
            "field": field,
            "message": message,
            "raw": dict(raw),
        }

    def _summarize_preview_errors(self, errors: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        counts: Dict[str, int] = {}
        for item in errors:
            code = str(item.get("code") or "unknown")
            counts[code] = counts.get(code, 0) + 1
        return [{"code": key, "count": counts[key]} for key in sorted(counts)]

    def _build_preview_quality_gate(self, rows: List[Dict[str, Any]], errors: List[Dict[str, Any]]) -> Dict[str, Any]:
        valid_rows = [item for item in rows if not item.get("errors")]

        def count_missing(field: str) -> int:
            return sum(1 for item in valid_rows if not item.get(field))

        checks: List[Dict[str, Any]] = []

        def push(code: str, status: str, count: int, message: str) -> None:
            checks.append(
                {
                    "code": code,
                    "status": status,
                    "severity": status,
                    "count": count,
                    "message": message,
                    "blocking": bool(status == "fail" and count > 0),
                }
            )

        push(
            "csv_validation",
            "pass" if not errors else "fail",
            len({int(item["row_no"]) for item in errors}),
            "csv rows are importable" if not errors else "csv contains blocking validation errors",
        )
        push(
            "batch_metadata",
            "pass" if count_missing("batch_no") == 0 else "warn",
            count_missing("batch_no"),
            "batch_no complete" if count_missing("batch_no") == 0 else "valid rows missing batch_no",
        )
        push(
            "equipment_metadata",
            "pass" if count_missing("equipment_id") == 0 else "warn",
            count_missing("equipment_id"),
            "equipment_id complete" if count_missing("equipment_id") == 0 else "valid rows missing equipment_id",
        )
        push(
            "operator_metadata",
            "pass" if count_missing("operator") == 0 else "warn",
            count_missing("operator"),
            "operator complete" if count_missing("operator") == 0 else "valid rows missing operator",
        )
        push(
            "fidelity_metadata",
            "pass" if count_missing("fidelity_level") == 0 else "warn",
            count_missing("fidelity_level"),
            "fidelity_level complete" if count_missing("fidelity_level") == 0 else "valid rows missing fidelity_level",
        )
        push(
            "cost_metadata",
            "pass" if count_missing("experiment_cost") == 0 else "warn",
            count_missing("experiment_cost"),
            "experiment_cost complete" if count_missing("experiment_cost") == 0 else "valid rows missing experiment_cost",
        )
        push(
            "duration_metadata",
            "pass" if count_missing("duration_seconds") == 0 else "warn",
            count_missing("duration_seconds"),
            "duration_seconds complete" if count_missing("duration_seconds") == 0 else "valid rows missing duration_seconds",
        )

        fail_count = sum(1 for item in checks if item["status"] == "fail" and item["count"] > 0)
        warn_count = sum(1 for item in checks if item["status"] == "warn" and item["count"] > 0)
        overall_status = "pass"
        if fail_count:
            overall_status = "fail"
        elif warn_count:
            overall_status = "warn"

        anomaly_tags: List[Dict[str, Any]] = []
        for item in checks:
            if item["count"] <= 0:
                continue
            if item["code"] == "csv_validation":
                anomaly_tags.append(
                    {
                        "code": "csv_validation_error",
                        "severity": "fail",
                        "count": item["count"],
                        "label": "CSV 存在阻断错误",
                    }
                )
            elif item["status"] == "warn":
                anomaly_tags.append(
                    {
                        "code": "preview_%s" % item["code"],
                        "severity": "warn",
                        "count": item["count"],
                        "label": item["message"],
                    }
                )

        return {
            "overall_status": overall_status,
            "label": "通过" if overall_status == "pass" else ("警告" if overall_status == "warn" else "阻断"),
            "message": "preview is import-ready"
            if overall_status == "pass"
            else ("preview can import but metadata review is recommended" if overall_status == "warn" else "preview has blocking errors"),
            "warning_count": warn_count,
            "failure_count": fail_count,
            "blocking": bool(fail_count > 0),
            "checks": checks,
            "anomaly_tags": anomaly_tags,
        }

    def _build_preview_recommended_action(self, preview: Dict[str, Any]) -> Dict[str, Any]:
        quality_gate = dict(preview.get("quality_gate") or {})
        if quality_gate.get("blocking"):
            return {
                "decision": "fix_csv_errors",
                "label": "修复 CSV",
                "reason": "预检存在阻断错误，需先修复后再导入",
                "confirm_enabled": False,
            }
        if quality_gate.get("overall_status") == "warn":
            return {
                "decision": "import_with_metadata_review",
                "label": "导入并补齐元数据",
                "reason": "CSV 可导入，但建议尽快补齐批次/设备/成本等字段",
                "confirm_enabled": True,
            }
        return {
            "decision": "confirm_import",
            "label": "确认导入",
            "reason": "CSV 通过预检，可以直接导入系统",
            "confirm_enabled": bool(preview.get("can_import")),
        }

    def preview_observations_from_csv(self, task_id: str, csv_text: str) -> Dict[str, Any]:
        observations, parse_errors = parse_observation_csv(csv_text)
        proposal_ids = [item.get("proposal_id", "") for item in observations if item.get("proposal_id")]
        proposal_records = self.store.get_proposal_records(proposal_ids)
        preview_rows: List[Dict[str, Any]] = []
        validation_errors: List[Dict[str, Any]] = list(parse_errors)
        parse_errors_by_row: Dict[int, List[Dict[str, Any]]] = {}
        for item in parse_errors:
            parse_errors_by_row.setdefault(int(item["row_no"]), []).append(item)
        for row_index, item in enumerate(observations, start=1):
            row_no = row_index + 1
            proposal_id = item.get("proposal_id", "")
            proposal = proposal_records.get(proposal_id)
            row_error_details = list(parse_errors_by_row.get(row_no, []))
            row_errors = [str(detail["message"]) for detail in row_error_details]
            extra_error_details: List[Dict[str, Any]] = []
            has_missing_proposal = any(detail.get("code") == "missing_proposal_id" for detail in row_error_details)
            has_missing_y_real = any(detail.get("code") == "missing_y_real" for detail in row_error_details)
            if not proposal_id and not has_missing_proposal:
                extra_error_details.append(
                    self._build_preview_error(
                        code="missing_proposal_id",
                        row_no=row_no,
                        field="proposal_id",
                        message="proposal_id is required",
                        raw=item,
                    )
                )
            elif proposal is None:
                extra_error_details.append(
                    self._build_preview_error(
                        code="proposal_not_found",
                        row_no=row_no,
                        field="proposal_id",
                        message="proposal not found",
                        raw=item,
                    )
                )
            elif proposal["task_id"] != task_id:
                extra_error_details.append(
                    self._build_preview_error(
                        code="proposal_other_task",
                        row_no=row_no,
                        field="proposal_id",
                        message="proposal belongs to another task",
                        raw=item,
                    )
                )
            elif proposal["status"] != "proposed":
                extra_error_details.append(
                    self._build_preview_error(
                        code="proposal_closed",
                        row_no=row_no,
                        field="proposal_id",
                        message="proposal is not open for observation",
                        raw=item,
                    )
                )
            if item.get("y_real") is None and not has_missing_y_real:
                extra_error_details.append(
                    self._build_preview_error(
                        code="missing_y_real",
                        row_no=row_no,
                        field="y_real",
                        message="y_real is required",
                        raw=item,
                    )
                )
            row_error_details.extend(extra_error_details)
            row_errors.extend([str(detail["message"]) for detail in extra_error_details])
            preview_rows.append(
                {
                    "row_no": row_no,
                    "proposal_id": proposal_id,
                    "iteration_index": proposal["iteration_index"] if proposal else None,
                    "status": proposal["status"] if proposal else "missing",
                    "y_real": item.get("y_real"),
                    "batch_no": item.get("batch_no"),
                    "equipment_id": item.get("equipment_id"),
                    "errors": row_errors,
                    "error_details": row_error_details,
                }
            )
            validation_errors.extend(extra_error_details)
        invalid_row_numbers = {int(item["row_no"]) for item in validation_errors}
        result = {
            "task_id": task_id,
            "row_count": len(observations),
            "valid_row_count": sum(1 for item in preview_rows if not item["errors"]),
            "invalid_row_count": len(invalid_row_numbers),
            "rows": preview_rows,
            "errors": validation_errors,
            "error_summary": self._summarize_preview_errors(validation_errors),
            "can_import": len(validation_errors) == 0 and len(observations) > 0,
        }
        result["quality_gate"] = self._build_preview_quality_gate(preview_rows, validation_errors)
        result["recommended_action"] = self._build_preview_recommended_action(result)
        self.store.create_event(
            task_id=task_id,
            event_type="preview_observations_csv",
            message="Previewed observations CSV",
            metadata={
                "row_count": result["row_count"],
                "can_import": result["can_import"],
                "error_summary": result["error_summary"],
                "quality_gate": result["quality_gate"]["overall_status"],
                "recommended_action": result["recommended_action"]["decision"],
            },
        )
        return result

    def _resolve_observation_defaults(self, config: TaskConfig, batch_template_name: Optional[str] = None) -> Dict[str, Any]:
        defaults = dict(config.metadata.get("default_observation", {}))
        if batch_template_name:
            for item in config.metadata.get("batch_templates", []):
                if item.get("name") == batch_template_name:
                    merged = {
                        **defaults,
                        **item,
                        "tags": list(item.get("tags", defaults.get("tags", []))),
                        "conditions": {**defaults.get("conditions", {}), **item.get("conditions", {})},
                        "metadata": {**defaults.get("metadata", {}), **item.get("metadata", {})},
                    }
                    return merged
        return defaults

    def build_observation_template(
        self,
        task_id: str,
        file_format: str = "json",
        batch_template_name: Optional[str] = None,
    ) -> Union[str, List[Dict[str, Any]]]:
        config = self.store.load_task_config(task_id)
        observation_defaults = self._resolve_observation_defaults(config, batch_template_name=batch_template_name)
        default_tags = list(observation_defaults.get("tags", []))
        default_conditions = dict(observation_defaults.get("conditions", {}))
        default_metadata = dict(observation_defaults.get("metadata", {}))
        batch_prefix = observation_defaults.get("batch_no_prefix", "BATCH")
        pending = self.list_open_proposals(task_id)
        payload = [
            {
                "proposal_id": item["proposal_id"],
                "y_real": None,
                "batch_no": "%s-%s" % (batch_prefix, item["iteration_index"]),
                "equipment_id": observation_defaults.get("equipment_id"),
                "operator": observation_defaults.get("operator"),
                "fidelity_level": observation_defaults.get("fidelity_level", "lab"),
                "experiment_cost": None,
                "duration_seconds": None,
                "tags": list(default_tags),
                "conditions": dict(default_conditions),
                "metadata": dict(default_metadata),
            }
            for item in pending
        ]
        self.store.create_event(
            task_id=task_id,
            event_type="export_observation_template",
            message="Exported observation template",
            metadata={"count": len(payload), "format": file_format, "batch_template": batch_template_name},
        )
        if file_format == "json":
            return payload
        if file_format == "csv":
            return records_to_csv(
                payload,
                [
                    "proposal_id",
                    "y_real",
                    "batch_no",
                    "equipment_id",
                    "operator",
                    "fidelity_level",
                    "experiment_cost",
                    "duration_seconds",
                    "tags",
                    "conditions",
                    "metadata",
                ],
            )
        raise ValueError("unsupported export format: %s" % file_format)

    def list_tasks(self, project_id: Optional[str] = None) -> List[Dict[str, Any]]:
        tasks = self.store.list_tasks(project_id=project_id)
        enriched = []
        for item in tasks:
            summary = self._refresh_task_state(item["task_id"])
            enriched.append(
                {
                    **item,
                    "project_id": summary.project_id,
                    "project_name": summary.project_name,
                    "target_y": summary.target_y,
                    "tolerance": summary.tolerance,
                    "completed_experiments": summary.completed_experiments,
                    "open_proposals": summary.open_proposals,
                    "best_error": summary.best_error,
                    "total_experiment_cost": summary.total_experiment_cost,
                }
            )
        return enriched

    def _refresh_task_state(self, task_id: str) -> TaskSummary:
        config = self.store.load_task_config(task_id)
        history = self.store.list_completed_experiments(task_id)
        open_proposals = self.store.list_open_proposals(task_id)
        latest_iteration = self.store.get_latest_iteration_index(task_id)
        best_error = min((item.error_to_target for item in history), default=None)

        status = "created"
        stop_reason = None

        if best_error is not None and best_error <= config.tolerance:
            status = "succeeded"
            stop_reason = "target_reached"
        elif latest_iteration >= config.max_iterations and not open_proposals:
            status = "stopped_budget"
            stop_reason = "iteration_budget_exhausted"
        elif open_proposals:
            status = "waiting_observation"
        elif history:
            status = "running"

        self.store.update_task_status(task_id, status=status, stop_reason=stop_reason)
        return self.store.get_summary(task_id)

    def bootstrap_task(self, task_id: str) -> List[CandidateProposal]:
        summary = self._refresh_task_state(task_id)
        if summary.status in {"succeeded", "stopped_budget"}:
            return []
        open_proposals = self.store.list_open_proposals(task_id)
        if open_proposals:
            return open_proposals

        config = self.store.load_task_config(task_id)
        if self.store.list_completed_experiments(task_id):
            return []

        rng = np.random.default_rng(config.random_seed)
        samples = sample_task_space(config, config.initial_samples, rng)
        run = self.store.create_run(
            task_id=task_id,
            run_kind="bootstrap",
            iteration_index=0,
            metadata={"strategy": "latin_hypercube_bootstrap"},
        )
        self.store.create_event(
            task_id=task_id,
            run_id=run.run_id,
            iteration_index=0,
            event_type="run_started",
            message="Bootstrap run started",
            metadata={"run_kind": "bootstrap"},
        )
        proposals = [
            CandidateProposal(
                proposal_id=str(uuid.uuid4()),
                task_id=task_id,
                run_id=run.run_id,
                iteration_index=0,
                candidate_index=index,
                x=[float(value) for value in row.tolist()],
                predicted_y=None,
                uncertainty=None,
                acquisition_score=None,
                source_models=["bootstrap_lhs"],
                metadata={"strategy": "latin_hypercube_bootstrap"},
            )
            for index, row in enumerate(samples)
        ]
        created = self.store.create_proposals(proposals)
        self.store.create_event(
            task_id=task_id,
            run_id=run.run_id,
            iteration_index=0,
            event_type="proposals_created",
            message="Bootstrap proposals created",
            metadata={"count": len(created)},
        )
        self._refresh_task_state(task_id)
        return created

    def propose_next_batch(self, task_id: str) -> Dict[str, Any]:
        summary = self._refresh_task_state(task_id)
        config = self.store.load_task_config(task_id)
        objective_summary = self._build_objective_summary(config)
        if summary.status == "succeeded":
            return {
                "proposals": [],
                "metrics": [],
                "message": "task already reached target tolerance",
                "summary": summary.to_dict(),
                "objective_summary": objective_summary,
            }
        if summary.status == "stopped_budget":
            return {
                "proposals": [],
                "metrics": [],
                "message": "task stopped because iteration budget is exhausted",
                "summary": summary.to_dict(),
                "objective_summary": objective_summary,
            }
        open_proposals = self.store.list_open_proposals(task_id)
        if open_proposals:
            return {
                "proposals": [item.to_dict() for item in open_proposals],
                "metrics": [],
                "message": "open proposals exist; complete current experiments first",
                "summary": summary.to_dict(),
                "objective_summary": objective_summary,
            }

        history = self.store.list_completed_experiments(task_id)
        if len(history) < max(3, config.initial_samples):
            next_iteration = self.store.get_latest_iteration_index(task_id) + 1
            rng = np.random.default_rng(config.random_seed + next_iteration)
            samples = sample_task_space(config, config.batch_size, rng)
            run = self.store.create_run(
                task_id=task_id,
                run_kind="exploration_fill",
                iteration_index=next_iteration,
                metadata={"strategy": "exploration_fill"},
            )
            self.store.create_event(
                task_id=task_id,
                run_id=run.run_id,
                iteration_index=next_iteration,
                event_type="run_started",
                message="Exploration fill run started",
                metadata={"run_kind": "exploration_fill"},
            )
            proposals = [
                CandidateProposal(
                    proposal_id=str(uuid.uuid4()),
                    task_id=task_id,
                    run_id=run.run_id,
                    iteration_index=next_iteration,
                    candidate_index=index,
                    x=[float(value) for value in row.tolist()],
                    predicted_y=None,
                    uncertainty=None,
                    acquisition_score=None,
                    source_models=["exploration_fill"],
                    metadata={"strategy": "exploration_fill"},
                )
                for index, row in enumerate(samples)
            ]
            self.store.create_proposals(proposals)
            self.store.create_event(
                task_id=task_id,
                run_id=run.run_id,
                iteration_index=next_iteration,
                event_type="proposals_created",
                message="Exploration fill proposals created",
                metadata={"count": len(proposals)},
            )
            updated_summary = self._refresh_task_state(task_id)
            return {
                "proposals": [item.to_dict() for item in proposals],
                "metrics": [],
                "message": "not enough observations; exploration proposals generated",
                "summary": updated_summary.to_dict(),
                "objective_summary": objective_summary,
            }

        x = np.asarray([item.x for item in history], dtype=float)
        y = np.asarray([item.y_real for item in history], dtype=float)
        history_profile = self._summarize_history_profile(history)
        model_zoo_strategy = self.recommend_model_zoo(task_id, history_size=len(history))
        ensemble = ModelEnsemble(
            build_default_model_zoo(
                config.model_zoo or None,
                dimension=config.dimension,
                history_size=len(history),
                response_profile=history_profile["response_profile"],
            )
        ).fit(x, y)

        next_iteration = self.store.get_latest_iteration_index(task_id) + 1
        if next_iteration > config.max_iterations:
            updated_summary = self._refresh_task_state(task_id)
            return {
                "proposals": [],
                "metrics": [item.to_dict() for item in ensemble.metrics],
                "message": "task stopped because iteration budget is exhausted",
                "summary": updated_summary.to_dict(),
                "objective_summary": objective_summary,
            }
        self.store.save_model_metrics(task_id, next_iteration, ensemble.metrics)

        solver = GoalOrientedBatchSolver(config)
        rng = np.random.default_rng(config.random_seed + next_iteration)
        run = self.store.create_run(
            task_id=task_id,
            run_kind="optimization",
            iteration_index=next_iteration,
            metadata={
                "strategy": "model_guided_proposal",
                "optimizer_backend": config.optimizer_backend,
                "acquisition_strategy": config.acquisition_strategy,
                "candidate_generator": config.candidate_generator,
                "optimizer_strategy": config.optimizer_strategy,
            },
        )
        self.store.create_event(
            task_id=task_id,
            run_id=run.run_id,
            iteration_index=next_iteration,
            event_type="run_started",
            message="Optimization run started",
            metadata={"run_kind": "optimization"},
        )
        plan = solver.plan_batch(
            task_id=task_id,
            run_id=run.run_id,
            iteration_index=next_iteration,
            ensemble=ensemble,
            history=history,
            rng=rng,
            preview=False,
        )
        proposals = plan["proposals"]
        optimizer_summary = dict(plan.get("optimizer_summary") or {})
        optimizer_summary["model_zoo_strategy"] = model_zoo_strategy
        optimizer_summary["objective_summary"] = dict(optimizer_summary.get("objective_summary") or objective_summary)
        for proposal in proposals:
            proposal.metadata["model_zoo_strategy"] = model_zoo_strategy
        if proposals:
            run_metadata = dict(run.metadata or {})
            run_metadata["optimizer_summary"] = optimizer_summary
            self.store.update_run_metadata(task_id, run.run_id, run_metadata)
        self.store.create_proposals(proposals)
        self.store.create_event(
            task_id=task_id,
            run_id=run.run_id,
            iteration_index=next_iteration,
            event_type="proposals_created",
            message="Model-guided proposals created",
            metadata={"count": len(proposals), "optimizer_summary": optimizer_summary},
        )
        updated_summary = self._refresh_task_state(task_id)
        return {
            "proposals": [item.to_dict() for item in proposals],
            "metrics": [item.to_dict() for item in ensemble.metrics],
            "optimizer_summary": optimizer_summary,
            "model_zoo_strategy": model_zoo_strategy,
            "objective_summary": dict(optimizer_summary.get("objective_summary") or objective_summary),
            "message": "model-guided proposals generated",
            "summary": updated_summary.to_dict(),
        }

    def record_observations(self, task_id: str, observations: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        completed = self.store.record_observations(task_id, observations)
        observed_run_ids = self.store.get_run_ids_for_proposals([item.proposal_id for item in completed])
        run_counts: Dict[str, Dict[str, Any]] = {}
        for item, run_id in zip(completed, observed_run_ids):
            if run_id:
                snapshot = run_counts.setdefault(run_id, {"count": 0, "iteration_index": item.iteration_index})
                snapshot["count"] += 1
        for run_id, snapshot in run_counts.items():
            self.store.create_event(
                task_id=task_id,
                run_id=run_id,
                iteration_index=int(snapshot["iteration_index"]),
                event_type="observations_recorded",
                message="Observations recorded for run",
                metadata={"count": int(snapshot["count"])},
            )
        self.store.create_event(
            task_id=task_id,
            iteration_index=max((item.iteration_index for item in completed), default=None),
            event_type="observations_recorded",
            message="Observations recorded",
            metadata={"count": len(completed)},
        )
        runs_by_id = {item.run_id: item for item in self.store.list_runs(task_id)}
        for run_id in run_counts:
            run = runs_by_id.get(run_id)
            if run and run.status == "completed":
                self.store.create_event(
                    task_id=task_id,
                    run_id=run_id,
                    iteration_index=run.iteration_index,
                    event_type="run_completed",
                    message="Run completed",
                    metadata={
                        "run_kind": run.run_kind,
                        "proposal_count": run.proposal_count,
                        "observed_count": run.observed_count,
                    },
                )
        self._refresh_task_state(task_id)
        return [item.to_dict() for item in completed]

    def import_observations_from_csv(self, task_id: str, csv_text: str) -> List[Dict[str, Any]]:
        payload = csv_to_observations(csv_text)
        self.store.create_event(
            task_id=task_id,
            event_type="import_observations_csv",
            message="Imported observations from CSV",
            metadata={"count": len(payload)},
        )
        return self.record_observations(task_id, payload)

    def query_experiments(
        self,
        task_id: str,
        **filters: Any,
    ) -> List[Dict[str, Any]]:
        items = self.store.query_completed_experiments(task_id, **filters)
        return [item.to_dict() for item in items]

    def query_project_experiments(
        self,
        project_id: str,
        **filters: Any,
    ) -> List[Dict[str, Any]]:
        items = self.store.query_completed_experiments_for_project(project_id, **filters)
        return [item.to_dict() for item in items]

    def list_open_proposals(self, task_id: str) -> List[Dict[str, Any]]:
        items = self.store.list_open_proposals(task_id)
        return [item.to_dict() for item in items]

    def report(self, task_id: str, iteration_index: Optional[int] = None) -> TaskReport:
        self.store.create_event(
            task_id=task_id,
            iteration_index=iteration_index,
            event_type="report_generated",
            message="Generated task report",
            metadata={"iteration_index": iteration_index},
        )
        self._refresh_task_state(task_id)
        report = self.store.get_task_report(task_id, iteration_index=iteration_index)
        config = self.store.load_task_config(task_id)
        objective_summary = self._build_objective_summary(config)
        report.objective_summary = objective_summary
        for item in report.iterations:
            if item.objective_summary:
                continue
            candidate_summary = None
            for record in item.records:
                if isinstance(record.proposal_metadata.get("objective_diagnostics"), dict):
                    candidate_summary = dict(record.proposal_metadata["objective_diagnostics"])
                    break
            item.objective_summary = candidate_summary or objective_summary
        return report

    def summary(self, task_id: str) -> TaskSummary:
        return self._refresh_task_state(task_id)

    def task_diagnostics(self, task_id: str) -> Dict[str, Any]:
        report = self.report(task_id).to_dict()
        iterations = list(report.get("iterations") or [])
        latest_iteration = iterations[-1] if iterations else None
        diagnostics_summary = dict(report.get("diagnostics_summary") or {})
        payload = {
            "task_id": task_id,
            "summary": dict(report.get("summary") or {}),
            "objective_summary": dict(report.get("objective_summary") or {}),
            "diagnostics_summary": diagnostics_summary,
            "latest_iteration": latest_iteration,
        }
        payload.update(diagnostics_summary)
        return payload
