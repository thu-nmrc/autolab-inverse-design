from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List

import numpy as np

from quant_inverse_system.core.types import ModelMetric
from quant_inverse_system.modeling.base import BaseSurrogateModel, PredictionResult, mae, rmse


@dataclass
class EnsemblePrediction:
    mean: np.ndarray
    std: np.ndarray
    epistemic_std: np.ndarray
    aleatoric_std: np.ndarray
    components: Dict[str, np.ndarray]
    per_model_mean: Dict[str, np.ndarray]
    per_model_std: Dict[str, np.ndarray]


class ModelEnsemble:
    def __init__(self, models: List[BaseSurrogateModel], bma_temperature: float = 2.0) -> None:
        self.models = models
        self.bma_temperature = float(bma_temperature)
        self.metrics: List[ModelMetric] = []
        self.weights: Dict[str, float] = {}
        self.std_scales: Dict[str, float] = {}

    def fit(self, x: np.ndarray, y: np.ndarray) -> "ModelEnsemble":
        x = np.asarray(x, dtype=float)
        y = np.asarray(y, dtype=float).reshape(-1)
        self.metrics = self._evaluate_models(x, y)
        self.weights = {metric.model_name: metric.weight for metric in self.metrics}
        self.std_scales = {metric.model_name: float(metric.std_scale or 1.0) for metric in self.metrics}
        for model in self.models:
            model.fit(x, y)
        return self

    def predict(self, x: np.ndarray) -> EnsemblePrediction:
        x = np.asarray(x, dtype=float)
        per_model_mean: Dict[str, np.ndarray] = {}
        per_model_std: Dict[str, np.ndarray] = {}
        component_accumulators: Dict[str, np.ndarray] = {}
        ensemble_mean = np.zeros(len(x), dtype=float)
        second_moment = np.zeros(len(x), dtype=float)

        for model in self.models:
            weight = self.weights.get(model.name, 0.0)
            prediction = model.predict(x)
            std_scale = float(self.std_scales.get(model.name, 1.0))
            calibrated_std = np.asarray(prediction.std, dtype=float) * std_scale
            per_model_mean[model.name] = prediction.mean
            per_model_std[model.name] = calibrated_std
            ensemble_mean += weight * prediction.mean
            second_moment += weight * (calibrated_std ** 2 + prediction.mean ** 2)
            adjusted_components = {}
            for key, values in (prediction.components or {}).items():
                values_np = np.asarray(values, dtype=float)
                adjusted_components[key] = values_np * std_scale if key.endswith("_std") else values_np
            adjusted_components["total_std"] = calibrated_std
            adjusted_components["std_scale"] = np.full(len(x), std_scale, dtype=float)
            for key, values in adjusted_components.items():
                component_accumulators[key] = component_accumulators.get(
                    key,
                    np.zeros(len(x), dtype=float),
                ) + weight * values

        variance = np.maximum(second_moment - ensemble_mean ** 2, 1e-9)
        aleatoric_variance = np.zeros(len(x), dtype=float)
        for model in self.models:
            weight = self.weights.get(model.name, 0.0)
            if weight <= 0.0:
                continue
            aleatoric_variance += weight * (per_model_std[model.name] ** 2)
        epistemic_variance = np.maximum(variance - aleatoric_variance, 1e-9)
        total_std = np.sqrt(variance)
        return EnsemblePrediction(
            mean=ensemble_mean,
            std=total_std,
            epistemic_std=np.sqrt(epistemic_variance),
            aleatoric_std=np.sqrt(np.maximum(aleatoric_variance, 1e-9)),
            components={
                **component_accumulators,
                "epistemic_std": np.sqrt(epistemic_variance),
                "aleatoric_std": np.sqrt(np.maximum(aleatoric_variance, 1e-9)),
                "total_std": total_std,
            },
            per_model_mean=per_model_mean,
            per_model_std=per_model_std,
        )

    def rank_models_for_target(
        self,
        candidate_index: int,
        target_y: float,
        prediction: EnsemblePrediction,
        top_k: int = 3,
    ) -> List[str]:
        scored = []
        for model in self.models:
            predicted = prediction.per_model_mean[model.name][candidate_index]
            gap = abs(predicted - target_y)
            scored.append((gap, model.name))
        scored.sort(key=lambda item: item[0])
        return [name for _, name in scored[:top_k]]

    def _evaluate_models(self, x: np.ndarray, y: np.ndarray) -> List[ModelMetric]:
        metrics: List[ModelMetric] = []
        losses: List[float] = []
        sample_count = len(x)
        y_scale = max(float(np.std(y)), 1e-6) if sample_count > 1 else 1.0
        use_kfold = sample_count > 12
        folds: List[List[int]] = []
        if use_kfold:
            k_folds = min(5, sample_count)
            order = np.argsort(y)
            folds = [order[k::k_folds].tolist() for k in range(k_folds)]

        for model in self.models:
            fast_loo_fn = getattr(model, "fast_loo", None)
            loo_result = fast_loo_fn(x, y) if (callable(fast_loo_fn) and sample_count >= 4) else None
            if loo_result is not None:
                predictions_arr, stds = loo_result
                predictions_arr = np.asarray(predictions_arr, dtype=float).reshape(-1)
                stds = np.maximum(np.asarray(stds, dtype=float).reshape(-1), 1e-6)
                residuals = y - predictions_arr
            elif sample_count < 3:
                fitted = model.clone().fit(x, y)
                prediction = fitted.predict(x)
                residuals = y - prediction.mean
                stds = np.maximum(np.asarray(prediction.std, dtype=float), 1e-6)
            elif use_kfold:
                predictions_arr = np.zeros(sample_count, dtype=float)
                stds = np.zeros(sample_count, dtype=float)
                for val_idx in folds:
                    mask = np.ones(sample_count, dtype=bool)
                    mask[val_idx] = False
                    fitted = model.clone().fit(x[mask], y[mask])
                    held_out = fitted.predict(x[val_idx])
                    predictions_arr[val_idx] = held_out.mean
                    stds[val_idx] = held_out.std
                stds = np.maximum(stds, 1e-6)
                residuals = y - predictions_arr
            else:
                predictions = []
                stds_list = []
                actuals = []
                for idx in range(sample_count):
                    mask = np.ones(sample_count, dtype=bool)
                    mask[idx] = False
                    fitted = model.clone().fit(x[mask], y[mask])
                    held_out = fitted.predict(x[idx : idx + 1])
                    predictions.append(float(held_out.mean[0]))
                    stds_list.append(float(held_out.std[0]))
                    actuals.append(float(y[idx]))
                residuals = np.asarray(actuals) - np.asarray(predictions)
                stds = np.maximum(np.asarray(stds_list, dtype=float), 1e-6)

            mae_value = mae(residuals)
            rmse_value = rmse(residuals)
            calibration_error = float(np.mean(np.abs(np.abs(residuals) - stds)))
            mean_predicted_std = float(np.mean(stds)) if len(stds) else 0.0
            calibration_ratio = float(np.mean(np.abs(residuals)) / max(mean_predicted_std, 1e-6))
            standardized_abs = np.abs(residuals) / np.maximum(stds, 1e-6)
            empirical_scale_68 = float(np.quantile(standardized_abs, 0.68)) if len(standardized_abs) else calibration_ratio
            empirical_scale_95 = float(np.quantile(standardized_abs, 0.95) / 2.0) if len(standardized_abs) else calibration_ratio
            std_scale = float(np.clip(0.7 * empirical_scale_68 + 0.3 * empirical_scale_95, 0.45, 2.8))
            interval_coverage_1sigma = float(np.mean(np.abs(residuals) <= stds)) if len(stds) else 0.0
            interval_coverage_2sigma = float(np.mean(np.abs(residuals) <= 2.0 * stds)) if len(stds) else 0.0
            if 0.85 <= calibration_ratio <= 1.15 and 0.55 <= interval_coverage_1sigma <= 0.8:
                calibration_status = "well_calibrated"
            elif calibration_ratio < 0.85:
                calibration_status = "underconfident"
            elif calibration_ratio > 1.15:
                calibration_status = "overconfident"
            else:
                calibration_status = "mixed"
            reliability_penalty = (
                abs(interval_coverage_1sigma - 0.68)
                + 0.6 * abs(interval_coverage_2sigma - 0.95)
                + 0.35 * abs(np.log(max(calibration_ratio, 1e-6)))
            )
            reliability_score = float(1.0 / (1.0 + reliability_penalty))

            # Standardized MAE + calibrated Gaussian NLL for Softmax-BMA weighting.
            scaled_std = np.maximum((stds * std_scale) / y_scale, 0.08)
            z_scores = (residuals / y_scale) / scaled_std
            nll = float(np.mean(0.5 * np.minimum(z_scores ** 2, 12.0) + np.log(scaled_std)))
            losses.append(0.70 * (mae_value / y_scale) + 0.30 * max(nll + 1.0, 0.0))

            metrics.append(
                ModelMetric(
                    model_name=model.name,
                    mae=mae_value,
                    rmse=rmse_value,
                    calibration_error=calibration_error,
                    weight=0.0,
                    mean_predicted_std=mean_predicted_std,
                    calibration_ratio=calibration_ratio,
                    std_scale=std_scale,
                    calibration_status=calibration_status,
                    interval_coverage_1sigma=interval_coverage_1sigma,
                    interval_coverage_2sigma=interval_coverage_2sigma,
                    reliability_score=reliability_score,
                )
            )

        if metrics:
            loss_arr = np.asarray(losses, dtype=float)
            spread = max(float(np.std(loss_arr)), 0.15)
            logits = -self.bma_temperature * (loss_arr - float(loss_arr.min())) / spread
            raw_weights = np.exp(np.clip(logits, -20.0, 0.0))
            total_weight = float(np.sum(raw_weights)) or 1.0
            for metric, weight in zip(metrics, raw_weights):
                metric.weight = float(weight / total_weight)
        metrics.sort(key=lambda item: (-item.weight, item.mae))
        return metrics
