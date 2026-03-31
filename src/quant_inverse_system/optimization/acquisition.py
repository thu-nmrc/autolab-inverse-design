from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Any, Dict, List, Optional

import numpy as np

from quant_inverse_system.config import TaskConfig
from quant_inverse_system.modeling.ensemble import EnsemblePrediction


@dataclass
class AcquisitionResult:
    scores: np.ndarray
    diagnostics: Dict[str, np.ndarray]


def normalize(values: np.ndarray) -> np.ndarray:
    values = np.asarray(values, dtype=float)
    scale = np.std(values)
    if scale < 1e-8:
        return np.zeros_like(values)
    return (values - np.mean(values)) / scale


def _normal_cdf(values: np.ndarray) -> np.ndarray:
    values = np.asarray(values, dtype=float)
    return 0.5 * (1.0 + np.vectorize(math.erf)(values / math.sqrt(2.0)))


def expected_absolute_gap(mean: np.ndarray, std: np.ndarray, target_y: float) -> np.ndarray:
    mean = np.asarray(mean, dtype=float)
    std = np.maximum(np.asarray(std, dtype=float), 1e-9)
    delta = np.abs(mean - float(target_y))
    z = delta / std
    return std * math.sqrt(2.0 / math.pi) * np.exp(-0.5 * z ** 2) + delta * (2.0 * _normal_cdf(z) - 1.0)


def target_hit_probability(mean: np.ndarray, std: np.ndarray, target_y: float, tolerance: float) -> np.ndarray:
    mean = np.asarray(mean, dtype=float)
    std = np.maximum(np.asarray(std, dtype=float), 1e-9)
    lower = (float(target_y) - float(tolerance) - mean) / std
    upper = (float(target_y) + float(tolerance) - mean) / std
    return np.clip(_normal_cdf(upper) - _normal_cdf(lower), 0.0, 1.0)


def _base_target_diagnostics(
    prediction: EnsemblePrediction,
    target_y: float,
    tolerance: float,
) -> Dict[str, np.ndarray]:
    target_gap = np.abs(prediction.mean - float(target_y))
    uncertainty = np.asarray(prediction.std, dtype=float)
    return {
        "target_gap": target_gap,
        "uncertainty": uncertainty,
        "expected_target_gap": expected_absolute_gap(prediction.mean, uncertainty, float(target_y)),
        "target_hit_probability": target_hit_probability(
            prediction.mean,
            uncertainty,
            float(target_y),
            float(tolerance),
        ),
    }


def build_objective_diagnostics(config: TaskConfig, prediction: EnsemblePrediction) -> Dict[str, Any]:
    primary = _base_target_diagnostics(prediction, config.target_y, config.tolerance)
    if prediction.components:
        for key in ("epistemic_std", "aleatoric_std", "nearest_train_distance", "local_std", "residual_std", "posterior_std"):
            if key in prediction.components:
                primary[key] = np.asarray(prediction.components[key], dtype=float)

    objective_specs = list(config.objectives or [])
    if not objective_specs:
        objective_specs = [
            {
                "name": "primary_target",
                "target_y": float(config.target_y),
                "tolerance": float(config.tolerance),
                "weight": 1.0,
            }
        ]
    else:
        objective_specs = [item.to_dict() for item in objective_specs]

    objectives: List[Dict[str, Any]] = []
    weights = np.asarray([float(item.get("weight", 1.0)) for item in objective_specs], dtype=float)
    if float(np.sum(weights)) <= 0.0:
        weights = np.ones(len(objective_specs), dtype=float)
    weights = weights / float(np.sum(weights))

    weighted_expected_gap = np.zeros_like(primary["expected_target_gap"], dtype=float)
    weighted_hit_probability = np.zeros_like(primary["target_hit_probability"], dtype=float)
    for weight, item in zip(weights, objective_specs):
        diagnostics = _base_target_diagnostics(
            prediction,
            target_y=float(item["target_y"]),
            tolerance=float(item["tolerance"]),
        )
        weighted_expected_gap += float(weight) * diagnostics["expected_target_gap"]
        weighted_hit_probability += float(weight) * diagnostics["target_hit_probability"]
        objectives.append(
            {
                "name": str(item["name"]),
                "target_y": float(item["target_y"]),
                "tolerance": float(item["tolerance"]),
                "weight": float(item.get("weight", 1.0)),
                **diagnostics,
            }
        )
    return {
        "primary": primary,
        "objectives": objectives,
        "objective_weighted_expected_target_gap": weighted_expected_gap,
        "objective_weighted_target_hit_probability": weighted_hit_probability,
    }


