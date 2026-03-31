from __future__ import annotations

import copy
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Dict, Optional, Tuple

import numpy as np


@dataclass
class PredictionResult:
    mean: np.ndarray
    std: np.ndarray
    components: Optional[Dict[str, np.ndarray]] = None


class BaseSurrogateModel(ABC):
    def __init__(self, name: str) -> None:
        self.name = name
        self._x_mean: np.ndarray = np.array([])
        self._x_std: np.ndarray = np.array([])
        self._x_train: np.ndarray = np.empty((0, 0))
        self._y_train: np.ndarray = np.array([])
        self._residual_scale: float = 1.0

    def clone(self) -> "BaseSurrogateModel":
        return copy.deepcopy(self)

    def fit(self, x: np.ndarray, y: np.ndarray) -> "BaseSurrogateModel":
        x = np.asarray(x, dtype=float)
        y = np.asarray(y, dtype=float).reshape(-1)
        if x.ndim != 2:
            raise ValueError("x must be a 2D array")
        if len(x) != len(y):
            raise ValueError("x and y length mismatch")
        if len(x) == 0:
            raise ValueError("training data is empty")

        self._x_mean = x.mean(axis=0)
        self._x_std = x.std(axis=0)
        self._x_std[self._x_std < 1e-8] = 1.0
        x_scaled = (x - self._x_mean) / self._x_std
        self._x_train = x_scaled
        self._y_train = y
        self._fit_scaled(x_scaled, y)

        train_pred = self._predict_mean_scaled(x_scaled)
        residuals = y - train_pred
        self._residual_scale = float(max(np.std(residuals), 1e-6))
        return self

    def predict(self, x: np.ndarray) -> PredictionResult:
        x = np.asarray(x, dtype=float)
        if x.ndim != 2:
            raise ValueError("x must be a 2D array")
        x_scaled = (x - self._x_mean) / self._x_std
        mean = self._predict_mean_scaled(x_scaled)
        components = self._build_uncertainty_components(x_scaled)
        local = np.asarray(components.get("local_std", np.zeros(len(x_scaled))), dtype=float)
        residual = np.asarray(
            components.get("residual_std", np.full(len(x_scaled), self._residual_scale, dtype=float)),
            dtype=float,
        )
        std = np.sqrt(np.maximum(residual ** 2 + local ** 2, 1e-12))
        components["total_std"] = std
        return PredictionResult(mean=mean, std=std, components=components)

    def _build_uncertainty_components(self, x_scaled: np.ndarray) -> Dict[str, np.ndarray]:
        nearest_distance = self._nearest_train_distance(x_scaled)
        local = self._estimate_local_uncertainty(x_scaled)
        residual = np.full(len(x_scaled), self._residual_scale, dtype=float)
        return {
            "residual_std": residual,
            "local_std": np.asarray(local, dtype=float),
            "nearest_train_distance": nearest_distance,
        }

    def _nearest_train_distance(self, x_scaled: np.ndarray) -> np.ndarray:
        if len(self._x_train) == 0:
            return np.ones(len(x_scaled), dtype=float)
        distances = np.linalg.norm(x_scaled[:, None, :] - self._x_train[None, :, :], axis=2)
        return distances.min(axis=1)

    def _estimate_local_uncertainty(self, x_scaled: np.ndarray) -> np.ndarray:
        if len(self._x_train) == 0:
            return np.ones(len(x_scaled))
        distances = np.linalg.norm(x_scaled[:, None, :] - self._x_train[None, :, :], axis=2)
        min_distances = distances.min(axis=1)
        return self._residual_scale * (0.5 + min_distances)

    @abstractmethod
    def _fit_scaled(self, x_scaled: np.ndarray, y: np.ndarray) -> None:
        raise NotImplementedError

    @abstractmethod
    def _predict_mean_scaled(self, x_scaled: np.ndarray) -> np.ndarray:
        raise NotImplementedError


def add_intercept(x: np.ndarray) -> np.ndarray:
    return np.concatenate([np.ones((len(x), 1)), x], axis=1)


def solve_ridge(design: np.ndarray, y: np.ndarray, alpha: float) -> np.ndarray:
    gram = design.T @ design
    ridge = np.eye(gram.shape[0]) * alpha
    ridge[0, 0] = 0.0
    return np.linalg.solve(gram + ridge, design.T @ y)


def rmse(values: np.ndarray) -> float:
    return float(np.sqrt(np.mean(np.square(values))))


def mae(values: np.ndarray) -> float:
    return float(np.mean(np.abs(values)))
