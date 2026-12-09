from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional

import numpy as np

from quant_inverse_system.modeling.base import BaseSurrogateModel, PredictionResult, add_intercept, solve_ridge

BOOSTER_FAMILIES = {"tree_ensemble", "boosting"}
BOOSTING_OPTIONAL_DEPENDENCIES = {"xgboost", "lightgbm", "catboost"}


def _dependency_install_hint(optional_dependency: Optional[str]) -> Optional[str]:
    if not optional_dependency:
        return None
    if optional_dependency in BOOSTING_OPTIONAL_DEPENDENCIES:
        return "python3 -m pip install -r requirements-boosting.txt"
    return "python3 -m pip install %s" % optional_dependency


def _runtime_install_hint(module_name: str, error_text: str) -> Optional[str]:
    if "libomp.dylib" in error_text:
        return "brew install libomp"
    return _dependency_install_hint(module_name)


def _unique_non_empty(items: List[str]) -> List[str]:
    seen = set()
    values: List[str] = []
    for item in items:
        if not item or item in seen:
            continue
        seen.add(item)
        values.append(item)
    return values


class MeanRegressor(BaseSurrogateModel):
    def __init__(self) -> None:
        super().__init__("mean_baseline")
        self._mean_value: float = 0.0

    def _fit_scaled(self, x_scaled: np.ndarray, y: np.ndarray) -> None:
        self._mean_value = float(np.mean(y))

    def _predict_mean_scaled(self, x_scaled: np.ndarray) -> np.ndarray:
        return np.full(len(x_scaled), self._mean_value, dtype=float)


class LinearRegressionModel(BaseSurrogateModel):
    def __init__(self) -> None:
        super().__init__("linear")
        self._coef: np.ndarray = np.array([])

    def _fit_scaled(self, x_scaled: np.ndarray, y: np.ndarray) -> None:
        design = add_intercept(x_scaled)
        self._coef, *_ = np.linalg.lstsq(design, y, rcond=None)

    def _predict_mean_scaled(self, x_scaled: np.ndarray) -> np.ndarray:
        design = add_intercept(x_scaled)
        return design @ self._coef


class RidgeRegressionModel(BaseSurrogateModel):
    def __init__(self, alpha: float) -> None:
        super().__init__("ridge_alpha_%s" % alpha)
        self.alpha = float(alpha)
        self._coef: np.ndarray = np.array([])

    def _fit_scaled(self, x_scaled: np.ndarray, y: np.ndarray) -> None:
        design = add_intercept(x_scaled)
        self._coef = solve_ridge(design, y, self.alpha)

    def _predict_mean_scaled(self, x_scaled: np.ndarray) -> np.ndarray:
        design = add_intercept(x_scaled)
        return design @ self._coef


def polynomial_features(x_scaled: np.ndarray) -> np.ndarray:
    features = [np.ones((len(x_scaled), 1)), x_scaled]
    squared = np.square(x_scaled)
    features.append(squared)
    interactions: List[np.ndarray] = []
    for left in range(x_scaled.shape[1]):
        for right in range(left + 1, x_scaled.shape[1]):
            interactions.append((x_scaled[:, left] * x_scaled[:, right])[:, None])
    if interactions:
        features.append(np.concatenate(interactions, axis=1))
    return np.concatenate(features, axis=1)


class PolynomialRegressionModel(BaseSurrogateModel):
    def __init__(self, alpha: float) -> None:
        super().__init__("poly2_alpha_%s" % alpha)
        self.alpha = float(alpha)
        self._coef: np.ndarray = np.array([])

    def _fit_scaled(self, x_scaled: np.ndarray, y: np.ndarray) -> None:
        design = polynomial_features(x_scaled)
        self._coef = solve_ridge(design, y, self.alpha)

    def _predict_mean_scaled(self, x_scaled: np.ndarray) -> np.ndarray:
        design = polynomial_features(x_scaled)
        return design @ self._coef


class KNNRegressorModel(BaseSurrogateModel):
    def __init__(self, neighbors: int) -> None:
        super().__init__("knn_%s" % neighbors)
        self.neighbors = int(neighbors)

    def _fit_scaled(self, x_scaled: np.ndarray, y: np.ndarray) -> None:
        return None

    def _predict_mean_scaled(self, x_scaled: np.ndarray) -> np.ndarray:
        distances = np.linalg.norm(x_scaled[:, None, :] - self._x_train[None, :, :], axis=2)
        nearest_idx = np.argsort(distances, axis=1)[:, : self.neighbors]
        return self._y_train[nearest_idx].mean(axis=1)

    def _estimate_local_uncertainty(self, x_scaled: np.ndarray) -> np.ndarray:
        distances = np.linalg.norm(x_scaled[:, None, :] - self._x_train[None, :, :], axis=2)
        nearest_idx = np.argsort(distances, axis=1)[:, : self.neighbors]
        local_y = self._y_train[nearest_idx]
        return np.std(local_y, axis=1) + distances[np.arange(len(x_scaled)), nearest_idx[:, 0]]


class InverseDistanceRegressorModel(BaseSurrogateModel):
    def __init__(self, power: float, eps: float = 1e-6) -> None:
        super().__init__("idw_power_%s" % power)
        self.power = float(power)
        self.eps = float(eps)

    def _fit_scaled(self, x_scaled: np.ndarray, y: np.ndarray) -> None:
        return None

    def _predict_mean_scaled(self, x_scaled: np.ndarray) -> np.ndarray:
        distances = np.linalg.norm(x_scaled[:, None, :] - self._x_train[None, :, :], axis=2)
        weights = 1.0 / np.maximum(distances, self.eps) ** self.power
        normalized = weights / np.maximum(weights.sum(axis=1, keepdims=True), self.eps)
        return normalized @ self._y_train

    def _estimate_local_uncertainty(self, x_scaled: np.ndarray) -> np.ndarray:
        distances = np.linalg.norm(x_scaled[:, None, :] - self._x_train[None, :, :], axis=2)
        min_distances = distances.min(axis=1)
        return self._residual_scale * (0.4 + min_distances)


class RBFKernelRegressorModel(BaseSurrogateModel):
    def __init__(self, length_scale: float, regularization: float = 1e-4) -> None:
        super().__init__("rbf_ls_%s" % length_scale)
        self.length_scale = float(length_scale)
        self.regularization = float(regularization)
        self._alpha: np.ndarray = np.array([])

    def _fit_scaled(self, x_scaled: np.ndarray, y: np.ndarray) -> None:
        kernel = self._kernel(x_scaled, x_scaled)
        kernel = kernel + np.eye(len(x_scaled)) * self.regularization
        self._alpha = np.linalg.solve(kernel, y)

    def _predict_mean_scaled(self, x_scaled: np.ndarray) -> np.ndarray:
        kernel = self._kernel(x_scaled, self._x_train)
        return kernel @ self._alpha

    def _estimate_local_uncertainty(self, x_scaled: np.ndarray) -> np.ndarray:
        kernel = self._kernel(x_scaled, self._x_train)
        max_similarity = np.max(kernel, axis=1)
        return self._residual_scale * (1.1 - max_similarity)

    def _kernel(self, left: np.ndarray, right: np.ndarray) -> np.ndarray:
        squared_distance = np.sum((left[:, None, :] - right[None, :, :]) ** 2, axis=2)
        return np.exp(-squared_distance / (2.0 * self.length_scale ** 2))


