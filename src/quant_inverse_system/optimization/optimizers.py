from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence

import numpy as np

from quant_inverse_system.config import TaskConfig
from quant_inverse_system.modeling.ensemble import EnsemblePrediction, ModelEnsemble
from quant_inverse_system.optimization.acquisition import AcquisitionResult, BaseAcquisitionFunction
from quant_inverse_system.optimization.sampling import normalized_min_distance


@dataclass
class OptimizerSelection:
    indices: List[int]
    candidates: np.ndarray
    prediction: EnsemblePrediction
    acquisition_result: AcquisitionResult
    diagnostics: Dict[str, object]


class BaseBatchOptimizer:
    name = "base"

    def optimize(
        self,
        config: TaskConfig,
        candidates: np.ndarray,
        prediction: EnsemblePrediction,
        acquisition_result: AcquisitionResult,
        ensemble: ModelEnsemble,
        acquisition: BaseAcquisitionFunction,
        chosen_bounds: np.ndarray,
        rng: np.random.Generator,
        ) -> OptimizerSelection:
        raise NotImplementedError


def _diagnostic_values(diagnostics: Dict[str, object], name: str) -> np.ndarray:
    values = np.asarray(diagnostics.get(name, []), dtype=float)
    if values.ndim == 0:
        values = values.reshape(1)
    return values


def _selection_summary(acquisition_result: AcquisitionResult, selected_indices: Sequence[int]) -> Dict[str, object]:
    if not selected_indices:
        return {}

    diagnostics = acquisition_result.diagnostics or {}
    summary: Dict[str, object] = {}

    target_gap = _diagnostic_values(diagnostics, "target_gap")
    expected_gap = _diagnostic_values(diagnostics, "expected_target_gap")
    hit_probability = _diagnostic_values(diagnostics, "target_hit_probability")
    uncertainty = _diagnostic_values(diagnostics, "uncertainty")
    chosen = np.asarray(list(selected_indices), dtype=int)

    if len(target_gap):
        selected_gaps = target_gap[chosen]
        summary["selected_mean_target_gap"] = float(np.mean(selected_gaps))
        summary["selected_best_target_gap"] = float(np.min(selected_gaps))
    if len(expected_gap):
        selected_expected = expected_gap[chosen]
        summary["selected_mean_expected_target_gap"] = float(np.mean(selected_expected))
        summary["selected_best_expected_target_gap"] = float(np.min(selected_expected))
    if len(hit_probability):
        selected_hit = hit_probability[chosen]
        summary["selected_mean_target_hit_probability"] = float(np.mean(selected_hit))
        summary["selected_best_target_hit_probability"] = float(np.max(selected_hit))
        summary["selected_risk_band_counts"] = {
            "high_confidence": int(np.sum(selected_hit >= 0.65)),
            "medium_confidence": int(np.sum((selected_hit >= 0.3) & (selected_hit < 0.65))),
            "low_confidence": int(np.sum(selected_hit < 0.3)),
        }
    if len(uncertainty):
        selected_uncertainty = uncertainty[chosen]
        summary["selected_mean_uncertainty"] = float(np.mean(selected_uncertainty))
        summary["selected_max_uncertainty"] = float(np.max(selected_uncertainty))
    return summary


