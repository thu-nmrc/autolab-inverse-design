from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np

from quant_inverse_system.config import TaskConfig
from quant_inverse_system.core.engine import OptimizationEngine
from quant_inverse_system.storage.factory import create_store, describe_database_target


def load_json(path: str) -> Any:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def save_json(data: Any) -> None:
    print(json.dumps(data, ensure_ascii=False, indent=2))


def save_text(text: str, path: Optional[str] = None) -> None:
    if path:
        Path(path).write_text(text, encoding="utf-8")
        return
    sys.stdout.write(text)


def create_engine(db_path: str) -> OptimizationEngine:
    return OptimizationEngine(create_store(db_path))


def demo_objective(config: TaskConfig, x: List[float]) -> float:
    objective = dict(config.metadata.get("demo_objective", {}))
    kind = objective.get("kind", "shifted_sphere")

    if kind == "shifted_sphere":
        center = np.asarray(objective.get("center", [0.0] * config.dimension), dtype=float)
        weights = np.asarray(objective.get("weights", [1.0] * config.dimension), dtype=float)
        offset = float(objective.get("offset", config.target_y))
        x_array = np.asarray(x, dtype=float)
        return float(offset + np.sum(weights * np.square(x_array - center)))

    if kind == "weighted_linear":
        coefficients = np.asarray(objective.get("coefficients", [1.0] * config.dimension), dtype=float)
        bias = float(objective.get("bias", 0.0))
        return float(np.dot(np.asarray(x, dtype=float), coefficients) + bias)

    raise ValueError("unsupported demo objective kind: %s" % kind)


def cmd_init_task(args: argparse.Namespace) -> None:
    config = TaskConfig.from_dict(load_json(args.config))
    engine = create_engine(args.db)
    engine.create_task(config)
    save_json({"status": "created", "task_id": config.task_id})


def cmd_bootstrap(args: argparse.Namespace) -> None:
    engine = create_engine(args.db)
    proposals = engine.bootstrap_task(args.task_id)
    save_json({"task_id": args.task_id, "proposals": [item.to_dict() for item in proposals]})


def cmd_observe(args: argparse.Namespace) -> None:
    payload = load_json(args.observations)
    if not isinstance(payload, list):
        raise ValueError("observations file must be a JSON array")
    engine = create_engine(args.db)
    completed = engine.record_observations(args.task_id, payload)
    save_json({"task_id": args.task_id, "observations": completed})


def cmd_propose(args: argparse.Namespace) -> None:
    engine = create_engine(args.db)
    result = engine.propose_next_batch(args.task_id)
    save_json(result)


def cmd_summary(args: argparse.Namespace) -> None:
    engine = create_engine(args.db)
    save_json(engine.summary(args.task_id).to_dict())


def cmd_task_diagnostics(args: argparse.Namespace) -> None:
    engine = create_engine(args.db)
    save_json(engine.task_diagnostics(args.task_id))


def cmd_describe_storage(args: argparse.Namespace) -> None:
    save_json(describe_database_target(args.db))


def cmd_describe_delivery(args: argparse.Namespace) -> None:
    from quant_inverse_system.integrations.factory import describe_delivery_target

    save_json(describe_delivery_target(args.target))


def cmd_list_models(args: argparse.Namespace) -> None:
    engine = create_engine(args.db)
    save_json({"models": engine.list_model_catalog()})


def cmd_describe_model_zoo(args: argparse.Namespace) -> None:
    engine = create_engine(args.db)
    save_json(engine.recommend_model_zoo(args.task_id, history_size=args.history_size))


def cmd_list_projects(args: argparse.Namespace) -> None:
    engine = create_engine(args.db)
    save_json({"projects": engine.list_projects()})


def cmd_create_project(args: argparse.Namespace) -> None:
    engine = create_engine(args.db)
    save_json(
        engine.create_project(
            args.project_id,
            args.project_name,
            description=args.description,
        )
    )


