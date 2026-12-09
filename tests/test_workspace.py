import asyncio
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from quant_inverse_system.api import workspace as ws
from quant_inverse_system.api.acp_bridge import AcpBridge
from quant_inverse_system.core.engine import OptimizationEngine
from quant_inverse_system.storage.factory import create_store

try:
    from fastapi.testclient import TestClient  # needs httpx

    from quant_inverse_system.api.app import create_app

    CLIENT_AVAILABLE = True
except Exception:  # pragma: no cover
    CLIENT_AVAILABLE = False

FAKE_AGENT = str(Path(__file__).resolve().parent / "fake_acp_agent.py")


def fake_command(mode="echo"):
    return [sys.executable, FAKE_AGENT], {"FAKE_ACP_MODE": mode}


def collect(bridge, key, text):
    async def run():
        return [event async for event in bridge.stream_prompt(key, text)]

    return asyncio.run(run())


class WorkspaceDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.engine = OptimizationEngine(create_store(os.path.join(cls.tmp.name, "ws.db")))
        cls.created = ws.create_session(cls.engine, seed=11)
        cls.task_id = cls.created["task_id"]

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_session_starts_with_four_open_proposals_and_measured_seed_data(self):
        self.assertEqual(self.created["seed_observations"], 8)
        self.assertEqual(self.created["round_1_proposals"], 4)
        trace = ws.build_trace(self.engine, self.task_id)
        self.assertTrue(trace["real_data"])
        self.assertFalse(trace["simulated_task"])
        self.assertEqual([r["iteration_index"] for r in trace["rounds"]], [0, 1])
        seed, first = trace["rounds"]
        self.assertEqual(seed["state"], "completed")
        self.assertTrue(all(c["simulated"] is False for c in seed["candidates"]))
        self.assertEqual(first["state"], "open")
        self.assertEqual(len(first["candidates"]), 4)
        self.assertEqual(first["training_size"], 8)
        self.assertTrue(first["models"], "model weights of the round are exposed")
        for c in first["candidates"]:
            self.assertIsNotNone(c["predicted_y"])
            self.assertIsNotNone(c["acquisition_score"])
            self.assertIsNone(c["y_real"])
            self.assertEqual(c["replicates_mpa"], [])

    def test_trace_read_does_not_write_events(self):
        before = len(self.engine.list_events(self.task_id, limit=500))
        ws.build_trace(self.engine, self.task_id)
        ws.build_trace(self.engine, self.task_id)
        self.assertEqual(len(self.engine.list_events(self.task_id, limit=500)), before)

    def test_measured_draft_has_provenance_and_writes_nothing(self):
        before = len(self.engine.list_open_proposals(self.task_id))
        draft = ws.draft_real_observations(self.engine, self.task_id)
        self.assertTrue(draft["real_data"])
        self.assertEqual(len(draft["observations"]), before)
        self.assertEqual(len(self.engine.list_open_proposals(self.task_id)), before)
        for obs in draft["observations"]:
            self.assertEqual(obs["fidelity_level"], "lab_measured")
            self.assertIn("real-measured", obs["tags"])
            self.assertIs(obs["metadata"]["simulated"], False)
            self.assertTrue(obs["metadata"]["csv_lines"])
            replicates = obs["metadata"]["replicates_mpa"]
            self.assertAlmostEqual(obs["y_real"], sum(replicates) / len(replicates), places=3)
        again = ws.draft_real_observations(self.engine, self.task_id)
        self.assertEqual([o["y_real"] for o in draft["observations"]], [o["y_real"] for o in again["observations"]])

    def test_measured_draft_rejects_unknown_proposals(self):
        with self.assertRaises(ValueError):
            ws.draft_real_observations(self.engine, self.task_id, proposal_ids=["nope"])

    def test_full_round_backfill_updates_next_round_and_context(self):
        engine = OptimizationEngine(create_store(os.path.join(self.tmp.name, "round.db")))
        task_id = ws.create_session(engine, seed=3)["task_id"]
        draft = ws.draft_real_observations(engine, task_id)
        engine.record_observations(task_id, draft["observations"])
        proposed = ws.propose_next_real_batch(engine, task_id)
        trace = ws.build_trace(engine, task_id)
        if proposed["proposals"]:
            self.assertEqual([r["iteration_index"] for r in trace["rounds"]], [0, 1, 2])
            self.assertEqual(trace["rounds"][2]["state"], "open")
            self.assertEqual(trace["rounds"][2]["training_size"], 12)
            used = {c["recipe_id"] for r in trace["rounds"][:2] for c in r["candidates"]}
            self.assertTrue(used.isdisjoint(c["recipe_id"] for c in trace["rounds"][2]["candidates"]))
        else:
            self.assertEqual(trace["status"], "succeeded")
        first = trace["rounds"][1]
        self.assertEqual(first["state"], "completed")
        for c in first["candidates"]:
            self.assertAlmostEqual(c["residual"], c["y_real"] - c["predicted_y"])
            self.assertFalse(c["simulated"])
            self.assertTrue(c["replicates_mpa"])
        self.assertIsNotNone(first["mean_abs_residual"])

        picked = first["candidates"][1]
        context = ws.build_chat_context(trace, 1, picked["proposal_id"])
        self.assertEqual(context["round_index"], 1)
        self.assertEqual(context["candidate_id"], picked["proposal_id"])
        self.assertIn("用户当前选中候选", context["text"])
        self.assertIn(picked["proposal_id"], context["text"])
        self.assertIn("真实实测", context["text"])
        self.assertIn("weight=", context["text"])
        self.assertIn("%.3f" % picked["acquisition_score"], context["text"])

    def test_context_without_selection_falls_back_to_latest_round(self):
        trace = ws.build_trace(self.engine, self.task_id)
        context = ws.build_chat_context(trace, None, None)
        self.assertEqual(context["round_index"], trace["rounds"][-1]["iteration_index"])
        self.assertIsNone(context["candidate_id"])
        self.assertNotIn("用户当前选中候选", context["text"])

    def test_list_sessions_only_returns_workspace_tasks(self):
        sessions = ws.list_sessions(self.engine)
        self.assertIn(self.task_id, [item["task_id"] for item in sessions])

    def test_multi_case_real_pools_and_context(self):
        cases = ws.list_cases()
        case_ids = [item["case_id"] for item in cases]
        self.assertEqual(case_ids, ["crossed_barrel", "olympus_hplc", "p3ht_cnt", "concrete_c50"])
        for item in cases:
            self.assertTrue(item["available"])
            self.assertGreater(item["pool_size"], 150)
            self.assertEqual(len(item["benchmark_ladder"]), 6)
            audit = ws.audit_case_pool(item["case_id"])
            self.assertTrue(audit["ok"], "data audit failed for %s: %s" % (item["case_id"], audit["issues"]))

        engine = OptimizationEngine(create_store(os.path.join(self.tmp.name, "multi.db")))
        for cid, expected_unit in [("crossed_barrel", "J"), ("olympus_hplc", "mAU·s"), ("p3ht_cnt", "S/cm")]:
            created = ws.create_session(engine, case_id=cid)
            self.assertEqual(created["case_id"], cid)
            self.assertEqual(created["unit"], expected_unit)
            self.assertEqual(created["round_1_proposals"], 4)
            draft = ws.draft_real_observations(engine, created["task_id"])
            self.assertEqual(len(draft["observations"]), 4)
            self.assertEqual(draft["unit"], expected_unit)
            engine.record_observations(created["task_id"], draft["observations"])
            ws.propose_next_real_batch(engine, created["task_id"])
            trace = ws.build_trace(engine, created["task_id"])
            self.assertEqual(trace["case_id"], cid)
            self.assertEqual(trace["unit"], expected_unit)
            self.assertEqual(len(trace["benchmark_ladder"]), 6)
            # Ensure every candidate in R1 has distinct parameter vectors (no duplicate recipes)
            r1_xs = [tuple(round(v, 5) for v in c["x"]) for c in trace["rounds"][1]["candidates"]]
            self.assertEqual(len(set(r1_xs)), 4)
            ctx = ws.build_chat_context(trace, 1, trace["rounds"][1]["candidates"][0]["proposal_id"])
            self.assertIn(expected_unit, ctx["text"])
            self.assertIn("5级逆向基准", ctx["text"])

    def test_fast_isotropic_gp_and_local_linear_stability(self):
        import numpy as np
        from quant_inverse_system.modeling.baselines import FastIsotropicGPModel, LocalLinearRegressionModel
        from quant_inverse_system.modeling.ensemble import ModelEnsemble

        rng = np.random.default_rng(0)
        x = rng.uniform(0, 10, size=(14, 4))
        y = 3.0 * x[:, 0] - 2.0 * np.sin(x[:, 1]) + 0.5 * x[:, 2] ** 2
        gp = FastIsotropicGPModel("gpr_matern25_iso", nu=2.5)
        loo = gp.fast_loo(x, y)
        self.assertIsNotNone(loo)
        self.assertEqual(loo[0].shape, (14,))
        self.assertTrue(np.all(loo[1] > 0))

        # Distant query point must not crash LocalLinearRegressionModel with Singular matrix
        ll = LocalLinearRegressionModel(bandwidth=0.25).fit(x, y)
        far_pred = ll.predict(np.array([[1000.0, -1000.0, 1000.0, -1000.0]]))
        self.assertTrue(np.all(np.isfinite(far_pred.mean)))

        ens = ModelEnsemble([gp, ll]).fit(x, y)
        self.assertAlmostEqual(sum(m.weight for m in ens.metrics), 1.0, places=6)


