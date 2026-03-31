from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class VariableSpec:
    name: str
    lower_bound: float
    upper_bound: float
    kind: str = "continuous"
    choices: Optional[List[float]] = None

    def validate(self) -> None:
        if self.lower_bound > self.upper_bound:
            raise ValueError("lower_bound must be <= upper_bound")
        if self.kind not in {"continuous", "integer", "categorical_numeric"}:
            raise ValueError("kind must be continuous, integer, or categorical_numeric")
        if self.kind == "categorical_numeric" and not self.choices:
            raise ValueError("categorical_numeric variables must provide choices")

    def coerce(self, value: float) -> float:
        value = min(max(float(value), self.lower_bound), self.upper_bound)
        if self.kind == "integer":
            return float(int(round(value)))
        if self.kind == "categorical_numeric" and self.choices:
            return float(min(self.choices, key=lambda item: abs(item - value)))
        return float(value)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "lower_bound": self.lower_bound,
            "upper_bound": self.upper_bound,
            "kind": self.kind,
            "choices": self.choices,
        }

    @classmethod
    def from_dict(cls, payload: Dict[str, Any]) -> "VariableSpec":
        item = cls(
            name=payload["name"],
            lower_bound=float(payload["lower_bound"]),
            upper_bound=float(payload["upper_bound"]),
            kind=payload.get("kind", "continuous"),
            choices=payload.get("choices"),
        )
        item.validate()
        return item


@dataclass
class LinearConstraintSpec:
    name: str
    coefficients: Dict[str, float]
    lower_bound: Optional[float] = None
    upper_bound: Optional[float] = None

    def validate(self, variable_names: List[str]) -> None:
        if not self.coefficients:
            raise ValueError("constraint coefficients cannot be empty")
        unknown = set(self.coefficients) - set(variable_names)
        if unknown:
            raise ValueError("constraint references unknown variables: %s" % sorted(unknown))
        if self.lower_bound is None and self.upper_bound is None:
            raise ValueError("constraint must define lower_bound or upper_bound")
        if self.lower_bound is not None and self.upper_bound is not None and self.lower_bound > self.upper_bound:
            raise ValueError("constraint lower_bound must be <= upper_bound")

    def evaluate(self, variable_map: Dict[str, float]) -> float:
        return float(sum(variable_map[name] * coefficient for name, coefficient in self.coefficients.items()))

    def is_satisfied(self, variable_map: Dict[str, float], atol: float = 1e-8) -> bool:
        value = self.evaluate(variable_map)
        if self.lower_bound is not None and value < self.lower_bound - atol:
            return False
        if self.upper_bound is not None and value > self.upper_bound + atol:
            return False
        return True

    def violation_amount(self, variable_map: Dict[str, float]) -> float:
        value = self.evaluate(variable_map)
        if self.lower_bound is not None and value < self.lower_bound:
            return float(self.lower_bound - value)
        if self.upper_bound is not None and value > self.upper_bound:
            return float(value - self.upper_bound)
        return 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "coefficients": self.coefficients,
            "lower_bound": self.lower_bound,
            "upper_bound": self.upper_bound,
        }

    @classmethod
    def from_dict(cls, payload: Dict[str, Any]) -> "LinearConstraintSpec":
        return cls(
            name=payload["name"],
            coefficients={str(key): float(value) for key, value in payload["coefficients"].items()},
            lower_bound=float(payload["lower_bound"]) if payload.get("lower_bound") is not None else None,
            upper_bound=float(payload["upper_bound"]) if payload.get("upper_bound") is not None else None,
        )


@dataclass
class ObjectiveSpec:
    name: str
    target_y: float
    tolerance: float
    weight: float = 1.0

    def validate(self) -> None:
        if not self.name:
            raise ValueError("objective name is required")
        if self.tolerance <= 0:
            raise ValueError("objective tolerance must be positive")
        if self.weight <= 0:
            raise ValueError("objective weight must be positive")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "target_y": self.target_y,
            "tolerance": self.tolerance,
            "weight": self.weight,
        }

    @classmethod
    def from_dict(cls, payload: Dict[str, Any]) -> "ObjectiveSpec":
        item = cls(
            name=str(payload["name"]),
            target_y=float(payload["target_y"]),
            tolerance=float(payload["tolerance"]),
            weight=float(payload.get("weight", 1.0)),
        )
        item.validate()
        return item