def cmd_get_project(args: argparse.Namespace) -> None:
    engine = create_engine(args.db)
    save_json(engine.get_project(args.project_id))


def cmd_get_project_summary(args: argparse.Namespace) -> None:
    engine = create_engine(args.db)
    save_json(engine.get_project_summary(args.project_id))


def cmd_get_project_report(args: argparse.Namespace) -> None:
    engine = create_engine(args.db)
    save_json(engine.get_project_report(args.project_id))


def cmd_list_project_experiments(args: argparse.Namespace) -> None:
    engine = create_engine(args.db)
    result = engine.query_project_experiments(
        args.project_id,
        batch_no=args.batch_no,
        equipment_id=args.equipment_id,
        operator=args.operator,
        fidelity_level=args.fidelity_level,
        tag=args.tag,
        min_y=args.min_y,
        max_y=args.max_y,
        limit=args.limit,
    )
    save_json({"project_id": args.project_id, "experiments": result})


def cmd_describe_optimizer(args: argparse.Namespace) -> None:
    engine = create_engine(args.db)
    save_json(engine.describe_optimizer_backend(args.task_id))


def cmd_preview_optimizer(args: argparse.Namespace) -> None:
    engine = create_engine(args.db)
    save_json(engine.preview_optimizer_plan(args.task_id))


def cmd_list_task_templates(args: argparse.Namespace) -> None:
    engine = create_engine(args.db)
    save_json({"templates": engine.list_task_templates()})


def cmd_get_task_template(args: argparse.Namespace) -> None:
    engine = create_engine(args.db)
    save_json(engine.get_task_template(args.template_id))


def cmd_instantiate_task_template(args: argparse.Namespace) -> None:
    engine = create_engine(args.db)
    overrides = load_json(args.overrides) if args.overrides else {}
    save_json(engine.instantiate_task_template(args.template_id, overrides=overrides))


def cmd_validate_task_config(args: argparse.Namespace) -> None:
    engine = create_engine(args.db)
    payload = load_json(args.config)
    save_json(engine.validate_task_payload(payload))


def cmd_list_task_config_versions(args: argparse.Namespace) -> None:
    engine = create_engine(args.db)
    save_json({"task_id": args.task_id, "versions": engine.list_task_config_snapshots(args.task_id, limit=args.limit)})


def cmd_rollback_task_config(args: argparse.Namespace) -> None:
    engine = create_engine(args.db)
    save_json(engine.rollback_task_config(args.task_id, args.snapshot_id))


def cmd_list_experiments(args: argparse.Namespace) -> None:
    engine = create_engine(args.db)
    result = engine.query_experiments(
        args.task_id,
        batch_no=args.batch_no,
        equipment_id=args.equipment_id,
        operator=args.operator,
        fidelity_level=args.fidelity_level,
        tag=args.tag,
        min_y=args.min_y,
        max_y=args.max_y,
        limit=args.limit,
    )
    save_json({"task_id": args.task_id, "experiments": result})


def cmd_report_task(args: argparse.Namespace) -> None:
    engine = create_engine(args.db)
    report = engine.report(args.task_id, iteration_index=args.iteration_index)
    save_json(report.to_dict())


def cmd_list_runs(args: argparse.Namespace) -> None:
    engine = create_engine(args.db)
    save_json({"task_id": args.task_id, "runs": engine.list_runs(args.task_id)})


def cmd_export_run_bundle(args: argparse.Namespace) -> None:
    engine = create_engine(args.db)
    save_json(engine.build_run_execution_bundle(args.task_id, args.run_id, batch_template_name=args.preset))


def cmd_acknowledge_run(args: argparse.Namespace) -> None:
    engine = create_engine(args.db)
    save_json(engine.acknowledge_run(args.task_id, args.run_id, actor=args.actor, note=args.note))


