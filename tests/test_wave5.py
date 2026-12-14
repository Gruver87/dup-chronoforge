"""Wave5: MCP stdio surface, path policy, ready=false."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from chronoforge import __version__
from chronoforge.mcp_server import _TOOLS, _handle, _safe_path, selftest

ROOT = Path(__file__).resolve().parents[1]


class TestMcpPackaging(unittest.TestCase):
    def test_files(self) -> None:
        for rel in (
            "server.json",
            "glama.json",
            "docs/MCP.md",
            "docs/GLAMA.md",
            "scripts/mcp_server.py",
            "src/chronoforge/mcp_server.py",
        ):
            self.assertTrue((ROOT / rel).is_file(), rel)

    def test_version_semver(self) -> None:
        parts = __version__.split(".")
        self.assertGreaterEqual(tuple(int(p) for p in parts), (0, 1, 5))

    def test_tool_names(self) -> None:
        names = {t["name"] for t in _TOOLS}
        self.assertEqual(
            names,
            {
                "chronoforge_run",
                "chronoforge_shrink_verify",
                "chronoforge_verify_bundle",
                "chronoforge_doctor",
                "chronoforge_honesty",
                "chronoforge_honesty_ledger",
                "chronoforge_version",
                "chronoforge_repro",
                "chronoforge_case_check",
            },
        )


class TestMcpPolicy(unittest.TestCase):
    def test_reject_traversal(self) -> None:
        with self.assertRaises(ValueError):
            _safe_path("../etc/passwd", field="path")

    def test_honesty_ready_false(self) -> None:
        res = _handle("chronoforge_honesty", {"lang": "en"})
        body = json.loads(res["content"][0]["text"])
        self.assertIs(body["ready"], False)
        self.assertEqual(body["tool"], "chronoforge_honesty")

    def test_run_verify_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            out = str(Path(td) / "run")
            # relative-looking path under temp: use Path name only via chdir? absolute OK without ..
            res = _handle("chronoforge_run", {"seed": "42", "out": out, "steps": 40})
            body = json.loads(res["content"][0]["text"])
            self.assertIs(body["ready"], False)
            self.assertTrue(Path(body["bundle"]).is_file())
            v = _handle("chronoforge_verify_bundle", {"path": body["bundle"]})
            vbody = json.loads(v["content"][0]["text"])
            self.assertIs(vbody["ready"], False)

    def test_shrink_verify_payload(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            out = str(Path(td) / "min.json")
            res = _handle(
                "chronoforge_shrink_verify",
                {"seed": "7", "by": "send", "verify": True, "out": out},
            )
            body = json.loads(res["content"][0]["text"])
            self.assertIs(body["ready"], False)
            self.assertIn("verified", body)

    def test_selftest(self) -> None:
        self.assertEqual(selftest(), 0)


if __name__ == "__main__":
    unittest.main()
