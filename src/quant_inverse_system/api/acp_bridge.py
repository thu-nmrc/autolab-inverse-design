"""Bridge between the browser chat pane and a local ``agy acp`` process.

``agy acp`` speaks the Agent Client Protocol (JSON-RPC 2.0, one JSON object per
line over stdio).  We keep one long-lived agent process per app instance, one ACP
session per browser conversation, and translate ``session/update`` notifications
into small JSON events that the API streams to the browser as Server-Sent Events.

The chat endpoint is loopback-only by default. The assistant can use the
agent's built-in web search for public research. Interactive clients can
respond to ACP requests for one-time permission.

``AUTOLAB_ACP_COMMAND`` overrides the command (shell-style string), which the
tests use to run a fake ACP server.
"""

from __future__ import annotations

import asyncio
import json
import os
import shlex
import shutil
from collections import deque
from uuid import uuid4
from typing import Any, AsyncIterator, Deque, Dict, List, Optional

PROTOCOL_VERSION = 1
START_TIMEOUT_S = 40.0
IDLE_TIMEOUT_S = 150.0

DEFAULT_SYSTEM_PROMPT = (
    "你是 AutoLab 实验优化工作空间里的助手。每条消息会附带当前轮次、模型和候选数据。\n"
    "讲解当前实验时，以工作空间上下文为准，保留模拟或实测的原有标记。\n"
    "用户要找案例、数据集、论文或基准时，主动调用内置网页搜索，优先核对论文、机构数据页和官方仓库。"
    "回答时给出可点击的 Markdown 来源链接，说明输入、输出、数据是否实测，以及能否在 AutoLab 做历史数据回放。"
    "表述证据来源，区分已查到的事实、适配建议和待核对信息。搜索词只包含研究所需的公开信息。\n"
    "用户要求下载数据或运行回测时，使用项目内的文件和终端工具，把下载和结果放在 data/ 下。"
    "使用实际下载的数据，以相同初始样本和实验预算比较 AutoLab 与对照。"
    "需要权限的工具会在工作空间里显示请求，等待用户处理后继续运行。"
    "用中文简洁回答，并给出演示结果和实际产出路径。"
)


class AcpError(RuntimeError):
    pass


def default_command() -> List[str]:
    configured = os.environ.get("AUTOLAB_ACP_COMMAND")
    if configured:
        return shlex.split(configured)
    return [os.environ.get("AUTOLAB_AGY_BIN", "agy"), "acp", "--sandbox"]


