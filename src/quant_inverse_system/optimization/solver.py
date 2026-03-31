from __future__ import annotations

import uuid
from typing import Any, Dict, List, Optional

import numpy as np

from quant_inverse_system.config import TaskConfig
from quant_inverse_system.core.types import CandidateProposal, CompletedExperiment
from quant_inverse_system.modeling.ensemble import ModelEnsemble
from quant_inverse_system.optimization.acquisition import build_objective_summary
from quant_inverse_system.optimization.adapters import build_optimizer_adapter


class GoalOrientedBatchSolver:
    def __init__(self, config: TaskConfig) -> None:
        self.config = config
        self.adapter = build_optimizer_adapter(config)
        self.bounds = np.asarray(
            [[item.lower_bound, item.upper_bound] for item in config.variables],
            dtype=float,
        )

    def describe_backend(self, history_size: int = 0) -> Dict[str, object]:
        return self.adapter.describe(self.config, history_size=history_size)

    def _build_optimizer_summary(self, artifacts: Any, objective_summary: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        adapter_diagnostics = dict(artifacts.diagnostics or {})
        optimizer_diagnostics = dict(artifacts.selection.diagnostics or {})
        requested_backend = str(adapter_diagnostics.get("optimizer_backend_requested", self.config.optimizer_backend))
        resolved_backend = str(adapter_diagnostics.get("optimizer_backend_resolved", self.config.optimizer_backend))
        return {
            "optimizer_backend": resolved_backend,
            "optimizer_backend_requested": requested_backend,
            "optimizer_strategy": self.config.optimizer_strategy,
            "acquisition_strategy": self.config.acquisition_strategy,
            "candidate_generator": self.config.candidate_generator,
            "optimizer_diagnostics": optimizer_diagnostics,
            "optimizer_adapter_diagnostics": adapter_diagnostics,
            "backend_capabilities": dict(adapter_diagnostics.get("backend_capabilities") or {}),
            "optimizer_trace": dict(optimizer_diagnostics.get("trace") or {}),
            "request_contract": dict(adapter_diagnostics.get("request_contract") or {}),
            "response_contract": dict(adapter_diagnostics.get("response_contract") or {}),
            "search_diagnostics": dict(adapter_diagnostics.get("search_diagnostics") or {}),
            "objective_summary": dict(objective_summary or {}) if objective_summary else None,
        }

    def _build_objective_summary(self, prediction: Any, chosen_index: Optional[int] = None) -> Dict[str, Any]:
        return build_objective_summary(self.config, prediction, chosen_index=chosen_index)

    def _constraint_margin_min(self, values: List[float]) -> Optional[float]:
        if not self.config.constraints:
            return None
        variable_map = self.config.vector_to_map(values)
        margins: List[float] = []
        for constraint in self.config.constraints:
            value = constraint.evaluate(variable_map)
            if constraint.lower_bound is not None:
                margins.append(float(value - constraint.lower_bound))
            if constraint.upper_bound is not None:
                margins.append(float(constraint.upper_bound - value))
        if not margins:
            return None
        return float(min(margins))

    def _build_candidate_risk(
        self,
        selected_prediction: Any,
        selected_acquisition: Any,
        chosen_index: int,
        values: List[float],
    ) -> Dict[str, Any]:
        diagnostics = selected_acquisition.diagnostics or {}
        uncertainty = float(selected_prediction.std[chosen_index])
        target_hit_probability = float(diagnostics.get("target_hit_probability", np.zeros(1))[chosen_index])
        expected_target_gap = float(diagnostics.get("expected_target_gap", np.zeros(1))[chosen_index])
        novelty = float(diagnostics.get("nearest_train_distance", np.zeros(1))[chosen_index]) if "nearest_train_distance" in diagnostics else None
        epistemic = float(diagnostics.get("epistemic_std", np.zeros(1))[chosen_index]) if "epistemic_std" in diagnostics else None
        aleatoric = float(diagnostics.get("aleatoric_std", np.zeros(1))[chosen_index]) if "aleatoric_std" in diagnostics else None
        constraint_margin_min = self._constraint_margin_min(values)
        risk_flags: List[str] = []
        if target_hit_probability < 0.2:
            risk_flags.append("low_hit_probability")
        if novelty is not None and novelty > 0.85:
            risk_flags.append("extrapolation")
        if constraint_margin_min is not None and constraint_margin_min < 0.12:
            risk_flags.append("near_constraint")
        if uncertainty > max(self.config.tolerance, 1e-6):
            risk_flags.append("high_uncertainty")
        if target_hit_probability >= 0.65 and expected_target_gap <= self.config.tolerance:
            selection_role = "exploit"
        elif novelty is not None and novelty > 0.65:
            selection_role = "explore"
        else:
            selection_role = "balanced"
        return {
            "selection_role": selection_role,
            "target_hit_probability": target_hit_probability,
            "expected_target_gap": expected_target_gap,
            "novelty_to_history": novelty,
            "constraint_margin_min": constraint_margin_min,
            "risk_flags": risk_flags,
            "uncertainty_components": {
                "epistemic_std": epistemic,
                "aleatoric_std": aleatoric,
            },
        }

    def _augment_search_diagnostics(
        self,
        optimizer_summary: Dict[str, Any],
        proposals: List[CandidateProposal],
    ) -> None:
        diagnostics = dict(optimizer_summary.get("search_diagnostics") or {})
        optimizer_diagnostics = dict(optimizer_summary.get("optimizer_diagnostics") or {})
        if not proposals:
            optimizer_summary["search_diagnostics"] = diagnostics
            return

        hit_probabilities: List[float] = []
        expected_gaps: List[float] = []
        novelties: List[float] = []
        constraint_margins: List[float] = []
        epistemic_values: List[float] = []
        aleatoric_values: List[float] = []
        uncertainties: List[float] = []
        role_counts: Dict[str, int] = {}
        risk_flag_counts: Dict[str, int] = {}

        for proposal in proposals:
            metadata = dict(proposal.metadata or {})
            risk = dict(metadata.get("candidate_risk") or {})
            components = dict(metadata.get("uncertainty_components") or {})
            if metadata.get("target_hit_probability") is not None:
                hit_probabilities.append(float(metadata["target_hit_probability"]))
            if metadata.get("expected_target_gap") is not None:
                expected_gaps.append(float(metadata["expected_target_gap"]))
            if proposal.uncertainty is not None:
                uncertainties.append(float(proposal.uncertainty))
            if risk.get("novelty_to_history") is not None:
                novelties.append(float(risk["novelty_to_history"]))
            if risk.get("constraint_margin_min") is not None:
                constraint_margins.append(float(risk["constraint_margin_min"]))
            if components.get("epistemic_std") is not None:
                epistemic_values.append(float(components["epistemic_std"]))
            if components.get("aleatoric_std") is not None:
                aleatoric_values.append(float(components["aleatoric_std"]))
            role = str(risk.get("selection_role") or "balanced")
            role_counts[role] = role_counts.get(role, 0) + 1
            for item in risk.get("risk_flags") or []:
                flag = str(item)
                risk_flag_counts[flag] = risk_flag_counts.get(flag, 0) + 1

        selected_count = len(proposals)
        mean_hit = float(np.mean(hit_probabilities)) if hit_probabilities else None
        mean_gap = float(np.mean(expected_gaps)) if expected_gaps else None
        mean_novelty = float(np.mean(novelties)) if novelties else None
        max_novelty = float(np.max(novelties)) if novelties else None
        min_diversity = None
        mean_diversity = None
        if len(proposals) >= 2:
            points = np.asarray([proposal.x for proposal in proposals], dtype=float)
            pairwise = np.linalg.norm(points[:, None, :] - points[None, :, :], axis=2)
            upper = pairwise[np.triu_indices(len(points), k=1)]
            if len(upper):
                span = np.maximum(self.bounds[:, 1] - self.bounds[:, 0], 1e-8)
                scale = float(np.sqrt(float(np.sum(span ** 2))))
                normalized = upper / max(scale, 1e-8)
                mean_diversity = float(np.mean(normalized))
                min_diversity = float(np.min(normalized))

        high_uncertainty_threshold = max(float(self.config.tolerance), 1e-6)
        high_epistemic_threshold = max(0.6 * float(self.config.tolerance), 1e-6)
        low_hit_probability_count = int(np.sum(np.asarray(hit_probabilities, dtype=float) < 0.3)) if hit_probabilities else 0
        high_uncertainty_count = int(np.sum(np.asarray(uncertainties, dtype=float) > high_uncertainty_threshold)) if uncertainties else 0
        high_epistemic_count = int(np.sum(np.asarray(epistemic_values, dtype=float) > high_epistemic_threshold)) if epistemic_values else 0
        far_from_train_count = int(np.sum(np.asarray(novelties, dtype=float) > 0.65)) if novelties else 0

        if role_counts.get("explore", 0) >= max(2, selected_count - 1):
            search_mode = "explore_heavy"
        elif role_counts.get("exploit", 0) >= max(2, selected_count - 1):
            search_mode = "exploit_heavy"
        else:
            search_mode = "balanced"

        unique_role_count = len([count for count in role_counts.values() if count > 0])
        role_targets = {
            str(role): int(count)
            for role, count in dict(optimizer_diagnostics.get("role_targets") or {}).items()
            if int(count) > 0
        }
        role_target_profile = str(optimizer_diagnostics.get("role_target_profile") or "balanced")
        role_target_profile_reason = str(optimizer_diagnostics.get("role_target_profile_reason") or "")
        available_role_counts = {
            str(role): int(count)
            for role, count in dict(optimizer_diagnostics.get("available_role_counts") or {}).items()
            if int(count) > 0
        }
        role_balance_gap = {
            role: int(role_targets.get(role, 0) - role_counts.get(role, 0))
            for role in role_targets
            if int(role_targets.get(role, 0) - role_counts.get(role, 0)) > 0
        }
        missing_roles = sorted(role_balance_gap)
        if unique_role_count <= 1:
            role_balance_status = "monolithic"
        elif unique_role_count == 2:
            role_balance_status = "mixed"
        else:
            role_balance_status = "well_balanced"

        batch_quality = "strong"
        degeneration_flags = [str(item) for item in diagnostics.get("degeneration_flags") or []]
        if min_diversity is not None and min_diversity < 0.08:
            degeneration_flags.append("low_diversity_batch")
        if mean_novelty is not None and mean_novelty > 0.82:
            degeneration_flags.append("over_extrapolated_batch")
        if mean_hit is not None and mean_hit < 0.22:
            degeneration_flags.append("low_confidence_batch")
        if search_mode == "exploit_heavy" and (min_diversity is not None and min_diversity < 0.12):
            degeneration_flags.append("over_greedy_batch")
        degeneration_flags = sorted(set(degeneration_flags))

        if any(flag in degeneration_flags for flag in ["no_selectable_candidates", "over_extrapolated_batch", "low_confidence_batch"]):
            batch_quality = "fragile"
        elif any(flag in degeneration_flags for flag in ["low_diversity_batch", "over_greedy_batch", "insufficient_selected_candidates"]):
            batch_quality = "acceptable"

        if batch_quality == "fragile":
            recommended_action = "fallback_to_bootstrap_or_manual_review"
        elif "over_greedy_batch" in degeneration_flags or search_mode == "exploit_heavy":
            recommended_action = "increase_exploration_or_batch_diversity"
        elif "low_diversity_batch" in degeneration_flags:
            recommended_action = "increase_exploration_or_batch_diversity"
        elif "over_extrapolated_batch" in degeneration_flags:
            recommended_action = "increase_candidate_pool"
        else:
            recommended_action = str(diagnostics.get("recommended_action") or "continue_current_strategy")

        diagnostics.update(
            {
                "search_mode": search_mode,
                "batch_quality": batch_quality,
                "role_balance_status": role_balance_status,
                "role_target_profile": role_target_profile,
                "role_target_profile_reason": role_target_profile_reason,
                "role_targets": role_targets,
                "role_balance_gap": role_balance_gap,
                "missing_roles": missing_roles,
                "available_role_counts": available_role_counts,
                "selected_role_counts": role_counts,
                "selected_risk_flag_counts": risk_flag_counts,
                "selected_mean_novelty": mean_novelty,
                "selected_max_novelty": max_novelty,
                "selected_diversity_mean": mean_diversity,
                "selected_diversity_min": min_diversity,
                "selected_high_uncertainty_count": high_uncertainty_count,
                "selected_high_epistemic_count": high_epistemic_count,
                "selected_far_from_train_count": far_from_train_count,
                "selected_low_hit_probability_count": low_hit_probability_count,
                "selected_mean_target_hit_probability": mean_hit,
                "selected_mean_expected_target_gap": mean_gap,
                "degeneration_flags": degeneration_flags,
                "recommended_action": recommended_action,
            }
        )
        optimizer_summary["search_diagnostics"] = diagnostics

    def plan_batch(
        self,
        task_id: str,
        run_id: str,
        iteration_index: int,
        ensemble: ModelEnsemble,
        history: List[CompletedExperiment],
        rng: np.random.Generator,
        preview: bool = False,
    ) -> Dict[str, Any]:
        artifacts = self.adapter.plan(self.config, ensemble, history, self.bounds, rng)
        selection = artifacts.selection
        chosen_indices = list(selection.indices)
        selected_candidates = artifacts.candidates
        selected_prediction = artifacts.prediction
        selected_acquisition = artifacts.acquisition_result
        base_scores = selected_acquisition.scores
        optimizer_objective_summary = self._build_objective_summary(selected_prediction)
        optimizer_summary = self._build_optimizer_summary(artifacts, objective_summary=optimizer_objective_summary)

        proposals: List[CandidateProposal] = []
        proposal_prefix = "preview" if preview else "proposal"
        for candidate_index, chosen_index in enumerate(chosen_indices):
            values = [float(value) for value in selected_candidates[chosen_index].tolist()]
            candidate_risk = self._build_candidate_risk(
                selected_prediction=selected_prediction,
                selected_acquisition=selected_acquisition,
                chosen_index=chosen_index,
                values=values,
            )
            proposal_objective_summary = self._build_objective_summary(selected_prediction, chosen_index=chosen_index)
            proposals.append(
                CandidateProposal(
                    proposal_id=f"{proposal_prefix}-{uuid.uuid4()}",
                    task_id=task_id,
                    run_id=run_id,
                    iteration_index=iteration_index,
                    candidate_index=candidate_index,
                    x=values,
                    predicted_y=float(selected_prediction.mean[chosen_index]),
                    uncertainty=float(selected_prediction.std[chosen_index]),
                    acquisition_score=float(base_scores[chosen_index]),
                    source_models=ensemble.rank_models_for_target(
                        candidate_index=chosen_index,
                        target_y=self.config.target_y,
                        prediction=selected_prediction,
                    ),
                    metadata={
                        "optimizer_backend": optimizer_summary["optimizer_backend"],
                        "optimizer_backend_requested": optimizer_summary["optimizer_backend_requested"],
                        "acquisition_strategy": self.config.acquisition_strategy,
                        "candidate_generator": self.config.candidate_generator,
                        "optimizer_strategy": self.config.optimizer_strategy,
                        "target_gap": float(np.abs(selected_prediction.mean[chosen_index] - self.config.target_y)),
                        "expected_target_gap": float(
                            selected_acquisition.diagnostics.get("expected_target_gap", np.zeros(len(selected_candidates)))[chosen_index]
                        ),
                        "target_hit_probability": float(
                            selected_acquisition.diagnostics.get("target_hit_probability", np.zeros(len(selected_candidates)))[chosen_index]
                        ),
                        "objective_scores": dict(proposal_objective_summary.get("aggregate") or {}),
                        "objective_diagnostics": proposal_objective_summary,
                        "uncertainty": float(selected_prediction.std[chosen_index]),
                        "uncertainty_components": candidate_risk["uncertainty_components"],
                        "candidate_risk": candidate_risk,
                        "acquisition_components": {
                            key: float(values[chosen_index])
                            for key, values in selected_acquisition.diagnostics.items()
                        },
                        "optimizer_diagnostics": optimizer_summary["optimizer_diagnostics"],
                        "optimizer_adapter_diagnostics": optimizer_summary["optimizer_adapter_diagnostics"],
                        "search_diagnostics": optimizer_summary["search_diagnostics"],
                        "constraint_violations": {},
                        "preview": preview,
                    },
                )
            )
        self._augment_search_diagnostics(optimizer_summary, proposals)
        return {"proposals": proposals, "optimizer_summary": optimizer_summary}

    def propose(
        self,
        task_id: str,
        run_id: str,
        iteration_index: int,
        ensemble: ModelEnsemble,
        history: List[CompletedExperiment],
        rng: np.random.Generator,
    ) -> List[CandidateProposal]:
        return self.plan_batch(
            task_id=task_id,
            run_id=run_id,
            iteration_index=iteration_index,
            ensemble=ensemble,
            history=history,
            rng=rng,
            preview=False,
        )["proposals"]