class LaplacianKernelRegressorModel(BaseSurrogateModel):
    def __init__(self, length_scale: float, regularization: float = 1e-4) -> None:
        super().__init__("laplacian_ls_%s" % length_scale)
        self.length_scale = float(length_scale)
        self.regularization = float(regularization)
        self._alpha: np.ndarray = np.array([])

    def _fit_scaled(self, x_scaled: np.ndarray, y: np.ndarray) -> None:
        kernel = self._kernel(x_scaled, x_scaled)
        kernel = kernel + np.eye(len(x_scaled)) * self.regularization
        self._alpha = np.linalg.solve(kernel, y)

    def _predict_mean_scaled(self, x_scaled: np.ndarray) -> np.ndarray:
        kernel = self._kernel(x_scaled, self._x_train)
        return kernel @ self._alpha

    def _estimate_local_uncertainty(self, x_scaled: np.ndarray) -> np.ndarray:
        kernel = self._kernel(x_scaled, self._x_train)
        max_similarity = np.max(kernel, axis=1)
        return self._residual_scale * (1.05 - max_similarity)

    def _kernel(self, left: np.ndarray, right: np.ndarray) -> np.ndarray:
        distances = np.linalg.norm(left[:, None, :] - right[None, :, :], axis=2)
        return np.exp(-distances / max(self.length_scale, 1e-8))


class LocalLinearRegressionModel(BaseSurrogateModel):
    def __init__(self, bandwidth: float, regularization: float = 1e-4) -> None:
        super().__init__("local_linear_bw_%s" % bandwidth)
        self.bandwidth = float(bandwidth)
        self.regularization = float(regularization)

    def _fit_scaled(self, x_scaled: np.ndarray, y: np.ndarray) -> None:
        return None

    def _predict_mean_scaled(self, x_scaled: np.ndarray) -> np.ndarray:
        outputs = []
        for row in x_scaled:
            distances = np.linalg.norm(self._x_train - row.reshape(1, -1), axis=1)
            weights = np.exp(-(distances ** 2) / (2.0 * max(self.bandwidth, 1e-8) ** 2))
            if float(np.sum(weights)) <= 1e-12:
                outputs.append(float(self._y_train[int(np.argmin(distances))]))
                continue
            design = add_intercept(self._x_train)
            gram = design.T @ (weights[:, None] * design)
            ridge = np.eye(gram.shape[0]) * self.regularization
            ridge[0, 0] = max(self.regularization * 1e-4, 1e-12)
            rhs = design.T @ (weights * self._y_train)
            try:
                coef = np.linalg.solve(gram + ridge, rhs)
            except np.linalg.LinAlgError:
                coef, *_ = np.linalg.lstsq(gram + ridge, rhs, rcond=None)
            outputs.append(float((add_intercept(row.reshape(1, -1)) @ coef)[0]))
        return np.asarray(outputs, dtype=float)

    def _estimate_local_uncertainty(self, x_scaled: np.ndarray) -> np.ndarray:
        distances = np.linalg.norm(x_scaled[:, None, :] - self._x_train[None, :, :], axis=2)
        nearest = distances.min(axis=1)
        return self._residual_scale * (0.35 + nearest / max(self.bandwidth, 1e-8))


class SklearnEnsembleTreeRegressorModel(BaseSurrogateModel):
    def __init__(
        self,
        name: str,
        estimator_cls_name: str,
        n_estimators: int,
        max_depth: Optional[int] = None,
        random_state: int = 7,
    ) -> None:
        super().__init__(name)
        self.estimator_cls_name = estimator_cls_name
        self.n_estimators = int(n_estimators)
        self.max_depth = max_depth
        self.random_state = int(random_state)
        self._model: Optional[Any] = None

    def _load_estimator_cls(self):
        from sklearn.ensemble import ExtraTreesRegressor, RandomForestRegressor

        registry = {
            "RandomForestRegressor": RandomForestRegressor,
            "ExtraTreesRegressor": ExtraTreesRegressor,
        }
        return registry[self.estimator_cls_name]

    def _fit_scaled(self, x_scaled: np.ndarray, y: np.ndarray) -> None:
        estimator_cls = self._load_estimator_cls()
        self._model = estimator_cls(
            n_estimators=self.n_estimators,
            max_depth=self.max_depth,
            random_state=self.random_state,
        )
        self._model.fit(x_scaled, y)

    def _predict_mean_scaled(self, x_scaled: np.ndarray) -> np.ndarray:
        if self._model is None:
            raise RuntimeError("model must be fit before prediction")
        return np.asarray(self._model.predict(x_scaled), dtype=float)

    def _estimate_local_uncertainty(self, x_scaled: np.ndarray) -> np.ndarray:
        if self._model is None:
            raise RuntimeError("model must be fit before prediction")
        estimators = getattr(self._model, "estimators_", [])
        if not estimators:
            return super()._estimate_local_uncertainty(x_scaled)
        per_tree = np.asarray([tree.predict(x_scaled) for tree in estimators], dtype=float)
        return np.std(per_tree, axis=0) + 1e-6


class SklearnDeterministicRegressorModel(BaseSurrogateModel):
    def __init__(self, name: str, estimator_factory: Callable[[], Any]) -> None:
        super().__init__(name)
        self.estimator_factory = estimator_factory
        self._model: Optional[Any] = None

    def _fit_scaled(self, x_scaled: np.ndarray, y: np.ndarray) -> None:
        self._model = self.estimator_factory()
        self._model.fit(x_scaled, y)

    def _predict_mean_scaled(self, x_scaled: np.ndarray) -> np.ndarray:
        if self._model is None:
            raise RuntimeError("model must be fit before prediction")
        return np.asarray(self._model.predict(x_scaled), dtype=float)