def _batch_efficiency_summary(
    config: TaskConfig,
    acquisition_result: AcquisitionResult,
    selected_indices: Sequence[int],
) -> Dict[str, object]:
    if not selected_indices:
        return {
            "batch_efficiency_score": 0.0,
            "batch_efficiency_status": "fragile",
            "batch_efficiency_reason": "no selected candidates",
        }

    diagnostics = acquisition_result.diagnostics or {}
    hit_probability = _diagnostic_values(diagnostics, "target_hit_probability")
    expected_gap = _diagnostic_values(diagnostics, "expected_target_gap")
    novelty = _diagnostic_values(diagnostics, "nearest_train_distance")
    uncertainty = _diagnostic_values(diagnostics, "uncertainty")
    chosen = np.asarray(list(selected_indices), dtype=int)

    selected_hit = hit_probability[chosen] if len(hit_probability) else np.asarray([], dtype=float)
    selected_gap = expected_gap[chosen] if len(expected_gap) else np.asarray([], dtype=float)
    selected_novelty = novelty[chosen] if len(novelty) else np.asarray([], dtype=float)
    selected_uncertainty = uncertainty[chosen] if len(uncertainty) else np.asarray([], dtype=float)

    hit_component = float(np.mean(selected_hit)) if len(selected_hit) else 0.0
    gap_component = 0.0
    if len(selected_gap):
        gap_component = float(np.mean(np.clip(1.0 - (selected_gap / max(config.tolerance, 1e-6)), 0.0, 1.0)))
    novelty_component = float(np.mean(np.clip(selected_novelty, 0.0, 1.0))) if len(selected_novelty) else 0.0
    uncertainty_component = 0.0
    if len(selected_uncertainty):
        uncertainty_component = float(
            np.mean(np.clip(1.0 - (selected_uncertainty / max(config.tolerance, 1e-6)), 0.0, 1.0))
        )

    score = (
        0.42 * hit_component
        + 0.28 * gap_component
        + 0.18 * novelty_component
        + 0.12 * uncertainty_component
    )
    score = float(np.clip(score, 0.0, 1.0))
    if score >= 0.68:
        status = "strong"
    elif score >= 0.42:
        status = "acceptable"
    else:
        status = "fragile"
    return {
        "batch_efficiency_score": score,
        "batch_efficiency_status": status,
        "batch_efficiency_reason": "weighted blend of target hit probability, expected gap, novelty, and uncertainty",
    }


def _candidate_role(config: TaskConfig, diagnostics: Dict[str, object], index: int) -> str:
    hit_probability = _diagnostic_values(diagnostics, "target_hit_probability")
    expected_gap = _diagnostic_values(diagnostics, "expected_target_gap")
    novelty = _diagnostic_values(diagnostics, "nearest_train_distance")
    if len(hit_probability) and len(expected_gap):
        if float(hit_probability[index]) >= 0.65 and float(expected_gap[index]) <= config.tolerance:
            return "exploit"
    if len(novelty) and float(novelty[index]) > 0.65:
        return "explore"
    return "balanced"


