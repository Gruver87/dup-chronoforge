"""Wave12: failure_id, history-check, fork-lite, cassette redaction, case_check MCP."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from chronoforge import __version__
from chronoforge.cassette import Cassette, redact_cassette_entries
from chronoforge.contracts import GAPS
from chronoforge.exit_codes import FORK_INVALID, HISTORY_ANOMALY, TABLE
from chronoforge.failure import make_failure_id, make_shrink_hash
from chronoforge.fork import build_fork_plan, fork_from_run
from chronoforge.harness import shrink_failing_inbox
from chronoforge.history_check import check_history
from chronoforge.mcp_server import _TOOLS, _handle
from chronoforge.nextstep import next_steps

ROOT = Path(__file__).resolve().parents[1]


class TestVersion(unittest.TestCase):
    def test_version_current(self) -> None:
        self.assertEqual(__version__, "0.1.15")


class TestFailureId(unittest.TestCase):
    def test_stable(self) -> None:
        a = make_failure_id(invariant="no_double_send", witness={"x": 1}, buggy=True)
        b = make_failure_id(invariant="no_double_send", witness={"x": 1}, buggy=True)
        self.assertEqual(a, b)
        report = shrink_failing_inbox(seed=7, by="send", verify=True)
        self.assertIn("failure_id", report)
        self.assertIn("shrink_hash", report)
        self.assertEqual(report["shrink_hash"], make_shrink_hash(report))


class TestHistory(unittest.TestCase):
    def test_ryw_anomaly(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "h.json"
            p.write_text(
                json.dumps(
                    {
                        "model": "rw-register",
                        "ops": [
                            {"op": "write", "key": "k", "value": 1},
                            {"op": "read", "key": "k", "value": 2},
                        ],
                    }
                ),
                encoding="utf-8",
            )
            r = check_history(p)
            self.assertFalse(r["ok"])
            self.assertTrue(r["anomalies"])
            self.assertIs(r["ready"], False)

    def test_vacuous(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "h.json"
            p.write_text(json.dumps({"model": "list-append", "ops": []}), encoding="utf-8")
            r = check_history(p)
            self.assertTrue(r["vacuous"])


class TestFork(unittest.TestCase):
    def test_plan_and_invalid(self) -> None:
        plan = build_fork_plan(choices=[{"kind": "run", "value": 1}], at=1, choose=9)
        self.assertTrue(plan["ok"])
        bad = build_fork_plan(choices=[], at=3, choose=1)
        self.assertFalse(bad["ok"])
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "choices.json").write_text(
                json.dumps({"choices": [{"kind": "a", "value": 1}, {"kind": "b", "value": 2}]}),
                encoding="utf-8",
            )
            out = fork_from_run(root, at=1, choose="alt")
            self.assertTrue(out["ok"])
            self.assertTrue(Path(out["written"]).is_file())


class TestCassetteRedact(unittest.TestCase):
    def test_redact_keys(self) -> None:
        entries = {
            "abcd1234ef": {
                "kind": "llm",
                "request": {"prompt": "hi", "api_key": "SECRET"},
                "response": {"text": "ok", "token": "T"},
            }
        }
        red, keys = redact_cassette_entries(entries)
        self.assertIn("api_key", keys)
        self.assertEqual(red["abcd1234ef"]["request"]["api_key"], "<redacted>")
        cas = Cassette(mode="record")
        cas._entries = entries
        with tempfile.TemporaryDirectory() as td:
            path = cas.save(Path(td) / "c.json")
            data = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(data["redaction_version"], 1)
            blob = path.read_text(encoding="utf-8")
            self.assertNotIn("SECRET", blob)


class TestMcpCaseCheck(unittest.TestCase):
    def test_tool_listed(self) -> None:
        # case_check remains as handler; default MCP surface is 5 product tools
        from chronoforge.mcp_server import _TOOLS_FULL

        self.assertIn("chronoforge_case_check", {t["name"] for t in _TOOLS_FULL})
        self.assertNotIn("chronoforge_case_check", {t["name"] for t in _TOOLS})

    def test_call(self) -> None:
        res = _handle("chronoforge_case_check", {})
        body = json.loads(res["content"][0]["text"])
        self.assertIs(body["ready"], False)
        self.assertIn("results", body)


class TestExitDocs(unittest.TestCase):
    def test_codes(self) -> None:
        self.assertIn(HISTORY_ANOMALY, TABLE)
        self.assertIn(FORK_INVALID, TABLE)
        text = (ROOT / "docs" / "EXIT_CODES.md").read_text(encoding="utf-8")
        self.assertIn("46", text)
        self.assertIn("47", text)
        for code in (HISTORY_ANOMALY, FORK_INVALID):
            self.assertTrue(next_steps(code))


class TestGaps(unittest.TestCase):
    def test_closed(self) -> None:
        by_id = {g["id"]: g for g in GAPS}
        self.assertEqual(by_id["failure_id_triage"]["fixed_in"], "0.1.12")
        self.assertEqual(by_id["cassette_key_redaction"]["fixed_in"], "0.1.12")
        self.assertEqual(by_id["elle_history_checker"]["fixed_in"], "0.1.12")
        self.assertEqual(by_id["fork_multiverse"]["fixed_in"], "0.1.12")
        self.assertEqual(by_id["elle_full_models"]["fixed_in"], "0.1.15")
        self.assertEqual(by_id["elle_full_models"].get("status"), "lite")


if __name__ == "__main__":
    unittest.main()
