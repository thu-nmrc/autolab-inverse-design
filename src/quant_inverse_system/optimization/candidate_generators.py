from __future__ import annotations

from typing import List

import numpy as np

from quant_inverse_system.config import TaskConfig
from quant_inverse_system.core.types import CompletedExperiment
from quant_inverse_system.optimization.sampling import generate_candidate_pool, sample_task_space


class BaseCandidateGenerator:
    name = "base"

    def generate(
        self,
        config: TaskConfig,
        history: List[CompletedExperiment],
        rng: np.random.Generator,
    ) -> np.ndarray:
        raise NotImplementedError


class GlobalCandidateGenerator(BaseCandidateGenerator):
    name = "global"

    def generate(
        self,
        config: TaskConfig,
        history: List[CompletedExperiment],
        rng: np.random.Generator,
    ) -> np.ndarray:
        del history
        return sample_task_space(config, config.candidate_pool_size, rng)


class HybridCandidateGenerator(BaseCandidateGenerator):
    name = "hybrid"

    def generate(
        self,
        config: TaskConfig,
        history: List[CompletedExperiment],
        rng: np.random.Generator,
    ) -> np.ndarray:
        return generate_candidate_pool(config, history, rng)


def build_candidate_generator(name: str) -> BaseCandidateGenerator:
    registry = {
        GlobalCandidateGenerator.name: GlobalCandidateGenerator,
        HybridCandidateGenerator.name: HybridCandidateGenerator,
    }
    if name not in registry:
        raise ValueError("unsupported candidate generator: %s" % name)
    return registry[name]()