class SklearnProbabilisticRegressorModel(BaseSurrogateModel):
    def __init__(self, name: str, estimator_factory: Callable[[], Any]) -> None:
        super().__init__(name)
        self.estimator_factory = estimator_factory
        self._model: Optional[Any] = None

    def _fit_scaled(self, x_scaled: np.ndarray, y: np.ndarray) -> None:
        self._model = self.estimator_factory()
        self._model.fit(x_scaled, y)

    def _predict_mean_scaled(self, x_scaled: np.ndarray) -> np.ndarray:
        if self._model is None:
            raise RuntimeError("model must be fit before prediction")
        return np.asarray(self._model.predict(x_scaled), dtype=float)

    def fast_loo(self, x: np.ndarray, y: np.ndarray) -> Optional[Tuple[np.ndarray, np.ndarray]]:
        """Closed-form GP leave-one-out when backed by sklearn GaussianProcessRegressor."""
        cloned = self.clone().fit(x, y)
        gp = getattr(cloned, "_model", None)
        if gp is None or not hasattr(gp, "L_") or not hasattr(gp, "alpha_"):
            return None
        try:
            from scipy.linalg import cho_solve

            L = gp.L_
            alpha = np.asarray(gp.alpha_, dtype=float).reshape(-1)
            k_inv = cho_solve((L, True), np.eye(len(y)))
            diag = np.maximum(np.diag(k_inv), 1e-9)
            y_mean = float(getattr(gp, "_y_train_mean", 0.0))
            raw_std = float(getattr(gp, "_y_train_std", 1.0))
            y_std = raw_std if raw_std > 1e-12 else 1.0
            y_norm = (np.asarray(y, dtype=float).reshape(-1) - y_mean) / y_std
            loo_mean = (y_norm - alpha / diag) * y_std + y_mean
            loo_std = np.maximum(np.sqrt(1.0 / diag) * y_std, 1e-6)
            return loo_mean, loo_std
        except Exception:
            return None

    def predict(self, x: np.ndarray) -> PredictionResult:
        if self._model is None:
            raise RuntimeError("model must be fit before prediction")
        x = np.asarray(x, dtype=float)
        if x.ndim != 2:
            raise ValueError("x must be a 2D array")
        x_scaled = (x - self._x_mean) / self._x_std
        mean, std = self._model.predict(x_scaled, return_std=True)
        mean = np.asarray(mean, dtype=float).reshape(-1)
        std = np.asarray(std, dtype=float).reshape(-1)
        residual_floor = np.full(len(x_scaled), 0.35 * self._residual_scale, dtype=float)
        nearest_distance = self._nearest_train_distance(x_scaled)
        fused_std = np.sqrt(np.maximum(std ** 2 + residual_floor ** 2, 1e-12))
        return PredictionResult(
            mean=mean,
            std=fused_std,
            components={
                "posterior_std": std,
                "residual_floor_std": residual_floor,
                "nearest_train_distance": nearest_distance,
                "total_std": fused_std,
            },
        )


class FastIsotropicGPModel(BaseSurrogateModel):
    """Regularized isotropic Matern GP with exact closed-form LOO evaluation."""

    def __init__(self, name: str, nu: float = 2.5) -> None:
        super().__init__(name)
        self.nu = float(nu)
        self._gp: Optional[Any] = None

    def _fit_scaled(self, x_scaled: np.ndarray, y: np.ndarray) -> None:
        from sklearn.gaussian_process import GaussianProcessRegressor
        from sklearn.gaussian_process.kernels import ConstantKernel, Matern, WhiteKernel

        kernel = (
            ConstantKernel(1.0, (1e-2, 1e2))
            * Matern(length_scale=1.0, length_scale_bounds=(0.15, 25.0), nu=self.nu)
            + WhiteKernel(noise_level=5e-2, noise_level_bounds=(1e-4, 2.0))
        )
        self._gp = GaussianProcessRegressor(
            kernel=kernel,
            alpha=1e-5,
            normalize_y=True,
            n_restarts_optimizer=0,
            random_state=7,
        )
        self._gp.fit(x_scaled, y)

    def _predict_mean_scaled(self, x_scaled: np.ndarray) -> np.ndarray:
        if self._gp is None:
            raise RuntimeError("model must be fit before prediction")
        return np.asarray(self._gp.predict(x_scaled), dtype=float)

    def predict(self, x: np.ndarray) -> PredictionResult:
        if self._gp is None:
            raise RuntimeError("model must be fit before prediction")
        x = np.asarray(x, dtype=float)
        if x.ndim != 2:
            raise ValueError("x must be a 2D array")
        x_scaled = (x - self._x_mean) / self._x_std
        mean, std = self._gp.predict(x_scaled, return_std=True)
        mean = np.asarray(mean, dtype=float).reshape(-1)
        std = np.maximum(np.asarray(std, dtype=float).reshape(-1), 1e-6)
        nearest_distance = self._nearest_train_distance(x_scaled)
        return PredictionResult(
            mean=mean,
            std=std,
            components={
                "posterior_std": std,
                "nearest_train_distance": nearest_distance,
                "total_std": std,
            },
        )

    def fast_loo(self, x: np.ndarray, y: np.ndarray) -> Optional[Tuple[np.ndarray, np.ndarray]]:
        cloned = self.clone().fit(x, y)
        gp = cloned._gp
        if gp is None or not hasattr(gp, "L_") or not hasattr(gp, "alpha_"):
            return None
        try:
            from scipy.linalg import cho_solve

            L = gp.L_
            alpha = np.asarray(gp.alpha_, dtype=float).reshape(-1)
            k_inv = cho_solve((L, True), np.eye(len(y)))
            diag = np.maximum(np.diag(k_inv), 1e-9)
            y_mean = float(getattr(gp, "_y_train_mean", 0.0))
            raw_std = float(getattr(gp, "_y_train_std", 1.0))
            y_std = raw_std if raw_std > 1e-12 else 1.0
            y_norm = (np.asarray(y, dtype=float).reshape(-1) - y_mean) / y_std
            loo_mean = (y_norm - alpha / diag) * y_std + y_mean
            loo_std = np.maximum(np.sqrt(1.0 / diag) * y_std, 1e-6)
            return loo_mean, loo_std
        except Exception:
            return None


def _sklearn_available() -> bool:
    try:
        import sklearn  # type: ignore  # noqa: F401

        return True
    except Exception:
        return False


def _module_availability(module_name: str) -> Dict[str, Any]:
    try:
        __import__(module_name)
        return {
            "available": True,
            "dependency_state": "available",
            "install_hint": _dependency_install_hint(module_name),
            "import_error": None,
        }
    except ModuleNotFoundError:
        return {
            "available": False,
            "dependency_state": "missing_optional_dependency",
            "install_hint": _dependency_install_hint(module_name),
            "import_error": None,
        }
    except Exception as exc:
        error_text = str(exc)
        return {
            "available": False,
            "dependency_state": "runtime_dependency_missing" if "libomp.dylib" in error_text else "optional_dependency_error",
            "install_hint": _runtime_install_hint(module_name, error_text),
            "import_error": error_text,
        }