def _role_target_profile(
    config: TaskConfig,
    diagnostics: Dict[str, object],
    available_roles: Sequence[str],
) -> Dict[str, object]:
    unique_roles = {role for role in available_roles if role}
    if not unique_roles or config.batch_size <= 0:
        return {
            "profile": "balanced",
            "reason": "no role-specific candidates available",
            "targets": {},
        }

    hit_probability = _diagnostic_values(diagnostics, "target_hit_probability")
    expected_gap = _diagnostic_values(diagnostics, "expected_target_gap")
    high_confidence_ratio = (
        float(np.mean(hit_probability >= 0.65))
        if len(hit_probability)
        else 0.0
    )
    low_confidence_ratio = (
        float(np.mean(hit_probability < 0.25))
        if len(hit_probability)
        else 0.0
    )
    on_target_ratio = (
        float(np.mean(expected_gap <= max(config.tolerance, 1e-6)))
        if len(expected_gap)
        else 0.0
    )

    ordered_roles = [role for role in ("exploit", "balanced", "explore") if role in unique_roles]
    targets = {role: 0 for role in ordered_roles}
    remaining = int(config.batch_size)

    if high_confidence_ratio >= 0.45 or on_target_ratio >= 0.35:
        profile = "exploit_bias"
        reason = "candidate pool already contains a meaningful share of target-hitting options"
        if "exploit" in targets:
            exploit_target = min(remaining, 2 if config.batch_size >= 3 else 1)
            targets["exploit"] = exploit_target
            remaining -= exploit_target
        if "balanced" in targets and remaining > 0:
            targets["balanced"] += 1
            remaining -= 1
        if "explore" in targets and remaining > 0:
            targets["explore"] += 1
            remaining -= 1
    elif low_confidence_ratio >= 0.55:
        profile = "exploration_push"
        reason = "candidate pool is still low-confidence, so the batch should reserve more exploration capacity"
        if "explore" in targets:
            explore_target = min(remaining, 2 if config.batch_size >= 3 else 1)
            targets["explore"] = explore_target
            remaining -= explore_target
        if "balanced" in targets and remaining > 0:
            targets["balanced"] += 1
            remaining -= 1
        if "exploit" in targets and remaining > 0:
            targets["exploit"] += 1
            remaining -= 1
    else:
        profile = "balanced"
        reason = "candidate pool mixes target-seeking and exploratory signals, so keep the batch composition balanced"
        if "exploit" in targets:
            targets["exploit"] = 1
            remaining -= 1
        if "explore" in targets and remaining > 0:
            targets["explore"] = 1
            remaining -= 1
        if "balanced" in targets and remaining > 0:
            targets["balanced"] += remaining
            remaining = 0

    if remaining > 0:
        for role in ordered_roles:
            if remaining <= 0:
                break
            targets[role] += 1
            remaining -= 1

    targets = {role: count for role, count in targets.items() if count > 0}
    if len(targets) == 1 and config.batch_size > 1 and "balanced" in unique_roles and "balanced" not in targets:
        lone_role = next(iter(targets))
        targets[lone_role] = max(1, targets[lone_role] - 1)
        targets["balanced"] = 1

    return {
        "profile": profile,
        "reason": reason,
        "targets": targets,
        "high_confidence_ratio": high_confidence_ratio,
        "low_confidence_ratio": low_confidence_ratio,
        "on_target_ratio": on_target_ratio,
    }


def _role_targets(
    config: TaskConfig,
    diagnostics: Dict[str, object],
    available_roles: Sequence[str],
) -> Dict[str, int]:
    return dict(_role_target_profile(config, diagnostics, available_roles).get("targets") or {})


def _legacy_role_targets(batch_size: int, available_roles: Sequence[str]) -> Dict[str, int]:
    ordered_roles = [role for role in ("exploit", "balanced", "explore") if role in set(available_roles)]
    if batch_size <= 0 or not ordered_roles:
        return {}
    if len(ordered_roles) == 1:
        return {ordered_roles[0]: int(batch_size)}

    targets = {role: 0 for role in ordered_roles}
    remaining = int(batch_size)
    if "exploit" in targets:
        targets["exploit"] = 1
        remaining -= 1
    if "explore" in targets and remaining > 0:
        targets["explore"] = 1
        remaining -= 1
    if "balanced" in targets and remaining > 0:
        targets["balanced"] += remaining
        remaining = 0
    if remaining > 0:
        for role in ordered_roles:
            if remaining <= 0:
                break
            targets[role] += 1
            remaining -= 1
    return {role: count for role, count in targets.items() if count > 0}