def cmd_handoff_run(args: argparse.Namespace) -> None:
    engine = create_engine(args.db)
    save_json(engine.handoff_run(args.task_id, args.run_id, actor=args.actor, note=args.note))


def cmd_execute_run_recommended_action(args: argparse.Namespace) -> None:
    engine = create_engine(args.db)
    save_json(
        engine.execute_run_recommended_action(
            args.task_id,
            args.run_id,
            actor=args.actor,
            note=args.note,
            batch_template_name=args.preset,
            delivery_target=args.delivery_target,
        )
    )


def cmd_execute_run_playbook(args: argparse.Namespace) -> None:
    engine = create_engine(args.db)
    save_json(
        engine.execute_run_playbook(
            args.task_id,
            args.run_id,
            actor=args.actor,
            note=args.note,
            batch_template_name=args.preset,
            delivery_target=args.delivery_target,
            max_steps=args.max_steps,
        )
    )


def cmd_export_run_package(args: argparse.Namespace) -> None:
    engine = create_engine(args.db)
    content = engine.export_run_package(args.task_id, args.run_id, batch_template_name=args.preset)
    output_path = args.output or f"{args.task_id}-{args.run_id[:8]}-run-package.zip"
    Path(output_path).write_bytes(content)
    save_json({"task_id": args.task_id, "run_id": args.run_id, "output": output_path})


def cmd_deliver_run_package(args: argparse.Namespace) -> None:
    engine = create_engine(args.db)
    save_json(
        engine.deliver_run_package(
            args.task_id,
            args.run_id,
            destination=args.destination,
            batch_template_name=args.preset,
        )
    )


def cmd_sync_run_delivery_receipt(args: argparse.Namespace) -> None:
    engine = create_engine(args.db)
    save_json(
        engine.sync_run_delivery_receipt(
            args.task_id,
            args.run_id,
            destination=args.destination,
        )
    )


def cmd_list_events(args: argparse.Namespace) -> None:
    engine = create_engine(args.db)
    save_json(
        {
            "task_id": args.task_id,
            "events": engine.list_events(args.task_id, run_id=args.run_id, limit=args.limit),
        }
    )


def cmd_export_open_proposals(args: argparse.Namespace) -> None:
    engine = create_engine(args.db)
    content = engine.export_open_proposals(args.task_id, file_format=args.format)
    if args.format == "json":
        save_json({"task_id": args.task_id, "proposals": content})
        return
    save_text(content, args.output)


def cmd_export_experiments(args: argparse.Namespace) -> None:
    engine = create_engine(args.db)
    content = engine.export_experiments(args.task_id, file_format=args.format)
    if args.format == "json":
        save_json({"task_id": args.task_id, "experiments": content})
        return
    save_text(content, args.output)


def cmd_export_project_experiments(args: argparse.Namespace) -> None:
    engine = create_engine(args.db)
    content = engine.export_project_experiments(args.project_id, file_format=args.format)
    if args.format == "json":
        save_json({"project_id": args.project_id, "experiments": content})
        return
    save_text(content, args.output)


def cmd_export_project_task_ledger(args: argparse.Namespace) -> None:
    engine = create_engine(args.db)
    content = engine.export_project_task_ledger(args.project_id, file_format=args.format)
    if args.format == "json":
        save_json({"project_id": args.project_id, "tasks": content})
        return
    save_text(content, args.output)


def cmd_export_observation_template(args: argparse.Namespace) -> None:
    engine = create_engine(args.db)
    content = engine.build_observation_template(args.task_id, file_format=args.format, batch_template_name=args.preset)
    if args.format == "json":
        save_json({"task_id": args.task_id, "observations": content})
        return
    save_text(content, args.output)


def cmd_export_execution_checklist(args: argparse.Namespace) -> None:
    engine = create_engine(args.db)
    content = engine.build_execution_checklist(args.task_id, file_format=args.format, batch_template_name=args.preset)
    if args.format == "json":
        save_json(content)
        return
    save_text(content, args.output)