@dataclass
class TaskConfig:
    project_id: str
    task_id: str
    task_name: str
    target_y: float
    tolerance: float
    variables: List[VariableSpec]
    objectives: List[ObjectiveSpec] = field(default_factory=list)
    constraints: List[LinearConstraintSpec] = field(default_factory=list)
    acquisition_strategy: str = "goal_ucb"
    candidate_generator: str = "hybrid"
    optimizer_backend: str = "builtin"
    optimizer_backend_options: Dict[str, Any] = field(default_factory=dict)
    optimizer_strategy: str = "ranked_pool"
    model_zoo: List[str] = field(default_factory=list)
    batch_size: int = 8
    initial_samples: int = 12
    candidate_pool_size: int = 1024
    max_iterations: int = 20
    exploration_weight: float = 0.35
    diversity_weight: float = 0.15
    random_seed: int = 7
    metadata: Dict[str, Any] = field(default_factory=dict)

    def validate(self) -> None:
        if not self.project_id:
            raise ValueError("project_id is required")
        if not self.task_id:
            raise ValueError("task_id is required")
        if self.batch_size <= 0:
            raise ValueError("batch_size must be positive")
        if self.initial_samples <= 0:
            raise ValueError("initial_samples must be positive")
        if self.candidate_pool_size < self.batch_size:
            raise ValueError("candidate_pool_size must be >= batch_size")
        if self.tolerance <= 0:
            raise ValueError("tolerance must be positive")
        if not self.acquisition_strategy:
            raise ValueError("acquisition_strategy is required")
        if not self.candidate_generator:
            raise ValueError("candidate_generator is required")
        if not self.optimizer_backend:
            raise ValueError("optimizer_backend is required")
        if not isinstance(self.optimizer_backend_options, dict):
            raise ValueError("optimizer_backend_options must be a mapping")
        if not self.optimizer_strategy:
            raise ValueError("optimizer_strategy is required")
        if not isinstance(self.model_zoo, list):
            raise ValueError("model_zoo must be a list")
        if any(not isinstance(item, str) or not item.strip() for item in self.model_zoo):
            raise ValueError("model_zoo entries must be non-empty strings")
        if not isinstance(self.objectives, list):
            raise ValueError("objectives must be a list")
        if not self.variables:
            raise ValueError("at least one variable is required")
        for variable in self.variables:
            variable.validate()
        for objective in self.objectives:
            objective.validate()
        objective_names = [item.name for item in self.objectives]
        if len(set(objective_names)) != len(objective_names):
            raise ValueError("objective names must be unique")
        variable_names = [item.name for item in self.variables]
        if len(set(variable_names)) != len(variable_names):
            raise ValueError("variable names must be unique")
        for constraint in self.constraints:
            constraint.validate(variable_names)

    @property
    def dimension(self) -> int:
        return len(self.variables)

    @property
    def variable_names(self) -> List[str]:
        return [item.name for item in self.variables]

    def clip_vector(self, values: List[float]) -> List[float]:
        return [spec.coerce(value) for spec, value in zip(self.variables, values)]

    def sample_from_unit(self, unit_values: List[float]) -> List[float]:
        result: List[float] = []
        for spec, unit_value in zip(self.variables, unit_values):
            scaled = spec.lower_bound + (spec.upper_bound - spec.lower_bound) * float(unit_value)
            result.append(spec.coerce(scaled))
        return result

    def vector_to_map(self, values: List[float]) -> Dict[str, float]:
        return {spec.name: float(value) for spec, value in zip(self.variables, values)}

    def is_feasible(self, values: List[float]) -> bool:
        variable_map = self.vector_to_map(values)
        return all(constraint.is_satisfied(variable_map) for constraint in self.constraints)

    def constraint_violations(self, values: List[float]) -> Dict[str, float]:
        variable_map = self.vector_to_map(values)
        return {
            constraint.name: constraint.violation_amount(variable_map)
            for constraint in self.constraints
            if constraint.violation_amount(variable_map) > 0.0
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "project_id": self.project_id,
            "task_id": self.task_id,
            "task_name": self.task_name,
            "target_y": self.target_y,
            "tolerance": self.tolerance,
            "objectives": [item.to_dict() for item in self.objectives],
            "constraints": [item.to_dict() for item in self.constraints],
            "acquisition_strategy": self.acquisition_strategy,
            "candidate_generator": self.candidate_generator,
            "optimizer_backend": self.optimizer_backend,
            "optimizer_backend_options": self.optimizer_backend_options,
            "optimizer_strategy": self.optimizer_strategy,
            "model_zoo": self.model_zoo,
            "batch_size": self.batch_size,
            "initial_samples": self.initial_samples,
            "candidate_pool_size": self.candidate_pool_size,
            "max_iterations": self.max_iterations,
            "exploration_weight": self.exploration_weight,
            "diversity_weight": self.diversity_weight,
            "random_seed": self.random_seed,
            "metadata": self.metadata,
            "variables": [item.to_dict() for item in self.variables],
        }

    @classmethod
    def from_dict(cls, payload: Dict[str, Any]) -> "TaskConfig":
        config = cls(
            project_id=payload.get("project_id", "default"),
            task_id=payload["task_id"],
            task_name=payload.get("task_name", payload["task_id"]),
            target_y=float(payload["target_y"]),
            tolerance=float(payload["tolerance"]),
            objectives=[
                ObjectiveSpec.from_dict(item)
                for item in payload.get("objectives", [])
            ],
            constraints=[
                LinearConstraintSpec.from_dict(item)
                for item in payload.get("constraints", [])
            ],
            acquisition_strategy=payload.get("acquisition_strategy", "goal_ucb"),
            candidate_generator=payload.get("candidate_generator", "hybrid"),
            optimizer_backend=payload.get("optimizer_backend", "builtin"),
            optimizer_backend_options=dict(payload.get("optimizer_backend_options", {})),
            optimizer_strategy=payload.get("optimizer_strategy", "ranked_pool"),
            model_zoo=list(payload.get("model_zoo", [])),
            batch_size=int(payload.get("batch_size", 8)),
            initial_samples=int(payload.get("initial_samples", 12)),
            candidate_pool_size=int(payload.get("candidate_pool_size", 1024)),
            max_iterations=int(payload.get("max_iterations", 20)),
            exploration_weight=float(payload.get("exploration_weight", 0.35)),
            diversity_weight=float(payload.get("diversity_weight", 0.15)),
            random_seed=int(payload.get("random_seed", 7)),
            metadata=dict(payload.get("metadata", {})),
            variables=[VariableSpec.from_dict(item) for item in payload["variables"]],
        )
        config.validate()
        return config