def _candidate_selection_score(
    config: TaskConfig,
    acquisition_result: AcquisitionResult,
    index: int,
    chosen_points: np.ndarray,
    candidates: np.ndarray,
    chosen_bounds: np.ndarray,
    chosen_roles: Optional[Sequence[str]] = None,
    available_roles: Optional[Sequence[str]] = None,
) -> float:
    diagnostics = acquisition_result.diagnostics or {}
    base_score = float(np.asarray(acquisition_result.scores, dtype=float)[index])
    diversity = normalized_min_distance(candidates[index], chosen_points, chosen_bounds)
    hit_probability = _diagnostic_values(diagnostics, "target_hit_probability")
    expected_gap = _diagnostic_values(diagnostics, "expected_target_gap")
    novelty = _diagnostic_values(diagnostics, "nearest_train_distance")
    epistemic = _diagnostic_values(diagnostics, "epistemic_std")

    score = base_score + config.diversity_weight * diversity
    if len(chosen_points) > 0 and diversity < 1e-6:
        score -= 1e6
    if len(hit_probability):
        score += 0.15 * float(hit_probability[index])
    if len(expected_gap):
        score -= 0.08 * float(expected_gap[index] / max(config.tolerance, 1e-6))
    if len(novelty):
        novelty_value = float(novelty[index])
        score += config.exploration_weight * 0.12 * novelty_value
        if novelty_value > 0.95:
            score -= 0.18
    if len(epistemic):
        score += config.exploration_weight * 0.1 * float(epistemic[index] / max(config.tolerance, 1e-6))
    if len(hit_probability) and float(hit_probability[index]) < 0.12:
        score -= 0.2
    candidate_role = _candidate_role(config, diagnostics, index)
    if chosen_roles is not None and available_roles:
        chosen_role_set = set(chosen_roles)
        available_role_set = set(available_roles)
        missing_roles = [role for role in available_role_set if role not in chosen_role_set]
        role_targets = _role_targets(config, diagnostics, available_roles)
        current_role_count = int(sum(1 for role in chosen_roles if role == candidate_role))
        target_role_count = int(role_targets.get(candidate_role, 0))
        if missing_roles and candidate_role in missing_roles:
            score += 0.12
        if target_role_count > 0 and current_role_count < target_role_count:
            score += 0.08 + 0.03 * float(target_role_count - current_role_count)
        elif target_role_count > 0 and current_role_count >= target_role_count:
            score -= 0.04 * float(current_role_count - target_role_count + 1)
        if chosen_roles and len(set(chosen_roles)) == 1 and candidate_role == chosen_roles[0]:
            score -= 0.08
    return score


def build_search_diagnostics(
    generated_candidate_count: int,
    feasible_candidate_count: int,
    selected_count: int,
    batch_size: int,
    extra: Optional[Dict[str, object]] = None,
) -> Dict[str, object]:
    feasible_ratio = (
        float(feasible_candidate_count / generated_candidate_count)
        if generated_candidate_count > 0
        else 0.0
    )
    selection_ratio = (
        float(selected_count / feasible_candidate_count)
        if feasible_candidate_count > 0
        else 0.0
    )
    health_status = "healthy"
    degeneration_flags: List[str] = []
    if generated_candidate_count == 0 or feasible_candidate_count == 0 or selected_count == 0:
        health_status = "failed"
        degeneration_flags.append("no_selectable_candidates")
    elif feasible_ratio < 0.1:
        health_status = "constraint_bottleneck"
        degeneration_flags.append("low_feasible_ratio")
    elif selected_count < batch_size:
        health_status = "selection_limited"
        degeneration_flags.append("insufficient_selected_candidates")
    elif generated_candidate_count < max(batch_size * 3, 12):
        health_status = "thin_pool"
        degeneration_flags.append("low_candidate_pool")

    diagnostics: Dict[str, object] = {
        "generated_candidate_count": int(generated_candidate_count),
        "feasible_candidate_count": int(feasible_candidate_count),
        "infeasible_candidate_count": int(max(generated_candidate_count - feasible_candidate_count, 0)),
        "selected_count": int(selected_count),
        "feasible_ratio": feasible_ratio,
        "selection_ratio": selection_ratio,
        "health_status": health_status,
        "degeneration_flags": degeneration_flags,
        "recommended_action": {
            "healthy": "continue_current_strategy",
            "thin_pool": "increase_candidate_pool",
            "constraint_bottleneck": "inspect_constraints_or_expand_domain",
            "selection_limited": "increase_exploration_or_batch_diversity",
            "failed": "fallback_to_bootstrap_or_manual_review",
        }[health_status],
    }
    if extra:
        diagnostics.update(extra)
    return diagnostics