class AcpBridgeTests(unittest.TestCase):
    def make(self, mode="echo", command=None):
        cmd, env = fake_command(mode)
        patcher = patch.dict(os.environ, env)
        patcher.start()
        self.addCleanup(patcher.stop)
        return AcpBridge(command=command or cmd, cwd=str(ROOT))

    def test_streams_text_and_reuses_session_per_chat(self):
        bridge = self.make()

        async def run():
            first = [e async for e in bridge.stream_prompt("a", "AutoLab 工作空间上下文 hi")]
            second = [e async for e in bridge.stream_prompt("a", "again")]
            other = [e async for e in bridge.stream_prompt("b", "other chat")]
            await bridge.close()
            return first, second, other

        first, second, other = asyncio.run(run())
        text1 = "".join(e["text"] for e in first if e["type"] == "text")
        text2 = "".join(e["text"] for e in second if e["type"] == "text")
        text3 = "".join(e["text"] for e in other if e["type"] == "text")
        self.assertIn("ctx=True", text1)
        self.assertIn("session=fake-1", text1)
        self.assertIn("ctx=False", text2)
        self.assertIn("session=fake-1", text2, "same chat keeps its ACP session")
        self.assertIn("session=fake-2", text3, "another chat gets its own session")
        self.assertEqual(first[-1]["type"], "done")
        self.assertTrue(any(e["type"] == "thought" for e in first))

    def test_permission_requests_are_rejected(self):
        bridge = self.make("permission")

        async def run():
            events = [e async for e in bridge.stream_prompt("a", "x")]
            await bridge.close()
            return events

        events = asyncio.run(run())
        self.assertTrue(any(e["type"] == "permission_denied" and e["title"] == "run shell" for e in events))
        text = "".join(e["text"] for e in events if e["type"] == "text")
        self.assertIn("deny", text)
        self.assertNotIn("allow", text)

    def test_interactive_permission_outlives_idle_timeout_and_is_answered_by_its_own_chat(self):
        bridge = self.make("permission")

        async def approve_after_delay(token):
            await asyncio.sleep(0.25)
            self.assertFalse(await bridge.decide_permission("other", token, True))
            self.assertTrue(await bridge.decide_permission("a", token, True))
            self.assertFalse(await bridge.decide_permission("a", token, True))

        async def run():
            events = []
            approval = None
            try:
                async for event in bridge.stream_prompt("a", "x", interactive_permissions=True):
                    events.append(event)
                    if event["type"] == "permission_request":
                        approval = asyncio.create_task(approve_after_delay(event["id"]))
                if approval:
                    await approval
                return events
            finally:
                await bridge.close()

        with patch("quant_inverse_system.api.acp_bridge.IDLE_TIMEOUT_S", 0.1):
            events = asyncio.run(run())
        self.assertEqual(events[-1]["type"], "done")
        self.assertTrue(any(e["type"] == "permission_request" for e in events))
        text = "".join(e["text"] for e in events if e["type"] == "text")
        self.assertIn('"optionId": "allow"', text)

    def test_quiet_interval_keeps_prompt_running_until_reply(self):
        bridge = self.make("slow")

        async def run():
            try:
                return [event async for event in bridge.stream_prompt("a", "x")]
            finally:
                await bridge.close()

        with patch("quant_inverse_system.api.acp_bridge.IDLE_TIMEOUT_S", 0.1):
            events = asyncio.run(run())
        self.assertTrue(any(event["type"] == "quiet" for event in events))
        self.assertFalse(any(event["type"] == "error" for event in events))
        self.assertEqual(events[-1]["type"], "done")

    def test_agent_crash_surfaces_as_error_and_recovers(self):
        bridge = self.make("die")

        async def run():
            crashed = [e async for e in bridge.stream_prompt("a", "x")]
            with patch.dict(os.environ, {"FAKE_ACP_MODE": "echo"}):
                recovered = [e async for e in bridge.stream_prompt("a", "y")]
            await bridge.close()
            return crashed, recovered

        crashed, recovered = asyncio.run(run())
        self.assertEqual(crashed[-1]["type"], "error")
        self.assertEqual(recovered[-1]["type"], "done")

    def test_missing_binary_is_a_friendly_error(self):
        bridge = AcpBridge(command=["definitely-not-agy-binary", "acp"], cwd=str(ROOT))
        events = collect(bridge, "a", "x")
        self.assertEqual(events[-1]["type"], "error")
        self.assertIn("找不到", events[-1]["message"])
        self.assertFalse(bridge.status()["binary_found"])