def _build_model_registry() -> Dict[str, Dict[str, Any]]:
    sklearn_ready = _sklearn_available()
    xgboost_status = _module_availability("xgboost")
    lightgbm_status = _module_availability("lightgbm")
    catboost_status = _module_availability("catboost")
    sklearn_optional = {
        "rf_64": {
            "factory": lambda: SklearnEnsembleTreeRegressorModel(
                name="rf_64",
                estimator_cls_name="RandomForestRegressor",
                n_estimators=64,
            ),
            "family": "tree_ensemble",
            "description": "Random forest ensemble with epistemic variance from tree disagreement.",
            "sample_regime": "small_to_medium",
            "uncertainty_source": "tree_disagreement",
            "optional_dependency": "scikit-learn",
            "available": sklearn_ready,
        },
        "extra_trees_64": {
            "factory": lambda: SklearnEnsembleTreeRegressorModel(
                name="extra_trees_64",
                estimator_cls_name="ExtraTreesRegressor",
                n_estimators=64,
            ),
            "family": "tree_ensemble",
            "description": "ExtraTrees ensemble with stronger randomization for exploratory surrogate behavior.",
            "sample_regime": "small_to_medium",
            "uncertainty_source": "tree_disagreement",
            "optional_dependency": "scikit-learn",
            "available": sklearn_ready,
        },
        "gbr_200": {
            "factory": lambda: SklearnDeterministicRegressorModel(
                name="gbr_200",
                estimator_factory=lambda: __import__("sklearn.ensemble", fromlist=["GradientBoostingRegressor"]).GradientBoostingRegressor(
                    n_estimators=200,
                    learning_rate=0.05,
                    max_depth=3,
                    random_state=7,
                ),
            ),
            "family": "boosting",
            "description": "Gradient boosting regressor for smoother nonlinear response surfaces.",
            "sample_regime": "medium",
            "uncertainty_source": "residual_plus_distance",
            "optional_dependency": "scikit-learn",
            "available": sklearn_ready,
        },
        "hist_gbr": {
            "factory": lambda: SklearnDeterministicRegressorModel(
                name="hist_gbr",
                estimator_factory=lambda: __import__("sklearn.ensemble", fromlist=["HistGradientBoostingRegressor"]).HistGradientBoostingRegressor(
                    max_depth=6,
                    learning_rate=0.05,
                    max_iter=200,
                    random_state=7,
                ),
            ),
            "family": "boosting",
            "description": "Histogram gradient boosting regressor for more expressive piecewise nonlinear fits.",
            "sample_regime": "medium",
            "uncertainty_source": "residual_plus_distance",
            "optional_dependency": "scikit-learn",
            "available": sklearn_ready,
        },
        "svr_rbf_c1": {
            "factory": lambda: SklearnDeterministicRegressorModel(
                name="svr_rbf_c1",
                estimator_factory=lambda: __import__("sklearn.svm", fromlist=["SVR"]).SVR(
                    kernel="rbf",
                    C=1.0,
                    gamma="scale",
                    epsilon=0.05,
                ),
            ),
            "family": "kernel",
            "description": "Support vector regressor with RBF kernel for robust small-sample nonlinear fits.",
            "sample_regime": "small",
            "uncertainty_source": "residual_plus_distance",
            "optional_dependency": "scikit-learn",
            "available": sklearn_ready,
        },
        "svr_rbf_c10": {
            "factory": lambda: SklearnDeterministicRegressorModel(
                name="svr_rbf_c10",
                estimator_factory=lambda: __import__("sklearn.svm", fromlist=["SVR"]).SVR(
                    kernel="rbf",
                    C=10.0,
                    gamma="scale",
                    epsilon=0.03,
                ),
            ),
            "family": "kernel",
            "description": "Higher-capacity RBF SVR for tighter nonlinear response surfaces once data becomes more stable.",
            "sample_regime": "small_to_medium",
            "uncertainty_source": "residual_plus_distance",
            "optional_dependency": "scikit-learn",
            "available": sklearn_ready,
        },
        "elastic_net_0.1": {
            "factory": lambda: SklearnDeterministicRegressorModel(
                name="elastic_net_0.1",
                estimator_factory=lambda: __import__("sklearn.linear_model", fromlist=["ElasticNet"]).ElasticNet(
                    alpha=0.1,
                    l1_ratio=0.35,
                    random_state=7,
                    max_iter=5000,
                ),
            ),
            "family": "linear",
            "description": "Elastic net regressor for noisy medium-dimensional settings with mixed sparsity and shrinkage.",
            "sample_regime": "small_to_medium",
            "uncertainty_source": "residual_plus_distance",
            "optional_dependency": "scikit-learn",
            "available": sklearn_ready,
        },
        "huber_linear": {
            "factory": lambda: SklearnDeterministicRegressorModel(
                name="huber_linear",
                estimator_factory=lambda: __import__("sklearn.linear_model", fromlist=["HuberRegressor"]).HuberRegressor(),
            ),
            "family": "linear",
            "description": "Huber regressor for robust linear fitting under outliers or measurement noise.",
            "sample_regime": "tiny_to_small",
            "uncertainty_source": "residual_plus_distance",
            "optional_dependency": "scikit-learn",
            "available": sklearn_ready,
        },
        "bayesian_ridge": {
            "factory": lambda: SklearnProbabilisticRegressorModel(
                name="bayesian_ridge",
                estimator_factory=lambda: __import__("sklearn.linear_model", fromlist=["BayesianRidge"]).BayesianRidge(),
            ),
            "family": "linear",
            "description": "Bayesian ridge regressor with posterior standard deviation for low-sample calibration.",
            "sample_regime": "tiny_to_small",
            "uncertainty_source": "posterior_std",
            "optional_dependency": "scikit-learn",
            "available": sklearn_ready,
        },
        "ard_regression": {
            "factory": lambda: SklearnProbabilisticRegressorModel(
                name="ard_regression",
                estimator_factory=lambda: __import__("sklearn.linear_model", fromlist=["ARDRegression"]).ARDRegression(),
            ),
            "family": "linear",
            "description": "Automatic relevance determination regression with posterior standard deviation and implicit feature sparsity.",
            "sample_regime": "tiny_to_small",
            "uncertainty_source": "posterior_std",
            "optional_dependency": "scikit-learn",
            "available": sklearn_ready,
        },
        "gpr_rbf": {
            "factory": lambda: SklearnProbabilisticRegressorModel(
                name="gpr_rbf",
                estimator_factory=lambda: __import__(
                    "sklearn.gaussian_process",
                    fromlist=["GaussianProcessRegressor"],
                ).GaussianProcessRegressor(
                    kernel=__import__(
                        "sklearn.gaussian_process.kernels",
                        fromlist=["ConstantKernel", "RBF", "WhiteKernel"],
                    ).ConstantKernel(1.0, (1e-3, 1e3))
                    * __import__(
                        "sklearn.gaussian_process.kernels",
                        fromlist=["ConstantKernel", "RBF", "WhiteKernel"],
                    ).RBF(length_scale=1.0, length_scale_bounds=(1e-2, 1e2))
                    + __import__(
                        "sklearn.gaussian_process.kernels",
                        fromlist=["ConstantKernel", "RBF", "WhiteKernel"],
                    ).WhiteKernel(noise_level=1e-3, noise_level_bounds=(1e-8, 1e0)),
                    alpha=1e-6,
                    normalize_y=True,
                    random_state=7,
                ),
            ),
            "family": "kernel",
            "description": "Gaussian process regressor with RBF kernel and posterior uncertainty for small-data inverse design.",
            "sample_regime": "small",
            "uncertainty_source": "posterior_std",
            "optional_dependency": "scikit-learn",
            "available": sklearn_ready,
        },
        "gpr_matern": {
            "factory": lambda: SklearnProbabilisticRegressorModel(
                name="gpr_matern",
                estimator_factory=lambda: __import__(
                    "sklearn.gaussian_process",
                    fromlist=["GaussianProcessRegressor"],
                ).GaussianProcessRegressor(
                    kernel=__import__(
                        "sklearn.gaussian_process.kernels",
                        fromlist=["ConstantKernel", "Matern", "WhiteKernel"],
                    ).ConstantKernel(1.0, (1e-3, 1e3))
                    * __import__(
                        "sklearn.gaussian_process.kernels",
                        fromlist=["ConstantKernel", "Matern", "WhiteKernel"],
                    ).Matern(length_scale=1.0, length_scale_bounds=(1e-2, 1e2), nu=2.5)
                    + __import__(
                        "sklearn.gaussian_process.kernels",
                        fromlist=["ConstantKernel", "Matern", "WhiteKernel"],
                    ).WhiteKernel(noise_level=1e-3, noise_level_bounds=(1e-8, 1e0)),
                    alpha=1e-6,
                    normalize_y=True,
                    random_state=7,
                ),
            ),
            "family": "kernel",
            "description": "Gaussian process regressor with Matern kernel for rougher response surfaces and calibrated posterior uncertainty.",
            "sample_regime": "small",
            "uncertainty_source": "posterior_std",
            "optional_dependency": "scikit-learn",
            "available": sklearn_ready,
        },
        "gpr_matern25_iso": {
            "factory": lambda: FastIsotropicGPModel(name="gpr_matern25_iso", nu=2.5),
            "family": "kernel",
            "description": "Regularized isotropic Matern-5/2 GP with exact closed-form LOO and calibrated posterior std for small-sample inverse design.",
            "sample_regime": "small",
            "uncertainty_source": "posterior_std",
            "optional_dependency": "scikit-learn",
            "available": sklearn_ready,
        },
        "gpr_matern15_iso": {
            "factory": lambda: FastIsotropicGPModel(name="gpr_matern15_iso", nu=1.5),
            "family": "kernel",
            "description": "Regularized isotropic Matern-3/2 GP for steeper or less smooth physical surfaces with exact closed-form LOO.",
            "sample_regime": "small",
            "uncertainty_source": "posterior_std",
            "optional_dependency": "scikit-learn",
            "available": sklearn_ready,
        },
        "xgb_regressor": {
            "factory": lambda: SklearnDeterministicRegressorModel(
                name="xgb_regressor",
                estimator_factory=lambda: __import__("xgboost", fromlist=["XGBRegressor"]).XGBRegressor(
                    n_estimators=256,
                    max_depth=5,
                    learning_rate=0.05,
                    subsample=0.9,
                    colsample_bytree=0.9,
                    objective="reg:squarederror",
                    random_state=7,
                    n_jobs=1,
                ),
            ),
            "family": "boosting",
            "description": "XGBoost regressor for richer tabular nonlinearities when the optional dependency is installed.",
            "sample_regime": "medium",
            "uncertainty_source": "residual_plus_distance",
            "optional_dependency": "xgboost",
            "available": xgboost_status["available"],
            "dependency_state": xgboost_status["dependency_state"],
            "install_hint": xgboost_status["install_hint"],
            "import_error": xgboost_status["import_error"],
        },
        "lightgbm_regressor": {
            "factory": lambda: SklearnDeterministicRegressorModel(
                name="lightgbm_regressor",
                estimator_factory=lambda: __import__("lightgbm", fromlist=["LGBMRegressor"]).LGBMRegressor(
                    n_estimators=256,
                    learning_rate=0.05,
                    max_depth=-1,
                    random_state=7,
                    n_jobs=1,
                ),
            ),
            "family": "boosting",
            "description": "LightGBM regressor for scalable gradient boosting once the optional dependency is available.",
            "sample_regime": "medium",
            "uncertainty_source": "residual_plus_distance",
            "optional_dependency": "lightgbm",
            "available": lightgbm_status["available"],
            "dependency_state": lightgbm_status["dependency_state"],
            "install_hint": lightgbm_status["install_hint"],
            "import_error": lightgbm_status["import_error"],
        },
        "catboost_regressor": {
            "factory": lambda: SklearnDeterministicRegressorModel(
                name="catboost_regressor",
                estimator_factory=lambda: __import__("catboost", fromlist=["CatBoostRegressor"]).CatBoostRegressor(
                    iterations=256,
                    depth=6,
                    learning_rate=0.05,
                    loss_function="RMSE",
                    verbose=False,
                    random_seed=7,
                ),
            ),
            "family": "boosting",
            "description": "CatBoost regressor for robust boosted tabular fits when the optional dependency is installed.",
            "sample_regime": "medium",
            "uncertainty_source": "residual_plus_distance",
            "optional_dependency": "catboost",
            "available": catboost_status["available"],
            "dependency_state": catboost_status["dependency_state"],
            "install_hint": catboost_status["install_hint"],
            "import_error": catboost_status["import_error"],
        },
    }
    registry: Dict[str, Dict[str, Any]] = {
        "mean_baseline": {
            "factory": MeanRegressor,
            "family": "baseline",
            "description": "Constant mean baseline used as a calibration floor.",
            "sample_regime": "tiny",
            "uncertainty_source": "global_residual",
            "available": True,
        },
        "linear": {
            "factory": LinearRegressionModel,
            "family": "linear",
            "description": "Ordinary least squares baseline for dominant linear trends.",
            "sample_regime": "tiny_to_small",
            "uncertainty_source": "residual_plus_distance",
            "available": True,
        },
        "ridge_alpha_0.01": {
            "factory": lambda: RidgeRegressionModel(alpha=0.01),
            "family": "linear",
            "description": "Lightly regularized linear model.",
            "sample_regime": "tiny_to_small",
            "uncertainty_source": "residual_plus_distance",
            "available": True,
        },
        "ridge_alpha_0.1": {
            "factory": lambda: RidgeRegressionModel(alpha=0.1),
            "family": "linear",
            "description": "Moderately regularized linear model.",
            "sample_regime": "tiny_to_small",
            "uncertainty_source": "residual_plus_distance",
            "available": True,
        },
        "ridge_alpha_1.0": {
            "factory": lambda: RidgeRegressionModel(alpha=1.0),
            "family": "linear",
            "description": "Stronger regularization for noisy low-sample regimes.",
            "sample_regime": "tiny_to_small",
            "uncertainty_source": "residual_plus_distance",
            "available": True,
        },
        "ridge_alpha_10.0": {
            "factory": lambda: RidgeRegressionModel(alpha=10.0),
            "family": "linear",
            "description": "Heavily regularized linear model for very noisy settings.",
            "sample_regime": "tiny",
            "uncertainty_source": "residual_plus_distance",
            "available": True,
        },
        "poly2_alpha_0.001": {
            "factory": lambda: PolynomialRegressionModel(alpha=0.001),
            "family": "polynomial",
            "description": "Quadratic surrogate with weak regularization.",
            "sample_regime": "small",
            "uncertainty_source": "residual_plus_distance",
            "available": True,
        },
        "poly2_alpha_0.1": {
            "factory": lambda: PolynomialRegressionModel(alpha=0.1),
            "family": "polynomial",
            "description": "Quadratic surrogate with moderate regularization.",
            "sample_regime": "small",
            "uncertainty_source": "residual_plus_distance",
            "available": True,
        },
        "poly2_alpha_1.0": {
            "factory": lambda: PolynomialRegressionModel(alpha=1.0),
            "family": "polynomial",
            "description": "Quadratic surrogate with stronger smoothing.",
            "sample_regime": "small",
            "uncertainty_source": "residual_plus_distance",
            "available": True,
        },
        "knn_3": {
            "factory": lambda: KNNRegressorModel(neighbors=3),
            "family": "local",
            "description": "Nearest-neighbor local averaging with tighter locality.",
            "sample_regime": "small_to_medium",
            "uncertainty_source": "neighbor_dispersion",
            "available": True,
        },
        "knn_5": {
            "factory": lambda: KNNRegressorModel(neighbors=5),
            "family": "local",
            "description": "Nearest-neighbor local averaging with smoother neighborhoods.",
            "sample_regime": "small_to_medium",
            "uncertainty_source": "neighbor_dispersion",
            "available": True,
        },
        "idw_power_1.0": {
            "factory": lambda: InverseDistanceRegressorModel(power=1.0),
            "family": "local",
            "description": "Inverse-distance weighted interpolation with softer locality.",
            "sample_regime": "small_to_medium",
            "uncertainty_source": "residual_plus_distance",
            "available": True,
        },
        "idw_power_2.0": {
            "factory": lambda: InverseDistanceRegressorModel(power=2.0),
            "family": "local",
            "description": "Inverse-distance weighted interpolation with sharper locality.",
            "sample_regime": "small_to_medium",
            "uncertainty_source": "residual_plus_distance",
            "available": True,
        },
        "rbf_ls_0.75": {
            "factory": lambda: RBFKernelRegressorModel(length_scale=0.75),
            "family": "kernel",
            "description": "RBF kernel regressor with shorter length scale for local nonlinear structure.",
            "sample_regime": "small",
            "uncertainty_source": "kernel_similarity",
            "available": True,
        },
        "rbf_ls_1.5": {
            "factory": lambda: RBFKernelRegressorModel(length_scale=1.5),
            "family": "kernel",
            "description": "RBF kernel regressor with smoother global bias.",
            "sample_regime": "small",
            "uncertainty_source": "kernel_similarity",
            "available": True,
        },
        "laplacian_ls_0.75": {
            "factory": lambda: LaplacianKernelRegressorModel(length_scale=0.75),
            "family": "kernel",
            "description": "Laplacian kernel regressor for sharper local response transitions.",
            "sample_regime": "small",
            "uncertainty_source": "kernel_similarity",
            "available": True,
        },
        "laplacian_ls_1.5": {
            "factory": lambda: LaplacianKernelRegressorModel(length_scale=1.5),
            "family": "kernel",
            "description": "Laplacian kernel regressor with smoother decay.",
            "sample_regime": "small",
            "uncertainty_source": "kernel_similarity",
            "available": True,
        },
        "local_linear_bw_0.75": {
            "factory": lambda: LocalLinearRegressionModel(bandwidth=0.75),
            "family": "local",
            "description": "Locally weighted linear regression with tighter neighborhoods.",
            "sample_regime": "small",
            "uncertainty_source": "residual_plus_distance",
            "available": True,
        },
        "local_linear_bw_1.5": {
            "factory": lambda: LocalLinearRegressionModel(bandwidth=1.5),
            "family": "local",
            "description": "Locally weighted linear regression with smoother neighborhoods.",
            "sample_regime": "small",
            "uncertainty_source": "residual_plus_distance",
            "available": True,
        },
    }
    registry.update(sklearn_optional)
    return registry


