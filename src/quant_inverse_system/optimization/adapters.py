from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List

import numpy as np

from quant_inverse_system.config import TaskConfig
from quant_inverse_system.core.types import CompletedExperiment
from quant_inverse_system.modeling.ensemble import EnsemblePrediction, ModelEnsemble
from quant_inverse_system.optimization.acquisition import (
    AcquisitionResult,
    BaseAcquisitionFunction,
    build_acquisition_function,
    build_target_diagnostics,
    target_hit_probability,
)
from quant_inverse_system.optimization.candidate_generators import BaseCandidateGenerator, build_candidate_generator
from quant_inverse_system.optimization.optimizers import (
    BaseBatchOptimizer,
    OptimizerSelection,
    _selection_summary,
    build_search_diagnostics,
    build_batch_optimizer,
)
from quant_inverse_system.optimization.sampling import normalized_min_distance


@dataclass
class OptimizationArtifacts:
    adapter_name: str
    candidates: np.ndarray
    prediction: EnsemblePrediction
    acquisition_result: AcquisitionResult
    selection: OptimizerSelection
    diagnostics: Dict[str, object]


def _build_objective_contract(config: TaskConfig) -> Dict[str, object]:
    objective_count = max(1, len(config.objectives))
    return {
        "objective_mode": "multi_objective_shell" if config.objectives else "single_target",
        "objective_count": int(objective_count),
        "supports_multi_objective": False,
    }


class BaseOptimizerAdapter:
    name = "base"

    def capabilities(self) -> Dict[str, object]:
        return {
            "backend": self.name,
            "supports_batch": True,
            "supports_constraints": True,
            "supports_goal_target": True,
            "supports_multi_objective": False,
            "supports_external_backend": False,
            "requires_optional_dependency": False,
            "implementation_status": "available",
        }

    def describe(self, config: TaskConfig, history_size: int = 0) -> Dict[str, object]:
        return {
            "backend_requested": config.optimizer_backend,
            "backend_resolved": self.name,
            "optimizer_strategy": config.optimizer_strategy,
            "acquisition_strategy": config.acquisition_strategy,
            "candidate_generator": config.candidate_generator,
            "batch_size": int(config.batch_size),
            "candidate_pool_size": int(config.candidate_pool_size),
            "dimension": int(config.dimension),
            "constraint_count": int(len(config.constraints)),
            "history_size": int(history_size),
            "allow_fallback": bool(config.optimizer_backend_options.get("allow_fallback", True)),
            "objective_contract": _build_objective_contract(config),
            "capabilities": self.capabilities(),
        }

    def plan(
        self,
        config: TaskConfig,
        ensemble: ModelEnsemble,
        history: List[CompletedExperiment],
        bounds: np.ndarray,
        rng: np.random.Generator,
    ) -> OptimizationArtifacts:
        raise NotImplementedError


class BuiltinOptimizerAdapter(BaseOptimizerAdapter):
    name = "builtin"

    def __init__(
        self,
        acquisition: BaseAcquisitionFunction,
        candidate_generator: BaseCandidateGenerator,
        optimizer: BaseBatchOptimizer,
    ) -> None:
        self.acquisition = acquisition
        self.candidate_generator = candidate_generator
        self.optimizer = optimizer

    def plan(
        self,
        config: TaskConfig,
        ensemble: ModelEnsemble,
        history: List[CompletedExperiment],
        bounds: np.ndarray,
        rng: np.random.Generator,
    ) -> OptimizationArtifacts:
        candidates = self.candidate_generator.generate(config, history, rng)
        raw_candidate_count = int(len(candidates))
        feasible_mask = np.asarray([config.is_feasible(row.tolist()) for row in candidates], dtype=bool)
        candidates = candidates[feasible_mask]
        if len(candidates) == 0:
            raise ValueError("no feasible candidates found for current constraints")
        prediction = ensemble.predict(candidates)
        acquisition_result = self.acquisition.score(config, prediction, rng)
        selection = self.optimizer.optimize(
            config=config,
            candidates=candidates,
            prediction=prediction,
            acquisition_result=acquisition_result,
            ensemble=ensemble,
            acquisition=self.acquisition,
            chosen_bounds=bounds,
            rng=rng,
        )
        request_contract = self.describe(config, history_size=len(history))
        response_contract = {
            "backend_requested": config.optimizer_backend,
            "backend_resolved": self.name,
            "backend_fallback": False,
            "objective_contract": _build_objective_contract(config),
            "feasible_candidate_count": int(len(candidates)),
            "candidate_count": int(len(selection.candidates)),
            "selected_count": int(len(selection.indices)),
            "selected_indices": [int(index) for index in selection.indices],
            "selection_summary": dict(selection.diagnostics.get("selection_summary") or {}),
        }
        return OptimizationArtifacts(
            adapter_name=self.name,
            candidates=selection.candidates,
            prediction=selection.prediction,
            acquisition_result=selection.acquisition_result,
            selection=selection,
            diagnostics={
                "optimizer_backend": self.name,
                "optimizer_backend_requested": config.optimizer_backend,
                "optimizer_backend_resolved": self.name,
                "optimizer_backend_fallback": False,
                "backend_capabilities": self.capabilities(),
                "objective_contract": _build_objective_contract(config),
                "request_contract": request_contract,
                "response_contract": response_contract,
                "search_diagnostics": build_search_diagnostics(
                    generated_candidate_count=raw_candidate_count,
                    feasible_candidate_count=int(len(candidates)),
                    selected_count=int(len(selection.indices)),
                    batch_size=int(config.batch_size),
                ),
                "feasible_candidate_count": int(len(candidates)),
                "selection": selection.diagnostics,
            },
        )