class AcpBridge:
    def __init__(
        self,
        command: Optional[List[str]] = None,
        cwd: Optional[str] = None,
        system_prompt: str = DEFAULT_SYSTEM_PROMPT,
    ) -> None:
        self.command = command or default_command()
        self.cwd = cwd or os.environ.get("AUTOLAB_ACP_CWD") or os.getcwd()
        self.system_prompt = system_prompt
        self._proc: Optional[asyncio.subprocess.Process] = None
        self._reader: Optional[asyncio.Task] = None
        self._stderr_task: Optional[asyncio.Task] = None
        self._start_lock: Optional[asyncio.Lock] = None
        self._next_id = 0
        self._pending: Dict[int, asyncio.Future] = {}
        self._sessions: Dict[str, str] = {}  # chat key -> ACP session id
        self._queues: Dict[str, asyncio.Queue] = {}  # ACP session id -> event queue
        self._interactive_sessions: Dict[str, str] = {}  # ACP session id -> browser chat key
        self._permissions: Dict[str, Dict[str, Any]] = {}
        self._key_locks: Dict[str, asyncio.Lock] = {}
        self._stderr_tail: Deque[str] = deque(maxlen=40)
        self.agent_info: Dict[str, Any] = {}
        self.agent_capabilities: Dict[str, Any] = {}
        self._history_reads: Dict[str, List[Dict[str, Any]]] = {}

    # ------------------------------------------------------------------ status
    def available(self) -> bool:
        binary = self.command[0]
        if os.path.isabs(binary):
            return os.path.exists(binary)
        return shutil.which(binary) is not None

    def status(self) -> Dict[str, Any]:
        return {
            "command": " ".join(self.command),
            "binary_found": self.available(),
            "running": bool(self._proc and self._proc.returncode is None),
            "agent": self.agent_info or None,
            "sessions": len(self._sessions),
        }

    # --------------------------------------------------------------- lifecycle
    async def _ensure_started(self) -> None:
        if self._start_lock is None:
            self._start_lock = asyncio.Lock()
        async with self._start_lock:
            if self._proc and self._proc.returncode is None:
                return
            self._reset_state()
            if not self.available():
                raise AcpError(
                    "找不到 `%s`。请先安装 Antigravity CLI（agy）并登录，或用 AUTOLAB_AGY_BIN / AUTOLAB_ACP_COMMAND 指定路径。"
                    % self.command[0]
                )
            try:
                self._proc = await asyncio.create_subprocess_exec(
                    *self.command,
                    stdin=asyncio.subprocess.PIPE,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                    limit=16 * 1024 * 1024,
                )
            except OSError as exc:
                raise AcpError("无法启动 `%s`: %s" % (" ".join(self.command), exc))
            self._reader = asyncio.create_task(self._read_loop(self._proc))
            self._stderr_task = asyncio.create_task(self._drain_stderr(self._proc))
            try:
                result = await self._request(
                    "initialize",
                    {"protocolVersion": PROTOCOL_VERSION, "clientCapabilities": {}},
                    timeout=START_TIMEOUT_S,
                )
            except Exception:
                await self.close()
                raise
            self.agent_info = dict(result.get("agentInfo") or {})
            self.agent_capabilities = dict(result.get("agentCapabilities") or {})

    def _reset_state(self) -> None:
        self._sessions.clear()
        self._queues.clear()
        self._interactive_sessions.clear()
        self._permissions.clear()
        self._history_reads.clear()
        for future in self._pending.values():
            if not future.done():
                future.cancel()
        self._pending.clear()

    async def close(self) -> None:
        proc, self._proc = self._proc, None
        for task in (self._reader, self._stderr_task):
            if task:
                task.cancel()
        self._reader = self._stderr_task = None
        if proc and proc.returncode is None:
            try:
                proc.terminate()
                await asyncio.wait_for(proc.wait(), timeout=3)
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass
        self._reset_state()

    # ---------------------------------------------------------------- plumbing
    async def _drain_stderr(self, proc: asyncio.subprocess.Process) -> None:
        assert proc.stderr is not None
        try:
            while True:
                line = await proc.stderr.readline()
                if not line:
                    return
                self._stderr_tail.append(line.decode("utf-8", "replace").rstrip())
        except asyncio.CancelledError:
            raise
        except Exception:
            return

    async def _send(self, obj: Dict[str, Any]) -> None:
        if not self._proc or self._proc.returncode is not None or self._proc.stdin is None:
            raise AcpError("agy acp 进程未运行")
        self._proc.stdin.write((json.dumps(obj, ensure_ascii=False) + "\n").encode("utf-8"))
        await self._proc.stdin.drain()

    async def _request(self, method: str, params: Dict[str, Any], timeout: Optional[float] = None) -> Dict[str, Any]:
        self._next_id += 1
        request_id = self._next_id
        future: asyncio.Future = asyncio.get_running_loop().create_future()
        self._pending[request_id] = future
        await self._send({"jsonrpc": "2.0", "id": request_id, "method": method, "params": params})
        try:
            return await asyncio.wait_for(future, timeout=timeout)
        except asyncio.TimeoutError:
            raise AcpError("等待 agy 响应 `%s` 超时" % method)
        finally:
            self._pending.pop(request_id, None)

    async def _read_loop(self, proc: asyncio.subprocess.Process) -> None:
        assert proc.stdout is not None
        try:
            while True:
                raw = await proc.stdout.readline()
                if not raw:
                    break
                try:
                    message = json.loads(raw)
                except ValueError:
                    continue
                await self._dispatch(message)
        except asyncio.CancelledError:
            raise
        except Exception as exc:  # pragma: no cover - defensive
            self._stderr_tail.append("reader error: %r" % exc)
        # Process ended: fail everything in flight so streams terminate.
        tail = self._diagnostic_tail()
        error = AcpError("agy acp 进程已退出%s" % ((": " + tail) if tail else ""))
        for future in list(self._pending.values()):
            if not future.done():
                future.set_exception(error)
        for queue in list(self._queues.values()):
            queue.put_nowait({"type": "error", "message": str(error)})

    def _diagnostic_tail(self) -> str:
        lines = [line for line in self._stderr_tail if line.strip()]
        return " | ".join(lines[-3:])[:400]

    async def _dispatch(self, message: Dict[str, Any]) -> None:
        method = message.get("method")
        msg_id = message.get("id")
        if method is None and msg_id is not None:  # response to our request
            future = self._pending.get(msg_id)
            if future and not future.done():
                if "error" in message:
                    err = message["error"] or {}
                    future.set_exception(AcpError(str(err.get("message") or err)))
                else:
                    future.set_result(message.get("result") or {})
            return
        if method == "session/update":
            params = message.get("params") or {}
            session_id = params.get("sessionId")
            update = params.get("update") or {}
            if session_id in self._history_reads:
                self._history_reads[session_id].append(update)
                return
            queue = self._queues.get(session_id)
            if queue is not None:
                for event in self._translate_update(update):
                    queue.put_nowait(event)
            return
        if method == "session/request_permission" and msg_id is not None:
            params = message.get("params") or {}
            session_id = params.get("sessionId")
            options = {option["kind"]: option["optionId"] for option in params.get("options") or []
                       if option.get("kind") in {"allow_once", "reject_once"} and option.get("optionId")}
            queue = self._queues.get(session_id)
            chat_key = self._interactive_sessions.get(session_id)
            tool = params.get("toolCall") or {}
            title = str(tool.get("title") or tool.get("name") or "工具调用")
            if queue is not None and chat_key is not None and "allow_once" in options:
                token = uuid4().hex
                self._permissions[token] = {"session_id": session_id, "chat_key": chat_key,
                                            "rpc_id": msg_id, "options": options}
                details = {key: tool[key] for key in ("rawInput", "locations") if tool.get(key)}
                queue.put_nowait({"type": "permission_request", "id": token,
                                  "title": title, "details": details})
            else:
                await self._permission_reply(msg_id, options.get("reject_once"))
                if queue is not None:
                    queue.put_nowait({"type": "permission_denied", "title": title})
            return
        if msg_id is not None:  # any other agent->client request: we implement none
            await self._send(
                {"jsonrpc": "2.0", "id": msg_id, "error": {"code": -32601, "message": "method not supported by AutoLab workspace"}}
            )

    async def _permission_reply(self, rpc_id: Any, option_id: Optional[str] = None) -> None:
        outcome = {"outcome": "selected", "optionId": option_id} if option_id else {"outcome": "cancelled"}
        await self._send({"jsonrpc": "2.0", "id": rpc_id, "result": {"outcome": outcome}})

    async def decide_permission(self, chat_key: str, token: str, allow: bool) -> bool:
        pending = self._permissions.get(token)
        if pending is None or pending["chat_key"] != chat_key:
            return False
        if self._interactive_sessions.get(pending["session_id"]) != chat_key:
            return False
        del self._permissions[token]
        choice = pending["options"].get("allow_once" if allow else "reject_once")
        await self._permission_reply(pending["rpc_id"], choice)
        queue = self._queues.get(pending["session_id"])
        if queue is not None:
            queue.put_nowait({"type": "status", "message": "已授权，继续执行…" if allow else "已拒绝，等待助手继续…"})
        return True

    @staticmethod
    def _translate_update(update: Dict[str, Any]) -> List[Dict[str, Any]]:
        kind = update.get("sessionUpdate")
        content = update.get("content") or {}
        if kind == "agent_message_chunk" and content.get("type") == "text":
            return [{"type": "text", "text": content.get("text", "")}]
        if kind == "agent_thought_chunk" and content.get("type") == "text":
            return [{"type": "thought", "text": content.get("text", "")}]
        if kind in ("tool_call", "tool_call_update"):
            return [
                {
                    "type": "tool",
                    "id": update.get("toolCallId"),
                    "title": update.get("title"),
                    "kind": update.get("kind"),
                    "status": update.get("status"),
                }
            ]
        return []

    # ------------------------------------------------------------------ public
    def _session_params(self) -> Dict[str, Any]:
        params: Dict[str, Any] = {"cwd": self.cwd, "mcpServers": []}
        if self.system_prompt:
            params["_meta"] = {"antigravity": {"systemPrompt": {"append": self.system_prompt}}}
        return params

    async def _load_session(self, key: str, session_id: str) -> None:
        if self.agent_capabilities.get("loadSession") is not True:
            raise AcpError("当前 Antigravity 版本不支持读取历史对话。")
        await self._request("session/load", {**self._session_params(), "sessionId": session_id}, timeout=START_TIMEOUT_S)
        self._sessions[key] = session_id

    async def read_history(self, key: str, session_id: str) -> List[Dict[str, str]]:
        lock = self._key_locks.setdefault(key, asyncio.Lock())
        async with lock:
            await self._ensure_started()
            updates: List[Dict[str, Any]] = []
            self._history_reads[session_id] = updates
            try:
                await self._load_session(key, session_id)
            finally:
                self._history_reads.pop(session_id, None)
        roles = {"user_message_chunk": "user", "agent_message_chunk": "assistant"}
        messages: List[Dict[str, str]] = []
        last_id = None
        for update in updates:
            role = roles.get(update.get("sessionUpdate"))
            content = update.get("content") or {}
            if role is None or content.get("type") != "text" or not content.get("text"):
                continue
            text = str(content["text"])
            message_id = update.get("messageId")
            begins_question = role == "user" and text.startswith("[AutoLab 工作空间上下文")
            if messages and messages[-1]["role"] == role and message_id == last_id and not begins_question:
                messages[-1]["text"] += text
            else:
                messages.append({"role": role, "text": text})
            last_id = message_id
        for message in messages:
            if message["role"] == "user" and message["text"].startswith("[AutoLab 工作空间上下文"):
                _, marker, question = message["text"].partition("\n\n[用户问题]\n")
                if marker:
                    message["text"] = question
        return messages

    async def _ensure_session(self, key: str, existing_id: Optional[str] = None) -> str:
        if key in self._sessions:
            return self._sessions[key]
        if existing_id:
            await self._load_session(key, existing_id)
            return existing_id
        result = await self._request("session/new", self._session_params(), timeout=START_TIMEOUT_S)
        session_id = result.get("sessionId")
        if not session_id:
            raise AcpError("agy 未返回 sessionId")
        self._sessions[key] = session_id
        return session_id

    async def warm(self, key: str) -> Dict[str, Any]:
        """Start the agent and open a session ahead of the first question (cold start is ~8s)."""
        try:
            await self._ensure_started()
            await self._ensure_session(key)
            return {"ok": True, **self.status()}
        except AcpError as exc:
            return {"ok": False, "error": str(exc), **self.status()}

    def forget(self, key: str) -> None:
        session_id = self._sessions.pop(key, None)
        if session_id:
            self._queues.pop(session_id, None)

    async def stream_prompt(
        self, key: str, text: str, *, interactive_permissions: bool = False,
        existing_session_id: Optional[str] = None,
    ) -> AsyncIterator[Dict[str, Any]]:
        """Stream output and permission requests for one chat turn."""
        lock = self._key_locks.setdefault(key, asyncio.Lock())
        if lock.locked():
            yield {"type": "error", "message": "上一条消息还在回答中，请稍候。"}
            return
        async with lock:
            session_id: Optional[str] = None
            prompt_task: Optional[asyncio.Task] = None
            finished = False
            try:
                yield {"type": "status", "message": "连接 agy acp…"}
                await self._ensure_started()
                session_id = await self._ensure_session(key, existing_session_id)
                yield {"type": "session", "session_id": session_id}
                queue: asyncio.Queue = asyncio.Queue()
                self._queues[session_id] = queue
                if interactive_permissions:
                    self._interactive_sessions[session_id] = key
                yield {"type": "status", "message": "已连接，等待回答…"}

                async def run_prompt() -> None:
                    try:
                        result = await self._request(
                            "session/prompt",
                            {"sessionId": session_id, "prompt": [{"type": "text", "text": text}]},
                        )
                        queue.put_nowait({"type": "done", "stop_reason": result.get("stopReason"), "usage": result.get("usage")})
                    except asyncio.CancelledError:
                        raise
                    except Exception as exc:
                        queue.put_nowait({"type": "error", "message": str(exc)})

                prompt_task = asyncio.create_task(run_prompt())
                while True:
                    awaiting_approval = any(item["session_id"] == session_id for item in self._permissions.values())
                    try:
                        event = await asyncio.wait_for(queue.get(), timeout=None if awaiting_approval else IDLE_TIMEOUT_S)
                    except asyncio.TimeoutError:
                        if any(item["session_id"] == session_id for item in self._permissions.values()):
                            continue
                        yield {"type": "quiet", "message": "仍在等待 Antigravity 返回，可以继续等待或点停止。"}
                        continue
                    yield event
                    if event["type"] in ("done", "error"):
                        finished = True
                        break
            except AcpError as exc:
                finished = True
                yield {"type": "error", "message": str(exc)}
            finally:
                if session_id:
                    self._queues.pop(session_id, None)
                    self._interactive_sessions.pop(session_id, None)
                    for token, pending in list(self._permissions.items()):
                        if pending["session_id"] != session_id:
                            continue
                        del self._permissions[token]
                        try:
                            await self._permission_reply(pending["rpc_id"])
                        except (AcpError, OSError):
                            pass
                if prompt_task and not prompt_task.done():
                    # Browser closed or user stopped the turn: ask the agent to stop.
                    if session_id and self._proc and self._proc.returncode is None:
                        try:
                            await self._send({"jsonrpc": "2.0", "method": "session/cancel", "params": {"sessionId": session_id}})
                        except Exception:
                            pass
                    prompt_task.cancel()
                if not finished and session_id:
                    # Stream was abandoned mid-turn; the ACP session state is uncertain, start fresh next time.
                    self.forget(key)