DEFAULT_MODEL_ZOO_NAMES = [
    "mean_baseline",
    "linear",
    "bayesian_ridge",
    "ard_regression",
    "huber_linear",
    "ridge_alpha_0.01",
    "ridge_alpha_0.1",
    "ridge_alpha_1.0",
    "poly2_alpha_0.001",
    "poly2_alpha_0.1",
    "knn_3",
    "knn_5",
    "idw_power_1.0",
    "idw_power_2.0",
    "rbf_ls_0.75",
    "rbf_ls_1.5",
    "gpr_rbf",
    "gpr_matern",
    "svr_rbf_c1",
    "elastic_net_0.1",
    "laplacian_ls_0.75",
    "local_linear_bw_0.75",
    "rf_64",
    "gbr_200",
]


def _append_available_model_names(
    registry: Dict[str, Dict[str, Any]],
    target: List[str],
    *names: str,
) -> None:
    for name in names:
        item = registry.get(name)
        if not item or not item.get("available", True):
            continue
        if name not in target:
            target.append(name)


def recommend_inverse_bma_model_zoo(
    dimension: int,
    history_size: int = 0,
) -> List[str]:
    """Pruned heterogeneous BMA surrogate pool validated on 4 real-world inverse datasets."""
    registry = _build_model_registry()
    dimension = max(int(dimension or 1), 1)
    history_size = max(int(history_size or 0), 0)
    names: List[str] = []
    _append_available_model_names(
        registry,
        names,
        "bayesian_ridge",
        "ard_regression",
        "huber_linear",
        "gpr_matern25_iso",
        "gpr_matern15_iso",
        "svr_rbf_c10",
        "knn_3",
    )
    if dimension <= 8 and history_size >= 8:
        _append_available_model_names(registry, names, "poly2_alpha_0.1")
    if history_size >= 10:
        _append_available_model_names(registry, names, "extra_trees_64", "rf_64")
    if len(names) < 5:
        _append_available_model_names(registry, names, "linear", "ridge_alpha_0.1", "rbf_ls_0.75", "idw_power_1.0")
    return names


