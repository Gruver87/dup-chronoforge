"""Wave11: pins, failpoints, plan, nextstep, emit-script, replay_contract."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from chronoforge import __version__
from chronoforge.bundle import verify_bundle, write_bundle
from chronoforge.cases import register_case
from chronoforge.contracts import GAPS
from chronoforge.exit_codes import PIN_VIOLATION, PLAN_ONLY, REPLAY_DRIFT, TABLE
from chronoforge.failpoints import FailpointRegistry, failpoint_decision
from chronoforge.harness import check_run, run_inbox_agent
from chronoforge.mcp_server import _handle
from chronoforge.nextstep import next_steps
from chronoforge.pins import check_all_pins, pin_case
from chronoforge.plan import build_explore_plan
from chronoforge.repro import emit_repro_script, repro_bundle

ROOT = Path(__file__).resolve().parents[1]


class TestVersion(unittest.TestCase):
    def test_version_at_least_0111(self) -> None:
        parts = [int(x) for x in __version__.split(".")]
        self.assertGreaterEqual(parts, [0, 1, 11])


class TestFailpoints(unittest.TestCase):
    def test_deterministic(self) -> None:
        a = failpoint_decision(seed=7, name="disk.write", call_index=0, p=0.5)
        b = failpoint_decision(seed=7, name="disk.write", call_index=0, p=0.5)
        self.assertEqual(a, b)
        reg = FailpointRegistry(seed=99)
        f1 = reg.check("net.drop", p=0.3)
        f2 = FailpointRegistry(seed=99).check("net.drop", p=0.3)
        self.assertEqual(f1, f2)
        self.assertEqual(len(reg.log), 1)


class TestPins(unittest.TestCase):
    def test_pin_and_check(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            reg = Path(td)
            rec = register_case(
                seed=42,
                buggy=True,
                trace_hash="x",
                out="runs/x",
                registry=reg,
            )
            pin = pin_case(rec["case_id"], expect="fail", registry=reg)
            self.assertEqual(pin["expect"], "fail")
            report = check_all_pins(registry=reg)
            self.assertTrue(report["ok"])
            self.assertEqual(report["violations"], 0)


class TestPlanNextstep(unittest.TestCase):
    def test_plan(self) -> None:
        plan = build_explore_plan(seed_start=0, budget_steps=100)
        self.assertEqual(plan["schema"], "dup.chronoforge.plan/1")
        self.assertIs(plan["ready"], False)

    def test_next_steps_coverage(self) -> None:
        for code in TABLE:
            steps = next_steps(code)
            self.assertTrue(steps, f"empty next_steps for {code}")
            self.assertLessEqual(len(steps), 3)

    def test_mcp_run_dry_run(self) -> None:
        res = _handle("chronoforge_run", {"dry_run": True, "seed": "1", "out": "runs/plan"})
        body = json.loads(res["content"][0]["text"])
        self.assertEqual(body["exit_code"], PLAN_ONLY)
        self.assertEqual(body["kind"], "run")
        self.assertIs(body["ready"], False)


class TestReproScript(unittest.TestCase):
    def test_emit_script(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "run"
            r = run_inbox_agent(seed=3)
            write_bundle(out, seed=3, result=r, check=check_run(r))
            payload, _code = repro_bundle(out, dry_run=True, emit_script=True)
            self.assertIn("chronoforge repro", payload["script"])
            self.assertIn("chronoforge repro", emit_repro_script(out))


class TestReplayContract(unittest.TestCase):
    def test_bundle_stamps_version(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "run"
            r = run_inbox_agent(seed=5)
            write_bundle(out, seed=5, result=r, check=check_run(r))
            bun = json.loads((out / "bundle.json").read_text(encoding="utf-8"))
            self.assertEqual(bun["replay_contract_version"], 1)
            ver = verify_bundle(bun)
            self.assertTrue(ver["ok"])
            legacy = dict(bun)
            del legacy["replay_contract_version"]
            soft = verify_bundle(legacy)
            self.assertTrue(soft["ok"])
            self.assertTrue(any("replay_contract" in w for w in soft["warnings"]))

    def test_exit_codes(self) -> None:
        self.assertIn(PIN_VIOLATION, TABLE)
        self.assertIn(PLAN_ONLY, TABLE)
        self.assertIn(REPLAY_DRIFT, TABLE)
        text = (ROOT / "docs" / "EXIT_CODES.md").read_text(encoding="utf-8")
        for code in (PIN_VIOLATION, PLAN_ONLY):
            self.assertIn(str(code), text)


class TestGaps(unittest.TestCase):
    def test_closed(self) -> None:
        by_id = {g["id"]: g for g in GAPS}
        self.assertEqual(by_id["replay_contract_v1"]["fixed_in"], "0.1.11")
        self.assertEqual(by_id["case_pins"]["fixed_in"], "0.1.11")
        self.assertEqual(by_id["failpoints_buggify"]["fixed_in"], "0.1.11")
        # elle lite closed in 0.1.12; cas-register lite landed in 0.1.14 (DSG still LATER)
        self.assertEqual(by_id["elle_history_checker"]["fixed_in"], "0.1.12")
        self.assertEqual(by_id["elle_full_models"]["fixed_in"], "0.1.15")
        self.assertEqual(by_id["elle_full_models"].get("status"), "lite")


if __name__ == "__main__":
    unittest.main()