def build_objective_summary(
    config: TaskConfig,
    prediction: EnsemblePrediction,
    chosen_index: Optional[int] = None,
) -> Dict[str, Any]:
    diagnostics = build_objective_diagnostics(config, prediction)
    objective_items = diagnostics["objectives"]
    summary: Dict[str, Any] = {
        "mode": "multi_objective_shell" if config.objectives else "single_target",
        "objective_count": len(objective_items),
        "supports_multi_objective": bool(config.objectives),
        "objectives": [],
    }
    for item in objective_items:
        if chosen_index is None:
            summary["objectives"].append(
                {
                    "name": item["name"],
                    "target_y": item["target_y"],
                    "tolerance": item["tolerance"],
                    "weight": item["weight"],
                    "mean_target_gap": float(np.mean(item["target_gap"])),
                    "mean_expected_target_gap": float(np.mean(item["expected_target_gap"])),
                    "mean_target_hit_probability": float(np.mean(item["target_hit_probability"])),
                }
            )
        else:
            summary["objectives"].append(
                {
                    "name": item["name"],
                    "target_y": item["target_y"],
                    "tolerance": item["tolerance"],
                    "weight": item["weight"],
                    "target_gap": float(item["target_gap"][chosen_index]),
                    "expected_target_gap": float(item["expected_target_gap"][chosen_index]),
                    "target_hit_probability": float(item["target_hit_probability"][chosen_index]),
                }
            )
    weighted_gap = np.asarray(diagnostics["objective_weighted_expected_target_gap"], dtype=float)
    weighted_hit = np.asarray(diagnostics["objective_weighted_target_hit_probability"], dtype=float)
    if chosen_index is None:
        summary["aggregate"] = {
            "mean_expected_target_gap": float(np.mean(weighted_gap)),
            "mean_target_hit_probability": float(np.mean(weighted_hit)),
        }
    else:
        summary["aggregate"] = {
            "expected_target_gap": float(weighted_gap[chosen_index]),
            "target_hit_probability": float(weighted_hit[chosen_index]),
        }
    return summary


def build_target_diagnostics(config: TaskConfig, prediction: EnsemblePrediction) -> Dict[str, np.ndarray]:
    objective_diagnostics = build_objective_diagnostics(config, prediction)
    diagnostics = dict(objective_diagnostics["primary"])
    diagnostics["objective_weighted_expected_target_gap"] = np.asarray(
        objective_diagnostics["objective_weighted_expected_target_gap"],
        dtype=float,
    )
    diagnostics["objective_weighted_target_hit_probability"] = np.asarray(
        objective_diagnostics["objective_weighted_target_hit_probability"],
        dtype=float,
    )
    return diagnostics


class BaseAcquisitionFunction:
    name = "base"

    def score(
        self,
        config: TaskConfig,
        prediction: EnsemblePrediction,
        rng: np.random.Generator,
    ) -> AcquisitionResult:
        raise NotImplementedError


class GoalGapAcquisition(BaseAcquisitionFunction):
    name = "goal_gap"

    def score(
        self,
        config: TaskConfig,
        prediction: EnsemblePrediction,
        rng: np.random.Generator,
    ) -> AcquisitionResult:
        del rng
        diagnostics = build_target_diagnostics(config, prediction)
        target_gap = diagnostics["target_gap"]
        uncertainty = diagnostics["uncertainty"]
        scores = -normalize(target_gap) + config.exploration_weight * normalize(uncertainty)
        return AcquisitionResult(
            scores=scores,
            diagnostics=diagnostics,
        )


class GoalUCBAcquisition(BaseAcquisitionFunction):
    name = "goal_ucb"

    def score(
        self,
        config: TaskConfig,
        prediction: EnsemblePrediction,
        rng: np.random.Generator,
    ) -> AcquisitionResult:
        del rng
        diagnostics = build_target_diagnostics(config, prediction)
        target_gap = diagnostics["target_gap"]
        uncertainty = diagnostics["uncertainty"]
        optimistic_gap = np.maximum(target_gap - config.exploration_weight * uncertainty, 0.0)
        diagnostics["optimistic_gap"] = optimistic_gap
        scores = -normalize(optimistic_gap)
        return AcquisitionResult(
            scores=scores,
            diagnostics=diagnostics,
        )


class GoalProbabilityAcquisition(BaseAcquisitionFunction):
    name = "goal_pi"

    def score(
        self,
        config: TaskConfig,
        prediction: EnsemblePrediction,
        rng: np.random.Generator,
    ) -> AcquisitionResult:
        del rng
        diagnostics = build_target_diagnostics(config, prediction)
        hit_probability = diagnostics["target_hit_probability"]
        uncertainty = diagnostics["uncertainty"]
        scores = normalize(hit_probability) + 0.2 * config.exploration_weight * normalize(uncertainty)
        diagnostics["probability_priority"] = hit_probability
        return AcquisitionResult(
            scores=scores,
            diagnostics=diagnostics,
        )


class ThompsonGoalAcquisition(BaseAcquisitionFunction):
    name = "thompson_goal"

    def score(
        self,
        config: TaskConfig,
        prediction: EnsemblePrediction,
        rng: np.random.Generator,
    ) -> AcquisitionResult:
        sampled_y = rng.normal(prediction.mean, prediction.std)
        sampled_gap = np.abs(sampled_y - config.target_y)
        diagnostics = build_target_diagnostics(config, prediction)
        diagnostics["sampled_y"] = sampled_y
        diagnostics["sampled_gap"] = sampled_gap
        scores = -normalize(sampled_gap)
        return AcquisitionResult(
            scores=scores,
            diagnostics=diagnostics,
        )


def build_acquisition_function(name: str) -> BaseAcquisitionFunction:
    registry = {
        GoalGapAcquisition.name: GoalGapAcquisition,
        GoalUCBAcquisition.name: GoalUCBAcquisition,
        GoalProbabilityAcquisition.name: GoalProbabilityAcquisition,
        ThompsonGoalAcquisition.name: ThompsonGoalAcquisition,
    }
    if name not in registry:
        raise ValueError("unsupported acquisition strategy: %s" % name)
    return registry[name]()