def recommend_model_zoo_names(
    dimension: int,
    history_size: int = 0,
    response_profile: str = "unknown",
) -> List[str]:
    registry = _build_model_registry()
    dimension = max(int(dimension or 1), 1)
    history_size = max(int(history_size or 0), 0)
    response_profile = str(response_profile or "unknown").lower()
    names: List[str] = []
    low_dimension = dimension <= 6
    medium_dimension = dimension <= 10
    high_dimension = dimension >= 10
    very_high_dimension = dimension >= 16

    # Pruned robust linear core (avoids 9x collinear ridge clones diluting BMA weights).
    _append_available_model_names(
        registry,
        names,
        "linear",
        "bayesian_ridge",
        "ard_regression",
        "huber_linear",
        "elastic_net_0.1",
    )
    if high_dimension:
        _append_available_model_names(registry, names, "ridge_alpha_10.0")

    tiny_history = history_size <= max(5, dimension + 2)
    moderate_history = history_size >= max(8, dimension * 2)
    early_tree_history = history_size >= 10
    rich_history = history_size >= max(12, dimension * 5)
    very_rich_history = history_size >= max(16, dimension * 6)
    smooth_response = response_profile == "smooth"
    rough_response = response_profile in {"rough", "noisy", "rough_noisy"}

    if tiny_history:
        if high_dimension:
            _append_available_model_names(registry, names, "svr_rbf_c1")
        else:
            _append_available_model_names(registry, names, "gpr_matern25_iso", "knn_3", "rbf_ls_0.75")
    else:
        _append_available_model_names(registry, names, "svr_rbf_c10")
        if not very_high_dimension:
            _append_available_model_names(registry, names, "knn_3", "gpr_matern25_iso", "gpr_matern15_iso")
        if low_dimension and not rough_response:
            _append_available_model_names(registry, names, "gpr_rbf", "gpr_matern")
        if dimension <= 8:
            _append_available_model_names(registry, names, "poly2_alpha_0.1")

    if moderate_history and not high_dimension:
        _append_available_model_names(registry, names, "rbf_ls_1.5")

    if early_tree_history or rich_history:
        _append_available_model_names(
            registry,
            names,
            "extra_trees_64",
            "rf_64",
            "catboost_regressor",
            "xgb_regressor",
            "lightgbm_regressor",
        )

    if very_rich_history:
        _append_available_model_names(
            registry,
            names,
            "gbr_200",
            "hist_gbr",
        )

    if smooth_response and low_dimension:
        _append_available_model_names(registry, names, "gpr_rbf", "gpr_matern", "rbf_ls_1.5")
    if rough_response:
        _append_available_model_names(
            registry,
            names,
            "huber_linear",
            "elastic_net_0.1",
            "extra_trees_64",
            "rf_64",
            "catboost_regressor",
            "xgb_regressor",
            "lightgbm_regressor",
        )
        for removable in ["gpr_rbf", "gpr_matern", "local_linear_bw_1.5"]:
            if removable in names and not smooth_response:
                names.remove(removable)

    # Guarantee a reasonably diverse ensemble even in constrained environments.
    if len(names) < 5:
        _append_available_model_names(
            registry,
            names,
            "poly2_alpha_0.1",
            "knn_3",
            "idw_power_1.0",
            "rbf_ls_0.75",
            "laplacian_ls_0.75",
        )
    return names


