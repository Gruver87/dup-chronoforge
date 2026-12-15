"""TDQS hygiene — Glama scores tools/list quality for the 5 product MCP tools."""

from __future__ import annotations

import unittest

from chronoforge.mcp_server import _CORE_TOOL_NAMES, _TOOLS, _TOOLS_FULL

_ANNOTATION_KEYS = {
    "readOnlyHint",
    "destructiveHint",
    "idempotentHint",
    "openWorldHint",
    "title",
}


class TestMcpTdqs(unittest.TestCase):
    def test_default_surface_is_five(self) -> None:
        self.assertEqual(len(_TOOLS), 5)
        self.assertEqual({t["name"] for t in _TOOLS}, set(_CORE_TOOL_NAMES))
        # Full catalog still exists for handlers / advanced profile
        self.assertGreaterEqual(len(_TOOLS_FULL), 5)

    def test_every_core_tool_has_tdqs_fields(self) -> None:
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
