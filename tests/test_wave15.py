"""Wave15 — DSG-G0, torn, failpoint DSL, secret scan, controls, glossary."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from chronoforge import __version__
from chronoforge.cli import main as cli_main
from chronoforge.contracts import gap_status_rows
from chronoforge.controls import run_controls
from chronoforge.disk_sim import run_crash_reopen_scenario
from chronoforge.dsg_lite import check_g0
from chronoforge.evidence_tar import pack_evidence_tar
from chronoforge.exit_codes import HISTORY_UNKNOWN, NO_COUNTEREXAMPLE, SECRET_HIT
from chronoforge.failpoint_dsl import check_order, parse_order_program
from chronoforge.glossary import explain_exit, lookup
from chronoforge.history_check import history_coverage
from chronoforge.secret_scan import scan_text


class Wave15DsgG0Tests(unittest.TestCase):
    def test_single_op_unknown(self) -> None:
        r = check_g0(data={"ops": [{"op": "write", "key": "k", "value": 1}]})
        self.assertEqual(r["verdict"], "unknown")
        self.assertFalse(r["ok"])

    def test_controls(self) -> None:
        r = run_controls()
        self.assertTrue(r["ok"], msg=r)
        self.assertIn("g0_positive", r["last_fired"])
        self.assertEqual(r["last_fired_build"], __version__)

    def test_controls_cli(self) -> None:
        code = cli_main(["controls"])
        self.assertEqual(code, NO_COUNTEREXAMPLE)

    def test_history_check_g0_cli_unknown(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "h.json"
            p.write_text(
                json.dumps({"model": "dsg-g0", "ops": [{"op": "write", "key": "a", "value": 1}]}),
                encoding="utf-8",
            )
            code = cli_main(["history-check", str(p), "--model", "dsg-g0"])
            self.assertEqual(code, HISTORY_UNKNOWN)

    def test_coverage_has_g0(self) -> None:
        cov = history_coverage()
        self.assertIn("dsg-g0", cov["implemented_lite"])
        self.assertIn("G-single", cov["absent"])


class Wave15TornTests(unittest.TestCase):
    def test_torn_prefix(self) -> None:
        r = run_crash_reopen_scenario(
            writes=[(0, b"ABCDEFGH")],
            flush_before_crash=False,
            mode="torn",
            torn_keep_prefix=4,
        )
        self.assertTrue(r["ok"], msg=r)
        self.assertTrue(r["torn_events"])

    def test_fsync_barrier(self) -> None:
        r = run_crash_reopen_scenario(
            writes=[(0, b"ABCDEFGH")],
            flush_before_crash=True,
            mode="torn",
            torn_keep_prefix=4,
        )
        self.assertTrue(r["ok"], msg=r)
        self.assertTrue(any(e.get("code") == "fsync_barrier_ok" for e in r["torn_events"]))

    def test_disk_sim_cli_torn(self) -> None:
        code = cli_main(["disk-sim", "--writes", "0:ABCDEFGH", "--no-flush", "--crash-mode", "torn"])
        self.assertEqual(code, NO_COUNTEREXAMPLE)


class Wave15FailpointDslTests(unittest.TestCase):
    def test_parse_and_order(self) -> None:
        prog = parse_order_program("before:a>b\nonce:a\nnth:b:1")
        self.assertTrue(prog["ok"], msg=prog)
        events = [
            {"name": "a", "fired": True},
            {"name": "b", "fired": True},
        ]
        chk = check_order(prog, events)
        self.assertTrue(chk["ok"], msg=chk)


class Wave15SecretScanTests(unittest.TestCase):
    def test_scan_hit(self) -> None:
        hits = scan_text("token AKIAIOSFODNN7EXAMPLE extra")
        self.assertTrue(any(h["rule"] == "aws_akid" for h in hits))

    def test_pack_blocks_secret(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "run"
            root.mkdir()
            (root / "leak.txt").write_text("AKIAIOSFODNN7EXAMPLE\n", encoding="utf-8")
            packed = pack_evidence_tar(root, out=Path(tmp) / "e.tar")
            self.assertFalse(packed["ok"])
            self.assertEqual(packed["code"], "secret_hit")
            code = cli_main(["evidence-pack", str(root), "--out", str(Path(tmp) / "e2.tar")])
            self.assertEqual(code, SECRET_HIT)


class Wave15GlossaryTests(unittest.TestCase):
    def test_legend(self) -> None:
        r = lookup("")
        self.assertTrue(r["ok"])
        self.assertIn("lite", r["legend"])

    def test_explain_unknown(self) -> None:
        r = explain_exit(HISTORY_UNKNOWN)
        self.assertTrue(r["ok"])
        self.assertIn("unknown", r["note"].lower())

    def test_cli_glossary(self) -> None:
        self.assertEqual(cli_main(["glossary", "g0"]), NO_COUNTEREXAMPLE)
        self.assertEqual(cli_main(["explain-exit", "49"]), NO_COUNTEREXAMPLE)


class Wave15HonestyTests(unittest.TestCase):
    def test_version(self) -> None:
        self.assertEqual(__version__, "0.1.17")

    def test_gaps(self) -> None:
        rows = {r["id"]: r for r in gap_status_rows()}
        self.assertEqual(rows["elle_full_models"]["status"], "lite")
        self.assertEqual(rows["disk_durability"]["status"], "lite")
        self.assertEqual(rows["failpoint_order_dsl"]["status"], "lite")
        self.assertEqual(rows["elle_controls"]["status"], "closed")
        self.assertEqual(rows["glossary_hooks"]["status"], "closed")
        self.assertIsNone(rows["hypervisor"]["fixed_in"])


if __name__ == "__main__":
    unittest.main()