def describe_recommended_model_zoo(
    dimension: int,
    history_size: int = 0,
    response_profile: str = "unknown",
) -> Dict[str, Any]:
    dimension = max(int(dimension or 1), 1)
    history_size = max(int(history_size or 0), 0)
    response_profile = str(response_profile or "unknown").lower()
    recommended = recommend_model_zoo_names(
        dimension=dimension,
        history_size=history_size,
        response_profile=response_profile,
    )
    catalog = list_model_catalog()
    catalog_by_name = {item["name"]: item for item in catalog}
    families = sorted({catalog_by_name[name]["family"] for name in recommended if name in catalog_by_name})
    low_dimension = dimension <= 6
    high_dimension = dimension >= 10
    very_high_dimension = dimension >= 16
    dimension_band = "low" if low_dimension else "medium" if not high_dimension else "high" if not very_high_dimension else "very_high"

    if history_size <= max(5, dimension + 2):
        stage = "cold_start"
        rationale = [
            "prioritize stable low-capacity surrogates for tiny datasets",
            "delay heavier nonlinear ensembles until real observations accumulate",
        ]
    elif history_size >= max(16, dimension * 6):
        stage = "rich_history"
        rationale = [
            "expand into tree ensemble and boosting models once enough observations exist",
            "retain linear and kernel anchors for calibration stability",
        ]
    elif history_size >= max(8, dimension * 3):
        stage = "growing_history"
        rationale = [
            "introduce broader nonlinear surrogates as the search surface becomes identifiable",
            "preserve a cross-family ensemble to reduce single-model bias",
        ]
    else:
        stage = "early_signal"
        rationale = [
            "blend core linear models with local and kernel models for mixed exploitation and exploration",
            "delay heavier ensemble models until the observation count is more reliable",
        ]

    if high_dimension:
        rationale.append("favor robust linear shrinkage and tree models over fragile local or quadratic surrogates in higher dimensions")
    elif low_dimension:
        rationale.append("retain GP and local-linear surrogates because low-dimensional geometry is still exploitable")

    suppressed_groups: List[str] = []
    if high_dimension:
        suppressed_groups.append("reduced quadratic, GP, and local-linear surrogates for high-dimensional stability")
    if response_profile in {"rough", "noisy", "rough_noisy"}:
        suppressed_groups.append("suppressed fragile GP and local-linear models under rough or noisy response behavior")
    if history_size <= max(5, dimension + 2):
        suppressed_groups.append("deferred tree ensemble and boosting models until enough observations accumulate")

    unavailable_optional = sorted(
        {
            item["optional_dependency"]
            for item in catalog
            if item.get("optional_dependency") and not item.get("available", True)
        }
    )

    family_counts: Dict[str, int] = {}
    for name in recommended:
        family = catalog_by_name.get(name, {}).get("family", "unknown")
        family_counts[family] = family_counts.get(family, 0) + 1

    return {
        "dimension": dimension,
        "dimension_band": dimension_band,
        "history_size": history_size,
        "response_profile": response_profile,
        "stage": stage,
        "model_zoo": recommended,
        "model_count": len(recommended),
        "families": families,
        "rationale": rationale,
        "diagnostics": {
            "family_counts": family_counts,
            "suppressed_groups": suppressed_groups,
            "unavailable_optional_dependencies": unavailable_optional,
        },
    }


def list_available_model_names() -> List[str]:
    return sorted(name for name, item in _build_model_registry().items() if item.get("available", True))


def list_model_catalog() -> List[Dict[str, Any]]:
    default_enabled = set(DEFAULT_MODEL_ZOO_NAMES)
    catalog = []
    for name, item in sorted(_build_model_registry().items()):
        optional_dependency = item.get("optional_dependency")
        available = bool(item.get("available", True))
        catalog.append(
            {
                "name": name,
                "family": item.get("family", "unknown"),
                "description": item.get("description", ""),
                "sample_regime": item.get("sample_regime", "unknown"),
                "uncertainty_source": item.get("uncertainty_source", "residual_plus_distance"),
                "available": available,
                "default_enabled": name in default_enabled,
                "optional_dependency": optional_dependency,
                "dependency_state": item.get("dependency_state")
                or ("available" if available else ("missing_optional_dependency" if optional_dependency else "missing_required_dependency")),
                "install_hint": None if available else (item.get("install_hint") or _dependency_install_hint(optional_dependency)),
                "import_error": item.get("import_error"),
                "is_booster": item.get("family", "unknown") in BOOSTER_FAMILIES,
            }
        )
    return catalog


