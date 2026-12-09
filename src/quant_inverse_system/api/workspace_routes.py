"""HTTP routes for the two-pane ``/workspace`` page.

The left pane mostly calls the pre-existing task API.  The routes here add only
what that API cannot express: a joined per-round trace, a simulated-observation
draft, session seeding, and the streaming chat endpoint backed by ``agy acp``.
"""

from __future__ import annotations

import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, AsyncIterator, Dict, List, Optional

from fastapi import FastAPI, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse, StreamingResponse

from quant_inverse_system.api import workspace as ws
from quant_inverse_system.api.acp_bridge import AcpBridge, AcpError
from quant_inverse_system.core.engine import OptimizationEngine

LOCAL_HOSTS = {"127.0.0.1", "::1", "localhost", "testclient"}
MAX_MESSAGE_CHARS = 4000


class WorkspaceChatIndex:
    """Local links from an experiment to its Antigravity conversations."""

    def __init__(self, path: Optional[Path] = None) -> None:
        self.path = path
        self.entries = json.loads(path.read_text(encoding="utf-8")) if path and path.exists() else {}

    def record(self, chat_id: str, task_id: str, session_id: str, title: str) -> None:
        data = dict(self.entries)
        data[chat_id] = {
            "chat_id": chat_id, "task_id": task_id, "session_id": session_id,
            "title": data.get(chat_id, {}).get("title") or title[:80],
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }
        if self.path:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=self.path.parent,
                                             delete=False) as file:
                temporary = Path(file.name)
                try:
                    json.dump(data, file, ensure_ascii=False)
                    file.close()
                    temporary.replace(self.path)
                finally:
                    temporary.unlink(missing_ok=True)
        self.entries = data


def _require_local(request: Request, *, allow_remote: bool = True) -> None:
    if allow_remote and os.environ.get("AUTOLAB_ALLOW_REMOTE_CHAT") == "1":
        return
    host = request.client.host if request.client else ""
    if host not in LOCAL_HOSTS:
        raise HTTPException(
            status_code=403,
            detail="聊天会启动本机 agy（使用你的登录凭据），只允许来自本机的请求。",
        )


def _sse(event: Dict[str, Any]) -> str:
    return "data: %s\n\n" % json.dumps(event, ensure_ascii=False)


