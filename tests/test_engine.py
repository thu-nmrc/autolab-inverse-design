import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from quant_inverse_system.config import TaskConfig
from quant_inverse_system.core.exchange import parse_observation_csv, records_to_csv
from quant_inverse_system.core.engine import OptimizationEngine
from quant_inverse_system.modeling.baselines import recommend_model_zoo_names
from quant_inverse_system.optimization.sampling import latin_hypercube
from quant_inverse_system.storage.base import ExperimentStore
from quant_inverse_system.storage.factory import create_store, describe_database_target, resolve_database_target
from quant_inverse_system.storage.postgres_store import PostgresExperimentStore
from quant_inverse_system.storage.sqlite_store import SQLiteExperimentStore

try:
    import botorch  # type: ignore  # noqa: F401

    BOTORCH_AVAILABLE = True
except Exception:
    BOTORCH_AVAILABLE = False


def hidden_objective(x):
    return 25.0 + 2.0 * (x[0] - 1.5) ** 2 + 3.0 * (x[1] - 0.25) ** 2


class EngineTests(unittest.TestCase):
    def make_config(self):
        return TaskConfig.from_dict(
            {
                "project_id": "default",
                "task_id": "unit-demo",
                "task_name": "Unit Demo",
                "target_y": 25.0,
                "tolerance": 0.7,
                "batch_size": 3,
                "initial_samples": 6,
                "candidate_pool_size": 96,
                "random_seed": 5,
                "variables": [
                    {"name": "x1", "lower_bound": -1.0, "upper_bound": 3.0},
                    {"name": "x2", "lower_bound": -1.0, "upper_bound": 2.0},
                ],
            }
        )

    def test_latin_hypercube_bounds(self):
        import numpy as np

        samples = latin_hypercube(12, 3, np.random.default_rng(3))
        self.assertEqual(samples.shape, (12, 3))
        self.assertTrue((samples >= 0.0).all())
        self.assertTrue((samples <= 1.0).all())

    def test_task_config_supports_custom_model_zoo(self):
        config = TaskConfig.from_dict(
            {
                "project_id": "default",
                "task_id": "model-zoo-demo",
                "task_name": "Model Zoo Demo",
                "target_y": 20.0,
                "tolerance": 0.5,
                "model_zoo": ["linear", "rbf_ls_0.75", "local_linear_bw_0.75"],
                "variables": [
                    {"name": "x1", "lower_bound": -1.0, "upper_bound": 1.0},
                    {"name": "x2", "lower_bound": -1.0, "upper_bound": 1.0},
                ],
            }
        )
        self.assertEqual(config.model_zoo, ["linear", "rbf_ls_0.75", "local_linear_bw_0.75"])

    def test_validation_rejects_unknown_model_zoo_entries(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "system.db")
            engine = OptimizationEngine(SQLiteExperimentStore(db_path))
            result = engine.validate_task_payload(
                {
                    "project_id": "default",
                    "task_id": "invalid-model-zoo",
                    "task_name": "Invalid Model Zoo",
                    "target_y": 20.0,
                    "tolerance": 0.5,
                    "model_zoo": ["linear", "does_not_exist"],
                    "variables": [
                        {"name": "x1", "lower_bound": -1.0, "upper_bound": 1.0},
                        {"name": "x2", "lower_bound": -1.0, "upper_bound": 1.0},
                    ],
                }
            )
            self.assertFalse(result["valid"])
            self.assertIn("unsupported model_zoo entries", result["errors"][0]["message"])

    def test_preview_respects_custom_model_zoo(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "system.db")
            engine = OptimizationEngine(SQLiteExperimentStore(db_path))
            config = TaskConfig.from_dict(
                {
                    "project_id": "default",
                    "task_id": "custom-zoo-task",
                    "task_name": "Custom Zoo Task",
                    "target_y": 25.0,
                    "tolerance": 0.7,
                    "batch_size": 2,
                    "initial_samples": 4,
                    "candidate_pool_size": 48,
                    "random_seed": 5,
                    "model_zoo": ["linear", "knn_3", "rbf_ls_0.75", "local_linear_bw_0.75"],
                    "variables": [
                        {"name": "x1", "lower_bound": -1.0, "upper_bound": 3.0},
                        {"name": "x2", "lower_bound": -1.0, "upper_bound": 2.0},
                    ],
                }
            )
            engine.create_task(config)
            proposals = engine.bootstrap_task(config.task_id)
            engine.record_observations(
                config.task_id,
                [{"proposal_id": item.proposal_id, "y_real": hidden_objective(item.x)} for item in proposals],
            )
            preview = engine.preview_optimizer_plan(config.task_id)
            self.assertTrue(preview["preview"])
            self.assertEqual(len(preview["metrics"]), 4)
            validation = engine.validate_task_payload(config.to_dict())
            self.assertTrue(validation["valid"])
            self.assertEqual(validation["summary"]["model_count"], 4)

    def test_task_config_accepts_optional_objectives_shell(self):
        config = TaskConfig.from_dict(
            {
                "project_id": "default",
                "task_id": "objective-shell-demo",
                "task_name": "Objective Shell Demo",
                "target_y": 20.0,
                "tolerance": 0.5,
                "objectives": [
                    {"name": "yield", "target_y": 20.0, "tolerance": 0.5, "weight": 0.7},
                    {"name": "stability", "target_y": 18.5, "tolerance": 0.8, "weight": 0.3},
                ],
                "variables": [
                    {"name": "x1", "lower_bound": -1.0, "upper_bound": 1.0},
                    {"name": "x2", "lower_bound": -1.0, "upper_bound": 1.0},
                ],
            }
        )
        self.assertEqual(len(config.objectives), 2)
        self.assertEqual(config.objectives[0].name, "yield")

    def test_validation_returns_objective_summary(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "system.db")
            engine = OptimizationEngine(SQLiteExperimentStore(db_path))
            result = engine.validate_task_payload(
                {
                    "project_id": "default",
                    "task_id": "objective-validate-demo",
                    "task_name": "Objective Validate Demo",
                    "target_y": 20.0,
                    "tolerance": 0.5,
                    "objectives": [
                        {"name": "yield", "target_y": 20.0, "tolerance": 0.5, "weight": 0.7},
                        {"name": "stability", "target_y": 18.5, "tolerance": 0.8, "weight": 0.3},
                    ],
                    "variables": [
                        {"name": "x1", "lower_bound": -1.0, "upper_bound": 1.0},
                        {"name": "x2", "lower_bound": -1.0, "upper_bound": 1.0},
                    ],
                }
            )
            self.assertTrue(result["valid"])
            self.assertEqual(result["summary"]["objective_summary"]["mode"], "multi_objective_shell")
            self.assertEqual(result["summary"]["objective_summary"]["objective_count"], 2)

    def test_preview_and_propose_return_objective_summary_shell(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "system.db")
            engine = OptimizationEngine(SQLiteExperimentStore(db_path))
            config = TaskConfig.from_dict(
                {
                    "project_id": "default",
                    "task_id": "objective-preview-demo",
                    "task_name": "Objective Preview Demo",
                    "target_y": 25.0,
                    "tolerance": 0.7,
                    "batch_size": 2,
                    "initial_samples": 4,
                    "candidate_pool_size": 48,
                    "random_seed": 5,
                    "objectives": [
                        {"name": "yield", "target_y": 25.0, "tolerance": 0.7, "weight": 0.8},
                        {"name": "uniformity", "target_y": 24.0, "tolerance": 1.0, "weight": 0.2},
                    ],
                    "variables": [
                        {"name": "x1", "lower_bound": -1.0, "upper_bound": 3.0},
                        {"name": "x2", "lower_bound": -1.0, "upper_bound": 2.0},
                    ],
                }
            )
            engine.create_task(config)
            proposals = engine.bootstrap_task(config.task_id)
            engine.record_observations(
                config.task_id,
                [{"proposal_id": item.proposal_id, "y_real": hidden_objective(item.x)} for item in proposals],
            )
            preview = engine.preview_optimizer_plan(config.task_id)
            self.assertEqual(preview["objective_summary"]["mode"], "multi_objective_shell")
            self.assertEqual(preview["optimizer_summary"]["objective_summary"]["objective_count"], 2)
            self.assertIn("objective_diagnostics", preview["proposals"][0]["metadata"])
            result = engine.propose_next_batch(config.task_id)
            self.assertEqual(result["objective_summary"]["mode"], "multi_objective_shell")
            self.assertEqual(result["optimizer_summary"]["objective_summary"]["objective_count"], 2)
            self.assertIn("objective_scores", result["proposals"][0]["metadata"])
            report = engine.report(config.task_id)
            self.assertEqual(report.objective_summary["mode"], "multi_objective_shell")
            self.assertEqual(report.iterations[-1].objective_summary["objective_count"], 2)
            diagnostics = engine.task_diagnostics(config.task_id)
            self.assertEqual(diagnostics["objective_summary"]["mode"], "multi_objective_shell")
            self.assertEqual(diagnostics["summary"]["task_id"], config.task_id)

    def test_model_catalog_exposes_default_and_optional_models(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "system.db")
            engine = OptimizationEngine(SQLiteExperimentStore(db_path))
            catalog = engine.list_model_catalog()
            names = {item["name"] for item in catalog}
            self.assertIn("linear", names)
            self.assertIn("rf_64", names)
            self.assertIn("gbr_200", names)
            self.assertIn("xgb_regressor", names)
            self.assertIn("lightgbm_regressor", names)
            self.assertIn("catboost_regressor", names)
            self.assertTrue(any(item["default_enabled"] for item in catalog if item["name"] == "rf_64"))
            self.assertTrue(all("family" in item for item in catalog))
            self.assertTrue(all("description" in item for item in catalog))
            self.assertTrue(all("sample_regime" in item for item in catalog))
            self.assertTrue(all("uncertainty_source" in item for item in catalog))
            self.assertEqual(next(item for item in catalog if item["name"] == "gbr_200")["family"], "boosting")
            xgb_item = next(item for item in catalog if item["name"] == "xgb_regressor")
            catboost_item = next(item for item in catalog if item["name"] == "catboost_regressor")
            self.assertIn(
                xgb_item["dependency_state"],
                {"available", "missing_optional_dependency", "runtime_dependency_missing", "optional_dependency_error"},
            )
            if xgb_item["dependency_state"] != "available":
                self.assertTrue(xgb_item["install_hint"])
            if catboost_item["dependency_state"] == "available":
                self.assertIsNone(catboost_item["install_hint"])
            else:
                self.assertTrue(catboost_item["install_hint"])
            self.assertTrue(next(item for item in catalog if item["name"] == "gbr_200")["is_booster"])

    def test_validation_reports_structured_optional_dependency_advice(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "system.db")
            engine = OptimizationEngine(SQLiteExperimentStore(db_path))
            result = engine.validate_task_payload(
                {
                    "project_id": "default",
                    "task_id": "missing-boosting-deps",
                    "task_name": "Missing Boosting Deps",
                    "target_y": 20.0,
                    "tolerance": 0.5,
                    "model_zoo": ["linear", "xgb_regressor"],
                    "variables": [
                        {"name": "x1", "lower_bound": -1.0, "upper_bound": 1.0},
                        {"name": "x2", "lower_bound": -1.0, "upper_bound": 1.0},
                    ],
                }
            )
            advice = result["model_zoo_advice"]
            xgb_entry = next(item for item in engine.list_model_catalog() if item["name"] == "xgb_regressor")
            if xgb_entry["dependency_state"] == "available":
                self.assertTrue(result["valid"])
                self.assertFalse(advice["unavailable_models"])
            else:
                self.assertFalse(result["valid"])
                self.assertIn("xgb_regressor", [item["name"] for item in advice["unavailable_models"]])
                self.assertIn("xgboost", advice["missing_optional_dependencies"])
                self.assertTrue(
                    any(
                        "requirements-boosting.txt" in hint or "libomp" in hint
                        for hint in advice["install_hints"]
                    )
                )

    def test_adaptive_default_model_zoo_expands_with_history(self):
        cold = recommend_model_zoo_names(dimension=2, history_size=0)
        warm = recommend_model_zoo_names(dimension=2, history_size=18)
        self.assertIn("linear", cold)
        self.assertIn("bayesian_ridge", cold)
        self.assertIn("ard_regression", cold)
        self.assertNotIn("gbr_200", cold)
        self.assertIn("rf_64", warm)
        self.assertIn("gbr_200", warm)
        self.assertIn("gpr_rbf", warm)
        self.assertIn("gpr_matern", warm)
        self.assertGreater(len(warm), len(cold))

    def test_high_dimension_default_model_zoo_prefers_robust_models(self):
        cold = recommend_model_zoo_names(dimension=14, history_size=2)
        warm = recommend_model_zoo_names(dimension=14, history_size=90)
        self.assertIn("elastic_net_0.1", cold)
        self.assertIn("huber_linear", cold)
        self.assertIn("ridge_alpha_10.0", cold)
        self.assertNotIn("poly2_alpha_0.001", cold)
        self.assertNotIn("gpr_rbf", cold)
        self.assertIn("rf_64", warm)

    def test_rough_response_profile_prefers_robust_models(self):
        rough = recommend_model_zoo_names(dimension=3, history_size=18, response_profile="rough_noisy")
        self.assertIn("huber_linear", rough)
        self.assertIn("elastic_net_0.1", rough)
        self.assertNotIn("gpr_rbf", rough)
        self.assertNotIn("gpr_matern", rough)

    def test_engine_can_describe_recommended_model_zoo(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "system.db")
            engine = OptimizationEngine(SQLiteExperimentStore(db_path))
            config = self.make_config()
            engine.create_task(config)

            recommendation = engine.recommend_model_zoo(config.task_id)
            self.assertEqual(recommendation["task_id"], config.task_id)
            self.assertFalse(recommendation["explicit_model_zoo"])
            self.assertIn("linear", recommendation["model_zoo"])
            self.assertGreaterEqual(recommendation["model_count"], 5)
            self.assertIn("stage", recommendation["strategy"])
            self.assertTrue(recommendation["strategy"]["rationale"])
            self.assertIn("dimension_band", recommendation)
            self.assertIn("response_profile", recommendation)
            self.assertIn("diagnostics", recommendation["strategy"])
            self.assertIn("family_counts", recommendation["strategy"]["diagnostics"])

    def test_engine_describe_model_catalog_surfaces_booster_upgrades(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "system.db")
            engine = OptimizationEngine(SQLiteExperimentStore(db_path))
            config = TaskConfig.from_dict(
                {
                    "project_id": "default",
                    "task_id": "booster-upgrade-demo",
                    "task_name": "Booster Upgrade Demo",
                    "target_y": 25.0,
                    "tolerance": 0.7,
                    "batch_size": 4,
                    "initial_samples": 8,
                    "candidate_pool_size": 64,
                    "random_seed": 5,
                    "model_zoo": ["linear", "ridge_alpha_0.1", "knn_3", "rbf_ls_0.75"],
                    "variables": [
                        {"name": "x1", "lower_bound": -1.0, "upper_bound": 3.0},
                        {"name": "x2", "lower_bound": -1.0, "upper_bound": 2.0},
                    ],
                }
            )
            engine.create_task(config)
            proposals = engine.bootstrap_task(config.task_id)
            engine.record_observations(
                config.task_id,
                [{"proposal_id": item.proposal_id, "y_real": hidden_objective(item.x)} for item in proposals],
            )
            for _ in range(2):
                next_batch = engine.propose_next_batch(config.task_id)
                engine.record_observations(
                    config.task_id,
                    [
                        {"proposal_id": item["proposal_id"], "y_real": hidden_objective(item["x"])}
                        for item in next_batch["proposals"]
                    ],
                )

            catalog = engine.describe_model_catalog(config.task_id)
            summary = catalog["summary"]
            booster_names = summary["available_booster_upgrade_names"]
            self.assertIn("rf_64", booster_names)
            rf_item = next(item for item in catalog["models"] if item["name"] == "rf_64")
            self.assertTrue(rf_item["recommended_now"])
            self.assertEqual(rf_item["selection_state"], "recommended_now")
            self.assertEqual(rf_item["upgrade_hint"], "append to the booster bundle")
            self.assertGreaterEqual(summary["available_booster_upgrade_count"], 1)
            self.assertGreaterEqual(summary["recommended_now_count"], 1)

    def test_engine_recommend_model_zoo_detects_rough_profile(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "system.db")
            engine = OptimizationEngine(SQLiteExperimentStore(db_path))
            config = self.make_config()
            engine.create_task(config)
            proposals = engine.bootstrap_task(config.task_id)
            noisy_values = [20.0, 34.0, 18.0, 36.0, 17.0, 35.0]
            engine.record_observations(
                config.task_id,
                [
                    {"proposal_id": proposal.proposal_id, "y_real": noisy_values[index]}
                    for index, proposal in enumerate(proposals)
                ],
            )
            recommendation = engine.recommend_model_zoo(config.task_id)
            self.assertEqual(recommendation["response_profile"], "rough_noisy")
            self.assertIn("huber_linear", recommendation["model_zoo"])
            self.assertTrue(recommendation["strategy"]["diagnostics"]["suppressed_groups"])

    def test_model_metrics_include_uncertainty_reliability_diagnostics(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "system.db")
            engine = OptimizationEngine(SQLiteExperimentStore(db_path))
            config = self.make_config()
            engine.create_task(config)
            proposals = engine.bootstrap_task(config.task_id)
            engine.record_observations(
                config.task_id,
                [{"proposal_id": item.proposal_id, "y_real": hidden_objective(item.x)} for item in proposals],
            )

            engine.propose_next_batch(config.task_id)
            metrics = engine.summary(config.task_id).latest_metrics
            self.assertTrue(metrics)
            first = metrics[0].to_dict()
            self.assertIn("mean_predicted_std", first)
            self.assertIn("calibration_ratio", first)
            self.assertIn("interval_coverage_1sigma", first)
            self.assertIn("interval_coverage_2sigma", first)
            self.assertIn("reliability_score", first)
            self.assertIn("std_scale", first)
            self.assertIn("calibration_status", first)
            self.assertIsNotNone(first["mean_predicted_std"])
            self.assertIsNotNone(first["reliability_score"])
            self.assertIsNotNone(first["std_scale"])
            self.assertIsNotNone(first["calibration_status"])

    def test_tree_models_can_participate_in_custom_model_zoo(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "system.db")
            engine = OptimizationEngine(SQLiteExperimentStore(db_path))
            config = TaskConfig.from_dict(
                {
                    "project_id": "default",
                    "task_id": "tree-zoo-task",
                    "task_name": "Tree Zoo Task",
                    "target_y": 25.0,
                    "tolerance": 0.7,
                    "batch_size": 2,
                    "initial_samples": 4,
                    "candidate_pool_size": 48,
                    "random_seed": 5,
                    "model_zoo": ["linear", "rf_64", "extra_trees_64", "rbf_ls_0.75"],
                    "variables": [
                        {"name": "x1", "lower_bound": -1.0, "upper_bound": 3.0},
                        {"name": "x2", "lower_bound": -1.0, "upper_bound": 2.0},
                    ],
                }
            )
            engine.create_task(config)
            proposals = engine.bootstrap_task(config.task_id)
            engine.record_observations(
                config.task_id,
                [{"proposal_id": item.proposal_id, "y_real": hidden_objective(item.x)} for item in proposals],
            )
            result = engine.propose_next_batch(config.task_id)
            metric_names = {item["model_name"] for item in result["metrics"]}
            self.assertIn("rf_64", metric_names)
            self.assertIn("extra_trees_64", metric_names)

    def test_boosting_models_can_participate_in_custom_model_zoo(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "system.db")
            engine = OptimizationEngine(SQLiteExperimentStore(db_path))
            config = TaskConfig.from_dict(
                {
                    "project_id": "default",
                    "task_id": "boosting-zoo-task",
                    "task_name": "Boosting Zoo Task",
                    "target_y": 25.0,
                    "tolerance": 0.7,
                    "batch_size": 2,
                    "initial_samples": 4,
                    "candidate_pool_size": 48,
                    "random_seed": 5,
                    "model_zoo": ["linear", "gbr_200", "hist_gbr", "rbf_ls_0.75"],
                    "variables": [
                        {"name": "x1", "lower_bound": -1.0, "upper_bound": 3.0},
                        {"name": "x2", "lower_bound": -1.0, "upper_bound": 2.0},
                    ],
                }
            )
            engine.create_task(config)
            proposals = engine.bootstrap_task(config.task_id)
            engine.record_observations(
                config.task_id,
                [{"proposal_id": item.proposal_id, "y_real": hidden_objective(item.x)} for item in proposals],
            )
            result = engine.propose_next_batch(config.task_id)
            metric_names = {item["model_name"] for item in result["metrics"]}
            self.assertIn("gbr_200", metric_names)
            self.assertIn("hist_gbr", metric_names)

    def test_probabilistic_models_can_participate_in_custom_model_zoo(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "system.db")
            engine = OptimizationEngine(SQLiteExperimentStore(db_path))
            config = TaskConfig.from_dict(
                {
                    "project_id": "default",
                    "task_id": "prob-zoo-task",
                    "task_name": "Probabilistic Zoo Task",
                    "target_y": 25.0,
                    "tolerance": 0.7,
                    "batch_size": 2,
                    "initial_samples": 4,
                    "candidate_pool_size": 48,
                    "random_seed": 5,
                    "model_zoo": ["linear", "bayesian_ridge", "ard_regression", "gpr_rbf", "gpr_matern"],
                    "variables": [
                        {"name": "x1", "lower_bound": -1.0, "upper_bound": 3.0},
                        {"name": "x2", "lower_bound": -1.0, "upper_bound": 2.0},
                    ],
                }
            )
            engine.create_task(config)
            proposals = engine.bootstrap_task(config.task_id)
            engine.record_observations(
                config.task_id,
                [{"proposal_id": item.proposal_id, "y_real": hidden_objective(item.x)} for item in proposals],
            )
            result = engine.propose_next_batch(config.task_id)
            metric_names = {item["model_name"] for item in result["metrics"]}
            self.assertIn("bayesian_ridge", metric_names)
            self.assertIn("ard_regression", metric_names)
            self.assertIn("gpr_rbf", metric_names)
            self.assertIn("gpr_matern", metric_names)

    def test_robust_linear_models_can_participate_in_custom_model_zoo(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "system.db")
            engine = OptimizationEngine(SQLiteExperimentStore(db_path))
            config = TaskConfig.from_dict(
                {
                    "project_id": "default",
                    "task_id": "robust-linear-zoo-task",
                    "task_name": "Robust Linear Zoo Task",
                    "target_y": 25.0,
                    "tolerance": 0.7,
                    "batch_size": 2,
                    "initial_samples": 4,
                    "candidate_pool_size": 48,
                    "random_seed": 5,
                    "model_zoo": ["linear", "huber_linear", "elastic_net_0.1", "bayesian_ridge"],
                    "variables": [
                        {"name": "x1", "lower_bound": -1.0, "upper_bound": 3.0},
                        {"name": "x2", "lower_bound": -1.0, "upper_bound": 2.0},
                    ],
                }
            )
            engine.create_task(config)
            proposals = engine.bootstrap_task(config.task_id)
            engine.record_observations(
                config.task_id,
                [{"proposal_id": item.proposal_id, "y_real": hidden_objective(item.x)} for item in proposals],
            )
            result = engine.propose_next_batch(config.task_id)
            metric_names = {item["model_name"] for item in result["metrics"]}
            self.assertIn("huber_linear", metric_names)
            self.assertIn("elastic_net_0.1", metric_names)

    def test_storage_factory_supports_sqlite_and_postgres_contract(self):
        self.assertTrue(resolve_database_target("sqlite:///tmp/qis.db").endswith("/tmp/qis.db"))
        self.assertIsInstance(create_store("/tmp/qis-local.db"), SQLiteExperimentStore)
        self.assertIsInstance(create_store("/tmp/qis-local.db"), ExperimentStore)
        sqlite_descriptor = describe_database_target("sqlite:///tmp/qis.db")
        self.assertEqual(sqlite_descriptor["backend"], "sqlite")
        self.assertTrue(sqlite_descriptor["implemented"])

        postgres_descriptor = describe_database_target("postgres://user:pass@localhost/qis")
        self.assertEqual(postgres_descriptor["backend"], "postgresql")
        self.assertFalse(postgres_descriptor["implemented"])
        self.assertEqual(postgres_descriptor["status"], "reserved")

        postgres_store = create_store("postgresql://user:pass@localhost/qis")
        self.assertIsInstance(postgres_store, PostgresExperimentStore)
        self.assertIsInstance(postgres_store, ExperimentStore)
        with self.assertRaises(NotImplementedError):
            postgres_store.list_projects()

    def test_list_tasks_returns_enriched_rows(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "system.db")
            engine = OptimizationEngine(SQLiteExperimentStore(db_path))
            config = self.make_config()
            engine.create_task(config)

            tasks = engine.list_tasks()
            self.assertEqual(len(tasks), 1)
            self.assertEqual(tasks[0]["project_id"], "default")
            self.assertEqual(tasks[0]["project_name"], "Default Workspace")
            self.assertEqual(tasks[0]["task_id"], config.task_id)
            self.assertEqual(tasks[0]["target_y"], config.target_y)
            self.assertEqual(tasks[0]["completed_experiments"], 0)

    def test_projects_can_be_created_and_tasks_filtered(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "system.db")
            engine = OptimizationEngine(SQLiteExperimentStore(db_path))
            engine.create_project("battery-lab", "Battery Lab", description="Electrochemistry workspace")

            config = TaskConfig.from_dict(
                {
                    "project_id": "battery-lab",
                    "task_id": "battery-task",
                    "task_name": "Battery Task",
                    "target_y": 25.0,
                    "tolerance": 0.7,
                    "batch_size": 3,
                    "initial_samples": 6,
                    "candidate_pool_size": 96,
                    "random_seed": 5,
                    "variables": [
                        {"name": "x1", "lower_bound": -1.0, "upper_bound": 3.0},
                        {"name": "x2", "lower_bound": -1.0, "upper_bound": 2.0},
                    ],
                }
            )
            engine.create_task(config)

            projects = engine.list_projects()
            battery = next(item for item in projects if item["project_id"] == "battery-lab")
            self.assertEqual(battery["project_name"], "Battery Lab")
            self.assertEqual(battery["task_count"], 1)

            filtered = engine.list_tasks(project_id="battery-lab")
            self.assertEqual(len(filtered), 1)
            self.assertEqual(filtered[0]["task_id"], "battery-task")

            project_detail = engine.get_project("battery-lab")
            self.assertEqual(project_detail["project_id"], "battery-lab")
            self.assertEqual(len(project_detail["tasks"]), 1)
            self.assertEqual(project_detail["tasks"][0]["project_id"], "battery-lab")

    def test_project_summary_and_report_aggregate_task_metrics(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "system.db")
            engine = OptimizationEngine(SQLiteExperimentStore(db_path))
            engine.create_project("chem-lab", "Chem Lab")

            for task_id, offset in [("chem-a", 0.0), ("chem-b", 1.0)]:
                config = TaskConfig.from_dict(
                    {
                        "project_id": "chem-lab",
                        "task_id": task_id,
                        "task_name": task_id.upper(),
                        "target_y": 20.0,
                        "tolerance": 0.3,
                        "batch_size": 2,
                        "initial_samples": 4,
                        "candidate_pool_size": 24,
                        "random_seed": 3,
                        "variables": [
                            {"name": "x1", "lower_bound": -1.0, "upper_bound": 1.0},
                            {"name": "x2", "lower_bound": -1.0, "upper_bound": 1.0},
                        ],
                    }
                )
                engine.create_task(config)
                initial = engine.bootstrap_task(task_id)
                engine.record_observations(
                    task_id,
                    [
                        {
                            "proposal_id": proposal.proposal_id,
                            "y_real": 20.0 + offset + proposal.x[0] ** 2 + proposal.x[1] ** 2,
                            "experiment_cost": 2.0,
                        }
                        for proposal in initial
                    ],
                )

            summary = engine.get_project_summary("chem-lab")
            self.assertEqual(summary["project_id"], "chem-lab")
            self.assertEqual(summary["task_count"], 2)
            self.assertEqual(summary["total_completed_experiments"], 8)
            self.assertAlmostEqual(summary["total_experiment_cost"], 16.0)
            self.assertIsNotNone(summary["best_task_id"])

            report = engine.get_project_report("chem-lab")
            self.assertEqual(report["summary"]["project_id"], "chem-lab")
            self.assertEqual(len(report["tasks"]), 2)
            self.assertTrue(all(item["project_id"] == "chem-lab" for item in report["tasks"]))

            ledger_csv = engine.export_project_task_ledger("chem-lab", file_format="csv")
            self.assertIn("task_id", ledger_csv)
            self.assertIn("chem-a", ledger_csv)
            self.assertIn("chem-b", ledger_csv)

    def test_project_experiments_can_be_queried_and_exported(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "system.db")
            engine = OptimizationEngine(SQLiteExperimentStore(db_path))
            engine.create_project("chem-lab", "Chem Lab")

            for task_id, operator in [("chem-a", "alice"), ("chem-b", "bob")]:
                config = TaskConfig.from_dict(
                    {
                        "project_id": "chem-lab",
                        "task_id": task_id,
                        "task_name": task_id.upper(),
                        "target_y": 20.0,
                        "tolerance": 0.3,
                        "batch_size": 2,
                        "initial_samples": 4,
                        "candidate_pool_size": 24,
                        "random_seed": 3,
                        "variables": [
                            {"name": "x1", "lower_bound": -1.0, "upper_bound": 1.0},
                            {"name": "x2", "lower_bound": -1.0, "upper_bound": 1.0},
                        ],
                    }
                )
                engine.create_task(config)
                initial = engine.bootstrap_task(task_id)
                engine.record_observations(
                    task_id,
                    [
                        {
                            "proposal_id": proposal.proposal_id,
                            "y_real": 20.0 + proposal.x[0] ** 2 + proposal.x[1] ** 2,
                            "batch_no": f"{task_id}-batch",
                            "equipment_id": "reactor-1",
                            "operator": operator,
                            "fidelity_level": "lab",
                            "experiment_cost": 2.0,
                            "tags": ["project-rollup", operator],
                        }
                        for proposal in initial
                    ],
                )

            filtered = engine.query_project_experiments("chem-lab", operator="bob", tag="project-rollup", limit=10)
            self.assertEqual(len(filtered), 4)
            self.assertTrue(all(item["project_id"] == "chem-lab" for item in filtered))
            self.assertTrue(all(item["task_name"] == "CHEM-B" for item in filtered))

            experiments_csv = engine.export_project_experiments("chem-lab", file_format="csv")
            self.assertIn("chem-lab", experiments_csv)
            self.assertIn("CHEM-A", experiments_csv)
            self.assertIn("CHEM-B", experiments_csv)

    def test_run_package_can_be_delivered_to_filesystem_drop(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "system.db")
            drop_path = str(Path(tmpdir) / "drop")
            engine = OptimizationEngine(SQLiteExperimentStore(db_path))
            config = self.make_config()
            engine.create_task(config)
            proposals = engine.bootstrap_task(config.task_id)
            runs = engine.list_runs(config.task_id)
            run_id = runs[0]["run_id"]

            receipt = engine.deliver_run_package(config.task_id, run_id, destination=drop_path)
            self.assertEqual(receipt["delivery"]["connector_type"], "filesystem_drop")
            self.assertTrue(Path(receipt["delivery"]["package_path"]).exists())
            self.assertTrue(Path(receipt["delivery"]["manifest_path"]).exists())
            self.assertTrue(receipt["package_export"]["delivered"])

            bundle = engine.build_run_execution_bundle(config.task_id, run_id)
            self.assertTrue(bundle["package_export"]["delivered"])
            self.assertEqual(bundle["package_export"]["delivery_connector"], "filesystem_drop")

            event_types = [item["event_type"] for item in engine.list_events(config.task_id, run_id=run_id, limit=20)]
            self.assertIn("run_package_delivered", event_types)

    def test_delivery_receipt_can_be_synced_from_filesystem_drop(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "system.db")
            drop_root = Path(tmpdir) / "drop"
            engine = OptimizationEngine(SQLiteExperimentStore(db_path))
            config = self.make_config()
            engine.create_task(config)
            engine.bootstrap_task(config.task_id)
            run_id = engine.list_runs(config.task_id)[0]["run_id"]

            delivery = engine.deliver_run_package(config.task_id, run_id, destination=str(drop_root))
            receipt_path = Path(delivery["delivery"]["delivery_dir"]) / "delivery-receipt.json"
            receipt_path.write_text(
                json.dumps(
                    {
                        "received_at": "2026-03-26T12:00:00+00:00",
                        "received_by": "lims-bot",
                        "status": "accepted",
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )

            synced = engine.sync_run_delivery_receipt(config.task_id, run_id)
            self.assertTrue(synced["package_export"]["receipt_synced"])
            self.assertTrue(synced["package_export"]["receipt_received"])
            self.assertEqual(synced["package_export"]["receipt_received_by"], "lims-bot")

            bundle = engine.build_run_execution_bundle(config.task_id, run_id)
            self.assertTrue(bundle["package_export"]["receipt_received"])
            self.assertEqual(bundle["package_export"]["receipt_payload"]["status"], "accepted")

            event_types = [item["event_type"] for item in engine.list_events(config.task_id, run_id=run_id, limit=20)]
            self.assertIn("run_delivery_receipt_synced", event_types)

    def test_open_proposals_endpoint_data_is_available_from_engine(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "system.db")
            engine = OptimizationEngine(SQLiteExperimentStore(db_path))
            config = self.make_config()
            engine.create_task(config)

            engine.bootstrap_task(config.task_id)
            pending = engine.list_open_proposals(config.task_id)
            self.assertEqual(len(pending), config.initial_samples)
            self.assertTrue(pending[0]["proposal_id"])

    def test_task_config_can_be_read_back_from_engine(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "system.db")
            engine = OptimizationEngine(SQLiteExperimentStore(db_path))
            config = self.make_config()
            engine.create_task(config)

            payload = engine.get_task_config(config.task_id)
            self.assertEqual(payload["task_id"], config.task_id)
            self.assertEqual(payload["task_name"], config.task_name)
            self.assertEqual(len(payload["variables"]), len(config.variables))

    def test_builtin_task_templates_are_available(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "system.db")
            engine = OptimizationEngine(SQLiteExperimentStore(db_path))

            templates = engine.list_task_templates()
            self.assertGreaterEqual(len(templates), 3)
            self.assertTrue(any(item["template_id"] == "battery-formulation" for item in templates))

            payload = engine.get_task_template("battery-formulation")
            self.assertEqual(payload["metadata"]["template_id"], "battery-formulation")
            self.assertGreaterEqual(len(payload["variables"]), 3)

            instantiated = engine.instantiate_task_template(
                "battery-formulation",
                overrides={"task_id": "battery-custom", "task_name": "Battery Custom", "target_y": 84.5},
            )
            self.assertEqual(instantiated["task_id"], "battery-custom")
            self.assertEqual(instantiated["task_name"], "Battery Custom")
            self.assertEqual(instantiated["target_y"], 84.5)

            validation = engine.validate_task_payload(instantiated)
            self.assertTrue(validation["valid"])
            self.assertEqual(validation["summary"]["dimension"], len(instantiated["variables"]))
            self.assertGreaterEqual(len(validation["warnings"]), 0)

            invalid = engine.validate_task_payload({"task_id": "", "variables": []})
            self.assertFalse(invalid["valid"])
            self.assertTrue(invalid["errors"])
            self.assertEqual(invalid["errors"][0]["section"], "basic")

            indexed_invalid = engine.validate_task_payload(
                {
                    "task_id": "bad-task",
                    "task_name": "Bad Task",
                    "target_y": 1.0,
                    "tolerance": 0.1,
                    "batch_size": 2,
                    "initial_samples": 2,
                    "candidate_pool_size": 2,
                    "variables": [
                        {"name": "x1", "lower_bound": 2.0, "upper_bound": 1.0},
                        {"name": "x1", "lower_bound": 0.0, "upper_bound": 1.0},
                    ],
                    "constraints": [
                        {"name": "c1", "coefficients": {"missing_x": 1.0}, "upper_bound": 1.0},
                    ],
                }
            )
            self.assertFalse(indexed_invalid["valid"])
            self.assertTrue(any(item.get("index") == 0 for item in indexed_invalid["errors"]))
            self.assertTrue(any(item.get("section") == "constraints" and item.get("index") == 0 for item in indexed_invalid["errors"]))

    def test_template_default_observation_values_flow_into_template_export(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "system.db")
            engine = OptimizationEngine(SQLiteExperimentStore(db_path))

            payload = engine.instantiate_task_template(
                "battery-formulation",
                overrides={"task_id": "battery-defaults", "task_name": "Battery Defaults"},
            )
            config = TaskConfig.from_dict(payload)
            engine.create_task(config)
            engine.bootstrap_task(config.task_id)

            template_items = engine.build_observation_template(config.task_id, file_format="json")
            self.assertEqual(template_items[0]["batch_no"], "BAT-0")
            self.assertEqual(template_items[0]["equipment_id"], "battery-line-1")
            self.assertEqual(template_items[0]["operator"], "cell-lab")
            self.assertEqual(template_items[0]["fidelity_level"], "lab")
            self.assertIn("battery", template_items[0]["tags"])
            self.assertEqual(template_items[0]["conditions"]["env"], "dry-room")

            validation_items = engine.build_observation_template(
                config.task_id,
                file_format="json",
                batch_template_name="validation",
            )
            self.assertEqual(validation_items[0]["batch_no"], "BAT-VAL-0")
            self.assertEqual(validation_items[0]["equipment_id"], "battery-line-2")
            self.assertEqual(validation_items[0]["operator"], "validation-team")
            self.assertIn("validation", validation_items[0]["tags"])

    def test_execution_checklist_uses_batch_template_defaults(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "system.db")
            engine = OptimizationEngine(SQLiteExperimentStore(db_path))

            payload = engine.instantiate_task_template(
                "battery-formulation",
                overrides={"task_id": "battery-checklist", "task_name": "Battery Checklist"},
            )
            config = TaskConfig.from_dict(payload)
            engine.create_task(config)
            engine.bootstrap_task(config.task_id)

            checklist = engine.build_execution_checklist(
                config.task_id,
                file_format="json",
                batch_template_name="validation",
            )
            self.assertEqual(checklist["task_id"], config.task_id)
            self.assertEqual(checklist["batch_template"], "validation")
            self.assertEqual(checklist["open_proposal_count"], config.initial_samples)
            self.assertEqual(len(checklist["rows"]), config.initial_samples)
            first_row = checklist["rows"][0]
            self.assertEqual(first_row["batch_no"], "BAT-VAL-0")
            self.assertEqual(first_row["equipment_id"], "battery-line-2")
            self.assertEqual(first_row["operator"], "validation-team")
            self.assertEqual(first_row["fidelity_level"], "pilot")
            self.assertEqual(first_row["status"], "proposed")
            self.assertIn("validation", first_row["tags"])
            self.assertIn("li_salt_ratio", first_row["x_map"])
            self.assertEqual(first_row["constraint_violations"], {})

            csv_text = engine.build_execution_checklist(
                config.task_id,
                file_format="csv",
                batch_template_name="validation",
            )
            self.assertIn("proposal_id,run_id,iteration_index", csv_text)
            self.assertIn("BAT-VAL-0", csv_text)

    def test_task_config_snapshots_and_rollback_work(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "system.db")
            engine = OptimizationEngine(SQLiteExperimentStore(db_path))
            config = self.make_config()
            engine.create_task(config)

            initial_versions = engine.list_task_config_snapshots(config.task_id)
            self.assertEqual(len(initial_versions), 1)
            self.assertEqual(initial_versions[0]["source"], "create_task")

            modified_payload = config.to_dict()
            modified_payload["batch_size"] = 5
            validation = engine.validate_task_payload(modified_payload)
            self.assertTrue(validation["valid"])

            versions = engine.list_task_config_snapshots(config.task_id)
            self.assertGreaterEqual(len(versions), 2)
            latest_snapshot = versions[0]
            self.assertEqual(latest_snapshot["source"], "validate_task")

            rollback = engine.rollback_task_config(config.task_id, latest_snapshot["snapshot_id"])
            self.assertEqual(rollback["config"]["batch_size"], 5)
            current = engine.get_task_config(config.task_id)
            self.assertEqual(current["batch_size"], 5)

            final_versions = engine.list_task_config_snapshots(config.task_id)
            self.assertEqual(final_versions[0]["source"], "rollback_task_config")

    def test_export_and_import_exchange_flows_work(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "system.db")
            engine = OptimizationEngine(SQLiteExperimentStore(db_path))
            config = self.make_config()
            engine.create_task(config)
            pending = engine.bootstrap_task(config.task_id)

            proposals_csv = engine.export_open_proposals(config.task_id, file_format="csv")
            self.assertIn("proposal_id", proposals_csv)
            self.assertIn(pending[0].proposal_id, proposals_csv)

            template_json = engine.build_observation_template(config.task_id, file_format="json")
            self.assertEqual(len(template_json), len(pending))

            csv_rows = []
            for index, proposal in enumerate(pending):
                csv_rows.append(
                    {
                        "proposal_id": proposal.proposal_id,
                        "y_real": hidden_objective(proposal.x),
                        "batch_no": "CSV-1",
                        "equipment_id": "reactor-csv",
                        "operator": "importer",
                        "fidelity_level": "lab",
                        "experiment_cost": 15.0 + index,
                        "duration_seconds": 30.0,
                        "tags": ["csv-import"],
                        "conditions": {"source": "csv"},
                        "metadata": {"channel": "csv"},
                    }
                )
            csv_text = records_to_csv(
                csv_rows,
                [
                    "proposal_id",
                    "y_real",
                    "batch_no",
                    "equipment_id",
                    "operator",
                    "fidelity_level",
                    "experiment_cost",
                    "duration_seconds",
                    "tags",
                    "conditions",
                    "metadata",
                ],
            )
            imported = engine.import_observations_from_csv(config.task_id, csv_text)
            self.assertEqual(len(imported), len(pending))

            experiments_csv = engine.export_experiments(config.task_id, file_format="csv")
            self.assertIn("reactor-csv", experiments_csv)

            report = engine.report(config.task_id).to_dict()
            self.assertTrue(report["events"])

            event_types = [item["event_type"] for item in engine.list_events(config.task_id, limit=20)]
            self.assertIn("export_open_proposals", event_types)
            self.assertIn("export_observation_template", event_types)
            self.assertIn("import_observations_csv", event_types)
            self.assertIn("observations_recorded", event_types)
            self.assertIn("run_completed", event_types)
            self.assertIn("export_experiments", event_types)
            self.assertIn("report_generated", event_types)

            runs = engine.list_runs(config.task_id)
            run_events = engine.list_events(config.task_id, run_id=runs[0]["run_id"], limit=20)
            run_event_types = [item["event_type"] for item in run_events]
            self.assertIn("run_started", run_event_types)
            self.assertIn("proposals_created", run_event_types)
            self.assertIn("observations_recorded", run_event_types)
            self.assertIn("run_completed", run_event_types)

    def test_parse_observation_csv_classifies_row_errors(self):
        csv_text = records_to_csv(
            [
                {
                    "proposal_id": "",
                    "y_real": "",
                    "batch_no": "CSV-1",
                    "equipment_id": "reactor",
                    "operator": "qa",
                    "fidelity_level": "lab",
                    "experiment_cost": "",
                    "duration_seconds": "",
                    "tags": [],
                    "conditions": {},
                    "metadata": {},
                },
                {
                    "proposal_id": "p-2",
                    "y_real": "not-a-number",
                    "batch_no": "CSV-2",
                    "equipment_id": "reactor",
                    "operator": "qa",
                    "fidelity_level": "lab",
                    "experiment_cost": "5.0",
                    "duration_seconds": "10.0",
                    "tags": [],
                    "conditions": {},
                    "metadata": {},
                },
            ],
            [
                "proposal_id",
                "y_real",
                "batch_no",
                "equipment_id",
                "operator",
                "fidelity_level",
                "experiment_cost",
                "duration_seconds",
                "tags",
                "conditions",
                "metadata",
            ],
        )

        observations, errors = parse_observation_csv(csv_text)
        self.assertEqual(len(observations), 2)
        self.assertTrue(any(item["code"] == "missing_proposal_id" for item in errors))
        self.assertTrue(any(item["code"] == "missing_y_real" for item in errors))
        self.assertTrue(any(item["code"] == "parse_error" and item["field"] == "y_real" for item in errors))

    def test_preview_observations_from_csv_reports_errors_before_import(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "system.db")
            engine = OptimizationEngine(SQLiteExperimentStore(db_path))
            config = self.make_config()
            engine.create_task(config)
            pending = engine.bootstrap_task(config.task_id)

            csv_text = records_to_csv(
                [
                    {
                        "proposal_id": pending[0].proposal_id,
                        "y_real": hidden_objective(pending[0].x),
                        "batch_no": "PREVIEW-1",
                        "equipment_id": "reactor-preview",
                        "operator": "qa",
                        "fidelity_level": "lab",
                        "experiment_cost": 10.0,
                        "duration_seconds": 12.0,
                        "tags": ["preview"],
                        "conditions": {"mode": "check"},
                        "metadata": {"source": "preview"},
                    },
                    {
                        "proposal_id": "missing-proposal",
                        "y_real": "",
                        "batch_no": "PREVIEW-1",
                        "equipment_id": "reactor-preview",
                        "operator": "qa",
                        "fidelity_level": "lab",
                        "experiment_cost": "",
                        "duration_seconds": "",
                        "tags": ["preview"],
                        "conditions": {"mode": "check"},
                        "metadata": {"source": "preview"},
                    },
                ],
                [
                    "proposal_id",
                    "y_real",
                    "batch_no",
                    "equipment_id",
                    "operator",
                    "fidelity_level",
                    "experiment_cost",
                    "duration_seconds",
                    "tags",
                    "conditions",
                    "metadata",
                ],
            )

            preview = engine.preview_observations_from_csv(config.task_id, csv_text)
            self.assertEqual(preview["row_count"], 2)
            self.assertEqual(preview["valid_row_count"], 1)
            self.assertGreaterEqual(preview["invalid_row_count"], 1)
            self.assertFalse(preview["can_import"])
            self.assertTrue(preview["errors"])
            self.assertTrue(any(item["code"] == "missing_y_real" for item in preview["errors"]))
            self.assertTrue(any(item["code"] == "proposal_not_found" for item in preview["errors"]))
            self.assertTrue(any(item["code"] == "missing_y_real" for item in preview["error_summary"]))
            self.assertTrue(any(item["code"] == "proposal_not_found" for item in preview["error_summary"]))
            self.assertEqual(preview["quality_gate"]["overall_status"], "fail")
            self.assertTrue(preview["quality_gate"]["blocking"])
            self.assertEqual(preview["recommended_action"]["decision"], "fix_csv_errors")
            self.assertFalse(preview["recommended_action"]["confirm_enabled"])

    def test_preview_observations_from_csv_classifies_proposal_states(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "system.db")
            engine = OptimizationEngine(SQLiteExperimentStore(db_path))
            config = self.make_config()
            engine.create_task(config)
            pending = engine.bootstrap_task(config.task_id)
            engine.record_observations(
                config.task_id,
                [{"proposal_id": pending[0].proposal_id, "y_real": hidden_objective(pending[0].x)}],
            )

            csv_text = records_to_csv(
                [
                    {
                        "proposal_id": "",
                        "y_real": "",
                        "batch_no": "PREVIEW-1",
                        "equipment_id": "reactor-preview",
                        "operator": "qa",
                        "fidelity_level": "lab",
                        "experiment_cost": "",
                        "duration_seconds": "",
                        "tags": ["preview"],
                        "conditions": {"mode": "check"},
                        "metadata": {"source": "preview"},
                    },
                    {
                        "proposal_id": "missing-proposal",
                        "y_real": hidden_objective(pending[0].x),
                        "batch_no": "PREVIEW-1",
                        "equipment_id": "reactor-preview",
                        "operator": "qa",
                        "fidelity_level": "lab",
                        "experiment_cost": "",
                        "duration_seconds": "",
                        "tags": ["preview"],
                        "conditions": {"mode": "check"},
                        "metadata": {"source": "preview"},
                    },
                    {
                        "proposal_id": pending[0].proposal_id,
                        "y_real": hidden_objective(pending[0].x),
                        "batch_no": "PREVIEW-1",
                        "equipment_id": "reactor-preview",
                        "operator": "qa",
                        "fidelity_level": "lab",
                        "experiment_cost": "",
                        "duration_seconds": "",
                        "tags": ["preview"],
                        "conditions": {"mode": "check"},
                        "metadata": {"source": "preview"},
                    },
                ],
                [
                    "proposal_id",
                    "y_real",
                    "batch_no",
                    "equipment_id",
                    "operator",
                    "fidelity_level",
                    "experiment_cost",
                    "duration_seconds",
                    "tags",
                    "conditions",
                    "metadata",
                ],
            )

            preview = engine.preview_observations_from_csv(config.task_id, csv_text)
            self.assertFalse(preview["can_import"])
            self.assertTrue(any(item.get("code") == "missing_proposal_id" for item in preview["errors"]))
            self.assertTrue(any(item.get("code") == "missing_y_real" for item in preview["errors"]))
            self.assertTrue(any(item.get("code") == "proposal_not_found" for item in preview["errors"]))
            self.assertTrue(any(item.get("code") == "proposal_closed" for item in preview["errors"]))
            self.assertTrue(any("proposal not found" in error for error in preview["rows"][1]["errors"]))
            self.assertTrue(any(detail.get("code") == "proposal_not_found" for detail in preview["rows"][1]["error_details"]))
            self.assertTrue(any("proposal is not open for observation" in error for error in preview["rows"][2]["errors"]))
            self.assertTrue(any(detail.get("code") == "proposal_closed" for detail in preview["rows"][2]["error_details"]))

    def test_preview_observations_from_csv_warns_on_missing_optional_metadata(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "system.db")
            engine = OptimizationEngine(SQLiteExperimentStore(db_path))
            config = self.make_config()
            engine.create_task(config)
            pending = engine.bootstrap_task(config.task_id)

            csv_text = records_to_csv(
                [
                    {
                        "proposal_id": pending[0].proposal_id,
                        "y_real": hidden_objective(pending[0].x),
                        "batch_no": "PREVIEW-OK-1",
                        "equipment_id": "",
                        "operator": "",
                        "fidelity_level": "lab",
                        "experiment_cost": "",
                        "duration_seconds": "",
                        "tags": ["preview"],
                        "conditions": {"mode": "check"},
                        "metadata": {"source": "preview"},
                    }
                ],
                [
                    "proposal_id",
                    "y_real",
                    "batch_no",
                    "equipment_id",
                    "operator",
                    "fidelity_level",
                    "experiment_cost",
                    "duration_seconds",
                    "tags",
                    "conditions",
                    "metadata",
                ],
            )

            preview = engine.preview_observations_from_csv(config.task_id, csv_text)
            self.assertTrue(preview["can_import"])
            self.assertEqual(preview["quality_gate"]["overall_status"], "warn")
            self.assertFalse(preview["quality_gate"]["blocking"])
            self.assertGreaterEqual(preview["quality_gate"]["warning_count"], 1)
            self.assertTrue(any(item["code"] == "preview_equipment_metadata" for item in preview["quality_gate"]["anomaly_tags"]))
            self.assertEqual(preview["recommended_action"]["decision"], "import_with_metadata_review")
            self.assertTrue(preview["recommended_action"]["confirm_enabled"])

    def test_runs_track_proposal_and_observation_cycles(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "system.db")
            engine = OptimizationEngine(SQLiteExperimentStore(db_path))
            config = self.make_config()
            engine.create_task(config)

            pending = engine.bootstrap_task(config.task_id)
            runs = engine.list_runs(config.task_id)
            self.assertEqual(len(runs), 1)
            self.assertEqual(runs[0]["run_kind"], "bootstrap")
            self.assertEqual(runs[0]["proposal_count"], config.initial_samples)
            self.assertEqual(runs[0]["observed_count"], 0)
            self.assertTrue(pending[0].run_id)

            engine.record_observations(
                config.task_id,
                [{"proposal_id": proposal.proposal_id, "y_real": hidden_objective(proposal.x)} for proposal in pending],
            )
            runs = engine.list_runs(config.task_id)
            self.assertEqual(runs[0]["status"], "completed")
            self.assertEqual(runs[0]["observed_count"], config.initial_samples)

            next_batch = engine.propose_next_batch(config.task_id)
            runs = engine.list_runs(config.task_id)
            self.assertEqual(len(runs), 2)
            self.assertEqual(runs[0]["run_kind"], "optimization")
            self.assertEqual(runs[0]["proposal_count"], config.batch_size)
            self.assertEqual(next_batch["proposals"][0]["run_id"], runs[0]["run_id"])

            report = engine.report(config.task_id).to_dict()
            self.assertEqual(len(report["runs"]), 2)

    def test_run_bundle_returns_checklist_template_and_events(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "system.db")
            engine = OptimizationEngine(SQLiteExperimentStore(db_path))

            payload = engine.instantiate_task_template(
                "chemical-yield",
                overrides={"task_id": "chemical-run-bundle", "task_name": "Chemical Run Bundle"},
            )
            config = TaskConfig.from_dict(payload)
            engine.create_task(config)

            pending = engine.bootstrap_task(config.task_id)
            runs = engine.list_runs(config.task_id)
            bundle = engine.build_run_execution_bundle(
                config.task_id,
                runs[0]["run_id"],
                batch_template_name="scaleup",
            )
            self.assertEqual(bundle["run"]["run_kind"], "bootstrap")
            self.assertEqual(bundle["pending_count"], config.initial_samples)
            self.assertEqual(bundle["observed_count"], 0)
            self.assertEqual(len(bundle["checklist"]), config.initial_samples)
            self.assertEqual(len(bundle["observation_template"]), config.initial_samples)
            self.assertEqual(bundle["checklist"][0]["run_id"], runs[0]["run_id"])
            self.assertEqual(bundle["checklist"][0]["equipment_id"], "reactor-train-b")
            self.assertEqual(bundle["checklist"][0]["operator"], "scaleup-team")
            self.assertEqual(bundle["checklist"][0]["fidelity_level"], "production")
            self.assertEqual(bundle["observation_template"][0]["batch_no"], "CHEM-SCL-0")
            self.assertEqual(bundle["observation_template"][0]["equipment_id"], "reactor-train-b")
            self.assertTrue(any(item["event_type"] == "run_started" for item in bundle["events"]))

            engine.record_observations(
                config.task_id,
                [{"proposal_id": pending[0].proposal_id, "y_real": hidden_objective(pending[0].x)}],
            )
            updated_bundle = engine.build_run_execution_bundle(
                config.task_id,
                runs[0]["run_id"],
                batch_template_name="scaleup",
            )
            self.assertEqual(updated_bundle["observed_count"], 1)
            self.assertEqual(updated_bundle["pending_count"], config.initial_samples - 1)
            self.assertEqual(len(updated_bundle["observation_template"]), config.initial_samples - 1)
            self.assertTrue(any(item["event_type"] == "export_run_bundle" for item in engine.list_events(config.task_id, run_id=runs[0]["run_id"], limit=20)))

    def test_run_bundle_exposes_acknowledgment_state_from_run_metadata(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "system.db")
            engine = OptimizationEngine(SQLiteExperimentStore(db_path))

            config = self.make_config()
            engine.create_task(config)
            engine.bootstrap_task(config.task_id)
            run = engine.list_runs(config.task_id)[0]
            engine.acknowledge_run(config.task_id, run["run_id"], actor="ops-team", note="scheduled")

            bundle = engine.build_run_execution_bundle(config.task_id, run["run_id"])
            self.assertTrue(bundle["run"]["metadata"]["acknowledged"])
            self.assertEqual(bundle["run"]["metadata"]["acknowledged_by"], "ops-team")
            self.assertEqual(bundle["acknowledgment"]["acknowledged_by"], "ops-team")
            self.assertEqual(bundle["acknowledgment"]["acknowledgment_note"], "scheduled")
            self.assertTrue(bundle["acknowledgment"]["acknowledged_at"])

    def test_run_bundle_dashboard_tracks_handoff_and_completion_progress(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "system.db")
            engine = OptimizationEngine(SQLiteExperimentStore(db_path))

            payload = engine.instantiate_task_template(
                "chemical-yield",
                overrides={"task_id": "chemical-run-dashboard", "task_name": "Chemical Run Dashboard"},
            )
            config = TaskConfig.from_dict(payload)
            engine.create_task(config)

            pending = engine.bootstrap_task(config.task_id)
            run = engine.list_runs(config.task_id)[0]

            bundle = engine.build_run_execution_bundle(config.task_id, run["run_id"], batch_template_name="scaleup")
            self.assertEqual(bundle["dashboard"]["stage"], "draft")
            self.assertEqual(bundle["dashboard"]["label"], "待准备")
            self.assertEqual(bundle["dashboard"]["progress_percent"], 0.0)
            self.assertFalse(bundle["dashboard"]["ready_for_handoff"])

            engine.acknowledge_run(config.task_id, run["run_id"], actor="ops-team", note="scheduled")
            engine.export_run_package(config.task_id, run["run_id"], batch_template_name="scaleup")
            bundle = engine.build_run_execution_bundle(config.task_id, run["run_id"], batch_template_name="scaleup")
            self.assertEqual(bundle["dashboard"]["stage"], "delivery_pending")
            self.assertEqual(bundle["dashboard"]["label"], "待投递")
            self.assertFalse(bundle["dashboard"]["ready_for_handoff"])
            self.assertFalse(bundle["dashboard"]["ready_for_completion"])
            self.assertEqual(bundle["package_export"]["exported"], True)
            self.assertGreaterEqual(bundle["package_export"]["export_count"], 1)

            engine.deliver_run_package(config.task_id, run["run_id"], destination=str(Path(tmpdir) / "drop"), batch_template_name="scaleup")
            bundle = engine.build_run_execution_bundle(config.task_id, run["run_id"], batch_template_name="scaleup")
            self.assertEqual(bundle["dashboard"]["stage"], "awaiting_receipt")
            self.assertEqual(bundle["dashboard"]["label"], "待回执")
            self.assertFalse(bundle["dashboard"]["ready_for_handoff"])
            self.assertTrue(bundle["package_export"]["delivered"])

            receipt_path = Path(tmpdir) / "drop" / config.task_id / run["run_id"] / "delivery-receipt.json"
            receipt_path.write_text(
                json.dumps({"received_at": "2026-03-26T12:00:00+00:00", "received_by": "lab-bot"}, ensure_ascii=False),
                encoding="utf-8",
            )
            engine.sync_run_delivery_receipt(config.task_id, run["run_id"], destination=str(Path(tmpdir) / "drop"))
            bundle = engine.build_run_execution_bundle(config.task_id, run["run_id"], batch_template_name="scaleup")
            self.assertEqual(bundle["dashboard"]["stage"], "ready_for_handoff")
            self.assertEqual(bundle["dashboard"]["label"], "待交接")
            self.assertTrue(bundle["dashboard"]["ready_for_handoff"])
            self.assertTrue(bundle["package_export"]["receipt_received"])

            engine.handoff_run(config.task_id, run["run_id"], actor="executor-1", note="picked up by lab team")
            bundle = engine.build_run_execution_bundle(config.task_id, run["run_id"], batch_template_name="scaleup")
            self.assertEqual(bundle["dashboard"]["stage"], "collecting_results")
            self.assertEqual(bundle["dashboard"]["label"], "执行中")
            self.assertTrue(bundle["handoff"]["handed_off"])
            self.assertEqual(bundle["handoff"]["handed_off_by"], "executor-1")
            self.assertEqual(bundle["handoff"]["handoff_note"], "picked up by lab team")
            self.assertTrue(any(item["event_type"] == "run_handed_off" for item in engine.list_events(config.task_id, run_id=run["run_id"], limit=20)))

            engine.record_observations(
                config.task_id,
                [{"proposal_id": proposal.proposal_id, "y_real": hidden_objective(proposal.x)} for proposal in pending],
            )
            bundle = engine.build_run_execution_bundle(config.task_id, run["run_id"], batch_template_name="scaleup")
            self.assertEqual(bundle["dashboard"]["stage"], "completed")
            self.assertEqual(bundle["dashboard"]["label"], "已完成")
            self.assertEqual(bundle["dashboard"]["progress_percent"], 100.0)
            self.assertTrue(bundle["dashboard"]["ready_for_completion"])

    def test_run_package_export_contains_manifest_bundle_package_export_and_events(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "system.db")
            engine = OptimizationEngine(SQLiteExperimentStore(db_path))

            payload = engine.instantiate_task_template(
                "chemical-yield",
                overrides={"task_id": "chemical-run-package", "task_name": "Chemical Run Package"},
            )
            config = TaskConfig.from_dict(payload)
            engine.create_task(config)
            engine.bootstrap_task(config.task_id)
            run = engine.list_runs(config.task_id)[0]
            engine.acknowledge_run(config.task_id, run["run_id"], actor="ops-user", note="queued for line b")

            package_bytes = engine.export_run_package(config.task_id, run["run_id"], batch_template_name="scaleup")
            self.assertGreater(len(package_bytes), 0)

            package_path = Path(tmpdir) / "run-package.zip"
            package_path.write_bytes(package_bytes)
            with zipfile.ZipFile(package_path, "r") as archive:
                names = set(archive.namelist())
                self.assertEqual(
                    names,
                    {
                        "manifest.json",
                        "checklist.csv",
                        "observation_template.csv",
                        "events.json",
                        "playbook_trace.json",
                        "bundle.json",
                    },
                )
                manifest = json.loads(archive.read("manifest.json").decode("utf-8"))
                self.assertEqual(manifest["task_id"], config.task_id)
                self.assertEqual(manifest["run"]["run_id"], run["run_id"])
                self.assertTrue(manifest["acknowledgment"]["acknowledged"])
                self.assertEqual(manifest["acknowledgment"]["acknowledged_by"], "ops-user")
                self.assertTrue(manifest["package_export"]["exported"])
                self.assertGreaterEqual(manifest["package_export"]["export_count"], 1)
                self.assertFalse(manifest["dashboard"]["ready_for_handoff"])
                self.assertIn("playbook_trace", manifest)
                checklist_csv = archive.read("checklist.csv").decode("utf-8")
                self.assertIn("proposal_id,run_id,iteration_index", checklist_csv)
                bundle = json.loads(archive.read("bundle.json").decode("utf-8"))
                self.assertEqual(bundle["batch_template"], "scaleup")
                self.assertEqual(bundle["checklist"][0]["equipment_id"], "reactor-train-b")
                self.assertTrue(bundle["package_export"]["exported"])
                playbook_trace = json.loads(archive.read("playbook_trace.json").decode("utf-8"))
                self.assertEqual(playbook_trace, bundle["playbook_trace"])
                events = json.loads(archive.read("events.json").decode("utf-8"))
                self.assertTrue(any(item["event_type"] == "run_acknowledged" for item in events))

            event_types = [item["event_type"] for item in engine.list_events(config.task_id, run_id=run["run_id"], limit=50)]
            self.assertIn("export_run_package", event_types)

    def test_run_handoff_and_dashboard_progress_are_reflected_in_bundle(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "system.db")
            engine = OptimizationEngine(SQLiteExperimentStore(db_path))
            config = self.make_config()
            engine.create_task(config)

            pending = engine.bootstrap_task(config.task_id)
            run = engine.list_runs(config.task_id)[0]

            draft_bundle = engine.build_run_execution_bundle(config.task_id, run["run_id"])
            self.assertEqual(draft_bundle["dashboard"]["stage"], "draft")
            self.assertEqual(draft_bundle["dashboard"]["progress_percent"], 0.0)
            self.assertFalse(draft_bundle["handoff"]["handed_off"])

            engine.acknowledge_run(config.task_id, run["run_id"], actor="ops-user", note="checked")
            engine.export_run_package(config.task_id, run["run_id"])
            ready_bundle = engine.build_run_execution_bundle(config.task_id, run["run_id"])
            self.assertEqual(ready_bundle["dashboard"]["stage"], "delivery_pending")
            self.assertTrue(ready_bundle["package_export"]["exported"])
            self.assertGreaterEqual(ready_bundle["package_export"]["export_count"], 1)
            self.assertFalse(ready_bundle["dashboard"]["ready_for_handoff"])

            engine.deliver_run_package(config.task_id, run["run_id"], destination=str(Path(tmpdir) / "drop"))
            ready_bundle = engine.build_run_execution_bundle(config.task_id, run["run_id"])
            self.assertEqual(ready_bundle["dashboard"]["stage"], "awaiting_receipt")
            self.assertTrue(ready_bundle["package_export"]["delivered"])
            self.assertFalse(ready_bundle["dashboard"]["ready_for_handoff"])

            receipt_path = Path(tmpdir) / "drop" / config.task_id / run["run_id"] / "delivery-receipt.json"
            receipt_path.write_text(
                json.dumps({"received_at": "2026-03-26T12:00:00+00:00", "received_by": "lab-bot"}, ensure_ascii=False),
                encoding="utf-8",
            )
            engine.sync_run_delivery_receipt(config.task_id, run["run_id"], destination=str(Path(tmpdir) / "drop"))
            ready_bundle = engine.build_run_execution_bundle(config.task_id, run["run_id"])
            self.assertEqual(ready_bundle["dashboard"]["stage"], "ready_for_handoff")
            self.assertTrue(ready_bundle["package_export"]["receipt_received"])
            self.assertTrue(ready_bundle["dashboard"]["ready_for_handoff"])

            handoff = engine.handoff_run(config.task_id, run["run_id"], actor="scheduler", note="sent to lab")
            self.assertTrue(handoff["handoff"]["handed_off"])
            self.assertEqual(handoff["handoff"]["handed_off_by"], "scheduler")

            in_progress_bundle = engine.build_run_execution_bundle(config.task_id, run["run_id"])
            self.assertEqual(in_progress_bundle["dashboard"]["stage"], "collecting_results")
            self.assertEqual(in_progress_bundle["dashboard"]["pending_count"], config.initial_samples)
            self.assertFalse(in_progress_bundle["dashboard"]["ready_for_completion"])

            engine.record_observations(
                config.task_id,
                [{"proposal_id": proposal.proposal_id, "y_real": hidden_objective(proposal.x)} for proposal in pending],
            )
            completed_bundle = engine.build_run_execution_bundle(config.task_id, run["run_id"])
            self.assertEqual(completed_bundle["dashboard"]["stage"], "completed")
            self.assertEqual(completed_bundle["dashboard"]["observed_count"], config.initial_samples)
            self.assertEqual(completed_bundle["dashboard"]["pending_count"], 0)
            self.assertEqual(completed_bundle["dashboard"]["progress_percent"], 100.0)
            self.assertTrue(completed_bundle["dashboard"]["ready_for_completion"])

            event_types = [item["event_type"] for item in engine.list_events(config.task_id, run_id=run["run_id"], limit=50)]
            self.assertIn("run_handed_off", event_types)

    def test_run_bundle_quality_report_and_next_actions_reflect_warning_state(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "system.db")
            engine = OptimizationEngine(SQLiteExperimentStore(db_path))
            config = self.make_config()
            engine.create_task(config)

            pending = engine.bootstrap_task(config.task_id)
            run = engine.list_runs(config.task_id)[0]
            engine.record_observations(
                config.task_id,
                [
                    {
                        "proposal_id": proposal.proposal_id,
                        "y_real": hidden_objective(proposal.x),
                        "batch_no": "QA-1",
                    }
                    for proposal in pending
                ],
            )

            bundle = engine.build_run_execution_bundle(config.task_id, run["run_id"])
            quality = bundle["quality_report"]
            self.assertEqual(quality["overall_status"], "warn")
            self.assertIn("summary", quality)
            self.assertIn("issues", quality)
            self.assertIn("severity_counts", quality)
            self.assertFalse(quality["is_blocking"])
            self.assertTrue(any(item["code"] == "equipment_metadata" for item in quality["issues"]))
            self.assertGreaterEqual(quality["severity_counts"]["warn"], 1)

            actions = bundle["next_actions"]
            self.assertTrue(actions)
            self.assertEqual(actions[0]["action_id"], "review_quality")
            self.assertFalse(actions[0]["executable"])
            self.assertTrue(any(item["action_id"] == "propose_next_batch" for item in actions))

            auto_strategy = bundle["auto_strategy"]
            self.assertEqual(auto_strategy["decision"], "review_before_ack")
            self.assertEqual(auto_strategy["recommended_action_id"], "review_quality")
            self.assertFalse(auto_strategy["blocking"])
            self.assertIn("missing_equipment_metadata", auto_strategy["anomaly_codes"])
            self.assertGreater(quality["metadata_completion_ratio"], 0.0)
            self.assertLess(quality["metadata_completion_ratio"], 1.0)
            self.assertTrue(any(item["code"] == "metadata_incomplete" for item in quality["anomaly_tags"]))

    def test_run_bundle_blocking_quality_stops_handoff_actions(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "system.db")
            store = SQLiteExperimentStore(db_path)
            engine = OptimizationEngine(store)
            config = TaskConfig.from_dict(
                {
                    "task_id": "quality-block-demo",
                    "task_name": "Quality Block Demo",
                    "target_y": 10.0,
                    "tolerance": 0.5,
                    "batch_size": 2,
                    "initial_samples": 3,
                    "candidate_pool_size": 32,
                    "variables": [
                        {"name": "a", "lower_bound": 0.0, "upper_bound": 5.0},
                        {"name": "b", "lower_bound": 0.0, "upper_bound": 5.0},
                    ],
                    "constraints": [
                        {
                            "name": "sum_limit",
                            "coefficients": {"a": 1.0, "b": 1.0},
                            "upper_bound": 4.0,
                        }
                    ],
                }
            )
            engine.create_task(config)
            engine.bootstrap_task(config.task_id)
            run = engine.list_runs(config.task_id)[0]

            with store._connect() as connection:
                proposal_id = connection.execute(
                    "SELECT proposal_id FROM proposals WHERE task_id = ? ORDER BY candidate_index LIMIT 1",
                    (config.task_id,),
                ).fetchone()["proposal_id"]
                connection.execute(
                    "UPDATE proposals SET x_json = ? WHERE proposal_id = ?",
                    (json.dumps([4.0, 4.0]), proposal_id),
                )
                connection.commit()

            bundle = engine.build_run_execution_bundle(config.task_id, run["run_id"])
            quality = bundle["quality_report"]
            self.assertTrue(quality["is_blocking"])
            self.assertTrue(any(item["code"] == "constraint_consistency" and item["blocking"] for item in quality["issues"]))

            actions = bundle["next_actions"]
            self.assertEqual(len(actions), 1)
            self.assertEqual(actions[0]["action_id"], "review_quality")
            self.assertFalse(actions[0]["executable"])

            auto_strategy = bundle["auto_strategy"]
            self.assertEqual(auto_strategy["decision"], "blocked_by_quality")
            self.assertTrue(auto_strategy["blocking"])
            self.assertEqual(auto_strategy["recommended_action_id"], "review_quality")
            self.assertIn("constraint_violation", auto_strategy["anomaly_codes"])

    def test_run_bundle_search_health_warns_before_next_batch(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "system.db")
            store = SQLiteExperimentStore(db_path)
            engine = OptimizationEngine(store)
            config = self.make_config()
            engine.create_task(config)

            initial = engine.bootstrap_task(config.task_id)
            engine.record_observations(
                config.task_id,
                [
                    {
                        "proposal_id": proposal.proposal_id,
                        "y_real": hidden_objective(proposal.x),
                        "batch_no": "SEARCH-0",
                        "equipment_id": "reactor-1",
                        "operator": "ops",
                        "fidelity_level": "lab",
                        "experiment_cost": 1.0,
                        "duration_seconds": 1.0,
                    }
                    for proposal in initial
                ],
            )

            result = engine.propose_next_batch(config.task_id)
            optimization_run = next(item for item in engine.list_runs(config.task_id) if item["run_kind"] == "optimization")
            engine.record_observations(
                config.task_id,
                [
                    {
                        "proposal_id": proposal["proposal_id"],
                        "y_real": hidden_objective(proposal["x"]),
                        "batch_no": "SEARCH-1",
                        "equipment_id": "reactor-1",
                        "operator": "ops",
                        "fidelity_level": "lab",
                        "experiment_cost": 1.0,
                        "duration_seconds": 1.0,
                    }
                    for proposal in result["proposals"]
                ],
            )

            run = store.get_run(config.task_id, optimization_run["run_id"])
            metadata = dict(run.metadata or {})
            optimizer_summary = dict(metadata.get("optimizer_summary") or {})
            search_diagnostics = dict(optimizer_summary.get("search_diagnostics") or {})
            search_diagnostics.update(
                {
                    "health_status": "selection_limited",
                    "batch_quality": "acceptable",
                    "search_mode": "balanced",
                    "recommended_action": "increase_exploration_or_batch_diversity",
                    "degeneration_flags": ["insufficient_selected_candidates"],
                }
            )
            optimizer_summary["search_diagnostics"] = search_diagnostics
            metadata["optimizer_summary"] = optimizer_summary
            store.update_run_metadata(config.task_id, optimization_run["run_id"], metadata)

            engine.acknowledge_run(config.task_id, optimization_run["run_id"], actor="ops")
            engine.deliver_run_package(
                config.task_id,
                optimization_run["run_id"],
                destination=str(Path(tmpdir) / "drop"),
            )
            receipt_path = Path(tmpdir) / "drop" / config.task_id / optimization_run["run_id"] / "delivery-receipt.json"
            receipt_path.write_text(
                json.dumps({"received_at": "2026-03-26T12:00:00+00:00", "received_by": "lims-bot"}, ensure_ascii=False),
                encoding="utf-8",
            )
            engine.sync_run_delivery_receipt(
                config.task_id,
                optimization_run["run_id"],
                destination=str(Path(tmpdir) / "drop"),
            )
            engine.handoff_run(config.task_id, optimization_run["run_id"], actor="ops")

            bundle = engine.build_run_execution_bundle(config.task_id, optimization_run["run_id"])
            actions = bundle["next_actions"]
            self.assertTrue(any(item["action_id"] == "review_search_strategy" for item in actions))
            self.assertTrue(any(item["action_id"] == "propose_next_batch" for item in actions))

            auto_strategy = bundle["auto_strategy"]
            self.assertEqual(auto_strategy["decision"], "stabilize_search_before_next_batch")
            self.assertEqual(auto_strategy["recommended_action_id"], "review_search_strategy")
            self.assertEqual(auto_strategy["search_health_status"], "selection_limited")
            self.assertEqual(auto_strategy["search_recovery_action"], "increase_exploration_or_batch_diversity")
            self.assertIn("insufficient_selected_candidates", auto_strategy["anomaly_codes"])

    def test_run_bundle_fragile_batch_quality_warns_before_next_batch(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "system.db")
            store = SQLiteExperimentStore(db_path)
            engine = OptimizationEngine(store)
            config = self.make_config()
            engine.create_task(config)

            initial = engine.bootstrap_task(config.task_id)
            engine.record_observations(
                config.task_id,
                [
                    {
                        "proposal_id": proposal.proposal_id,
                        "y_real": hidden_objective(proposal.x),
                        "batch_no": "BATCH-0",
                        "equipment_id": "reactor-1",
                        "operator": "ops",
                        "fidelity_level": "lab",
                        "experiment_cost": 1.0,
                        "duration_seconds": 1.0,
                    }
                    for proposal in initial
                ],
            )

            result = engine.propose_next_batch(config.task_id)
            optimization_run = next(item for item in engine.list_runs(config.task_id) if item["run_kind"] == "optimization")
            engine.record_observations(
                config.task_id,
                [
                    {
                        "proposal_id": proposal["proposal_id"],
                        "y_real": hidden_objective(proposal["x"]),
                        "batch_no": "BATCH-1",
                        "equipment_id": "reactor-1",
                        "operator": "ops",
                        "fidelity_level": "lab",
                        "experiment_cost": 1.0,
                        "duration_seconds": 1.0,
                    }
                    for proposal in result["proposals"]
                ],
            )

            run = store.get_run(config.task_id, optimization_run["run_id"])
            metadata = dict(run.metadata or {})
            optimizer_summary = dict(metadata.get("optimizer_summary") or {})
            search_diagnostics = dict(optimizer_summary.get("search_diagnostics") or {})
            search_diagnostics.update(
                {
                    "health_status": "healthy",
                    "batch_quality": "fragile",
                    "search_mode": "exploit_heavy",
                    "recommended_action": "increase_exploration_or_batch_diversity",
                    "degeneration_flags": ["over_greedy_batch"],
                }
            )
            optimizer_summary["search_diagnostics"] = search_diagnostics
            metadata["optimizer_summary"] = optimizer_summary
            store.update_run_metadata(config.task_id, optimization_run["run_id"], metadata)

            engine.acknowledge_run(config.task_id, optimization_run["run_id"], actor="ops")
            engine.deliver_run_package(
                config.task_id,
                optimization_run["run_id"],
                destination=str(Path(tmpdir) / "drop"),
            )
            receipt_path = Path(tmpdir) / "drop" / config.task_id / optimization_run["run_id"] / "delivery-receipt.json"
            receipt_path.write_text(
                json.dumps({"received_at": "2026-03-26T12:00:00+00:00", "received_by": "lims-bot"}, ensure_ascii=False),
                encoding="utf-8",
            )
            engine.sync_run_delivery_receipt(
                config.task_id,
                optimization_run["run_id"],
                destination=str(Path(tmpdir) / "drop"),
            )
            engine.handoff_run(config.task_id, optimization_run["run_id"], actor="ops")

            bundle = engine.build_run_execution_bundle(config.task_id, optimization_run["run_id"])
            self.assertTrue(any(item["action_id"] == "review_search_strategy" for item in bundle["next_actions"]))
            auto_strategy = bundle["auto_strategy"]
            self.assertEqual(auto_strategy["decision"], "stabilize_batch_before_next_batch")
            self.assertEqual(auto_strategy["recommended_action_id"], "review_search_strategy")
            self.assertEqual(auto_strategy["batch_quality"], "fragile")
            self.assertEqual(auto_strategy["search_mode"], "exploit_heavy")

    def test_run_bundle_uses_task_level_recovery_when_calibration_trend_is_bad(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "system.db")
            engine = OptimizationEngine(SQLiteExperimentStore(db_path))
            config = self.make_config()
            engine.create_task(config)

            initial = engine.bootstrap_task(config.task_id)
            engine.record_observations(
                config.task_id,
                [
                    {
                        "proposal_id": proposal.proposal_id,
                        "y_real": hidden_objective(proposal.x),
                        "batch_no": "CAL-0",
                        "equipment_id": "reactor-1",
                        "operator": "ops",
                        "fidelity_level": "lab",
                        "experiment_cost": 1.0,
                        "duration_seconds": 1.0,
                    }
                    for proposal in initial
                ],
            )

            result = engine.propose_next_batch(config.task_id)
            optimization_run = next(item for item in engine.list_runs(config.task_id) if item["run_kind"] == "optimization")
            engine.record_observations(
                config.task_id,
                [
                    {
                        "proposal_id": proposal["proposal_id"],
                        "y_real": hidden_objective(proposal["x"]),
                        "batch_no": "CAL-1",
                        "equipment_id": "reactor-1",
                        "operator": "ops",
                        "fidelity_level": "lab",
                        "experiment_cost": 1.0,
                        "duration_seconds": 1.0,
                    }
                    for proposal in result["proposals"]
                ],
            )
            engine.acknowledge_run(config.task_id, optimization_run["run_id"], actor="ops")
            engine.deliver_run_package(
                config.task_id,
                optimization_run["run_id"],
                destination=str(Path(tmpdir) / "drop"),
            )
            receipt_path = Path(tmpdir) / "drop" / config.task_id / optimization_run["run_id"] / "delivery-receipt.json"
            receipt_path.write_text(
                json.dumps({"received_at": "2026-03-26T12:00:00+00:00", "received_by": "lims-bot"}, ensure_ascii=False),
                encoding="utf-8",
            )
            engine.sync_run_delivery_receipt(
                config.task_id,
                optimization_run["run_id"],
                destination=str(Path(tmpdir) / "drop"),
            )
            engine.handoff_run(config.task_id, optimization_run["run_id"], actor="ops")

            fake_report = SimpleNamespace(
                to_dict=lambda: {
                    "objective_summary": {"mode": "single_target", "objective_count": 1},
                    "diagnostics_summary": {
                        "latest_batch_profile": {
                            "iteration_index": 0,
                            "search_mode": "balanced",
                            "batch_quality": "acceptable",
                            "role_balance_status": "mixed",
                        },
                        "recommended_recovery": {
                            "action_id": "review_model_calibration",
                            "label": "review_model_calibration",
                            "reason": "latest calibration is overconfident with worsening trend",
                            "signal": "calibration",
                        }
                    }
                }
            )
            original_report = engine.report

            def patched_report(task_id: str, iteration_index=None):
                if iteration_index is None:
                    return fake_report
                return original_report(task_id, iteration_index=iteration_index)

            with patch.object(engine, "report", side_effect=patched_report):
                bundle = engine.build_run_execution_bundle(config.task_id, optimization_run["run_id"])

            self.assertEqual(bundle["objective_summary"]["mode"], "single_target")
            self.assertEqual(bundle["task_diagnostics_summary"]["recommended_recovery"]["action_id"], "review_model_calibration")
            self.assertIn("latest_batch_profile", bundle["task_diagnostics_summary"])
            self.assertIn("task_latest_iteration", bundle)
            self.assertTrue(any(item["action_id"] == "review_task_diagnostics" for item in bundle["next_actions"]))
            auto_strategy = bundle["auto_strategy"]
            self.assertEqual(auto_strategy["decision"], "stabilize_model_calibration")
            self.assertEqual(auto_strategy["recommended_action_id"], "review_task_diagnostics")
            self.assertEqual(auto_strategy["task_recommended_recovery"]["action_id"], "review_model_calibration")
            self.assertIn("task_latest_batch_profile", auto_strategy)
            self.assertEqual(auto_strategy["objective_mode"], "single_target")
            self.assertEqual(auto_strategy["objective_count"], 1)

    def test_execute_run_recommended_action_advances_run_strategy(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "system.db")
            engine = OptimizationEngine(SQLiteExperimentStore(db_path))
            config = self.make_config()
            engine.create_task(config)
            engine.bootstrap_task(config.task_id)
            run = engine.list_runs(config.task_id)[0]

            first = engine.execute_run_recommended_action(config.task_id, run["run_id"], actor="ops", note="ack")
            self.assertEqual(first["action"]["action_id"], "acknowledge_run")
            self.assertTrue(first["bundle"]["acknowledgment"]["acknowledged"])
            self.assertEqual(first["bundle"]["auto_strategy"]["recommended_action_id"], "export_run_package")
            self.assertIn("task_recommended_recovery", first["input_summary"])
            self.assertIn("task_recommended_recovery", first["output_summary"])
            self.assertIn("task_latest_batch_profile", first["input_summary"])
            self.assertIn("task_latest_batch_profile", first["output_summary"])
            self.assertIn("role_target_profile", first["input_summary"])
            self.assertIn("role_target_profile_reason", first["input_summary"])
            self.assertIn("role_target_profile", first["output_summary"])

            second = engine.execute_run_recommended_action(config.task_id, run["run_id"], actor="ops", note="pkg")
            self.assertEqual(second["action"]["action_id"], "export_run_package")
            self.assertTrue(second["result"]["download_ready"])
            self.assertGreater(second["result"]["package_size_bytes"], 0)
            self.assertTrue(second["bundle"]["package_export"]["exported"])
            self.assertEqual(second["bundle"]["auto_strategy"]["recommended_action_id"], "deliver_run_package")
            self.assertIn("task_recommended_recovery", second["output_summary"])

            third = engine.execute_run_recommended_action(
                config.task_id,
                run["run_id"],
                actor="ops",
                note="deliver",
                delivery_target=str(Path(tmpdir) / "drop"),
            )
            self.assertEqual(third["action"]["action_id"], "deliver_run_package")
            self.assertTrue(third["bundle"]["package_export"]["delivered"])
            self.assertIsNone(third["bundle"]["auto_strategy"]["recommended_action_id"])

            receipt_path = Path(tmpdir) / "drop" / config.task_id / run["run_id"] / "delivery-receipt.json"
            receipt_path.write_text(
                json.dumps({"received_at": "2026-03-26T12:00:00+00:00", "received_by": "lims-bot"}, ensure_ascii=False),
                encoding="utf-8",
            )
            fourth = engine.execute_run_recommended_action(
                config.task_id,
                run["run_id"],
                actor="ops",
                note="receipt",
                delivery_target=str(Path(tmpdir) / "drop"),
            )
            self.assertEqual(fourth["action"]["action_id"], "sync_run_delivery_receipt")
            self.assertTrue(fourth["bundle"]["package_export"]["receipt_received"])
            self.assertEqual(fourth["bundle"]["auto_strategy"]["recommended_action_id"], "handoff_run")
            self.assertIn("task_recommended_recovery", fourth["output_summary"])

            event_types = [item["event_type"] for item in engine.list_events(config.task_id, run_id=run["run_id"], limit=50)]
            self.assertIn("run_recommended_action_executed", event_types)

    def test_execute_run_recommended_action_rejects_non_executable_quality_review(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "system.db")
            engine = OptimizationEngine(SQLiteExperimentStore(db_path))
            config = self.make_config()
            engine.create_task(config)

            pending = engine.bootstrap_task(config.task_id)
            run = engine.list_runs(config.task_id)[0]
            engine.record_observations(
                config.task_id,
                [
                    {
                        "proposal_id": proposal.proposal_id,
                        "y_real": hidden_objective(proposal.x),
                        "batch_no": "QA-2",
                    }
                    for proposal in pending
                ],
            )

            with self.assertRaisesRegex(ValueError, "recommended action is not executable"):
                engine.execute_run_recommended_action(config.task_id, run["run_id"], actor="ops")

    def test_execute_run_playbook_advances_until_manual_or_result_gate(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "system.db")
            engine = OptimizationEngine(SQLiteExperimentStore(db_path))
            config = self.make_config()
            engine.create_task(config)
            engine.bootstrap_task(config.task_id)
            run = engine.list_runs(config.task_id)[0]

            receipt_dir = Path(tmpdir) / "drop" / config.task_id / run["run_id"]
            receipt_dir.mkdir(parents=True, exist_ok=True)
            (receipt_dir / "delivery-receipt.json").write_text(
                json.dumps({"received_at": "2026-03-26T12:00:00+00:00", "received_by": "lims-bot"}, ensure_ascii=False),
                encoding="utf-8",
            )
            result = engine.execute_run_playbook(
                config.task_id,
                run["run_id"],
                actor="ops",
                note="playbook",
                delivery_target=str(Path(tmpdir) / "drop"),
                max_steps=5,
            )
            self.assertEqual(result["step_count"], 5)
            self.assertEqual(
                [item["action"]["action_id"] for item in result["steps"]],
                ["acknowledge_run", "export_run_package", "deliver_run_package", "sync_run_delivery_receipt", "handoff_run"],
            )
            self.assertIn(
                result["stop_reason"],
                {"recommended action is not executable: collect_observations", "no_executable_action", "max_steps_reached"},
            )
            self.assertTrue(result["bundle"]["acknowledgment"]["acknowledged"])
            self.assertTrue(result["bundle"]["package_export"]["exported"])
            self.assertTrue(result["bundle"]["package_export"]["delivered"])
            self.assertTrue(result["bundle"]["package_export"]["receipt_received"])
            self.assertTrue(result["bundle"]["handoff"]["handed_off"])
            self.assertTrue(result["bundle"]["playbook_trace"])
            self.assertEqual(result["bundle"]["playbook_trace"][-1]["playbook_id"], result["playbook_id"])
            self.assertEqual(result["bundle"]["playbook_trace"][-1]["step_count"], 5)
            self.assertEqual(
                [item["action_id"] for item in result["bundle"]["playbook_trace"][-1]["steps"]],
                ["acknowledge_run", "export_run_package", "deliver_run_package", "sync_run_delivery_receipt", "handoff_run"],
            )
            self.assertEqual(result["bundle"]["playbook_trace"][-1]["steps"][0]["input_summary"]["actor"], "ops")
            self.assertIn("task_recommended_recovery", result["bundle"]["playbook_trace"][-1]["steps"][0]["input_summary"])
            self.assertIn("task_latest_batch_profile", result["bundle"]["playbook_trace"][-1]["steps"][0]["input_summary"])
            self.assertIn("search_mode", result["bundle"]["playbook_trace"][-1]["steps"][0]["input_summary"])
            self.assertIn("batch_quality", result["bundle"]["playbook_trace"][-1]["steps"][0]["input_summary"])
            self.assertIn("role_target_profile", result["bundle"]["playbook_trace"][-1]["steps"][0]["input_summary"])
            self.assertTrue(result["bundle"]["playbook_trace"][-1]["steps"][1]["output_summary"]["download_ready"])
            self.assertTrue(result["bundle"]["playbook_trace"][-1]["steps"][2]["output_summary"]["delivered"])
            self.assertTrue(result["bundle"]["playbook_trace"][-1]["steps"][3]["output_summary"]["receipt_received"])
            self.assertIn("task_recommended_recovery", result["bundle"]["playbook_trace"][-1]["steps"][4]["output_summary"])
            self.assertIn("task_latest_batch_profile", result["bundle"]["playbook_trace"][-1]["steps"][4]["output_summary"])
            self.assertIn("task_recovery_reason", result["bundle"]["playbook_trace"][-1]["steps"][4]["output_summary"])
            self.assertIn("role_target_profile", result["bundle"]["playbook_trace"][-1]["steps"][4]["output_summary"])

            event_types = [item["event_type"] for item in engine.list_events(config.task_id, run_id=run["run_id"], limit=50)]
            self.assertIn("run_playbook_executed", event_types)

    def test_execute_run_playbook_stops_after_terminal_task_action(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "system.db")
            engine = OptimizationEngine(SQLiteExperimentStore(db_path))
            payload = self.make_config().to_dict()
            payload["tolerance"] = 1e-9
            config = TaskConfig.from_dict(payload)
            engine.create_task(config)

            initial = engine.bootstrap_task(config.task_id)
            engine.record_observations(
                config.task_id,
                [
                    {
                        "proposal_id": proposal.proposal_id,
                        "y_real": hidden_objective(proposal.x),
                        "batch_no": "PLAYBOOK-1",
                        "equipment_id": "reactor-1",
                        "operator": "ops",
                        "fidelity_level": "lab",
                        "experiment_cost": 1.0,
                        "duration_seconds": 1.0,
                    }
                    for proposal in initial
                ],
            )
            run = engine.list_runs(config.task_id)[0]
            receipt_dir = Path(tmpdir) / "drop" / config.task_id / run["run_id"]
            receipt_dir.mkdir(parents=True, exist_ok=True)
            (receipt_dir / "delivery-receipt.json").write_text(
                json.dumps({"received_at": "2026-03-26T12:00:00+00:00", "received_by": "lims-bot"}, ensure_ascii=False),
                encoding="utf-8",
            )
            result = engine.execute_run_playbook(
                config.task_id,
                run["run_id"],
                actor="ops",
                delivery_target=str(Path(tmpdir) / "drop"),
                max_steps=6,
            )
            self.assertEqual(result["step_count"], 6)
            self.assertEqual(
                [item["action"]["action_id"] for item in result["steps"]],
                [
                    "acknowledge_run",
                    "export_run_package",
                    "deliver_run_package",
                    "sync_run_delivery_receipt",
                    "handoff_run",
                    "propose_next_batch",
                ],
            )
            self.assertEqual(result["stop_reason"], "terminal_task_action")
            self.assertEqual(result["bundle"]["playbook_trace"][-1]["stop_reason"], "terminal_task_action")

    def test_closed_loop_generates_model_guided_batch(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "system.db")
            store = SQLiteExperimentStore(db_path)
            engine = OptimizationEngine(store)
            config = self.make_config()
            engine.create_task(config)

            initial = engine.bootstrap_task(config.task_id)
            self.assertEqual(len(initial), config.initial_samples)

            first_batch = []
            for proposal in initial:
                first_batch.append(
                    {
                        "proposal_id": proposal.proposal_id,
                        "y_real": hidden_objective(proposal.x),
                        "metadata": {"stage": "bootstrap"},
                    }
                )
            engine.record_observations(config.task_id, first_batch)

            result = engine.propose_next_batch(config.task_id)
            self.assertEqual(len(result["proposals"]), config.batch_size)
            self.assertTrue(result["metrics"])
            self.assertEqual(result["summary"]["status"], "waiting_observation")

            second_batch = []
            for proposal in store.list_open_proposals(config.task_id):
                self.assertGreaterEqual(proposal.x[0], -1.0)
                self.assertLessEqual(proposal.x[0], 3.0)
                second_batch.append(
                    {
                        "proposal_id": proposal.proposal_id,
                        "y_real": hidden_objective(proposal.x),
                        "metadata": {"stage": "iteration_1"},
                    }
                )
            engine.record_observations(config.task_id, second_batch)

            summary = engine.summary(config.task_id)
            self.assertEqual(summary.completed_experiments, config.initial_samples + config.batch_size)
            self.assertIsNotNone(summary.best_error)
            self.assertLess(summary.best_error, 4.5)
            self.assertIn(summary.status, {"running", "succeeded", "stopped_budget"})
            self.assertEqual(summary.total_experiment_cost, 0.0)

    def test_constraints_are_enforced_in_bootstrap_and_proposals(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "system.db")
            store = SQLiteExperimentStore(db_path)
            engine = OptimizationEngine(store)
            config = TaskConfig.from_dict(
                {
                    "task_id": "constraint-demo",
                    "task_name": "Constraint Demo",
                    "target_y": 15.0,
                    "tolerance": 0.5,
                    "batch_size": 3,
                    "initial_samples": 5,
                    "candidate_pool_size": 80,
                    "random_seed": 9,
                    "variables": [
                        {"name": "a", "lower_bound": 0.0, "upper_bound": 10.0},
                        {"name": "b", "lower_bound": 0.0, "upper_bound": 10.0},
                    ],
                    "constraints": [
                        {
                            "name": "sum_limit",
                            "coefficients": {"a": 1.0, "b": 1.0},
                            "upper_bound": 8.0,
                        }
                    ],
                }
            )
            engine.create_task(config)

            initial = engine.bootstrap_task(config.task_id)
            self.assertEqual(engine.summary(config.task_id).status, "waiting_observation")
            for proposal in initial:
                self.assertLessEqual(proposal.x[0] + proposal.x[1], 8.0 + 1e-8)

            observations = []
            for proposal in initial:
                observations.append(
                    {
                        "proposal_id": proposal.proposal_id,
                        "y_real": 15.0 + (proposal.x[0] - 3.0) ** 2 + (proposal.x[1] - 2.0) ** 2,
                    }
                )
            engine.record_observations(config.task_id, observations)

            result = engine.propose_next_batch(config.task_id)
            for proposal in result["proposals"]:
                self.assertLessEqual(proposal["x"][0] + proposal["x"][1], 8.0 + 1e-8)

    def test_target_reached_transitions_to_succeeded(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "system.db")
            store = SQLiteExperimentStore(db_path)
            engine = OptimizationEngine(store)
            config = TaskConfig.from_dict(
                {
                    "task_id": "success-demo",
                    "task_name": "Success Demo",
                    "target_y": 10.0,
                    "tolerance": 0.2,
                    "batch_size": 2,
                    "initial_samples": 3,
                    "max_iterations": 2,
                    "candidate_pool_size": 40,
                    "random_seed": 3,
                    "variables": [
                        {"name": "x1", "lower_bound": 0.0, "upper_bound": 1.0},
                    ],
                }
            )
            engine.create_task(config)
            bootstrap = engine.bootstrap_task(config.task_id)
            hit = bootstrap[0]
            observations = []
            for index, proposal in enumerate(bootstrap):
                observations.append(
                    {
                        "proposal_id": proposal.proposal_id,
                        "y_real": 10.0 if index == 0 else 11.0,
                    }
                )
            engine.record_observations(config.task_id, observations)

            summary = engine.summary(config.task_id)
            self.assertEqual(summary.status, "succeeded")
            self.assertEqual(summary.stop_reason, "target_reached")

            next_batch = engine.propose_next_batch(config.task_id)
            self.assertEqual(next_batch["proposals"], [])
            self.assertEqual(next_batch["summary"]["status"], "succeeded")

    def test_strategy_plugins_are_usable(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "system.db")
            store = SQLiteExperimentStore(db_path)
            engine = OptimizationEngine(store)
            config = TaskConfig.from_dict(
                {
                    "task_id": "strategy-demo",
                    "task_name": "Strategy Demo",
                    "target_y": 12.0,
                    "tolerance": 0.2,
                    "batch_size": 2,
                    "initial_samples": 4,
                    "candidate_pool_size": 48,
                    "random_seed": 13,
                    "optimizer_backend": "builtin",
                    "acquisition_strategy": "thompson_goal",
                    "candidate_generator": "global",
                    "optimizer_strategy": "adaptive_bo",
                    "variables": [
                        {"name": "x1", "lower_bound": -2.0, "upper_bound": 2.0},
                        {"name": "x2", "lower_bound": -2.0, "upper_bound": 2.0},
                    ],
                }
            )
            engine.create_task(config)
            initial = engine.bootstrap_task(config.task_id)
            engine.record_observations(
                config.task_id,
                [
                    {
                        "proposal_id": proposal.proposal_id,
                        "y_real": 12.0 + 0.5 * proposal.x[0] ** 2 + 0.8 * proposal.x[1] ** 2,
                    }
                    for proposal in initial
                ],
            )

            preview = engine.preview_optimizer_plan(config.task_id)
            self.assertTrue(preview["preview"])
            self.assertIn(
                "selected_mean_target_hit_probability",
                preview["optimizer_summary"]["optimizer_diagnostics"]["selection_summary"],
            )
            self.assertIn("target_hit_probability", preview["proposals"][0]["metadata"])
            self.assertIn("candidate_risk", preview["proposals"][0]["metadata"])
            self.assertIn("uncertainty_components", preview["proposals"][0]["metadata"])
            self.assertIn("epistemic_std", preview["proposals"][0]["metadata"]["acquisition_components"])
            self.assertIn("aleatoric_std", preview["proposals"][0]["metadata"]["acquisition_components"])

            result = engine.propose_next_batch(config.task_id)
            self.assertEqual(len(result["proposals"]), config.batch_size)
            self.assertEqual(result["optimizer_summary"]["optimizer_strategy"], "adaptive_bo")
            self.assertEqual(result["optimizer_summary"]["optimizer_backend"], "builtin")
            self.assertEqual(result["optimizer_summary"]["backend_capabilities"]["backend"], "builtin")
            self.assertEqual(result["optimizer_summary"]["backend_capabilities"]["implementation_status"], "available")
            self.assertEqual(result["optimizer_summary"]["candidate_generator"], "global")
            self.assertEqual(result["optimizer_summary"]["acquisition_strategy"], "thompson_goal")
            self.assertTrue(result["optimizer_summary"]["optimizer_trace"]["seed_indices"])
            self.assertIn("model_zoo_strategy", result)
            self.assertEqual(
                result["optimizer_summary"]["model_zoo_strategy"]["response_profile"],
                result["model_zoo_strategy"]["response_profile"],
            )
            self.assertIn("dimension_band", result["optimizer_summary"]["model_zoo_strategy"])
            self.assertIn("diagnostics", result["optimizer_summary"]["model_zoo_strategy"]["strategy"])
            self.assertEqual(
                len(result["optimizer_summary"]["optimizer_trace"]["selected_indices"]),
                config.batch_size,
            )
            self.assertIn("selection_summary", result["optimizer_summary"]["optimizer_diagnostics"])
            self.assertIn("search_diagnostics", result["optimizer_summary"])
            self.assertIn(
                "selected_mean_target_hit_probability",
                result["optimizer_summary"]["optimizer_diagnostics"]["selection_summary"],
            )
            self.assertIn("feasible_candidate_count", result["optimizer_summary"]["search_diagnostics"])
            self.assertIn("health_status", result["optimizer_summary"]["search_diagnostics"])
            self.assertIn("degeneration_flags", result["optimizer_summary"]["search_diagnostics"])
            self.assertIn("recommended_action", result["optimizer_summary"]["search_diagnostics"])
            self.assertIn("search_mode", result["optimizer_summary"]["search_diagnostics"])
            self.assertIn("batch_quality", result["optimizer_summary"]["search_diagnostics"])
            self.assertIn("role_target_profile", result["optimizer_summary"]["search_diagnostics"])
            self.assertIn("role_target_profile_reason", result["optimizer_summary"]["search_diagnostics"])
            self.assertIn("role_targets", result["optimizer_summary"]["search_diagnostics"])
            self.assertIn("role_balance_gap", result["optimizer_summary"]["search_diagnostics"])
            self.assertIn("missing_roles", result["optimizer_summary"]["search_diagnostics"])
            self.assertIn("selected_role_counts", result["optimizer_summary"]["search_diagnostics"])
            self.assertIn("selected_diversity_mean", result["optimizer_summary"]["search_diagnostics"])
            self.assertIn("selected_mean_novelty", result["optimizer_summary"]["search_diagnostics"])
            for proposal in result["proposals"]:
                self.assertEqual(proposal["metadata"]["acquisition_strategy"], "thompson_goal")
                self.assertEqual(proposal["metadata"]["candidate_generator"], "global")
                self.assertEqual(proposal["metadata"]["optimizer_backend"], "builtin")
                self.assertEqual(proposal["metadata"]["optimizer_strategy"], "adaptive_bo")
                self.assertEqual(proposal["metadata"]["optimizer_diagnostics"]["optimizer_strategy"], "adaptive_bo")
                self.assertEqual(proposal["metadata"]["optimizer_adapter_diagnostics"]["optimizer_backend"], "builtin")
                self.assertEqual(proposal["metadata"]["optimizer_adapter_diagnostics"]["backend_capabilities"]["backend"], "builtin")
                self.assertIn("model_zoo_strategy", proposal["metadata"])
                self.assertEqual(
                    proposal["metadata"]["model_zoo_strategy"]["response_profile"],
                    result["model_zoo_strategy"]["response_profile"],
                )
                self.assertGreaterEqual(proposal["metadata"]["optimizer_diagnostics"]["merged_candidate_count"], 1)
                self.assertIn("trace", proposal["metadata"]["optimizer_diagnostics"])
                self.assertIn("target_hit_probability", proposal["metadata"])
                self.assertIn("expected_target_gap", proposal["metadata"])
                self.assertIn("candidate_risk", proposal["metadata"])
                self.assertIn("selection_role", proposal["metadata"]["candidate_risk"])
                self.assertIn("risk_flags", proposal["metadata"]["candidate_risk"])
                self.assertIn("novelty_to_history", proposal["metadata"]["candidate_risk"])
                self.assertIn("uncertainty_components", proposal["metadata"])

    def test_goal_pi_acquisition_is_usable(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "system.db")
            store = SQLiteExperimentStore(db_path)
            engine = OptimizationEngine(store)
            config = TaskConfig.from_dict(
                {
                    "task_id": "goal-pi-demo",
                    "task_name": "Goal PI Demo",
                    "target_y": 10.0,
                    "tolerance": 0.1,
                    "batch_size": 2,
                    "initial_samples": 4,
                    "candidate_pool_size": 48,
                    "random_seed": 17,
                    "optimizer_backend": "builtin",
                    "acquisition_strategy": "goal_pi",
                    "candidate_generator": "hybrid",
                    "optimizer_strategy": "ranked_pool",
                    "variables": [
                        {"name": "x1", "lower_bound": -2.0, "upper_bound": 2.0},
                        {"name": "x2", "lower_bound": -2.0, "upper_bound": 2.0},
                    ],
                }
            )
            engine.create_task(config)
            initial = engine.bootstrap_task(config.task_id)
            engine.record_observations(
                config.task_id,
                [
                    {
                        "proposal_id": proposal.proposal_id,
                        "y_real": 12.0 + 0.4 * proposal.x[0] ** 2 + 0.6 * proposal.x[1] ** 2,
                    }
                    for proposal in initial
                ],
            )

            preview = engine.preview_optimizer_plan(config.task_id)
            self.assertEqual(preview["optimizer_summary"]["acquisition_strategy"], "goal_pi")
            self.assertTrue(preview["proposals"])
            self.assertEqual(preview["proposals"][0]["metadata"]["acquisition_strategy"], "goal_pi")
            self.assertIn("target_hit_probability", preview["proposals"][0]["metadata"])

            result = engine.propose_next_batch(config.task_id)
            if result["proposals"]:
                self.assertEqual(result["optimizer_summary"]["acquisition_strategy"], "goal_pi")
                for proposal in result["proposals"]:
                    self.assertEqual(proposal["metadata"]["acquisition_strategy"], "goal_pi")
                    self.assertIn("target_hit_probability", proposal["metadata"])
                self.assertIn("target_hit_probability", proposal["metadata"]["acquisition_components"])
                self.assertIn("expected_target_gap", proposal["metadata"]["acquisition_components"])
                self.assertIn("epistemic_std", proposal["metadata"]["acquisition_components"])
                self.assertIn("aleatoric_std", proposal["metadata"]["acquisition_components"])

            run = next(item for item in engine.list_runs(config.task_id) if item["run_kind"] == "optimization")
            bundle = engine.build_run_execution_bundle(config.task_id, run["run_id"])
            self.assertEqual(bundle["optimizer_summary"]["optimizer_backend"], "builtin")
            self.assertEqual(bundle["optimizer_summary"]["optimizer_strategy"], "ranked_pool")
            self.assertEqual(bundle["optimizer_summary"]["optimizer_diagnostics"]["optimizer_strategy"], "ranked_pool")
            self.assertEqual(bundle["optimizer_summary"]["backend_capabilities"]["backend"], "builtin")
            self.assertEqual(
                bundle["optimizer_summary"]["model_zoo_strategy"]["response_profile"],
                result["model_zoo_strategy"]["response_profile"],
            )
            self.assertEqual(
                bundle["optimizer_summary"]["optimizer_diagnostics"]["selected_indices"],
                result["optimizer_summary"]["optimizer_diagnostics"]["selected_indices"],
            )
            self.assertEqual(
                bundle["optimizer_summary"]["optimizer_diagnostics"]["selected_count"],
                config.batch_size,
            )

    def test_botorch_backend_falls_back_to_builtin_with_reason(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "system.db")
            engine = OptimizationEngine(SQLiteExperimentStore(db_path))
            config = TaskConfig.from_dict(
                {
                    "task_id": "backend-fallback-demo",
                    "task_name": "Backend Fallback Demo",
                    "target_y": 9.0,
                    "tolerance": 1e-9,
                    "batch_size": 2,
                    "initial_samples": 4,
                    "candidate_pool_size": 48,
                    "random_seed": 7,
                    "optimizer_backend": "botorch",
                    "optimizer_strategy": "adaptive_bo",
                    "variables": [
                        {"name": "x1", "lower_bound": -1.0, "upper_bound": 1.0},
                        {"name": "x2", "lower_bound": -1.0, "upper_bound": 1.0},
                    ],
                }
            )
            engine.create_task(config)
            initial = engine.bootstrap_task(config.task_id)
            engine.record_observations(
                config.task_id,
                [{"proposal_id": proposal.proposal_id, "y_real": 10.0 + proposal.x[0] ** 2 + proposal.x[1] ** 2} for proposal in initial],
            )

            result = engine.propose_next_batch(config.task_id)
            self.assertEqual(result["optimizer_summary"]["optimizer_backend_requested"], "botorch")
            self.assertEqual(result["optimizer_summary"]["backend_capabilities"]["backend"], "botorch")
            if BOTORCH_AVAILABLE:
                self.assertEqual(result["optimizer_summary"]["optimizer_backend"], "botorch")
                self.assertFalse(
                    result["optimizer_summary"]["optimizer_adapter_diagnostics"]["optimizer_backend_fallback"]
                )
                self.assertEqual(result["optimizer_summary"]["backend_capabilities"]["implementation_status"], "available")
                self.assertEqual(result["optimizer_summary"]["request_contract"]["backend_resolved"], "botorch")
                self.assertEqual(result["optimizer_summary"]["response_contract"]["backend_resolved"], "botorch")
            else:
                self.assertEqual(result["optimizer_summary"]["optimizer_backend"], "builtin")
                self.assertTrue(
                    result["optimizer_summary"]["optimizer_adapter_diagnostics"]["optimizer_backend_fallback"]
                )
                self.assertEqual(result["optimizer_summary"]["backend_capabilities"]["implementation_status"], "placeholder")
                self.assertIn(
                    "botorch",
                    result["optimizer_summary"]["optimizer_adapter_diagnostics"]["optimizer_backend_fallback_reason"],
                )

    def test_botorch_backend_can_fail_without_fallback(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "system.db")
            engine = OptimizationEngine(SQLiteExperimentStore(db_path))
            config = TaskConfig.from_dict(
                {
                    "task_id": "backend-strict-demo",
                    "task_name": "Backend Strict Demo",
                    "target_y": 9.0,
                    "tolerance": 1e-9,
                    "batch_size": 2,
                    "initial_samples": 4,
                    "candidate_pool_size": 48,
                    "random_seed": 7,
                    "optimizer_backend": "botorch",
                    "optimizer_backend_options": {"allow_fallback": False},
                    "optimizer_strategy": "adaptive_bo",
                    "variables": [
                        {"name": "x1", "lower_bound": -1.0, "upper_bound": 1.0},
                        {"name": "x2", "lower_bound": -1.0, "upper_bound": 1.0},
                    ],
                }
            )
            engine.create_task(config)
            initial = engine.bootstrap_task(config.task_id)
            engine.record_observations(
                config.task_id,
                [{"proposal_id": proposal.proposal_id, "y_real": 10.0 + proposal.x[0] ** 2 + proposal.x[1] ** 2} for proposal in initial],
            )

            if BOTORCH_AVAILABLE:
                result = engine.propose_next_batch(config.task_id)
                self.assertEqual(result["optimizer_summary"]["optimizer_backend"], "botorch")
                self.assertEqual(result["optimizer_summary"]["response_contract"]["backend_resolved"], "botorch")
            else:
                with self.assertRaisesRegex(ImportError, "botorch backend requested"):
                    engine.propose_next_batch(config.task_id)

    def test_describe_optimizer_backend_exposes_contract_and_capability(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "system.db")
            engine = OptimizationEngine(SQLiteExperimentStore(db_path))
            config = TaskConfig.from_dict(
                {
                    "task_id": "optimizer-describe-demo",
                    "task_name": "Optimizer Describe Demo",
                    "target_y": 11.0,
                    "tolerance": 0.1,
                    "batch_size": 2,
                    "initial_samples": 4,
                    "candidate_pool_size": 32,
                    "optimizer_backend": "botorch",
                    "optimizer_backend_options": {"allow_fallback": False},
                    "optimizer_strategy": "adaptive_bo",
                    "variables": [
                        {"name": "x1", "lower_bound": -1.0, "upper_bound": 1.0},
                        {"name": "x2", "lower_bound": -1.0, "upper_bound": 1.0},
                    ],
                }
            )
            engine.create_task(config)

            description = engine.describe_optimizer_backend(config.task_id)
            contract = description["contract"]
            self.assertEqual(description["task_id"], config.task_id)
            self.assertEqual(description["history_size"], 0)
            self.assertEqual(description["history_threshold"], config.initial_samples)
            self.assertFalse(description["ready_for_model_guided"])
            self.assertEqual(contract["backend_requested"], "botorch")
            self.assertFalse(contract["fallback_enabled"])
            self.assertFalse(contract["fallback_active"])
            self.assertEqual(description["backend_capabilities"]["backend"], "botorch")
            if BOTORCH_AVAILABLE:
                self.assertEqual(contract["backend_resolved"], "botorch")
                self.assertEqual(description["backend_capabilities"]["implementation_status"], "available")
            else:
                self.assertEqual(contract["backend_resolved"], "botorch")
                self.assertEqual(description["backend_capabilities"]["implementation_status"], "placeholder")

    def test_preview_optimizer_plan_is_non_persistent_and_returns_contracts(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "system.db")
            engine = OptimizationEngine(SQLiteExperimentStore(db_path))
            config = TaskConfig.from_dict(
                {
                    "task_id": "optimizer-preview-demo",
                    "task_name": "Optimizer Preview Demo",
                    "target_y": 12.0,
                    "tolerance": 1e-9,
                    "batch_size": 2,
                    "initial_samples": 4,
                    "candidate_pool_size": 48,
                    "random_seed": 19,
                    "optimizer_backend": "builtin",
                    "candidate_generator": "global",
                    "acquisition_strategy": "goal_ucb",
                    "optimizer_strategy": "adaptive_bo",
                    "variables": [
                        {"name": "x1", "lower_bound": -2.0, "upper_bound": 2.0},
                        {"name": "x2", "lower_bound": -2.0, "upper_bound": 2.0},
                    ],
                }
            )
            engine.create_task(config)
            initial = engine.bootstrap_task(config.task_id)
            engine.record_observations(
                config.task_id,
                [
                    {
                        "proposal_id": proposal.proposal_id,
                        "y_real": 13.0 + 0.3 * proposal.x[0] ** 2 + 0.6 * proposal.x[1] ** 2,
                    }
                    for proposal in initial
                ],
            )
            run_count_before = len(engine.list_runs(config.task_id))
            open_count_before = len(engine.list_open_proposals(config.task_id))

            preview = engine.preview_optimizer_plan(config.task_id)
            self.assertTrue(preview["preview"])
            self.assertEqual(preview["message"], "model-guided optimizer preview generated")
            self.assertEqual(len(preview["proposals"]), config.batch_size)
            self.assertEqual(preview["optimizer_summary"]["optimizer_backend"], "builtin")
            self.assertEqual(preview["optimizer_summary"]["optimizer_strategy"], "adaptive_bo")
            self.assertEqual(preview["optimizer_summary"]["request_contract"]["backend_requested"], "builtin")
            self.assertEqual(preview["optimizer_summary"]["response_contract"]["backend_resolved"], "builtin")
            self.assertIn("model_zoo_strategy", preview)
            self.assertEqual(
                preview["optimizer_summary"]["model_zoo_strategy"]["response_profile"],
                preview["model_zoo_strategy"]["response_profile"],
            )
            self.assertIn("dimension_band", preview["model_zoo_strategy"])
            self.assertEqual(
                len(preview["optimizer_summary"]["response_contract"]["selected_indices"]),
                config.batch_size,
            )
            self.assertTrue(all("model_zoo_strategy" in item["metadata"] for item in preview["proposals"]))
            self.assertTrue(all(item["metadata"]["preview"] for item in preview["proposals"]))
            self.assertEqual(len(engine.list_runs(config.task_id)), run_count_before)
            self.assertEqual(len(engine.list_open_proposals(config.task_id)), open_count_before)

    def test_query_experiments_supports_structured_filters(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "system.db")
            store = SQLiteExperimentStore(db_path)
            engine = OptimizationEngine(store)
            config = self.make_config()
            engine.create_task(config)
            initial = engine.bootstrap_task(config.task_id)

            observations = []
            for index, proposal in enumerate(initial):
                observations.append(
                    {
                        "proposal_id": proposal.proposal_id,
                        "y_real": hidden_objective(proposal.x),
                        "batch_no": "B-1" if index < 3 else "B-2",
                        "equipment_id": "reactor-a" if index % 2 == 0 else "reactor-b",
                        "operator": "alice" if index < 2 else "bob",
                        "fidelity_level": "lab",
                        "experiment_cost": 12.5 + index,
                        "duration_seconds": 60 + index,
                        "tags": ["screening"] if index < 3 else ["screening", "priority"],
                        "conditions": {"temperature_zone": "high" if index % 2 == 0 else "low"},
                    }
                )
            engine.record_observations(config.task_id, observations)

            filtered = engine.query_experiments(
                config.task_id,
                batch_no="B-2",
                equipment_id="reactor-b",
                tag="priority",
                limit=5,
            )
            self.assertEqual(len(filtered), 2)
            for item in filtered:
                self.assertEqual(item["operator"], "bob")
                self.assertEqual(item["fidelity_level"], "lab")
                self.assertGreater(item["experiment_cost"], 0.0)
                self.assertIn("priority", item["tags"])

            summary = engine.summary(config.task_id)
            self.assertGreater(summary.total_experiment_cost, 0.0)

    def test_task_report_groups_iterations_and_costs(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "system.db")
            store = SQLiteExperimentStore(db_path)
            engine = OptimizationEngine(store)
            config = self.make_config()
            engine.create_task(config)

            initial = engine.bootstrap_task(config.task_id)
            engine.record_observations(
                config.task_id,
                [
                    {
                        "proposal_id": proposal.proposal_id,
                        "y_real": hidden_objective(proposal.x),
                        "batch_no": "BOOT",
                        "equipment_id": "reactor-1",
                        "operator": "alice",
                        "fidelity_level": "lab",
                        "experiment_cost": 10.0,
                        "duration_seconds": 30.0,
                    }
                    for proposal in initial
                ],
            )

            next_batch = engine.propose_next_batch(config.task_id)
            self.assertGreaterEqual(len(next_batch["metrics"]), 10)
            engine.record_observations(
                config.task_id,
                [
                    {
                        "proposal_id": proposal["proposal_id"],
                        "y_real": hidden_objective(proposal["x"]),
                        "batch_no": "ITER-1",
                        "equipment_id": "reactor-2",
                        "operator": "bob",
                        "fidelity_level": "pilot",
                        "experiment_cost": 20.0,
                        "duration_seconds": 45.0,
                    }
                    for proposal in next_batch["proposals"]
                ],
            )

            report = engine.report(config.task_id).to_dict()
            self.assertEqual(report["summary"]["completed_experiments"], config.initial_samples + config.batch_size)
            self.assertEqual(len(report["iterations"]), 2)

            bootstrap_iteration = report["iterations"][0]
            guided_iteration = report["iterations"][1]
            self.assertEqual(bootstrap_iteration["proposal_count"], config.initial_samples)
            self.assertEqual(bootstrap_iteration["observed_count"], config.initial_samples)
            self.assertEqual(bootstrap_iteration["total_cost"], float(config.initial_samples * 10.0))
            self.assertIsNone(bootstrap_iteration["model_zoo_strategy"])
            self.assertEqual(guided_iteration["proposal_count"], config.batch_size)
            self.assertEqual(guided_iteration["observed_count"], config.batch_size)
            self.assertGreater(len(guided_iteration["top_models"]), 0)
            self.assertIsNotNone(guided_iteration["model_zoo_strategy"])
            self.assertIn("response_profile", guided_iteration["model_zoo_strategy"])
            self.assertIn("strategy", guided_iteration["model_zoo_strategy"])
            self.assertIsNotNone(guided_iteration["forecast_vs_realized"])
            self.assertIn("predicted_mean_target_hit_probability", guided_iteration["forecast_vs_realized"])
            self.assertIn("mean_abs_prediction_error", guided_iteration["forecast_vs_realized"])
            self.assertIsNotNone(guided_iteration["optimizer_health"])
            self.assertIn("health_status", guided_iteration["optimizer_health"])
            self.assertIn("recommended_action", guided_iteration["optimizer_health"])
            self.assertIsNotNone(guided_iteration["calibration_summary"])
            self.assertIn("dominant_status", guided_iteration["calibration_summary"])
            self.assertIn("mean_reliability_score", guided_iteration["calibration_summary"])
            self.assertIsNotNone(report["diagnostics_summary"])
            self.assertIn("latest_search_health", report["diagnostics_summary"])
            self.assertIn("average_reliability_score", report["diagnostics_summary"])
            self.assertIn("search_health_trend", report["diagnostics_summary"])
            self.assertIn("calibration_trend", report["diagnostics_summary"])
            self.assertIn("recommended_recovery", report["diagnostics_summary"])
            self.assertIn("search_mode_trend", report["diagnostics_summary"])
            self.assertIn("batch_quality_trend", report["diagnostics_summary"])
            self.assertIn("batch_efficiency_counts", report["diagnostics_summary"])
            self.assertIn("batch_efficiency_trend", report["diagnostics_summary"])
            self.assertIn("latest_batch_profile", report["diagnostics_summary"])
            self.assertIn("diagnostics_timeline", report["diagnostics_summary"])
            self.assertIn("direction", report["diagnostics_summary"]["search_health_trend"])
            self.assertIn("direction", report["diagnostics_summary"]["calibration_trend"])
            self.assertIn("direction", report["diagnostics_summary"]["batch_quality_trend"])
            self.assertIn("direction", report["diagnostics_summary"]["batch_efficiency_trend"])
            self.assertIn("action_id", report["diagnostics_summary"]["recommended_recovery"])
            self.assertIn("context", report["diagnostics_summary"]["recommended_recovery"])
            self.assertIn("search_mode", report["diagnostics_summary"]["latest_batch_profile"])
            self.assertIn("role_targets", report["diagnostics_summary"]["latest_batch_profile"])
            self.assertIn("role_balance_gap", report["diagnostics_summary"]["latest_batch_profile"])
            self.assertIn("role_target_trend", report["diagnostics_summary"])
            self.assertIn("missing_role_counts", report["diagnostics_summary"])
            self.assertIn("batch_efficiency_status", report["diagnostics_summary"]["latest_batch_profile"])
            self.assertEqual(
                report["diagnostics_summary"]["diagnostics_timeline"][-1]["iteration_index"],
                guided_iteration["iteration_index"],
            )
            diagnostics = engine.task_diagnostics(config.task_id)
            self.assertIn("summary", diagnostics)
            self.assertIn("objective_summary", diagnostics)
            self.assertIn("recommended_recovery", diagnostics)
            self.assertIn("batch_quality_trend", diagnostics)
            self.assertIn("batch_efficiency_trend", diagnostics)
            self.assertIn("latest_batch_profile", diagnostics)
            self.assertIn("latest_iteration", diagnostics)
            self.assertIn("diagnostics_timeline", diagnostics)
            self.assertIn("role_target_trend", diagnostics["diagnostics_summary"])
            self.assertIn("batch_efficiency_counts", diagnostics["diagnostics_summary"])
            self.assertEqual(
                diagnostics["recommended_recovery"]["action_id"],
                report["diagnostics_summary"]["recommended_recovery"]["action_id"],
            )
            self.assertEqual(
                diagnostics["latest_iteration"]["iteration_index"],
                guided_iteration["iteration_index"],
            )
            self.assertEqual(guided_iteration["records"][0]["batch_no"], "ITER-1")

            single_iteration = engine.report(config.task_id, iteration_index=1).to_dict()
            self.assertEqual(len(single_iteration["iterations"]), 1)
            self.assertEqual(single_iteration["iterations"][0]["iteration_index"], 1)

    def test_task_diagnostics_recommend_search_review_for_fragile_batch_trend(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "system.db")
            store = SQLiteExperimentStore(db_path)
            engine = OptimizationEngine(store)
            config = self.make_config()
            engine.create_task(config)

            initial = engine.bootstrap_task(config.task_id)
            engine.record_observations(
                config.task_id,
                [{"proposal_id": item.proposal_id, "y_real": hidden_objective(item.x)} for item in initial],
            )

            first = engine.propose_next_batch(config.task_id)
            engine.record_observations(
                config.task_id,
                [{"proposal_id": item["proposal_id"], "y_real": hidden_objective(item["x"])} for item in first["proposals"]],
            )
            with store._connect() as connection:
                rows = connection.execute(
                    "SELECT proposal_id, metadata_json FROM proposals WHERE task_id = ? AND iteration_index = ?",
                    (config.task_id, 1),
                ).fetchall()
                for row in rows:
                    metadata = json.loads(row["metadata_json"]) if row["metadata_json"] else {}
                    metadata["search_diagnostics"] = {
                        **dict(metadata.get("search_diagnostics") or {}),
                        "health_status": "healthy",
                        "batch_quality": "acceptable",
                        "search_mode": "balanced",
                        "recommended_action": "continue_current_strategy",
                    }
                    connection.execute(
                        "UPDATE proposals SET metadata_json = ? WHERE proposal_id = ?",
                        (json.dumps(metadata), row["proposal_id"]),
                    )
                connection.commit()

            second = engine.propose_next_batch(config.task_id)
            engine.record_observations(
                config.task_id,
                [{"proposal_id": item["proposal_id"], "y_real": hidden_objective(item["x"])} for item in second["proposals"]],
            )
            with store._connect() as connection:
                rows = connection.execute(
                    "SELECT proposal_id, metadata_json FROM proposals WHERE task_id = ? AND iteration_index = ?",
                    (config.task_id, 2),
                ).fetchall()
                for row in rows:
                    metadata = json.loads(row["metadata_json"]) if row["metadata_json"] else {}
                    metadata["search_diagnostics"] = {
                        **dict(metadata.get("search_diagnostics") or {}),
                        "health_status": "healthy",
                        "batch_quality": "fragile",
                        "search_mode": "exploit_heavy",
                        "role_balance_status": "monolithic",
                        "recommended_action": "increase_exploration_or_batch_diversity",
                    }
                    connection.execute(
                        "UPDATE proposals SET metadata_json = ? WHERE proposal_id = ?",
                        (json.dumps(metadata), row["proposal_id"]),
                    )
                connection.commit()

            diagnostics = engine.task_diagnostics(config.task_id)
            self.assertEqual(diagnostics["batch_quality_trend"]["latest_quality"], "fragile")
            self.assertIn(diagnostics["batch_quality_trend"]["direction"], {"stable", "worsening"})
            self.assertEqual(diagnostics["recommended_recovery"]["action_id"], "review_search_strategy")
            self.assertEqual(diagnostics["recommended_recovery"]["signal"], "batch_quality")
            self.assertEqual(diagnostics["recommended_recovery"]["context"]["latest_batch_quality"], "fragile")
            self.assertEqual(diagnostics["recommended_recovery"]["context"]["latest_search_mode"], "exploit_heavy")
            self.assertEqual(diagnostics["role_balance_trend"]["latest_status"], "monolithic")

    def test_task_diagnostics_recommend_search_review_for_fragile_batch_efficiency(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "system.db")
            store = SQLiteExperimentStore(db_path)
            engine = OptimizationEngine(store)
            config = self.make_config()
            engine.create_task(config)

            initial = engine.bootstrap_task(config.task_id)
            engine.record_observations(
                config.task_id,
                [{"proposal_id": item.proposal_id, "y_real": hidden_objective(item.x)} for item in initial],
            )

            first = engine.propose_next_batch(config.task_id)
            engine.record_observations(
                config.task_id,
                [{"proposal_id": item["proposal_id"], "y_real": hidden_objective(item["x"])} for item in first["proposals"]],
            )
            with store._connect() as connection:
                rows = connection.execute(
                    "SELECT proposal_id, metadata_json FROM proposals WHERE task_id = ? AND iteration_index = ?",
                    (config.task_id, 1),
                ).fetchall()
                for row in rows:
                    metadata = json.loads(row["metadata_json"]) if row["metadata_json"] else {}
                    metadata["search_diagnostics"] = {
                        **dict(metadata.get("search_diagnostics") or {}),
                        "health_status": "healthy",
                        "batch_quality": "acceptable",
                        "batch_efficiency_status": "strong",
                        "batch_efficiency_score": 0.86,
                        "batch_efficiency_reason": "strong exploratory batch",
                        "search_mode": "balanced",
                        "role_balance_status": "well_balanced",
                        "recommended_action": "continue_current_strategy",
                    }
                    connection.execute(
                        "UPDATE proposals SET metadata_json = ? WHERE proposal_id = ?",
                        (json.dumps(metadata), row["proposal_id"]),
                    )
                connection.commit()

            second = engine.propose_next_batch(config.task_id)
            engine.record_observations(
                config.task_id,
                [{"proposal_id": item["proposal_id"], "y_real": hidden_objective(item["x"])} for item in second["proposals"]],
            )
            with store._connect() as connection:
                rows = connection.execute(
                    "SELECT proposal_id, metadata_json FROM proposals WHERE task_id = ? AND iteration_index = ?",
                    (config.task_id, 2),
                ).fetchall()
                for row in rows:
                    metadata = json.loads(row["metadata_json"]) if row["metadata_json"] else {}
                    metadata["search_diagnostics"] = {
                        **dict(metadata.get("search_diagnostics") or {}),
                        "health_status": "healthy",
                        "batch_quality": "acceptable",
                        "batch_efficiency_status": "fragile",
                        "batch_efficiency_score": 0.24,
                        "batch_efficiency_reason": "fragile batch with low target-hit density",
                        "search_mode": "balanced",
                        "role_balance_status": "mixed",
                        "recommended_action": "increase_exploration_or_batch_diversity",
                    }
                    connection.execute(
                        "UPDATE proposals SET metadata_json = ? WHERE proposal_id = ?",
                        (json.dumps(metadata), row["proposal_id"]),
                    )
                connection.commit()

            diagnostics = engine.task_diagnostics(config.task_id)
            self.assertEqual(diagnostics["batch_efficiency_trend"]["latest_status"], "fragile")
            self.assertIn(diagnostics["batch_efficiency_trend"]["direction"], {"stable", "worsening"})
            self.assertEqual(diagnostics["recommended_recovery"]["action_id"], "review_search_strategy")
            self.assertEqual(diagnostics["recommended_recovery"]["signal"], "batch_efficiency")
            self.assertEqual(diagnostics["recommended_recovery"]["context"]["latest_batch_efficiency_status"], "fragile")
            self.assertEqual(diagnostics["recommended_recovery"]["context"]["latest_search_mode"], "balanced")

    def test_task_diagnostics_recommend_search_review_for_exploit_heavy_trend(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "system.db")
            store = SQLiteExperimentStore(db_path)
            engine = OptimizationEngine(store)
            config = self.make_config()
            engine.create_task(config)

            initial = engine.bootstrap_task(config.task_id)
            engine.record_observations(
                config.task_id,
                [{"proposal_id": item.proposal_id, "y_real": hidden_objective(item.x)} for item in initial],
            )

            first = engine.propose_next_batch(config.task_id)
            engine.record_observations(
                config.task_id,
                [{"proposal_id": item["proposal_id"], "y_real": hidden_objective(item["x"])} for item in first["proposals"]],
            )
            with store._connect() as connection:
                rows = connection.execute(
                    "SELECT proposal_id, metadata_json FROM proposals WHERE task_id = ? AND iteration_index = ?",
                    (config.task_id, 1),
                ).fetchall()
                for row in rows:
                    metadata = json.loads(row["metadata_json"]) if row["metadata_json"] else {}
                    metadata["search_diagnostics"] = {
                        **dict(metadata.get("search_diagnostics") or {}),
                        "health_status": "healthy",
                        "batch_quality": "acceptable",
                        "search_mode": "balanced",
                        "role_balance_status": "well_balanced",
                        "recommended_action": "continue_current_strategy",
                    }
                    connection.execute(
                        "UPDATE proposals SET metadata_json = ? WHERE proposal_id = ?",
                        (json.dumps(metadata), row["proposal_id"]),
                    )
                connection.commit()

            second = engine.propose_next_batch(config.task_id)
            engine.record_observations(
                config.task_id,
                [{"proposal_id": item["proposal_id"], "y_real": hidden_objective(item["x"])} for item in second["proposals"]],
            )
            with store._connect() as connection:
                rows = connection.execute(
                    "SELECT proposal_id, metadata_json FROM proposals WHERE task_id = ? AND iteration_index = ?",
                    (config.task_id, 2),
                ).fetchall()
                for row in rows:
                    metadata = json.loads(row["metadata_json"]) if row["metadata_json"] else {}
                    metadata["search_diagnostics"] = {
                        **dict(metadata.get("search_diagnostics") or {}),
                        "health_status": "healthy",
                        "batch_quality": "acceptable",
                        "search_mode": "exploit_heavy",
                        "role_balance_status": "mixed",
                        "recommended_action": "increase_exploration_or_batch_diversity",
                    }
                    connection.execute(
                        "UPDATE proposals SET metadata_json = ? WHERE proposal_id = ?",
                        (json.dumps(metadata), row["proposal_id"]),
                    )
                connection.commit()

            diagnostics = engine.task_diagnostics(config.task_id)
            self.assertEqual(diagnostics["search_mode_trend"]["latest_mode"], "exploit_heavy")
            self.assertEqual(diagnostics["recommended_recovery"]["action_id"], "review_search_strategy")
            self.assertEqual(diagnostics["recommended_recovery"]["signal"], "search_mode")
            self.assertEqual(diagnostics["recommended_recovery"]["context"]["latest_search_mode"], "exploit_heavy")

    def test_task_diagnostics_recommend_search_review_for_monolithic_role_balance(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "system.db")
            store = SQLiteExperimentStore(db_path)
            engine = OptimizationEngine(store)
            config = self.make_config()
            engine.create_task(config)

            initial = engine.bootstrap_task(config.task_id)
            engine.record_observations(
                config.task_id,
                [{"proposal_id": item.proposal_id, "y_real": hidden_objective(item.x)} for item in initial],
            )

            first = engine.propose_next_batch(config.task_id)
            optimization_runs = [item for item in engine.list_runs(config.task_id) if item["run_kind"] == "optimization"]
            first_run_id = optimization_runs[0]["run_id"]
            engine.record_observations(
                config.task_id,
                [{"proposal_id": item["proposal_id"], "y_real": hidden_objective(item["x"])} for item in first["proposals"]],
            )
            with store._connect() as connection:
                rows = connection.execute(
                    "SELECT proposal_id, metadata_json FROM proposals WHERE task_id = ? AND iteration_index = ?",
                    (config.task_id, 1),
                ).fetchall()
                for row in rows:
                    metadata = json.loads(row["metadata_json"]) if row["metadata_json"] else {}
                    metadata["search_diagnostics"] = {
                        **dict(metadata.get("search_diagnostics") or {}),
                        "health_status": "healthy",
                        "batch_quality": "acceptable",
                        "search_mode": "balanced",
                        "role_balance_status": "well_balanced",
                        "recommended_action": "continue_current_strategy",
                    }
                    connection.execute(
                        "UPDATE proposals SET metadata_json = ? WHERE proposal_id = ?",
                        (json.dumps(metadata), row["proposal_id"]),
                    )
                connection.commit()

            second = engine.propose_next_batch(config.task_id)
            optimization_runs = [item for item in engine.list_runs(config.task_id) if item["run_kind"] == "optimization"]
            second_run_id = optimization_runs[-1]["run_id"]
            engine.record_observations(
                config.task_id,
                [{"proposal_id": item["proposal_id"], "y_real": hidden_objective(item["x"])} for item in second["proposals"]],
            )
            with store._connect() as connection:
                rows = connection.execute(
                    "SELECT proposal_id, metadata_json FROM proposals WHERE task_id = ? AND iteration_index = ?",
                    (config.task_id, 2),
                ).fetchall()
                for row in rows:
                    metadata = json.loads(row["metadata_json"]) if row["metadata_json"] else {}
                    metadata["search_diagnostics"] = {
                        **dict(metadata.get("search_diagnostics") or {}),
                        "health_status": "healthy",
                        "batch_quality": "acceptable",
                        "search_mode": "balanced",
                        "role_balance_status": "monolithic",
                        "recommended_action": "increase_exploration_or_batch_diversity",
                    }
                    connection.execute(
                        "UPDATE proposals SET metadata_json = ? WHERE proposal_id = ?",
                        (json.dumps(metadata), row["proposal_id"]),
                    )
                connection.commit()

            diagnostics = engine.task_diagnostics(config.task_id)
            self.assertEqual(diagnostics["role_balance_trend"]["latest_status"], "monolithic")
            self.assertIn(diagnostics["role_balance_trend"]["direction"], {"stable", "worsening"})
            self.assertEqual(diagnostics["recommended_recovery"]["action_id"], "review_search_strategy")
            self.assertEqual(diagnostics["recommended_recovery"]["signal"], "role_balance")
            self.assertEqual(diagnostics["recommended_recovery"]["context"]["latest_role_balance_status"], "monolithic")

    def test_task_diagnostics_recommend_search_review_for_missing_role_targets(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "system.db")
            store = SQLiteExperimentStore(db_path)
            engine = OptimizationEngine(store)
            config = self.make_config()
            engine.create_task(config)

            initial = engine.bootstrap_task(config.task_id)
            engine.record_observations(
                config.task_id,
                [{"proposal_id": item.proposal_id, "y_real": hidden_objective(item.x)} for item in initial],
            )

            first = engine.propose_next_batch(config.task_id)
            optimization_runs = [item for item in engine.list_runs(config.task_id) if item["run_kind"] == "optimization"]
            first_run_id = optimization_runs[0]["run_id"]
            engine.record_observations(
                config.task_id,
                [{"proposal_id": item["proposal_id"], "y_real": hidden_objective(item["x"])} for item in first["proposals"]],
            )
            with store._connect() as connection:
                rows = connection.execute(
                    "SELECT proposal_id, metadata_json FROM proposals WHERE task_id = ? AND run_id = ?",
                    (config.task_id, first_run_id),
                ).fetchall()
                for row in rows:
                    metadata = json.loads(row["metadata_json"]) if row["metadata_json"] else {}
                    metadata["search_diagnostics"] = {
                        **dict(metadata.get("search_diagnostics") or {}),
                        "health_status": "healthy",
                        "batch_quality": "acceptable",
                        "search_mode": "balanced",
                        "role_balance_status": "well_balanced",
                        "role_targets": {"exploit": 1, "explore": 1, "balanced": 2},
                        "role_balance_gap": {},
                        "missing_roles": [],
                        "recommended_action": "continue_current_strategy",
                    }
                    connection.execute(
                        "UPDATE proposals SET metadata_json = ? WHERE proposal_id = ?",
                        (json.dumps(metadata), row["proposal_id"]),
                    )
                connection.commit()

            second = engine.propose_next_batch(config.task_id)
            optimization_runs = [item for item in engine.list_runs(config.task_id) if item["run_kind"] == "optimization"]
            second_run_id = optimization_runs[-1]["run_id"]
            engine.record_observations(
                config.task_id,
                [{"proposal_id": item["proposal_id"], "y_real": hidden_objective(item["x"])} for item in second["proposals"]],
            )
            with store._connect() as connection:
                rows = connection.execute(
                    "SELECT proposal_id, metadata_json FROM proposals WHERE task_id = ? AND run_id = ?",
                    (config.task_id, second_run_id),
                ).fetchall()
                for row in rows:
                    metadata = json.loads(row["metadata_json"]) if row["metadata_json"] else {}
                    metadata["search_diagnostics"] = {
                        **dict(metadata.get("search_diagnostics") or {}),
                        "health_status": "healthy",
                        "batch_quality": "acceptable",
                        "search_mode": "balanced",
                        "role_balance_status": "mixed",
                        "role_targets": {"exploit": 1, "explore": 1, "balanced": 2},
                        "role_balance_gap": {"explore": 1},
                        "missing_roles": ["explore"],
                        "recommended_action": "increase_exploration_or_batch_diversity",
                    }
                    connection.execute(
                        "UPDATE proposals SET metadata_json = ? WHERE proposal_id = ?",
                        (json.dumps(metadata), row["proposal_id"]),
                    )
                connection.commit()

            diagnostics = engine.task_diagnostics(config.task_id)
            self.assertEqual(diagnostics["recommended_recovery"]["action_id"], "review_search_strategy")
            self.assertEqual(diagnostics["recommended_recovery"]["signal"], "role_targets")
            self.assertIn("latest_missing_count", diagnostics["diagnostics_summary"]["role_target_trend"])
            self.assertIn("previous_missing_count", diagnostics["diagnostics_summary"]["role_target_trend"])
            self.assertIn("direction", diagnostics["diagnostics_summary"]["role_target_trend"])
            self.assertIn("missing_role_streak", diagnostics["diagnostics_summary"]["role_target_trend"])

    def test_task_diagnostics_missing_role_streak_enters_auto_strategy(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "system.db")
            store = SQLiteExperimentStore(db_path)
            engine = OptimizationEngine(store)
            config = self.make_config()
            engine.create_task(config)

            initial = engine.bootstrap_task(config.task_id)
            engine.record_observations(
                config.task_id,
                [{"proposal_id": item.proposal_id, "y_real": hidden_objective(item.x)} for item in initial],
            )

            for _ in range(2):
                result = engine.propose_next_batch(config.task_id)
                engine.record_observations(
                    config.task_id,
                    [{"proposal_id": item["proposal_id"], "y_real": hidden_objective(item["x"])} for item in result["proposals"]],
                )

            with store._connect() as connection:
                for iteration_index in (1, 2):
                    rows = connection.execute(
                        "SELECT proposal_id, metadata_json FROM proposals WHERE task_id = ? AND iteration_index = ?",
                        (config.task_id, iteration_index),
                    ).fetchall()
                    for row in rows:
                        metadata = json.loads(row["metadata_json"]) if row["metadata_json"] else {}
                        metadata["search_diagnostics"] = {
                            **dict(metadata.get("search_diagnostics") or {}),
                            "health_status": "healthy",
                            "batch_quality": "acceptable",
                            "search_mode": "balanced",
                            "role_balance_status": "mixed",
                            "role_targets": {"exploit": 1, "explore": 1, "balanced": 2},
                            "role_balance_gap": {"explore": 1},
                            "missing_roles": ["explore"],
                            "recommended_action": "increase_exploration_or_batch_diversity",
                        }
                        connection.execute(
                            "UPDATE proposals SET metadata_json = ? WHERE proposal_id = ?",
                            (json.dumps(metadata), row["proposal_id"]),
                        )
                connection.commit()

            diagnostics = engine.task_diagnostics(config.task_id)
            self.assertEqual(diagnostics["diagnostics_summary"]["role_target_trend"]["direction"], "stable")
            self.assertEqual(diagnostics["diagnostics_summary"]["role_target_trend"]["missing_role_streak"], 2)
            self.assertEqual(diagnostics["recommended_recovery"]["signal"], "role_targets")
            self.assertEqual(diagnostics["recommended_recovery"]["context"]["missing_role_streak"], 2)

            latest_run = [item for item in engine.list_runs(config.task_id) if item["run_kind"] == "optimization"][-1]
            bundle = engine.build_run_execution_bundle(config.task_id, latest_run["run_id"])
            self.assertEqual(bundle["task_diagnostics_summary"]["recommended_recovery"]["signal"], "role_targets")
            self.assertEqual(bundle["task_diagnostics_summary"]["recommended_recovery"]["context"]["missing_role_streak"], 2)


if __name__ == "__main__":
    unittest.main()