class RankedPoolBatchOptimizer(BaseBatchOptimizer):
    name = "ranked_pool"

    def optimize(
        self,
        config: TaskConfig,
        candidates: np.ndarray,
        prediction: EnsemblePrediction,
        acquisition_result: AcquisitionResult,
        ensemble: ModelEnsemble,
        acquisition: BaseAcquisitionFunction,
        chosen_bounds: np.ndarray,
        rng: np.random.Generator,
    ) -> OptimizerSelection:
        del ensemble, acquisition, rng
        chosen_indices: List[int] = []
        chosen_roles: List[str] = []
        chosen_points = np.empty((0, config.dimension), dtype=float)
        diagnostics = acquisition_result.diagnostics or {}
        available_roles = [
            _candidate_role(config, diagnostics, index)
            for index in range(len(candidates))
        ]
        role_target_profile = _role_target_profile(config, diagnostics, available_roles)
        role_targets = dict(role_target_profile.get("targets") or {})
        available_role_counts = {
            role: int(sum(1 for item in available_roles if item == role))
            for role in sorted(set(available_roles))
        }

        for _ in range(config.batch_size):
            best_index = None
            best_score = None
            for index in range(len(candidates)):
                if index in chosen_indices:
                    continue
                score = _candidate_selection_score(
                    config=config,
                    acquisition_result=acquisition_result,
                    index=index,
                    chosen_points=chosen_points,
                    candidates=candidates,
                    chosen_bounds=chosen_bounds,
                    chosen_roles=chosen_roles,
                    available_roles=available_roles,
                )
                if best_score is None or score > best_score:
                    best_score = score
                    best_index = index
            if best_index is None:
                break
            chosen_indices.append(best_index)
            chosen_roles.append(available_roles[best_index])
            chosen_points = np.vstack([chosen_points, candidates[best_index]])

        return OptimizerSelection(
            indices=chosen_indices,
            candidates=candidates,
            prediction=prediction,
            acquisition_result=acquisition_result,
            diagnostics={
                "optimizer_strategy": self.name,
                "candidate_count": int(len(candidates)),
                "selected_count": int(len(chosen_indices)),
                "selected_indices": [int(index) for index in chosen_indices],
                "selected_roles": chosen_roles,
                "available_role_counts": available_role_counts,
                "role_target_profile": str(role_target_profile.get("profile") or "balanced"),
                "role_target_profile_reason": str(role_target_profile.get("reason") or ""),
                "role_target_high_confidence_ratio": float(role_target_profile.get("high_confidence_ratio") or 0.0),
                "role_target_low_confidence_ratio": float(role_target_profile.get("low_confidence_ratio") or 0.0),
                "role_target_on_target_ratio": float(role_target_profile.get("on_target_ratio") or 0.0),
                "role_targets": role_targets,
                **_batch_efficiency_summary(config, acquisition_result, chosen_indices),
                "selection_summary": _selection_summary(acquisition_result, chosen_indices),
            },
        )


