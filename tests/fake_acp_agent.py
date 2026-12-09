"""A tiny fake ACP agent used by tests/test_workspace.py (speaks line-delimited JSON-RPC on stdio)."""
import json
import os
import sys
import time

MODE = os.environ.get("FAKE_ACP_MODE", "echo")
SESSION_COUNT = 0


def send(obj):
    sys.stdout.write(json.dumps(obj, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def update(session_id, payload):
    send({"jsonrpc": "2.0", "method": "session/update", "params": {"sessionId": session_id, "update": payload}})


for line in sys.stdin:
    msg = json.loads(line)
    method, mid = msg.get("method"), msg.get("id")
    if method == "initialize":
        send({"jsonrpc": "2.0", "id": mid, "result": {"protocolVersion": 1, "agentCapabilities": {"loadSession": True}, "agentInfo": {"name": "fake-acp", "version": "0"}}})
    elif method == "session/new":
        SESSION_COUNT += 1
        send({"jsonrpc": "2.0", "id": mid, "result": {"sessionId": "fake-%d" % SESSION_COUNT}})
    elif method == "session/load":
        sid = msg["params"]["sessionId"]
        update(sid, {"sessionUpdate": "user_message_chunk", "content": {"type": "text", "text": "[AutoLab 工作空间上下文]\n\n[用户问题]\n原来的问题？"}})
        update(sid, {"sessionUpdate": "agent_message_chunk", "content": {"type": "text", "text": "历史回答"}})
        send({"jsonrpc": "2.0", "id": mid, "result": {}})
    elif method == "session/prompt":
        sid = msg["params"]["sessionId"]
        text = msg["params"]["prompt"][0]["text"]
        if MODE == "die":
            sys.exit(3)
        update(sid, {"sessionUpdate": "agent_thought_chunk", "content": {"type": "text", "text": "thinking"}})
        if MODE == "permission":
            send({"jsonrpc": "2.0", "id": 900, "method": "session/request_permission", "params": {
                "sessionId": sid, "toolCall": {"title": "run shell"},
                "options": [{"optionId": "allow", "kind": "allow_once"}, {"optionId": "deny", "kind": "reject_once"}]}})
            reply = json.loads(sys.stdin.readline())
            outcome = reply["result"]["outcome"]
            update(sid, {"sessionUpdate": "agent_message_chunk", "content": {"type": "text", "text": "permission=%s" % json.dumps(outcome)}})
        else:
            if MODE == "slow":
                time.sleep(0.25)
            has_ctx = "AutoLab 工作空间上下文" in text
            update(sid, {"sessionUpdate": "agent_message_chunk", "content": {"type": "text", "text": "hello "}})
            update(sid, {"sessionUpdate": "agent_message_chunk", "content": {"type": "text", "text": "ctx=%s session=%s" % (has_ctx, sid)}})
        send({"jsonrpc": "2.0", "id": mid, "result": {"stopReason": "end_turn"}})
    elif mid is not None:
        send({"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": "nope"}})
