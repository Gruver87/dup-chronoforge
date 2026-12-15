"""Wave8: budget exhausted, strict cassette schema, repro env, exit sync, gaps."""

from __future__ import annotations

import re
import tempfile
import unittest
from pathlib import Path

from chronoforge import __version__
from chronoforge.cassette import validate_cassette_data, validate_cassette_file
from chronoforge.contracts import GAPS
from chronoforge.exit_codes import BUDGET_EXHAUSTED, SCHEMA_MISMATCH, TABLE
from chronoforge.explore import explore_seeds
from chronoforge.mcp_server import _TOOLS, _err, _handle

ROOT = Path(__file__).resolve().parents[1]


class TestBudgetExhausted(unittest.TestCase):
    def test_no_bug_exhausts(self) -> None:
        rep = explore_seeds(base_seed=1, budget_steps=3, buggy_double_send=False)
        self.assertTrue(rep["budget_exhausted"])
        self.assertEqual(rep["status"], "incomplete")
        self.assertEqual(rep["event"]["event"], "budget_exhausted")


class TestCassetteStrict(unittest.TestCase):
    def test_strict_schema_fails(self) -> None:
        data = {
            "schema": "dup.chronoforge.cassette/1",
            "schema_version": 99,
            "entries": {"a" * 64: {"kind": "llm", "request": {}, "response": 1}},
        }
        soft = validate_cassette_data(data, strict_schema=False)
        hard = validate_cassette_data(data, strict_schema=True)
        self.assertEqual(soft, [])  # structural ok; warning only
        self.assertTrue(any("schema_version" in i for i in hard))

    def test_file_strict(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "c.json"
            p.write_text(
                '{"schema":"dup.chronoforge.cassette/1","schema_version":99,'
                '"entries":{"' + ("b" * 64) + '":{"kind":"t","request":{},"response":null}}}',
                encoding="utf-8",
            )
            rep = validate_cassette_file(p, strict_schema=True)
            self.assertFalse(rep["ok"])


class TestMcpVersionAndErrors(unittest.TestCase):
    def test_version_tool(self) -> None:
        from chronoforge.mcp_server import _TOOLS_FULL

        self.assertIn("chronoforge_version", {t["name"] for t in _TOOLS_FULL})
        self.assertNotIn("chronoforge_version", {t["name"] for t in _TOOLS})
        body = __import__("json").loads(_handle("chronoforge_version", {})["content"][0]["text"])
        self.assertEqual(body["version"], __version__)
        self.assertIs(body["ready"], False)

    def test_err_shape(self) -> None:
        res = _err("boom", exit_code=60, code="USAGE_CONFIG", hint="fix flags")
        body = __import__("json").loads(res["content"][0]["text"])
        self.assertFalse(body["ok"])
        self.assertEqual(body["code"], "USAGE_CONFIG")
        self.assertEqual(body["message"], "boom")
        self.assertIn("hint", body)


class TestGapsAndExitSync(unittest.TestCase):
    def test_gaps_schema(self) -> None:
        for g in GAPS:
            self.assertIn("id", g)
            self.assertIn("since", g)
            self.assertIn("fixed_in", g)
            self.assertIn("summary", g)

    def test_exit_codes_md_sync(self) -> None:
        text = (ROOT / "docs" / "EXIT_CODES.md").read_text(encoding="utf-8")
        md_codes = {int(m.group(1)) for m in re.finditer(r"^\|\s*(\d+)\s*\|", text, re.M)}
        self.assertTrue(md_codes)
        self.assertTrue(set(TABLE.keys()).issubset(md_codes) or md_codes.issubset(set(TABLE.keys())))
        # every TABLE code must appear in the doc
        missing = set(TABLE.keys()) - md_codes
        self.assertEqual(missing, set(), f"EXIT_CODES.md missing codes: {missing}")
        self.assertIn(BUDGET_EXHAUSTED, TABLE)
        self.assertIn(SCHEMA_MISMATCH, TABLE)

    def test_version_pins(self) -> None:
        self.assertGreaterEqual(tuple(int(p) for p in __version__.split(".")), (0, 1, 8))
        self.assertIn(__version__, (ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        self.assertIn(__version__, (ROOT / "server.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