def register_workspace_routes(
    app: FastAPI,
    engine: OptimizationEngine,
    static_dir: Path,
    bridge: Optional[AcpBridge] = None,
) -> AcpBridge:
    repo = Path(__file__).resolve().parents[3]
    storage = Path(os.environ.get("QIS_DB_PATH", repo / "data/system.db"))
    index_path = Path(os.environ.get("AUTOLAB_CHAT_HISTORY", storage.with_suffix(".workspace-chats.json"))) if bridge is None else None
    chat_index = WorkspaceChatIndex(index_path)
    bridge = bridge or AcpBridge(cwd=str(repo))

    @app.get("/workspace")
    def workspace_page() -> FileResponse:
        return FileResponse(static_dir / "workspace.html")

    @app.get("/workspace/cases")
    def workspace_cases() -> Dict[str, Any]:
        return {
            "cases": ws.list_cases(),
            "featured_case_id": ws.FEATURED_CASE_ID,
            "default_case_id": ws.DEFAULT_CASE_ID,
        }

    @app.get("/workspace/sessions")
    def workspace_sessions() -> Dict[str, Any]:
        return {"sessions": ws.list_sessions(engine)}

    @app.post("/workspace/sessions")
    def workspace_create_session(payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        try:
            body = payload or {}
            seed = body.get("seed")
            case_id = body.get("case_id")
            return ws.create_session(
                engine,
                seed=int(seed) if seed is not None else None,
                case_id=str(case_id) if case_id else None,
            )
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    @app.get("/workspace/tasks/{task_id}/trace")
    def workspace_trace(task_id: str) -> Dict[str, Any]:
        try:
            return ws.build_trace(engine, task_id)
        except Exception as exc:
            raise HTTPException(status_code=404, detail=str(exc))

    @app.post("/workspace/tasks/{task_id}/reveal-observations")
    def workspace_reveal_observations(task_id: str, payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Look up real lab observations from the UCI dataset for open proposals. Writes nothing."""
        data = payload or {}
        try:
            return ws.draft_real_observations(
                engine,
                task_id,
                proposal_ids=data.get("proposal_ids"),
            )
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    @app.post("/workspace/tasks/{task_id}/proposals")
    def workspace_propose_next_batch(task_id: str) -> Dict[str, Any]:
        """Propose the next batch from the remaining untried real UCI formulations."""
        try:
            return ws.propose_next_real_batch(engine, task_id)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    @app.get("/workspace/tasks/{task_id}/chat-context")
    def workspace_chat_context(task_id: str, round_index: Optional[int] = None, candidate_id: Optional[str] = None) -> Dict[str, Any]:
        try:
            return ws.build_chat_context(ws.build_trace(engine, task_id), round_index, candidate_id)
        except Exception as exc:
            raise HTTPException(status_code=404, detail=str(exc))

    @app.get("/workspace/chat/status")
    def workspace_chat_status() -> Dict[str, Any]:
        return bridge.status()

    @app.get("/workspace/chat/history")
    async def list_chat_history(request: Request, task_id: str) -> Dict[str, Any]:
        _require_local(request, allow_remote=False)
        entries = [entry for entry in chat_index.entries.values() if entry["task_id"] == task_id]
        entries.sort(key=lambda entry: entry["updated_at"], reverse=True)
        return {"chats": [{"chat_id": entry["chat_id"], "title": entry["title"]} for entry in entries]}

    @app.get("/workspace/chat/history/{chat_id}")
    async def read_chat_history(request: Request, chat_id: str, task_id: str) -> Dict[str, Any]:
        _require_local(request, allow_remote=False)
        entry = chat_index.entries.get(chat_id)
        if not entry or entry["task_id"] != task_id:
            raise HTTPException(status_code=404, detail="找不到这段对话。")
        try:
            return {"messages": await bridge.read_history(chat_id, entry["session_id"])}
        except AcpError as exc:
            raise HTTPException(status_code=502, detail=str(exc))

    @app.post("/workspace/chat/warmup")
    async def workspace_chat_warmup(request: Request, payload: Dict[str, Any]) -> Dict[str, Any]:
        _require_local(request)
        chat_id = str(payload.get("chat_id") or "default")
        if chat_id in chat_index.entries:
            return {"ok": True, **bridge.status()}
        return await bridge.warm(chat_id)

    @app.post("/workspace/chat/reset")
    def workspace_chat_reset(request: Request, payload: Dict[str, Any]) -> Dict[str, Any]:
        _require_local(request)
        bridge.forget(str(payload.get("chat_id") or ""))
        return {"status": "ok"}

    @app.post("/workspace/chat/permission")
    async def workspace_chat_permission(request: Request, payload: Dict[str, Any]) -> Dict[str, Any]:
        _require_local(request, allow_remote=False)
        allow = payload.get("allow")
        if not isinstance(allow, bool):
            raise HTTPException(status_code=400, detail="allow must be a boolean")
        if not await bridge.decide_permission(str(payload.get("chat_id") or ""),
                                              str(payload.get("permission_id") or ""), allow):
            raise HTTPException(status_code=404, detail="权限请求已经结束，或不属于当前对话。")
        return {"status": "ok"}

    @app.post("/workspace/chat")
    async def workspace_chat(request: Request, payload: Dict[str, Any]) -> StreamingResponse:
        _require_local(request)
        message = str(payload.get("message") or "").strip()
        task_id = str(payload.get("task_id") or "")
        chat_id = str(payload.get("chat_id") or task_id or "default")
        entry = chat_index.entries.get(chat_id)
        if entry and entry["task_id"] != task_id:
            raise HTTPException(status_code=404, detail="对话不属于当前实验。")
        if not message:
            raise HTTPException(status_code=400, detail="message is empty")
        if len(message) > MAX_MESSAGE_CHARS:
            raise HTTPException(status_code=400, detail="message too long (max %d chars)" % MAX_MESSAGE_CHARS)
        try:
            trace = await run_in_threadpool(ws.build_trace, engine, task_id)
        except Exception as exc:
            raise HTTPException(status_code=404, detail="unknown task: %s" % exc)
        context = ws.build_chat_context(trace, payload.get("round_index"), payload.get("candidate_id"))
        prompt = "%s\n\n[用户问题]\n%s" % (context["text"], message)
        interactive = payload.get("interactive_permissions") is True and request.client is not None and request.client.host in LOCAL_HOSTS

        async def events() -> AsyncIterator[str]:
            yield _sse(
                {
                    "type": "context",
                    "text": context["text"],
                    "round_index": context["round_index"],
                    "candidate_id": context["candidate_id"],
                }
            )
            async for event in bridge.stream_prompt(
                chat_id, prompt, interactive_permissions=interactive,
                existing_session_id=entry["session_id"] if entry else None,
            ):
                if event["type"] == "session":
                    chat_index.record(chat_id, task_id, event["session_id"], message)
                else:
                    yield _sse(event)

        return StreamingResponse(
            events(),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    return bridge