class AdaptiveBOBatchOptimizer(BaseBatchOptimizer):
    name = "adaptive_bo"

    def _coerce_rows(self, config: TaskConfig, rows: np.ndarray) -> np.ndarray:
        return np.asarray([config.clip_vector(row.tolist()) for row in rows], dtype=float)

    def _dedupe_rows(self, rows: np.ndarray) -> np.ndarray:
        if len(rows) == 0:
            return rows
        seen = set()
        ordered: List[np.ndarray] = []
        for row in rows:
            key = tuple(np.round(np.asarray(row, dtype=float), 8).tolist())
            if key in seen:
                continue
            seen.add(key)
            ordered.append(np.asarray(row, dtype=float))
        return np.asarray(ordered, dtype=float) if ordered else np.empty((0, rows.shape[1]), dtype=float)

    def optimize(
        self,
        config: TaskConfig,
        candidates: np.ndarray,
        prediction: EnsemblePrediction,
        acquisition_result: AcquisitionResult,
        ensemble: ModelEnsemble,
        acquisition: BaseAcquisitionFunction,
        chosen_bounds: np.ndarray,
        rng: np.random.Generator,
    ) -> OptimizerSelection:
        base_scores = np.asarray(acquisition_result.scores, dtype=float)
        top_seed_count = min(len(candidates), max(config.batch_size * 2, 6))
        seed_indices = np.argsort(base_scores)[-top_seed_count:]
        lower = chosen_bounds[:, 0]
        upper = chosen_bounds[:, 1]
        span = np.maximum(upper - lower, 1e-8)
        local_scale = span * max(0.04, min(0.18, 0.06 + config.exploration_weight * 0.2))
        local_rounds = max(2, min(4, config.dimension + 1))
        branch_width = max(4, min(12, config.batch_size * 3))

        refined_rows: List[np.ndarray] = [candidates[index] for index in seed_indices.tolist()]
        local_eval_count = 0
        for seed_index in seed_indices.tolist():
            center = np.asarray(candidates[seed_index], dtype=float)
            best_point = center
            best_prediction = ensemble.predict(center.reshape(1, -1))
            best_result = acquisition.score(config, best_prediction, rng)
            best_score = float(best_result.scores[0])

            for step in range(local_rounds):
                noise = rng.normal(loc=0.0, scale=1.0 / float(step + 1), size=(branch_width, config.dimension))
                branch = best_point.reshape(1, -1) + noise * local_scale.reshape(1, -1)
                branch = np.clip(branch, lower.reshape(1, -1), upper.reshape(1, -1))
                branch = self._coerce_rows(config, branch)
                feasible = np.asarray([config.is_feasible(row.tolist()) for row in branch], dtype=bool)
                branch = branch[feasible]
                if len(branch) == 0:
                    continue
                local_eval_count += int(len(branch))
                branch_prediction = ensemble.predict(branch)
                branch_result = acquisition.score(config, branch_prediction, rng)
                branch_scores = np.asarray(branch_result.scores, dtype=float)
                local_best_index = int(np.argmax(branch_scores))
                local_best_score = float(branch_scores[local_best_index])
                if local_best_score >= best_score:
                    best_score = local_best_score
                    best_point = branch[local_best_index]
                    best_prediction = ensemble.predict(best_point.reshape(1, -1))
                    best_result = acquisition.score(config, best_prediction, rng)
                refined_rows.append(best_point)

        merged_candidates = self._dedupe_rows(np.vstack([candidates, np.asarray(refined_rows, dtype=float)]))
        merged_prediction = ensemble.predict(merged_candidates)
        merged_result = acquisition.score(config, merged_prediction, rng)
        ranked = RankedPoolBatchOptimizer().optimize(
            config=config,
            candidates=merged_candidates,
            prediction=merged_prediction,
            acquisition_result=merged_result,
            ensemble=ensemble,
            acquisition=acquisition,
            chosen_bounds=chosen_bounds,
            rng=rng,
        )
        ranked.diagnostics.update(
            {
                "optimizer_strategy": self.name,
                "seed_count": int(len(seed_indices)),
                "seed_indices": [int(index) for index in seed_indices.tolist()],
                "local_rounds": int(local_rounds),
                "branch_width": int(branch_width),
                "local_candidate_evaluations": int(local_eval_count),
                "merged_candidate_count": int(len(merged_candidates)),
                "refined_candidate_count": int(max(len(merged_candidates) - len(candidates), 0)),
                **_batch_efficiency_summary(config, merged_result, ranked.indices),
                "trace": {
                    "seed_indices": [int(index) for index in seed_indices.tolist()],
                    "selected_indices": [int(index) for index in ranked.indices],
                    "local_rounds": int(local_rounds),
                    "branch_width": int(branch_width),
                    "local_candidate_evaluations": int(local_eval_count),
                    "merged_candidate_count": int(len(merged_candidates)),
                    "refined_candidate_count": int(max(len(merged_candidates) - len(candidates), 0)),
                },
            }
        )
        return ranked


def build_batch_optimizer(name: str) -> BaseBatchOptimizer:
    registry = {
        RankedPoolBatchOptimizer.name: RankedPoolBatchOptimizer,
        AdaptiveBOBatchOptimizer.name: AdaptiveBOBatchOptimizer,
    }
    if name not in registry:
        raise ValueError("unsupported optimizer strategy: %s" % name)
    return registry[name]()
