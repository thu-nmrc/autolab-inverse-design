from __future__ import annotations

from typing import List

import numpy as np

from quant_inverse_system.config import TaskConfig
from quant_inverse_system.core.types import CompletedExperiment


def latin_hypercube(n_samples: int, dimension: int, rng: np.random.Generator) -> np.ndarray:
    cut = np.linspace(0.0, 1.0, n_samples + 1)
    points = np.zeros((n_samples, dimension), dtype=float)
    for dim in range(dimension):
        lower = cut[:-1]
        upper = cut[1:]
        points[:, dim] = rng.uniform(lower, upper)
        rng.shuffle(points[:, dim])
    return points


def sample_task_space(config: TaskConfig, n_samples: int, rng: np.random.Generator) -> np.ndarray:
    if not config.constraints:
        units = latin_hypercube(n_samples, config.dimension, rng)
        return np.asarray([config.sample_from_unit(row.tolist()) for row in units], dtype=float)

    accepted: List[List[float]] = []
    attempts = 0
    max_attempts = max(2000, n_samples * 200)
    while len(accepted) < n_samples and attempts < max_attempts:
        batch_size = max(n_samples * 2, 32)
        units = latin_hypercube(batch_size, config.dimension, rng)
        for row in units:
            candidate = config.sample_from_unit(row.tolist())
            if config.is_feasible(candidate):
                accepted.append(candidate)
                if len(accepted) >= n_samples:
                    break
        attempts += batch_size

    if len(accepted) < n_samples:
        raise ValueError("unable to sample enough feasible points; relax constraints or increase bounds")
    return np.asarray(accepted[:n_samples], dtype=float)


def generate_candidate_pool(
    config: TaskConfig,
    history: List[CompletedExperiment],
    rng: np.random.Generator,
) -> np.ndarray:
    global_count = max(config.batch_size * 4, int(config.candidate_pool_size * 0.6))
    local_count = config.candidate_pool_size - global_count

    global_candidates = sample_task_space(config, global_count, rng)
    if not history or local_count <= 0:
        return global_candidates

    top_history = sorted(history, key=lambda item: item.error_to_target)[: min(5, len(history))]
    local_candidates = []
    attempts = 0
    max_attempts = max(local_count * 50, 500)
    while len(local_candidates) < local_count and attempts < max_attempts:
        anchor = np.asarray(top_history[attempts % len(top_history)].x, dtype=float)
        noise = rng.normal(0.0, 0.15, size=config.dimension)
        unit_anchor = []
        for dim, variable in enumerate(config.variables):
            span = variable.upper_bound - variable.lower_bound
            scaled = anchor[dim] + noise[dim] * span
            unit_anchor.append(variable.coerce(float(scaled)))
        if config.is_feasible(unit_anchor):
            local_candidates.append(unit_anchor)
        attempts += 1

    if local_candidates:
        local_candidates_array = np.asarray(local_candidates, dtype=float)
        return np.concatenate([global_candidates, local_candidates_array], axis=0)
    return global_candidates


def normalized_min_distance(candidate: np.ndarray, selected: np.ndarray, bounds: np.ndarray) -> float:
    if len(selected) == 0:
        return 1.0
    span = np.where(bounds[:, 1] - bounds[:, 0] < 1e-8, 1.0, bounds[:, 1] - bounds[:, 0])
    candidate_scaled = (candidate - bounds[:, 0]) / span
    selected_scaled = (selected - bounds[:, 0]) / span
    distances = np.linalg.norm(selected_scaled - candidate_scaled, axis=1)
    return float(np.min(distances))
