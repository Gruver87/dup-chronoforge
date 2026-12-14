"""TDQS hygiene — Glama scores tools/list quality, not runtime PASS."""

from __future__ import annotations

import unittest

from chronoforge.mcp_server import _TOOLS

_ANNOTATION_KEYS = {
    "readOnlyHint",
    "destructiveHint",
    "idempotentHint",
    "openWorldHint",
    "title",
}


class TestMcpTdqs(unittest.TestCase):
    def test_every_tool_has_tdqs_fields(self) -> None:
        self.assertGreaterEqual(len(_TOOLS), 9)
        names = {t["name"] for t in _TOOLS}
        for expected in (
            "chronoforge_run",
            "chronoforge_shrink_verify",
            "chronoforge_verify_bundle",
            "chronoforge_doctor",
            "chronoforge_honesty",
            "chronoforge_version",
            "chronoforge_repro",
            "chronoforge_honesty_ledger",
            "chronoforge_case_check",
        ):
            self.assertIn(expected, names)

        for tool in _TOOLS:
            name = tool["name"]
            self.assertTrue(tool.get("title"), name)
            desc = tool.get("description") or ""
            self.assertGreaterEqual(len(desc), 140, name)
            low = desc.lower()
            self.assertTrue("use " in low or "Use " in desc, name)
            self.assertTrue("not " in low, name)
            ann = tool.get("annotations") or {}
            self.assertTrue(_ANNOTATION_KEYS <= set(ann.keys()), name)
            schema = tool.get("inputSchema") or {}
            self.assertEqual(schema.get("type"), "object", name)
            for pname, pschema in (schema.get("properties") or {}).items():
                self.assertIsInstance(pschema, dict, f"{name}.{pname}")
                self.assertTrue(pschema.get("description"), f"{name}.{pname}")


if __name__ == "__main__":
    unittest.main()