def annotate_model_catalog(
    catalog: Optional[List[Dict[str, Any]]] = None,
    *,
    recommended_names: Optional[List[str]] = None,
    selected_names: Optional[List[str]] = None,
) -> List[Dict[str, Any]]:
    annotated = [dict(item) for item in (catalog if catalog is not None else list_model_catalog())]
    recommended_set = set(recommended_names or [])
    selected_set = set(selected_names or [])
    for item in annotated:
        name = item["name"]
        is_selected = name in selected_set
        is_recommended = name in recommended_set
        available = bool(item.get("available", True))
        item["selected"] = is_selected
        item["recommended_now"] = is_recommended
        if is_selected:
            selection_state = "selected"
        elif not available:
            selection_state = "missing_optional_dependency"
        elif is_recommended:
            selection_state = "recommended_now"
        else:
            selection_state = "available"
        item["selection_state"] = selection_state
        if item.get("is_booster") and available and is_recommended and not is_selected:
            item["upgrade_hint"] = "append to the booster bundle"
        elif not available and item.get("optional_dependency"):
            item["upgrade_hint"] = str(item.get("install_hint") or "install %s to enable" % item["optional_dependency"])
        else:
            item["upgrade_hint"] = None
    return annotated


def build_model_zoo_advice(
    selected_names: Optional[List[str]] = None,
    *,
    dimension: Optional[int] = None,
    history_size: int = 0,
    response_profile: str = "unknown",
) -> Dict[str, Any]:
    registry = _build_model_registry()
    catalog = list_model_catalog()
    recommended_names: List[str] = []
    if dimension is not None:
        recommended_names = recommend_model_zoo_names(
            dimension=dimension,
            history_size=history_size,
            response_profile=response_profile,
        )
    selected = [str(item) for item in (selected_names or []) if str(item).strip()]
    selected_set = set(selected)
    unknown_names = [name for name in selected if name not in registry]
    unavailable_models: List[Dict[str, Any]] = []
    missing_optional_dependencies: List[str] = []
    install_hints: List[str] = []
    for name in selected:
        item = registry.get(name)
        if not item:
            continue
        if not item.get("available", True):
            dependency = item.get("optional_dependency")
            dependency_state = item.get("dependency_state") or (
                "missing_optional_dependency" if dependency else "missing_required_dependency"
            )
            unavailable_models.append(
                {
                    "name": name,
                    "family": item.get("family", "unknown"),
                    "available": False,
                    "dependency_state": dependency_state,
                    "optional_dependency": dependency,
                    "install_hint": item.get("install_hint") or _dependency_install_hint(dependency),
                    "import_error": item.get("import_error"),
                    "description": item.get("description", ""),
                    "sample_regime": item.get("sample_regime", "unknown"),
                }
            )
            if dependency:
                missing_optional_dependencies.append(dependency)
                hint = item.get("install_hint") or _dependency_install_hint(dependency)
                if hint:
                    install_hints.append(hint)

    if any(name in BOOSTING_OPTIONAL_DEPENDENCIES for name in missing_optional_dependencies):
        install_hints.append("python3 -m pip install -r requirements-boosting.txt")

    recommended_booster_upgrades = []
    if recommended_names:
        recommended_set = set(recommended_names)
        for item in catalog:
            if item["name"] not in recommended_set:
                continue
            if item["name"] in selected_set:
                continue
            if not item.get("available", True):
                continue
            if item.get("is_booster"):
                recommended_booster_upgrades.append(
                    {
                        "name": item["name"],
                        "family": item.get("family", "unknown"),
                        "description": item.get("description", ""),
                        "sample_regime": item.get("sample_regime", "unknown"),
                        "uncertainty_source": item.get("uncertainty_source", "residual_plus_distance"),
                        "optional_dependency": item.get("optional_dependency"),
                        "upgrade_hint": item.get("upgrade_hint") or "append to the booster bundle",
                    }
                )

    available_catalog = annotate_model_catalog(
        catalog,
        recommended_names=recommended_names or None,
        selected_names=selected or None,
    )
    available_recommended_names = [item["name"] for item in available_catalog if item.get("recommended_now")]
    selection_state_counts: Dict[str, int] = {}
    for item in available_catalog:
        state = str(item.get("selection_state") or "available")
        selection_state_counts[state] = selection_state_counts.get(state, 0) + 1

    booster_bundle = [
        item["name"]
        for item in available_catalog
        if item.get("is_booster") and item.get("recommended_now") and item.get("available", True)
    ]
    return {
        "selected_names": selected,
        "recommended_names": recommended_names,
        "recommended_now_names": available_recommended_names,
        "recommended_now_count": len(available_recommended_names),
        "available_booster_upgrades": recommended_booster_upgrades,
        "available_booster_upgrade_names": [item["name"] for item in recommended_booster_upgrades],
        "available_booster_upgrade_count": len(recommended_booster_upgrades),
        "booster_bundle_names": booster_bundle,
        "missing_optional_dependencies": _unique_non_empty(missing_optional_dependencies),
        "unknown_names": _unique_non_empty(unknown_names),
        "unavailable_models": unavailable_models,
        "install_hints": _unique_non_empty(install_hints),
        "selection_state_counts": selection_state_counts,
    }


def resolve_model_zoo_names(
    selected_names: Optional[List[str]] = None,
    *,
    dimension: Optional[int] = None,
    history_size: int = 0,
    response_profile: str = "unknown",
) -> List[str]:
    if selected_names:
        names = list(selected_names)
    else:
        names = recommend_model_zoo_names(
            dimension=dimension or 1,
            history_size=history_size,
            response_profile=response_profile,
        )
    registry = _build_model_registry()
    unknown = [name for name in names if name not in registry]
    if unknown:
        raise ValueError("unsupported model_zoo entries: %s" % ", ".join(sorted(unknown)))
    unavailable = [name for name in names if not registry[name].get("available", True)]
    if unavailable:
        raise ValueError("model_zoo entries require optional dependencies: %s" % ", ".join(sorted(unavailable)))
    if not names:
        raise ValueError("model_zoo cannot be empty")
    return names


def build_default_model_zoo(
    selected_names: Optional[List[str]] = None,
    *,
    dimension: Optional[int] = None,
    history_size: int = 0,
    response_profile: str = "unknown",
) -> List[BaseSurrogateModel]:
    registry = _build_model_registry()
    names = resolve_model_zoo_names(
        selected_names,
        dimension=dimension,
        history_size=history_size,
        response_profile=response_profile,
    )
    return [registry[name]["factory"]() for name in names]