def cmd_import_observations_csv(args: argparse.Namespace) -> None:
    csv_text = Path(args.csv_file).read_text(encoding="utf-8")
    engine = create_engine(args.db)
    completed = engine.import_observations_from_csv(args.task_id, csv_text)
    save_json({"task_id": args.task_id, "observations": completed})


def cmd_simulate_demo(args: argparse.Namespace) -> None:
    config = TaskConfig.from_dict(load_json(args.config))
    engine = create_engine(args.db)
    if not engine.store.task_exists(config.task_id):
        engine.create_task(config)

    proposals = engine.bootstrap_task(config.task_id)
    for _ in range(args.iterations):
        pending = proposals or engine.store.list_open_proposals(config.task_id)
        if pending:
            observations = []
            for item in pending:
                observations.append(
                    {
                        "proposal_id": item.proposal_id,
                        "y_real": demo_objective(config, item.x),
                        "batch_no": "SIM-%02d" % item.iteration_index,
                        "equipment_id": "simulator-1",
                        "operator": "system",
                        "fidelity_level": "simulation",
                        "experiment_cost": 1.0,
                        "duration_seconds": 0.1,
                        "tags": ["simulation", "auto-loop"],
                        "conditions": {"mode": "offline"},
                        "metadata": {"source": "simulation"},
                    }
                )
            engine.record_observations(config.task_id, observations)

        summary = engine.summary(config.task_id)
        if summary.best_error is not None and summary.best_error <= config.tolerance:
            break
        engine.propose_next_batch(config.task_id)
        proposals = engine.store.list_open_proposals(config.task_id)

    save_json(engine.summary(config.task_id).to_dict())


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Quant inverse optimization system")
    subparsers = parser.add_subparsers(dest="command", required=True)

    init_task = subparsers.add_parser("init-task")
    init_task.add_argument("--config", required=True)
    init_task.add_argument("--db", required=True)
    init_task.set_defaults(func=cmd_init_task)

    bootstrap = subparsers.add_parser("bootstrap")
    bootstrap.add_argument("--task-id", required=True)
    bootstrap.add_argument("--db", required=True)
    bootstrap.set_defaults(func=cmd_bootstrap)

    observe = subparsers.add_parser("observe")
    observe.add_argument("--task-id", required=True)
    observe.add_argument("--db", required=True)
    observe.add_argument("--observations", required=True)
    observe.set_defaults(func=cmd_observe)

    propose = subparsers.add_parser("propose")
    propose.add_argument("--task-id", required=True)
    propose.add_argument("--db", required=True)
    propose.set_defaults(func=cmd_propose)

    summary = subparsers.add_parser("summary")
    summary.add_argument("--task-id", required=True)
    summary.add_argument("--db", required=True)
    summary.set_defaults(func=cmd_summary)

    describe_storage = subparsers.add_parser("describe-storage")
    describe_storage.add_argument("--db", required=True)
    describe_storage.set_defaults(func=cmd_describe_storage)

    describe_delivery = subparsers.add_parser("describe-delivery")
    describe_delivery.add_argument("--target", required=True)
    describe_delivery.set_defaults(func=cmd_describe_delivery)

    list_models = subparsers.add_parser("list-models")
    list_models.add_argument("--db", required=True)
    list_models.set_defaults(func=cmd_list_models)

    describe_model_zoo = subparsers.add_parser("describe-model-zoo")
    describe_model_zoo.add_argument("--task-id", required=True)
    describe_model_zoo.add_argument("--history-size", type=int)
    describe_model_zoo.add_argument("--db", required=True)
    describe_model_zoo.set_defaults(func=cmd_describe_model_zoo)

    list_projects = subparsers.add_parser("list-projects")
    list_projects.add_argument("--db", required=True)
    list_projects.set_defaults(func=cmd_list_projects)

    create_project = subparsers.add_parser("create-project")
    create_project.add_argument("--project-id", required=True)
    create_project.add_argument("--project-name", required=True)
    create_project.add_argument("--description")
    create_project.add_argument("--db", required=True)
    create_project.set_defaults(func=cmd_create_project)

    get_project = subparsers.add_parser("get-project")
    get_project.add_argument("--project-id", required=True)
    get_project.add_argument("--db", required=True)
    get_project.set_defaults(func=cmd_get_project)

    get_project_summary = subparsers.add_parser("get-project-summary")
    get_project_summary.add_argument("--project-id", required=True)
    get_project_summary.add_argument("--db", required=True)
    get_project_summary.set_defaults(func=cmd_get_project_summary)

    get_project_report = subparsers.add_parser("get-project-report")
    get_project_report.add_argument("--project-id", required=True)
    get_project_report.add_argument("--db", required=True)
    get_project_report.set_defaults(func=cmd_get_project_report)

    list_project_experiments = subparsers.add_parser("list-project-experiments")
    list_project_experiments.add_argument("--project-id", required=True)
    list_project_experiments.add_argument("--db", required=True)
    list_project_experiments.add_argument("--batch-no")
    list_project_experiments.add_argument("--equipment-id")
    list_project_experiments.add_argument("--operator")
    list_project_experiments.add_argument("--fidelity-level")
    list_project_experiments.add_argument("--tag")
    list_project_experiments.add_argument("--min-y", type=float)
    list_project_experiments.add_argument("--max-y", type=float)
    list_project_experiments.add_argument("--limit", type=int)
    list_project_experiments.set_defaults(func=cmd_list_project_experiments)

    describe_optimizer = subparsers.add_parser("describe-optimizer")
    describe_optimizer.add_argument("--task-id", required=True)
    describe_optimizer.add_argument("--db", required=True)
    describe_optimizer.set_defaults(func=cmd_describe_optimizer)

    preview_optimizer = subparsers.add_parser("preview-optimizer")
    preview_optimizer.add_argument("--task-id", required=True)
    preview_optimizer.add_argument("--db", required=True)
    preview_optimizer.set_defaults(func=cmd_preview_optimizer)

    list_templates = subparsers.add_parser("list-task-templates")
    list_templates.add_argument("--db", required=True)
    list_templates.set_defaults(func=cmd_list_task_templates)

    get_template = subparsers.add_parser("get-task-template")
    get_template.add_argument("--template-id", required=True)
    get_template.add_argument("--db", required=True)
    get_template.set_defaults(func=cmd_get_task_template)

    instantiate_template = subparsers.add_parser("instantiate-task-template")
    instantiate_template.add_argument("--template-id", required=True)
    instantiate_template.add_argument("--db", required=True)
    instantiate_template.add_argument("--overrides")
    instantiate_template.set_defaults(func=cmd_instantiate_task_template)

    validate_task = subparsers.add_parser("validate-task-config")
    validate_task.add_argument("--config", required=True)
    validate_task.add_argument("--db", required=True)
    validate_task.set_defaults(func=cmd_validate_task_config)

    list_config_versions = subparsers.add_parser("list-task-config-versions")
    list_config_versions.add_argument("--task-id", required=True)
    list_config_versions.add_argument("--db", required=True)
    list_config_versions.add_argument("--limit", type=int, default=20)
    list_config_versions.set_defaults(func=cmd_list_task_config_versions)

    rollback_config = subparsers.add_parser("rollback-task-config")
    rollback_config.add_argument("--task-id", required=True)
    rollback_config.add_argument("--snapshot-id", required=True)
    rollback_config.add_argument("--db", required=True)
    rollback_config.set_defaults(func=cmd_rollback_task_config)

    list_experiments = subparsers.add_parser("list-experiments")
    list_experiments.add_argument("--task-id", required=True)
    list_experiments.add_argument("--db", required=True)
    list_experiments.add_argument("--batch-no")
    list_experiments.add_argument("--equipment-id")
    list_experiments.add_argument("--operator")
    list_experiments.add_argument("--fidelity-level")
    list_experiments.add_argument("--tag")
    list_experiments.add_argument("--min-y", type=float)
    list_experiments.add_argument("--max-y", type=float)
    list_experiments.add_argument("--limit", type=int)
    list_experiments.set_defaults(func=cmd_list_experiments)

    report_task = subparsers.add_parser("report-task")
    report_task.add_argument("--task-id", required=True)
    report_task.add_argument("--db", required=True)
    report_task.add_argument("--iteration-index", type=int)
    report_task.set_defaults(func=cmd_report_task)

    task_diagnostics = subparsers.add_parser("task-diagnostics")
    task_diagnostics.add_argument("--task-id", required=True)
    task_diagnostics.add_argument("--db", required=True)
    task_diagnostics.set_defaults(func=cmd_task_diagnostics)

    list_runs = subparsers.add_parser("list-runs")
    list_runs.add_argument("--task-id", required=True)
    list_runs.add_argument("--db", required=True)
    list_runs.set_defaults(func=cmd_list_runs)

    run_bundle = subparsers.add_parser("export-run-bundle")
    run_bundle.add_argument("--task-id", required=True)
    run_bundle.add_argument("--run-id", required=True)
    run_bundle.add_argument("--db", required=True)
    run_bundle.add_argument("--preset")
    run_bundle.set_defaults(func=cmd_export_run_bundle)

    acknowledge_run = subparsers.add_parser("acknowledge-run")
    acknowledge_run.add_argument("--task-id", required=True)
    acknowledge_run.add_argument("--run-id", required=True)
    acknowledge_run.add_argument("--db", required=True)
    acknowledge_run.add_argument("--actor")
    acknowledge_run.add_argument("--note")
    acknowledge_run.set_defaults(func=cmd_acknowledge_run)

    handoff_run = subparsers.add_parser("handoff-run")
    handoff_run.add_argument("--task-id", required=True)
    handoff_run.add_argument("--run-id", required=True)
    handoff_run.add_argument("--db", required=True)
    handoff_run.add_argument("--actor")
    handoff_run.add_argument("--note")
    handoff_run.set_defaults(func=cmd_handoff_run)

    execute_recommended_run = subparsers.add_parser("execute-run-recommended-action")
    execute_recommended_run.add_argument("--task-id", required=True)
    execute_recommended_run.add_argument("--run-id", required=True)
    execute_recommended_run.add_argument("--db", required=True)
    execute_recommended_run.add_argument("--actor")
    execute_recommended_run.add_argument("--note")
    execute_recommended_run.add_argument("--preset")
    execute_recommended_run.add_argument("--delivery-target")
    execute_recommended_run.set_defaults(func=cmd_execute_run_recommended_action)

    execute_run_playbook = subparsers.add_parser("execute-run-playbook")
    execute_run_playbook.add_argument("--task-id", required=True)
    execute_run_playbook.add_argument("--run-id", required=True)
    execute_run_playbook.add_argument("--db", required=True)
    execute_run_playbook.add_argument("--actor")
    execute_run_playbook.add_argument("--note")
    execute_run_playbook.add_argument("--preset")
    execute_run_playbook.add_argument("--delivery-target")
    execute_run_playbook.add_argument("--max-steps", type=int, default=5)
    execute_run_playbook.set_defaults(func=cmd_execute_run_playbook)

    export_run_package = subparsers.add_parser("export-run-package")
    export_run_package.add_argument("--task-id", required=True)
    export_run_package.add_argument("--run-id", required=True)
    export_run_package.add_argument("--db", required=True)
    export_run_package.add_argument("--preset")
    export_run_package.add_argument("--output")
    export_run_package.set_defaults(func=cmd_export_run_package)

    deliver_run_package = subparsers.add_parser("deliver-run-package")
    deliver_run_package.add_argument("--task-id", required=True)
    deliver_run_package.add_argument("--run-id", required=True)
    deliver_run_package.add_argument("--db", required=True)
    deliver_run_package.add_argument("--destination", required=True)
    deliver_run_package.add_argument("--preset")
    deliver_run_package.set_defaults(func=cmd_deliver_run_package)

    sync_delivery_receipt = subparsers.add_parser("sync-run-delivery-receipt")
    sync_delivery_receipt.add_argument("--task-id", required=True)
    sync_delivery_receipt.add_argument("--run-id", required=True)
    sync_delivery_receipt.add_argument("--db", required=True)
    sync_delivery_receipt.add_argument("--destination")
    sync_delivery_receipt.set_defaults(func=cmd_sync_run_delivery_receipt)

    list_events = subparsers.add_parser("list-events")
    list_events.add_argument("--task-id", required=True)
    list_events.add_argument("--db", required=True)
    list_events.add_argument("--run-id")
    list_events.add_argument("--limit", type=int, default=50)
    list_events.set_defaults(func=cmd_list_events)

    export_open = subparsers.add_parser("export-open-proposals")
    export_open.add_argument("--task-id", required=True)
    export_open.add_argument("--db", required=True)
    export_open.add_argument("--format", choices=["json", "csv"], default="csv")
    export_open.add_argument("--output")
    export_open.set_defaults(func=cmd_export_open_proposals)

    export_experiments = subparsers.add_parser("export-experiments")
    export_experiments.add_argument("--task-id", required=True)
    export_experiments.add_argument("--db", required=True)
    export_experiments.add_argument("--format", choices=["json", "csv"], default="csv")
    export_experiments.add_argument("--output")
    export_experiments.set_defaults(func=cmd_export_experiments)

    export_project_experiments = subparsers.add_parser("export-project-experiments")
    export_project_experiments.add_argument("--project-id", required=True)
    export_project_experiments.add_argument("--db", required=True)
    export_project_experiments.add_argument("--format", choices=["json", "csv"], default="csv")
    export_project_experiments.add_argument("--output")
    export_project_experiments.set_defaults(func=cmd_export_project_experiments)

    export_project_task_ledger = subparsers.add_parser("export-project-task-ledger")
    export_project_task_ledger.add_argument("--project-id", required=True)
    export_project_task_ledger.add_argument("--db", required=True)
    export_project_task_ledger.add_argument("--format", choices=["json", "csv"], default="csv")
    export_project_task_ledger.add_argument("--output")
    export_project_task_ledger.set_defaults(func=cmd_export_project_task_ledger)

    export_template = subparsers.add_parser("export-observation-template")
    export_template.add_argument("--task-id", required=True)
    export_template.add_argument("--db", required=True)
    export_template.add_argument("--format", choices=["json", "csv"], default="csv")
    export_template.add_argument("--preset")
    export_template.add_argument("--output")
    export_template.set_defaults(func=cmd_export_observation_template)

    export_checklist = subparsers.add_parser("export-execution-checklist")
    export_checklist.add_argument("--task-id", required=True)
    export_checklist.add_argument("--db", required=True)
    export_checklist.add_argument("--format", choices=["json", "csv"], default="json")
    export_checklist.add_argument("--preset")
    export_checklist.add_argument("--output")
    export_checklist.set_defaults(func=cmd_export_execution_checklist)

    import_obs_csv = subparsers.add_parser("import-observations-csv")
    import_obs_csv.add_argument("--task-id", required=True)
    import_obs_csv.add_argument("--db", required=True)
    import_obs_csv.add_argument("--csv-file", required=True)
    import_obs_csv.set_defaults(func=cmd_import_observations_csv)

    simulate = subparsers.add_parser("simulate-demo")
    simulate.add_argument("--config", required=True)
    simulate.add_argument("--db", required=True)
    simulate.add_argument("--iterations", type=int, default=4)
    simulate.set_defaults(func=cmd_simulate_demo)

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