@unittest.skipUnless(CLIENT_AVAILABLE, "fastapi TestClient (httpx) not installed")
class WorkspaceRouteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.env = patch.dict(
            os.environ,
            {
                "QIS_DB_PATH": os.path.join(cls.tmp.name, "routes.db"),
                "AUTOLAB_ACP_COMMAND": "%s %s" % (sys.executable, FAKE_AGENT),
                "FAKE_ACP_MODE": "echo",
            },
        )
        cls.env.start()
        cls.app = create_app()
        cls.client = TestClient(cls.app)
        cls.client.__enter__()

    @classmethod
    def tearDownClass(cls):
        cls.client.__exit__(None, None, None)
        cls.env.stop()
        cls.tmp.cleanup()

    def test_page_is_served(self):
        res = self.client.get("/workspace")
        self.assertEqual(res.status_code, 200)
        self.assertIn("AutoLab 工作空间", res.text)
        self.assertEqual(self.client.get("/assets/workspace.js").status_code, 200)

    def test_end_to_end_round_through_http(self):
        created = self.client.post("/workspace/sessions", json={"seed": 5}).json()
        task_id = created["task_id"]
        trace = self.client.get("/workspace/tasks/%s/trace" % task_id).json()
        first = trace["rounds"][1]
        self.assertEqual(len(first["candidates"]), 4)

        draft = self.client.post("/workspace/tasks/%s/reveal-observations" % task_id, json={}).json()
        self.assertTrue(draft["real_data"])
        self.assertEqual(len(draft["observations"]), 4)
        self.assertEqual(len(self.client.get("/tasks/%s/open-proposals" % task_id).json()["proposals"]), 4)

        # The browser records measured values through the shared observation endpoint.
        self.assertEqual(self.client.post("/tasks/%s/observations" % task_id, json=draft["observations"]).status_code, 200)
        proposed = self.client.post("/workspace/tasks/%s/proposals" % task_id).json()
        trace = self.client.get("/workspace/tasks/%s/trace" % task_id).json()
        self.assertEqual(trace["rounds"][1]["state"], "completed")
        if proposed["proposals"]:
            self.assertEqual(trace["rounds"][-1]["iteration_index"], 2)
        else:
            self.assertEqual(trace["status"], "succeeded")

        missing = self.client.get("/workspace/tasks/nope/trace")
        self.assertEqual(missing.status_code, 404)

    def test_cases_endpoint_and_case_selection(self):
        res = self.client.get("/workspace/cases")
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertEqual(body["featured_case_id"], "crossed_barrel")
        self.assertEqual([c["case_id"] for c in body["cases"]], ["crossed_barrel", "olympus_hplc", "p3ht_cnt", "concrete_c50"])

        created = self.client.post("/workspace/sessions", json={"case_id": "crossed_barrel", "seed": 7})
        self.assertEqual(created.status_code, 200)
        self.assertEqual(created.json()["case_id"], "crossed_barrel")
        self.assertEqual(created.json()["unit"], "J")

        bad = self.client.post("/workspace/sessions", json={"case_id": "nonexistent"})
        self.assertEqual(bad.status_code, 400)

    def test_chat_streams_sse_with_context_event_first(self):
        task_id = self.client.post("/workspace/sessions", json={"seed": 9}).json()["task_id"]
        trace = self.client.get("/workspace/tasks/%s/trace" % task_id).json()
        candidate = trace["rounds"][1]["candidates"][2]["proposal_id"]
        with self.client.stream(
            "POST",
            "/workspace/chat",
            json={"task_id": task_id, "chat_id": "t1", "round_index": 1, "candidate_id": candidate, "message": "why?"},
        ) as res:
            self.assertEqual(res.status_code, 200)
            self.assertTrue(res.headers["content-type"].startswith("text/event-stream"))
            events = [json.loads(line[5:]) for line in res.iter_lines() if line.startswith("data:")]
        self.assertEqual(events[0]["type"], "context")
        self.assertEqual(events[0]["candidate_id"], candidate)
        self.assertIn("用户当前选中候选", events[0]["text"])
        text = "".join(e.get("text", "") for e in events if e["type"] == "text")
        self.assertIn("ctx=True", text)
        self.assertEqual(events[-1]["type"], "done")

    def test_chat_history_survives_a_fresh_app(self):
        task = self.client.post("/workspace/sessions", json={"seed": 27}).json()["task_id"]
        payload = {"task_id": task, "chat_id": "persisted-chat", "message": "原来的问题？"}
        response = self.client.post("/workspace/chat", json=payload)
        self.assertIn('"type": "done"', response.text)
        with TestClient(create_app()) as fresh:
            items = fresh.get("/workspace/chat/history", params={"task_id": task}).json()["chats"]
            self.assertIn({"chat_id": "persisted-chat", "title": "原来的问题？"}, items)
            path = "/workspace/chat/history/persisted-chat"
            self.assertEqual(fresh.get(path, params={"task_id": "unrelated"}).status_code, 404)
            restored = fresh.get(path, params={"task_id": task})
            self.assertEqual(restored.json()["messages"], [
                {"role": "user", "text": "原来的问题？"},
                {"role": "assistant", "text": "历史回答"},
            ])
            continued = fresh.post("/workspace/chat", json={**payload, "message": "继续上段聊天"})
            self.assertIn('"type": "done"', continued.text)

    def test_chat_validates_input_and_is_local_only(self):
        self.assertEqual(self.client.post("/workspace/chat", json={"task_id": "x", "message": "  "}).status_code, 400)
        self.assertEqual(self.client.post("/workspace/chat", json={"task_id": "nope", "message": "hi"}).status_code, 404)
        remote = TestClient(self.app, client=("203.0.113.9", 5000))
        self.assertEqual(remote.post("/workspace/chat", json={"task_id": "x", "message": "hi"}).status_code, 403)
        self.assertEqual(remote.post("/workspace/chat/warmup", json={}).status_code, 403)


if __name__ == "__main__":
    unittest.main()
