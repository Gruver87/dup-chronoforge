"""Wave13 — envelope, fork caps, coverage, quickstart, MCP contract."""

from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path

from chronoforge import __version__
from chronoforge.cli import main as cli_main
from chronoforge.contracts import gap_status_rows, honesty_payload
from chronoforge.envelope import capture_envelope, compare_envelopes, envelope_hash
from chronoforge.exit_codes import CAP_EXCEEDED, NO_COUNTEREXAMPLE
from chronoforge.fork import build_fork_plan
from chronoforge.history_check import history_coverage
from chronoforge.mcp_server import _TOOLS


class Wave13EnvelopeTests(unittest.TestCase):
    def test_envelope_hash_stable(self) -> None:
        a = capture_envelope(cwd=".")
        b = dict(a)
        self.assertEqual(a["envelope_hash"], envelope_hash(b))
        self.assertTrue(compare_envelopes(a, a)["hard_match"])

    def test_envelope_in_doctor(self) -> None:
        from chronoforge.guard import doctor_determinism

        d = doctor_determinism()
        self.assertIn("envelope_hash", d)
        self.assertEqual(d.get("ready"), False)


class Wave13CapsTests(unittest.TestCase):
    def test_fork_cap_depth(self) -> None:
        plan = build_fork_plan(choices=[{"i": 0}] * 10, at=5, choose="x", max_depth=2)
        self.assertFalse(plan["ok"])
        self.assertEqual(plan["code"], "fork_cap_depth")

    def test_fork_cap_branches(self) -> None:
        plan = build_fork_plan(
            choices=[{"i": 0}],
            at=0,
            choose="x",
            max_branches=2,
            branch_index=2,
        )
        self.assertFalse(plan["ok"])
        self.assertEqual(plan["code"], "fork_cap_branches")


class Wave13CoverageHonestyTests(unittest.TestCase):
    def test_history_coverage(self) -> None:
        cov = history_coverage()
        self.assertIn("list-append", cov["implemented_lite"])
        self.assertIn("cas-register", cov["absent"])
        self.assertFalse(cov["ready"])

    def test_gap_table(self) -> None:
        rows = {r["id"]: r for r in gap_status_rows()}
        self.assertEqual(rows["varied_env_envelope"]["status"], "lite")
        self.assertEqual(rows["multiverse_caps"]["status"], "lite")
        self.assertIsNone(rows["hypervisor"]["fixed_in"])
        payload = honesty_payload()
        self.assertFalse(payload["ready"])
        self.assertIn("gap_table", payload)

    def test_version(self) -> None:
        self.assertEqual(__version__, "0.1.13")


class Wave13QuickstartTests(unittest.TestCase):
    def test_quickstart_cli(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "demo"
            code = cli_main(["quickstart", "--out", str(out)])
            self.assertEqual(code, NO_COUNTEREXAMPLE)
            self.assertTrue((out / "bundle.json").is_file())
            bun = json.loads((out / "bundle.json").read_text(encoding="utf-8"))
            self.assertIn("envelope_hash", bun)


class Wave13McpContractTests(unittest.TestCase):
    def test_tools_list_stable_names(self) -> None:
        names = sorted(t["name"] for t in _TOOLS)
        # Additive-only contract for 0.1.x — these must remain.
        required = {
            "chronoforge_run",
            "chronoforge_shrink_verify",
            "chronoforge_verify_bundle",
            "chronoforge_doctor",
            "chronoforge_honesty",
            "chronoforge_version",
            "chronoforge_repro",
            "chronoforge_case_check",
        }
        self.assertTrue(required.issubset(set(names)), msg=names)


if __name__ == "__main__":
    unittest.main()