class BotorchOptimizerAdapter(BaseOptimizerAdapter):
    name = "botorch"

    def __init__(self, fallback_adapter: BuiltinOptimizerAdapter) -> None:
        self.fallback_adapter = fallback_adapter

    def _import_backend(self) -> Dict[str, Any]:
        import torch
        from botorch.acquisition.monte_carlo import qSimpleRegret, qUpperConfidenceBound
        from botorch.acquisition.objective import GenericMCObjective
        from botorch.fit import fit_gpytorch_mll
        from botorch.models import SingleTaskGP
        from botorch.models.transforms.outcome import Standardize
        from botorch.optim import optimize_acqf
        from botorch.sampling.normal import SobolQMCNormalSampler
        from gpytorch.mlls import ExactMarginalLogLikelihood

        return {
            "torch": torch,
            "qSimpleRegret": qSimpleRegret,
            "qUpperConfidenceBound": qUpperConfidenceBound,
            "GenericMCObjective": GenericMCObjective,
            "fit_gpytorch_mll": fit_gpytorch_mll,
            "SingleTaskGP": SingleTaskGP,
            "Standardize": Standardize,
            "optimize_acqf": optimize_acqf,
            "SobolQMCNormalSampler": SobolQMCNormalSampler,
            "ExactMarginalLogLikelihood": ExactMarginalLogLikelihood,
        }

    def _resolve_unavailable_reason(self) -> str:
        try:
            self._import_backend()
        except Exception as exc:
            return "botorch backend requested but import failed: %s" % exc
        return ""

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

    def _normalized_constraints(self, config: TaskConfig, lower: np.ndarray, span: np.ndarray) -> List[tuple]:
        constraints = []
        name_to_index = {item.name: index for index, item in enumerate(config.variables)}
        for constraint in config.constraints:
            indices = np.asarray([name_to_index[name] for name in constraint.coefficients], dtype=int)
            coefficients = np.asarray(
                [constraint.coefficients[config.variables[index].name] for index in indices],
                dtype=float,
            )
            scaled = coefficients * span[indices]
            offset = float(np.sum(coefficients * lower[indices]))
            if constraint.lower_bound is not None:
                constraints.append((indices.tolist(), scaled.tolist(), float(constraint.lower_bound - offset)))
            if constraint.upper_bound is not None:
                constraints.append((indices.tolist(), (-scaled).tolist(), float(-(constraint.upper_bound - offset))))
        return constraints

    def _build_objective(self, modules: Dict[str, Any], target_y: float):
        torch = modules["torch"]
        GenericMCObjective = modules["GenericMCObjective"]

        def objective_fn(samples, X=None):
            del X
            return -torch.abs(samples.squeeze(-1) - target_y)

        return GenericMCObjective(objective_fn)

    def _build_acquisition(self, modules: Dict[str, Any], config: TaskConfig, model: Any, rng: np.random.Generator):
        torch = modules["torch"]
        qSimpleRegret = modules["qSimpleRegret"]
        qUpperConfidenceBound = modules["qUpperConfidenceBound"]
        SobolQMCNormalSampler = modules["SobolQMCNormalSampler"]
        objective = self._build_objective(modules, config.target_y)

        if config.acquisition_strategy == "goal_ucb":
            beta = float(max(0.05, 0.25 + config.exploration_weight * 2.5))
            return qUpperConfidenceBound(
                model=model,
                beta=beta,
                sampler=SobolQMCNormalSampler(sample_shape=torch.Size([128]), seed=int(rng.integers(0, 2**31 - 1))),
                objective=objective,
            )

        sample_shape = torch.Size([1 if config.acquisition_strategy == "thompson_goal" else 128])
        return qSimpleRegret(
            model=model,
            sampler=SobolQMCNormalSampler(sample_shape=sample_shape, seed=int(rng.integers(0, 2**31 - 1))),
            objective=objective,
        )

    def _select_diverse_indices(
        self,
        config: TaskConfig,
        candidates: np.ndarray,
        scores: np.ndarray,
        chosen_bounds: np.ndarray,
    ) -> List[int]:
        chosen_indices: List[int] = []
        chosen_points = np.empty((0, config.dimension), dtype=float)
        for _ in range(min(config.batch_size, len(candidates))):
            best_index = None
            best_score = None
            for index in range(len(candidates)):
                if index in chosen_indices:
                    continue
                diversity = normalized_min_distance(candidates[index], chosen_points, chosen_bounds)
                score = float(scores[index] + config.diversity_weight * diversity)
                if best_score is None or score > best_score:
                    best_score = score
                    best_index = index
            if best_index is None:
                break
            chosen_indices.append(best_index)
            chosen_points = np.vstack([chosen_points, candidates[best_index]])
        return chosen_indices

    def _execute_backend_plan(
        self,
        modules: Dict[str, Any],
        config: TaskConfig,
        ensemble: ModelEnsemble,
        history: List[CompletedExperiment],
        bounds: np.ndarray,
        rng: np.random.Generator,
    ) -> OptimizationArtifacts:
        torch = modules["torch"]
        fit_gpytorch_mll = modules["fit_gpytorch_mll"]
        SingleTaskGP = modules["SingleTaskGP"]
        Standardize = modules["Standardize"]
        optimize_acqf = modules["optimize_acqf"]
        ExactMarginalLogLikelihood = modules["ExactMarginalLogLikelihood"]

        lower = bounds[:, 0]
        upper = bounds[:, 1]
        span = np.maximum(upper - lower, 1e-8)
        train_x = np.asarray([item.x for item in history], dtype=float)
        train_y = np.asarray([item.y_real for item in history], dtype=float).reshape(-1, 1)
        train_x_unit = np.clip((train_x - lower.reshape(1, -1)) / span.reshape(1, -1), 0.0, 1.0)

        dtype = torch.double
        train_x_tensor = torch.tensor(train_x_unit, dtype=dtype)
        train_y_tensor = torch.tensor(train_y, dtype=dtype)
        model = SingleTaskGP(train_X=train_x_tensor, train_Y=train_y_tensor, outcome_transform=Standardize(m=1))
        mll = ExactMarginalLogLikelihood(model.likelihood, model)
        fit_gpytorch_mll(mll)
        model.eval()
        model.likelihood.eval()

        optimized_q = int(config.batch_size if config.optimizer_strategy == "ranked_pool" else min(max(config.batch_size * 2, 4), 8))
        num_restarts = int(min(max(6, config.batch_size * 3), 24))
        raw_samples = int(min(max(64, config.batch_size * 32), max(128, config.candidate_pool_size)))
        acquisition = self._build_acquisition(modules, config, model, rng)
        normalized_constraints = self._normalized_constraints(config, lower, span)
        torch_constraints = [
            (
                torch.tensor(indices, dtype=torch.long),
                torch.tensor(coefficients, dtype=dtype),
                float(rhs),
            )
            for indices, coefficients, rhs in normalized_constraints
        ]
        unit_bounds = torch.stack(
            [
                torch.zeros(config.dimension, dtype=dtype),
                torch.ones(config.dimension, dtype=dtype),
            ]
        )
        candidate_unit, _ = optimize_acqf(
            acq_function=acquisition,
            bounds=unit_bounds,
            q=optimized_q,
            num_restarts=num_restarts,
            raw_samples=raw_samples,
            inequality_constraints=torch_constraints or None,
            sequential=bool(config.optimizer_strategy == "adaptive_bo"),
            options={"batch_limit": 4, "maxiter": 200},
        )

        candidate_unit_np = candidate_unit.detach().cpu().numpy()
        candidate_rows = lower.reshape(1, -1) + candidate_unit_np * span.reshape(1, -1)
        candidate_rows = self._coerce_rows(config, candidate_rows)
        candidate_rows = self._dedupe_rows(candidate_rows)
        raw_candidate_count = int(len(candidate_rows))
        feasible_mask = np.asarray([config.is_feasible(row.tolist()) for row in candidate_rows], dtype=bool)
        candidate_rows = candidate_rows[feasible_mask]
        if len(candidate_rows) == 0:
            raise ValueError("botorch optimization produced no feasible candidates")

        if len(candidate_rows) < config.batch_size:
            fallback_artifacts = self.fallback_adapter.plan(config, ensemble, history, bounds, rng)
            candidate_rows = self._dedupe_rows(np.vstack([candidate_rows, fallback_artifacts.candidates]))
            feasible_mask = np.asarray([config.is_feasible(row.tolist()) for row in candidate_rows], dtype=bool)
            candidate_rows = candidate_rows[feasible_mask]

        candidate_unit_np = np.clip((candidate_rows - lower.reshape(1, -1)) / span.reshape(1, -1), 0.0, 1.0)
        candidate_tensor = torch.tensor(candidate_unit_np, dtype=dtype)
        posterior = model.posterior(candidate_tensor)
        gp_mean = posterior.mean.detach().cpu().numpy().reshape(-1)
        gp_variance = posterior.variance.detach().cpu().numpy().reshape(-1)
        gp_std = np.sqrt(np.maximum(gp_variance, 1e-12))
        acq_scores = []
        for index in range(len(candidate_rows)):
            value = acquisition(candidate_tensor[index : index + 1].unsqueeze(0))
            acq_scores.append(float(value.detach().cpu().reshape(-1)[0]))
        acq_scores_np = np.asarray(acq_scores, dtype=float)
        selected_indices = self._select_diverse_indices(config, candidate_rows, acq_scores_np, bounds)
        prediction = ensemble.predict(candidate_rows)
        acquisition_result = AcquisitionResult(
            scores=acq_scores_np,
            diagnostics=build_target_diagnostics(config, prediction),
        )
        acquisition_result.diagnostics["gp_mean"] = gp_mean
        acquisition_result.diagnostics["gp_std"] = gp_std
        acquisition_result.diagnostics["gp_target_hit_probability"] = target_hit_probability(
            gp_mean,
            gp_std,
            config.target_y,
            config.tolerance,
        )
        trace = {
            "selected_indices": [int(index) for index in selected_indices],
            "optimized_q": int(optimized_q),
            "num_restarts": int(num_restarts),
            "raw_samples": int(raw_samples),
            "candidate_count": int(len(candidate_rows)),
            "constraint_count": int(len(normalized_constraints)),
        }
        selection = OptimizerSelection(
            indices=selected_indices,
            candidates=candidate_rows,
            prediction=prediction,
            acquisition_result=acquisition_result,
            diagnostics={
                "optimizer_strategy": config.optimizer_strategy,
                "candidate_count": int(len(candidate_rows)),
                "selected_count": int(len(selected_indices)),
                "selected_indices": [int(index) for index in selected_indices],
                "optimized_q": int(optimized_q),
                "num_restarts": int(num_restarts),
                "raw_samples": int(raw_samples),
                "backend_solver": "botorch_optimize_acqf",
                "selection_summary": _selection_summary(acquisition_result, selected_indices),
                "trace": trace,
            },
        )
        request_contract = self.describe(config, history_size=len(history))
        response_contract = {
            "backend_requested": self.name,
            "backend_resolved": self.name,
            "backend_fallback": False,
            "candidate_count": int(len(candidate_rows)),
            "selected_count": int(len(selected_indices)),
            "selected_indices": [int(index) for index in selected_indices],
            "optimized_q": int(optimized_q),
            "num_restarts": int(num_restarts),
            "raw_samples": int(raw_samples),
            "selection_summary": dict(selection.diagnostics.get("selection_summary") or {}),
        }
        return OptimizationArtifacts(
            adapter_name=self.name,
            candidates=candidate_rows,
            prediction=prediction,
            acquisition_result=acquisition_result,
            selection=selection,
            diagnostics={
                "optimizer_backend": self.name,
                "optimizer_backend_requested": config.optimizer_backend,
                "optimizer_backend_resolved": self.name,
                "optimizer_backend_fallback": False,
                "backend_capabilities": self.capabilities(),
                "request_contract": request_contract,
                "response_contract": response_contract,
                "search_diagnostics": build_search_diagnostics(
                    generated_candidate_count=raw_candidate_count,
                    feasible_candidate_count=int(len(candidate_rows)),
                    selected_count=int(len(selected_indices)),
                    batch_size=int(config.batch_size),
                    extra={"constraint_count": int(len(normalized_constraints))},
                ),
                "selection": selection.diagnostics,
            },
        )

    def capabilities(self) -> Dict[str, object]:
        reason = self._resolve_unavailable_reason()
        available = not bool(reason)
        return {
            "backend": self.name,
            "supports_batch": True,
            "supports_constraints": True,
            "supports_goal_target": True,
            "supports_external_backend": True,
            "requires_optional_dependency": True,
            "implementation_status": "available" if available else "placeholder",
            "availability_reason": None if available else reason,
            "fallback_backend": self.fallback_adapter.name,
        }

    def describe(self, config: TaskConfig, history_size: int = 0) -> Dict[str, object]:
        contract = super().describe(config, history_size=history_size)
        reason = self._resolve_unavailable_reason()
        available = contract["capabilities"]["implementation_status"] == "available"
        allow_fallback = bool(config.optimizer_backend_options.get("allow_fallback", True))
        contract["backend_resolved"] = self.name if available or not allow_fallback else self.fallback_adapter.name
        contract["fallback_backend"] = self.fallback_adapter.name
        contract["fallback_enabled"] = allow_fallback
        contract["fallback_active"] = (not available) and allow_fallback
        contract["availability_reason"] = None if available else reason
        return contract

    def plan(
        self,
        config: TaskConfig,
        ensemble: ModelEnsemble,
        history: List[CompletedExperiment],
        bounds: np.ndarray,
        rng: np.random.Generator,
    ) -> OptimizationArtifacts:
        reason = self._resolve_unavailable_reason()
        allow_fallback = bool(config.optimizer_backend_options.get("allow_fallback", True))
        if not reason:
            try:
                return self._execute_backend_plan(self._import_backend(), config, ensemble, history, bounds, rng)
            except Exception as exc:
                reason = "botorch backend execution failed: %s" % exc
        if not allow_fallback:
            raise ImportError(reason)
        artifacts = self.fallback_adapter.plan(config, ensemble, history, bounds, rng)
        diagnostics = dict(artifacts.diagnostics)
        request_contract = self.describe(config, history_size=len(history))
        response_contract = dict(diagnostics.get("response_contract") or {})
        response_contract.update(
            {
                "backend_requested": self.name,
                "backend_resolved": self.fallback_adapter.name,
                "backend_fallback": True,
                "fallback_reason": reason,
            }
        )
        diagnostics.update(
            {
                "optimizer_backend": self.fallback_adapter.name,
                "optimizer_backend_requested": self.name,
                "optimizer_backend_resolved": self.fallback_adapter.name,
                "optimizer_backend_fallback": True,
                "optimizer_backend_fallback_reason": reason,
                "backend_capabilities": self.capabilities(),
                "request_contract": request_contract,
                "response_contract": response_contract,
                "search_diagnostics": dict(diagnostics.get("search_diagnostics") or {}),
            }
        )
        return OptimizationArtifacts(
            adapter_name=self.fallback_adapter.name,
            candidates=artifacts.candidates,
            prediction=artifacts.prediction,
            acquisition_result=artifacts.acquisition_result,
            selection=artifacts.selection,
            diagnostics=diagnostics,
        )


def build_optimizer_adapter(config: TaskConfig) -> BaseOptimizerAdapter:
    builtin_adapter = BuiltinOptimizerAdapter(
        acquisition=build_acquisition_function(config.acquisition_strategy),
        candidate_generator=build_candidate_generator(config.candidate_generator),
        optimizer=build_batch_optimizer(config.optimizer_strategy),
    )
    if config.optimizer_backend == BuiltinOptimizerAdapter.name:
        return builtin_adapter
    if config.optimizer_backend == BotorchOptimizerAdapter.name:
        return BotorchOptimizerAdapter(builtin_adapter)
    raise ValueError("unsupported optimizer backend: %s" % config.optimizer_backend)
