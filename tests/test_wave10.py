"""Wave10: case_id registry, ledger, import-blackbox, bridge version, no blackbox_* tools."""

from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path

from chronoforge import __version__
from chronoforge.blackbox_import import BRIDGE_CONTRACT_VERSION, import_blackbox
from chronoforge.bundle import write_bundle
from chronoforge.cases import load_case, register_case
from chronoforge.contracts import GAPS
from chronoforge.guard import doctor_determinism
from chronoforge.harness import check_run, run_inbox_agent
from chronoforge.ledger import append_event, read_ledger
from chronoforge.mcp_server import _TOOLS, _handle
from chronoforge.repro import emit_env_snapshot

ROOT = Path(__file__).resolve().parents[1]


class TestVersion(unittest.TestCase):
    def test_version_at_least_0110(self) -> None:
        parts = [int(x) for x in __version__.split(".")]
        self.assertGreaterEqual(parts, [0, 1, 10])


class TestCaseRegistry(unittest.TestCase):
    def test_register_and_load(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            reg = Path(td) / "cases"
            rec = register_case(
                seed=7,
                buggy=True,
                trace_hash="abc",
                out="runs/x",
                registry=reg,
            )
            self.assertEqual(rec["schema"], "dup.chronoforge.case/1")
            self.assertIs(rec["ready"], False)
            loaded = load_case(rec["case_id"], registry=reg)
            self.assertEqual(loaded["out"], "runs/x")


class TestLedger(unittest.TestCase):
    def test_append_read(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            sid = "sessdeadbeef"
            append_event(sid, tool="chronoforge_run", claim="obs", evidence_ref="c1", root=root)
            data = read_ledger(sid, root=root)
            self.assertEqual(data["count"], 1)
            self.assertIs(data["ready"], False)


class TestImportBlackbox(unittest.TestCase):
    def test_missing_artifact(self) -> None:
        r = import_blackbox(artifact=None)
        self.assertFalse(r["ok"])
        self.assertEqual(r["code"], "blackbox_ref_unresolved")

    def test_path_traversal(self) -> None:
        r = import_blackbox(artifact="../secrets.json")
        self.assertFalse(r["ok"])
        self.assertEqual(r["code"], "path_rejected")

    def test_dry_run_and_commit(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            art = Path(td) / "rec.json"
            art.write_text('{"session":"demo","events":[]}\n', encoding="utf-8")
            out = Path(td) / "imported"
            dry = import_blackbox(artifact=art, ref="bb://1", out=out, commit=False)
            self.assertTrue(dry["ok"])
            self.assertTrue(dry["dry_run"])
            self.assertEqual(dry["bridge_contract_version"], BRIDGE_CONTRACT_VERSION)
            self.assertFalse(out.exists())
            live = import_blackbox(artifact=art, ref="bb://1", out=out, commit=True)
            self.assertTrue(live["ok"])
            self.assertFalse(live["dry_run"])
            self.assertTrue((out / "BLACKBOX_IMPORT.json").is_file())


class TestEmitEnvRedaction(unittest.TestCase):
    def test_redacted_names_only(self) -> None:
        os.environ["CHRONOFORGE_TEST_API_KEY"] = "should-never-appear"
        try:
            snap = emit_env_snapshot()
            self.assertIn("redacted", snap)
            self.assertIn("CHRONOFORGE_TEST_API_KEY", snap["redacted"])
            blob = json.dumps(snap)
            self.assertNotIn("should-never-appear", blob)
        finally:
            del os.environ["CHRONOFORGE_TEST_API_KEY"]


class TestDoctorBridge(unittest.TestCase):
    def test_bridge_contract(self) -> None:
        d = doctor_determinism()
        self.assertEqual(d["blackbox_bridge"]["bridge_contract_version"], 1)
        self.assertIs(d["blackbox_bridge"]["merge_tools"], False)


class TestMcpWave10(unittest.TestCase):
    def test_no_blackbox_tools(self) -> None:
        from chronoforge.mcp_server import _TOOLS_FULL

        names = {t["name"] for t in _TOOLS}
        full = {t["name"] for t in _TOOLS_FULL}
        self.assertTrue(all(not n.startswith("blackbox_") for n in full))
        self.assertIn("chronoforge_honesty_ledger", full)
        self.assertNotIn("chronoforge_honesty_ledger", names)
        self.assertIn("chronoforge_repro", names)

    def test_run_registers_case(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            out = str(Path(td) / "run")
            # register into cwd-relative .chronoforge — use isolated cwd via out only;
            # case file lands in process cwd; assert case_id present
            res = _handle("chronoforge_run", {"seed": "3", "out": out, "steps": 40})
            body = json.loads(res["content"][0]["text"])
            self.assertIs(body["ready"], False)
            self.assertIn("case_id", body)
            self.assertEqual(body.get("egress", {}).get("mode"), "none")

    def test_ledger_tool(self) -> None:
        from chronoforge.ledger import default_sessions_root

        sid = "wave10ledgersmoke"
        append_event(sid, tool="t", claim="c", evidence_ref="e")
        res = _handle("chronoforge_honesty_ledger", {"session_id": sid})
        body = json.loads(res["content"][0]["text"])
        self.assertGreaterEqual(body["count"], 1)
        self.assertIs(body["ready"], False)
        p = default_sessions_root() / f"{sid}.jsonl"
        if p.is_file():
            p.unlink()

    def test_repro_by_case_id(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "run"
            r = run_inbox_agent(seed=11, buggy_double_send=False)
            c = check_run(r)
            write_bundle(out, seed=11, result=r, check=c)
            rec = register_case(
                seed=11,
                buggy=False,
                trace_hash=r.get("trace_hash"),
                out=str(out),
            )
            res = _handle(
                "chronoforge_repro",
                {"case_id": rec["case_id"], "dry_run": True},
            )
            body = json.loads(res["content"][0]["text"])
            self.assertTrue(body.get("dry_run"))
            self.assertEqual(body.get("case_id"), rec["case_id"])


class TestGaps(unittest.TestCase):
    def test_closed_wave10(self) -> None:
        by_id = {g["id"]: g for g in GAPS}
        self.assertEqual(by_id["blackbox_import_cli"]["fixed_in"], "0.1.10")
        self.assertEqual(by_id["case_id_registry"]["fixed_in"], "0.1.10")
        self.assertEqual(by_id["honesty_session_ledger"]["fixed_in"], "0.1.10")

    def test_docs(self) -> None:
        self.assertTrue((ROOT / "docs" / "TROUBLESHOOTING.md").is_file())
        text = (ROOT / "docs" / "BLACKBOX_BRIDGE.md").read_text(encoding="utf-8")
        self.assertIn("bridge_contract_version", text)
        self.assertIn("import-blackbox", text)


if __name__ == "__main__":
    unittest.main()
