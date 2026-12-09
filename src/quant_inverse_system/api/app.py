from __future__ import annotations

import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Dict, List, Optional

from quant_inverse_system.config import TaskConfig
from quant_inverse_system.core.engine import OptimizationEngine
from quant_inverse_system.storage.factory import create_store, describe_database_target

try:
    from fastapi import FastAPI, HTTPException
    from fastapi.responses import FileResponse
    from fastapi.responses import PlainTextResponse
    from fastapi.responses import Response
    from fastapi.staticfiles import StaticFiles
except ImportError:  # pragma: no cover
    FastAPI = None  # type: ignore
    HTTPException = RuntimeError  # type: ignore
    FileResponse = None  # type: ignore
    PlainTextResponse = None  # type: ignore
    Response = None  # type: ignore
    StaticFiles = None  # type: ignore


def create_app() -> "FastAPI":
    if FastAPI is None:  # pragma: no cover
        raise ImportError("FastAPI is not installed. Run: python3 -m pip install -e '.[api]'")

    database_target = os.environ.get("QIS_DB_URL") or os.environ.get("QIS_DB_PATH", "./data/system.db")
    engine = OptimizationEngine(create_store(database_target))
    bridges: List[Any] = []

    @asynccontextmanager
    async def lifespan(_app: "FastAPI"):
        yield
        for bridge in bridges:  # stop the local `agy acp` process, if the chat pane started one
            await bridge.close()

    app = FastAPI(title="Quant Inverse System", version="0.1.0", lifespan=lifespan)
    static_dir = Path(__file__).resolve().parent / "static"
    app.mount("/assets", StaticFiles(directory=str(static_dir)), name="assets")

    from quant_inverse_system.api.workspace_routes import register_workspace_routes

    bridges.append(register_workspace_routes(app, engine, static_dir))

    @app.get("/")
    def root() -> Dict[str, str]:
        return {"message": "Quant Inverse System API", "demo": "/demo", "dashboard": "/dashboard", "workspace": "/workspace"}

    @app.get("/demo")
    def demo() -> "FileResponse":
        return FileResponse(static_dir / "demo.html")

    @app.get("/system/storage")
    def storage_descriptor() -> Dict[str, Any]:
        return describe_database_target(database_target)

    @app.get("/system/delivery")
    def delivery_descriptor(target: Optional[str] = None) -> Dict[str, Any]:
        from quant_inverse_system.integrations.factory import describe_delivery_target

        return describe_delivery_target(target or "./data/drop")

    @app.get("/system/models")
    def model_catalog(task_id: Optional[str] = None, history_size: Optional[int] = None) -> Dict[str, Any]:
        if task_id is None:
            return {"models": engine.list_model_catalog(), "summary": None}
        return engine.describe_model_catalog(task_id=task_id, history_size=history_size)

    @app.get("/dashboard")
    def dashboard() -> "FileResponse":
        return FileResponse(static_dir / "dashboard.html")

    @app.get("/tasks")
    def list_tasks(project_id: Optional[str] = None) -> Dict[str, Any]:
        try:
            return {"tasks": engine.list_tasks(project_id=project_id)}
        except Exception as exc:  # pragma: no cover
            raise HTTPException(status_code=400, detail=str(exc))

    @app.get("/projects")
    def list_projects() -> Dict[str, Any]:
        try:
            return {"projects": engine.list_projects()}
        except Exception as exc:  # pragma: no cover
            raise HTTPException(status_code=400, detail=str(exc))

    @app.post("/projects")
    def create_project(payload: Dict[str, Any]) -> Dict[str, Any]:
        try:
            return engine.create_project(
                payload["project_id"],
                payload.get("project_name", payload["project_id"]),
                description=payload.get("description"),
                metadata=payload.get("metadata"),
            )
        except Exception as exc:  # pragma: no cover
            raise HTTPException(status_code=400, detail=str(exc))

    @app.get("/projects/{project_id}")
    def get_project(project_id: str) -> Dict[str, Any]:
        try:
            return engine.get_project(project_id)
        except Exception as exc:  # pragma: no cover
            raise HTTPException(status_code=400, detail=str(exc))

    @app.get("/projects/{project_id}/summary")
    def get_project_summary(project_id: str) -> Dict[str, Any]:
        try:
            return engine.get_project_summary(project_id)
        except Exception as exc:  # pragma: no cover
            raise HTTPException(status_code=400, detail=str(exc))

    @app.get("/projects/{project_id}/report")
    def get_project_report(project_id: str) -> Dict[str, Any]:
        try:
            return engine.get_project_report(project_id)
        except Exception as exc:  # pragma: no cover
            raise HTTPException(status_code=400, detail=str(exc))

    @app.get("/projects/{project_id}/experiments")
    def list_project_experiments(
        project_id: str,
        batch_no: Optional[str] = None,
        equipment_id: Optional[str] = None,
        operator: Optional[str] = None,
        fidelity_level: Optional[str] = None,
        tag: Optional[str] = None,
        min_y: Optional[float] = None,
        max_y: Optional[float] = None,
        limit: Optional[int] = None,
    ) -> Dict[str, Any]:
        try:
            return {
                "project_id": project_id,
                "experiments": engine.query_project_experiments(
                    project_id,
                    batch_no=batch_no,
                    equipment_id=equipment_id,
                    operator=operator,
                    fidelity_level=fidelity_level,
                    tag=tag,
                    min_y=min_y,
                    max_y=max_y,
                    limit=limit,
                ),
            }
        except Exception as exc:  # pragma: no cover
            raise HTTPException(status_code=400, detail=str(exc))

    @app.get("/task-templates")
    def list_task_templates() -> Dict[str, Any]:
        try:
            return {"templates": engine.list_task_templates()}
        except Exception as exc:  # pragma: no cover
            raise HTTPException(status_code=400, detail=str(exc))

    @app.get("/task-templates/{template_id}")
    def task_template(template_id: str) -> Dict[str, Any]:
        try:
            return engine.get_task_template(template_id)
        except Exception as exc:  # pragma: no cover
            raise HTTPException(status_code=404, detail=str(exc))

    @app.post("/task-templates/{template_id}/instantiate")
    def instantiate_template(template_id: str, payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        try:
            return engine.instantiate_task_template(template_id, overrides=payload or {})
        except Exception as exc:  # pragma: no cover
            raise HTTPException(status_code=404, detail=str(exc))

    @app.post("/tasks/validate")
    def validate_task(payload: Dict[str, Any]) -> Dict[str, Any]:
        try:
            return engine.validate_task_payload(payload)
        except Exception as exc:  # pragma: no cover
            raise HTTPException(status_code=400, detail=str(exc))

    @app.post("/tasks")
    def create_task(payload: Dict[str, Any]) -> Dict[str, Any]:
        try:
            config = TaskConfig.from_dict(payload)
            engine.create_task(config)
            return {"task_id": config.task_id, "status": "created"}
        except Exception as exc:  # pragma: no cover
            raise HTTPException(status_code=400, detail=str(exc))

    @app.get("/tasks/{task_id}/config")
    def task_config(task_id: str) -> Dict[str, Any]:
        try:
            return engine.get_task_config(task_id)
        except Exception as exc:  # pragma: no cover
            raise HTTPException(status_code=400, detail=str(exc))

    @app.get("/tasks/{task_id}/optimizer-capabilities")
    def optimizer_capabilities(task_id: str) -> Dict[str, Any]:
        try:
            return engine.describe_optimizer_backend(task_id)
        except Exception as exc:  # pragma: no cover
            raise HTTPException(status_code=400, detail=str(exc))

    @app.get("/tasks/{task_id}/optimizer-preview")
    def optimizer_preview(task_id: str) -> Dict[str, Any]:
        try:
            return engine.preview_optimizer_plan(task_id)
        except Exception as exc:  # pragma: no cover
            raise HTTPException(status_code=400, detail=str(exc))

    @app.get("/tasks/{task_id}/model-zoo")
    def recommended_model_zoo(task_id: str, history_size: Optional[int] = None) -> Dict[str, Any]:
        try:
            return engine.recommend_model_zoo(task_id, history_size=history_size)
        except Exception as exc:  # pragma: no cover
            raise HTTPException(status_code=400, detail=str(exc))

    @app.get("/tasks/{task_id}/config-versions")
    def task_config_versions(task_id: str, limit: Optional[int] = 20) -> Dict[str, Any]:
        try:
            return {"task_id": task_id, "versions": engine.list_task_config_snapshots(task_id, limit=limit)}
        except Exception as exc:  # pragma: no cover
            raise HTTPException(status_code=400, detail=str(exc))

    @app.post("/tasks/{task_id}/config-rollback")
    def rollback_task_config(task_id: str, payload: Dict[str, str]) -> Dict[str, Any]:
        try:
            return engine.rollback_task_config(task_id, payload["snapshot_id"])
        except Exception as exc:  # pragma: no cover
            raise HTTPException(status_code=400, detail=str(exc))

    @app.post("/tasks/{task_id}/bootstrap")
    def bootstrap_task(task_id: str) -> Dict[str, Any]:
        try:
            proposals = engine.bootstrap_task(task_id)
            return {"task_id": task_id, "proposals": [item.to_dict() for item in proposals]}
        except Exception as exc:  # pragma: no cover
            raise HTTPException(status_code=400, detail=str(exc))

    @app.post("/tasks/{task_id}/proposals")
    def propose(task_id: str) -> Dict[str, Any]:
        try:
            return engine.propose_next_batch(task_id)
        except Exception as exc:  # pragma: no cover
            raise HTTPException(status_code=400, detail=str(exc))

    @app.post("/tasks/{task_id}/observations")
    def observe(task_id: str, payload: List[Dict[str, Any]]) -> Dict[str, Any]:
        try:
            items = engine.record_observations(task_id, payload)
            return {"task_id": task_id, "observations": items}
        except Exception as exc:  # pragma: no cover
            raise HTTPException(status_code=400, detail=str(exc))

    @app.get("/tasks/{task_id}/open-proposals")
    def open_proposals(task_id: str) -> Dict[str, Any]:
        try:
            return {"task_id": task_id, "proposals": engine.list_open_proposals(task_id)}
        except Exception as exc:  # pragma: no cover
            raise HTTPException(status_code=400, detail=str(exc))

    @app.get("/tasks/{task_id}/execution-checklist")
    def execution_checklist(task_id: str, preset: Optional[str] = None) -> Dict[str, Any]:
        try:
            return engine.build_execution_checklist(task_id, file_format="json", batch_template_name=preset)
        except Exception as exc:  # pragma: no cover
            raise HTTPException(status_code=400, detail=str(exc))

    @app.get("/tasks/{task_id}/runs")
    def list_runs(task_id: str) -> Dict[str, Any]:
        try:
            return {"task_id": task_id, "runs": engine.list_runs(task_id)}
        except Exception as exc:  # pragma: no cover
            raise HTTPException(status_code=400, detail=str(exc))

    @app.get("/tasks/{task_id}/runs/{run_id}/bundle")
    def run_bundle(task_id: str, run_id: str, preset: Optional[str] = None) -> Dict[str, Any]:
        try:
            return engine.build_run_execution_bundle(task_id, run_id, batch_template_name=preset)
        except Exception as exc:  # pragma: no cover
            raise HTTPException(status_code=400, detail=str(exc))

    @app.post("/tasks/{task_id}/runs/{run_id}/acknowledge")
    def acknowledge_run(task_id: str, run_id: str, payload: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
        try:
            data = payload or {}
            return engine.acknowledge_run(task_id, run_id, actor=data.get("actor"), note=data.get("note"))
        except Exception as exc:  # pragma: no cover
            raise HTTPException(status_code=400, detail=str(exc))

    @app.post("/tasks/{task_id}/runs/{run_id}/handoff")
    def handoff_run(task_id: str, run_id: str, payload: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
        try:
            data = payload or {}
            return engine.handoff_run(task_id, run_id, actor=data.get("actor"), note=data.get("note"))
        except Exception as exc:  # pragma: no cover
            raise HTTPException(status_code=400, detail=str(exc))

    @app.post("/tasks/{task_id}/runs/{run_id}/execute-recommended-action")
    def execute_recommended_run_action(
        task_id: str,
        run_id: str,
        payload: Optional[Dict[str, str]] = None,
        preset: Optional[str] = None,
    ) -> Dict[str, Any]:
        try:
            data = payload or {}
            return engine.execute_run_recommended_action(
                task_id,
                run_id,
                actor=data.get("actor"),
                note=data.get("note"),
                batch_template_name=preset,
                delivery_target=data.get("delivery_target"),
            )
        except Exception as exc:  # pragma: no cover
            raise HTTPException(status_code=400, detail=str(exc))

    @app.post("/tasks/{task_id}/runs/{run_id}/execute-playbook")
    def execute_run_playbook(
        task_id: str,
        run_id: str,
        payload: Optional[Dict[str, Any]] = None,
        preset: Optional[str] = None,
    ) -> Dict[str, Any]:
        try:
            data = payload or {}
            return engine.execute_run_playbook(
                task_id,
                run_id,
                actor=data.get("actor"),
                note=data.get("note"),
                batch_template_name=preset,
                delivery_target=data.get("delivery_target"),
                max_steps=int(data.get("max_steps", 5)),
            )
        except Exception as exc:  # pragma: no cover
            raise HTTPException(status_code=400, detail=str(exc))

    @app.get("/tasks/{task_id}/events")
    def list_events(task_id: str, run_id: Optional[str] = None, limit: Optional[int] = 50) -> Dict[str, Any]:
        try:
            return {"task_id": task_id, "events": engine.list_events(task_id, run_id=run_id, limit=limit)}
        except Exception as exc:  # pragma: no cover
            raise HTTPException(status_code=400, detail=str(exc))

    @app.get("/tasks/{task_id}/exports/open-proposals.csv")
    def export_open_proposals_csv(task_id: str) -> "PlainTextResponse":
        try:
            content = engine.export_open_proposals(task_id, file_format="csv")
            return PlainTextResponse(
                content,
                media_type="text/csv",
                headers={"Content-Disposition": f'attachment; filename="{task_id}-open-proposals.csv"'},
            )
        except Exception as exc:  # pragma: no cover
            raise HTTPException(status_code=400, detail=str(exc))

    @app.get("/tasks/{task_id}/exports/experiments.csv")
    def export_experiments_csv(task_id: str) -> "PlainTextResponse":
        try:
            content = engine.export_experiments(task_id, file_format="csv")
            return PlainTextResponse(
                content,
                media_type="text/csv",
                headers={"Content-Disposition": f'attachment; filename="{task_id}-experiments.csv"'},
            )
        except Exception as exc:  # pragma: no cover
            raise HTTPException(status_code=400, detail=str(exc))

    @app.get("/projects/{project_id}/exports/experiments.csv")
    def export_project_experiments_csv(project_id: str) -> "PlainTextResponse":
        try:
            content = engine.export_project_experiments(project_id, file_format="csv")
            return PlainTextResponse(
                content,
                media_type="text/csv",
                headers={"Content-Disposition": f'attachment; filename="{project_id}-experiments.csv"'},
            )
        except Exception as exc:  # pragma: no cover
            raise HTTPException(status_code=400, detail=str(exc))

    @app.get("/projects/{project_id}/exports/task-ledger.csv")
    def export_project_task_ledger_csv(project_id: str) -> "PlainTextResponse":
        try:
            content = engine.export_project_task_ledger(project_id, file_format="csv")
            return PlainTextResponse(
                content,
                media_type="text/csv",
                headers={"Content-Disposition": f'attachment; filename="{project_id}-task-ledger.csv"'},
            )
        except Exception as exc:  # pragma: no cover
            raise HTTPException(status_code=400, detail=str(exc))

    @app.get("/tasks/{task_id}/exports/observation-template.csv")
    def export_observation_template_csv(task_id: str, preset: Optional[str] = None) -> "PlainTextResponse":
        try:
            content = engine.build_observation_template(task_id, file_format="csv", batch_template_name=preset)
            return PlainTextResponse(
                content,
                media_type="text/csv",
                headers={"Content-Disposition": f'attachment; filename="{task_id}-observation-template.csv"'},
            )
        except Exception as exc:  # pragma: no cover
            raise HTTPException(status_code=400, detail=str(exc))

    @app.get("/tasks/{task_id}/exports/execution-checklist.csv")
    def export_execution_checklist_csv(task_id: str, preset: Optional[str] = None) -> "PlainTextResponse":
        try:
            content = engine.build_execution_checklist(task_id, file_format="csv", batch_template_name=preset)
            return PlainTextResponse(
                content,
                media_type="text/csv",
                headers={"Content-Disposition": f'attachment; filename="{task_id}-execution-checklist.csv"'},
            )
        except Exception as exc:  # pragma: no cover
            raise HTTPException(status_code=400, detail=str(exc))

    @app.get("/tasks/{task_id}/runs/{run_id}/package.zip")
    def export_run_package(task_id: str, run_id: str, preset: Optional[str] = None) -> "Response":
        try:
            content = engine.export_run_package(task_id, run_id, batch_template_name=preset)
            return Response(
                content=content,
                media_type="application/zip",
                headers={"Content-Disposition": f'attachment; filename="{task_id}-{run_id[:8]}-run-package.zip"'},
            )
        except Exception as exc:  # pragma: no cover
            raise HTTPException(status_code=400, detail=str(exc))

    @app.post("/tasks/{task_id}/runs/{run_id}/deliver")
    def deliver_run_package(task_id: str, run_id: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        try:
            return engine.deliver_run_package(
                task_id,
                run_id,
                destination=payload["destination"],
                batch_template_name=payload.get("preset"),
            )
        except Exception as exc:  # pragma: no cover
            raise HTTPException(status_code=400, detail=str(exc))

    @app.post("/tasks/{task_id}/runs/{run_id}/sync-delivery-receipt")
    def sync_run_delivery_receipt(task_id: str, run_id: str, payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        try:
            data = payload or {}
            return engine.sync_run_delivery_receipt(task_id, run_id, destination=data.get("destination"))
        except Exception as exc:  # pragma: no cover
            raise HTTPException(status_code=400, detail=str(exc))

    @app.post("/tasks/{task_id}/observations/import-csv")
    def import_observations_csv(task_id: str, payload: Dict[str, str]) -> Dict[str, Any]:
        try:
            content = payload.get("csv_text", "")
            items = engine.import_observations_from_csv(task_id, content)
            return {"task_id": task_id, "observations": items}
        except Exception as exc:  # pragma: no cover
            raise HTTPException(status_code=400, detail=str(exc))

    @app.post("/tasks/{task_id}/observations/preview-csv")
    def preview_observations_csv(task_id: str, payload: Dict[str, str]) -> Dict[str, Any]:
        try:
            content = payload.get("csv_text", "")
            return engine.preview_observations_from_csv(task_id, content)
        except Exception as exc:  # pragma: no cover
            raise HTTPException(status_code=400, detail=str(exc))

    @app.get("/tasks/{task_id}/summary")
    def summary(task_id: str) -> Dict[str, Any]:
        try:
            return engine.summary(task_id).to_dict()
        except Exception as exc:  # pragma: no cover
            raise HTTPException(status_code=404, detail=str(exc))

    @app.get("/tasks/{task_id}/diagnostics")
    def task_diagnostics(task_id: str) -> Dict[str, Any]:
        try:
            return engine.task_diagnostics(task_id)
        except Exception as exc:  # pragma: no cover
            raise HTTPException(status_code=404, detail=str(exc))

    @app.get("/tasks/{task_id}/experiments")
    def list_experiments(
        task_id: str,
        batch_no: Optional[str] = None,
        equipment_id: Optional[str] = None,
        operator: Optional[str] = None,
        fidelity_level: Optional[str] = None,
        tag: Optional[str] = None,
        min_y: Optional[float] = None,
        max_y: Optional[float] = None,
        limit: Optional[int] = None,
    ) -> Dict[str, Any]:
        try:
            return {
                "task_id": task_id,
                "experiments": engine.query_experiments(
                    task_id,
                    batch_no=batch_no,
                    equipment_id=equipment_id,
                    operator=operator,
                    fidelity_level=fidelity_level,
                    tag=tag,
                    min_y=min_y,
                    max_y=max_y,
                    limit=limit,
                ),
            }
        except Exception as exc:  # pragma: no cover
            raise HTTPException(status_code=400, detail=str(exc))

    @app.get("/tasks/{task_id}/report")
    def report(task_id: str, iteration_index: Optional[int] = None) -> Dict[str, Any]:
        try:
            return engine.report(task_id, iteration_index=iteration_index).to_dict()
        except Exception as exc:  # pragma: no cover
            raise HTTPException(status_code=400, detail=str(exc))

    return app
