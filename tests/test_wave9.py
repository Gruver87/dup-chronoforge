"""Wave9: MCP chronoforge_repro + dry_run + blackbox_ref refuse."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from chronoforge import __version__
from chronoforge.harness import check_run, run_inbox_agent
from chronoforge.bundle import write_bundle
from chronoforge.mcp_server import _TOOLS, _handle
from chronoforge.repro import repro_bundle

ROOT = Path(__file__).resolve().parents[1]


class TestReproMcp(unittest.TestCase):
    def test_tool_listed(self) -> None:
        self.assertIn("chronoforge_repro", {t["name"] for t in _TOOLS})

    def test_version_at_least_019(self) -> None:
        # Wave9 introduced repro; later waves bump version
        parts = [int(x) for x in __version__.split(".")]
        self.assertGreaterEqual(parts, [0, 1, 9])

    def test_blackbox_ref_alone(self) -> None:
        res = _handle("chronoforge_repro", {"blackbox_ref": "bb://sess/1"})
        self.assertTrue(res.get("isError"))
        body = json.loads(res["content"][0]["text"])
        self.assertEqual(body["code"], "blackbox_ref_unresolved")

    def test_dry_run_and_repro(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "run"
            r = run_inbox_agent(seed=42, buggy_double_send=False)
            c = check_run(r)
            write_bundle(out, seed=42, result=r, check=c)
            dry = _handle(
                "chronoforge_repro",
                {"path": str(out), "dry_run": True, "emit_env": True},
            )
            dbody = json.loads(dry["content"][0]["text"])
            self.assertTrue(dbody["dry_run"])
            self.assertIs(dbody["ready"], False)
            self.assertIn("env", dbody)

            live = _handle("chronoforge_repro", {"path": str(out), "repeat": 2})
            lbody = json.loads(live["content"][0]["text"])
            self.assertTrue(lbody["same_trace_hash"])
            self.assertTrue(lbody["stable"])
            self.assertEqual(lbody["repeats"], 2)

    def test_path_reject(self) -> None:
        res = _handle("chronoforge_repro", {"path": "../secrets"})
        self.assertTrue(res.get("isError"))
        body = json.loads(res["content"][0]["text"])
        self.assertEqual(body["code"], "path_rejected")

    def test_shared_repro(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "run"
            r = run_inbox_agent(seed=1)
            write_bundle(out, seed=1, result=r, check=check_run(r))
            payload, code = repro_bundle(out, emit_env=True)
            self.assertIs(payload["ready"], False)
            self.assertIn("env", payload)
            self.assertIn(code, (0, 10, 31))


class TestBridgeDoc(unittest.TestCase):
    def test_docs(self) -> None:
        self.assertTrue((ROOT / "docs" / "BLACKBOX_BRIDGE.md").is_file())
        self.assertTrue((ROOT / "examples" / "cursor-mcp.dup-labs.example.json").is_file())


if __name__ == "__main__":
    unittest.main()
