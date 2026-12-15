"""Wave14 — cas-register, disk-sim, egress pin, evidence tar, FAQ/gaps."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from chronoforge import __version__
from chronoforge.cli import main as cli_main
from chronoforge.contracts import gap_status_rows
from chronoforge.disk_sim import SimBlockDevice, run_crash_reopen_scenario
from chronoforge.egress import compare_pin_maps, pin_host
from chronoforge.evidence_tar import pack_evidence_tar, verify_evidence_tar
from chronoforge.exit_codes import NO_COUNTEREXAMPLE, POLICY_EGRESS
from chronoforge.guard import doctor_determinism
from chronoforge.history_check import check_cas_register, history_coverage


class Wave14CasRegisterTests(unittest.TestCase):
    def test_cas_ok_path(self) -> None:
        body = check_cas_register(
            [
                {"op": "write", "key": "k", "value": 1},
                {"op": "cas", "key": "k", "expect": 1, "value": 2, "ok": True},
                {"op": "read", "key": "k", "value": 2},
            ]
        )
        self.assertEqual(body["anomalies"], [])
        self.assertFalse(body["vacuous"])

    def test_cas_false_ok(self) -> None:
        body = check_cas_register(
            [
                {"op": "write", "key": "k", "value": 1},
                {"op": "cas", "key": "k", "expect": 9, "value": 2, "ok": True},
            ]
        )
        self.assertTrue(any(a["code"] == "G-cas-false-ok" for a in body["anomalies"]))

    def test_history_check_cli_cas(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "h.json"
            path.write_text(
                json.dumps(
                    {
                        "model": "cas-register",
                        "ops": [
                            {"op": "write", "key": "a", "value": "x"},
                            {"op": "cas", "key": "a", "from": "x", "to": "y", "ok": True},
                            {"op": "read", "key": "a", "value": "y"},
                        ],
                    }
                ),
                encoding="utf-8",
            )
            code = cli_main(["history-check", str(path), "--model", "cas-register"])
            self.assertEqual(code, NO_COUNTEREXAMPLE)

    def test_coverage_has_cas(self) -> None:
        cov = history_coverage()
        self.assertIn("cas-register", cov["implemented_lite"])
        self.assertNotIn("cas-register", cov["absent"])
        self.assertIn("dsg-ww-wr-rw", cov["absent"])


class Wave14DiskSimTests(unittest.TestCase):
    def test_flush_survives_crash(self) -> None:
        r = run_crash_reopen_scenario(
            writes=[(0, b"kept")],
            flush_before_crash=True,
        )
        self.assertTrue(r["ok"])
        self.assertEqual(r["fidelity"], "model")
        self.assertFalse(r["ready"])

    def test_unflushed_dropped(self) -> None:
        r = run_crash_reopen_scenario(
            writes=[(1, b"gone")],
            flush_before_crash=False,
        )
        self.assertTrue(r["ok"])
        self.assertEqual(r["violations"], [])

    def test_reopen_reads_durable(self) -> None:
        dev = SimBlockDevice()
        dev.write(2, b"abc")
        dev.flush()
        view = dev.reopen()
        self.assertTrue(view.read(2).startswith(b"abc"))

    def test_disk_sim_cli(self) -> None:
        code = cli_main(["disk-sim", "--writes", "0:demo", "--flush"])
        self.assertEqual(code, NO_COUNTEREXAMPLE)
        code2 = cli_main(["disk-sim", "--writes", "0:demo", "--no-flush"])
        self.assertEqual(code2, NO_COUNTEREXAMPLE)


class Wave14EgressPinTests(unittest.TestCase):
    def test_compare_pin_maps_match(self) -> None:
        r = compare_pin_maps({"ex.com": ["1.2.3.4"]}, {"ex.com": ["1.2.3.4"]})
        self.assertTrue(r["ok"])

    def test_compare_pin_maps_drift(self) -> None:
        r = compare_pin_maps({"ex.com": ["1.2.3.4"]}, {"ex.com": ["9.9.9.9"]})
        self.assertFalse(r["ok"])
        self.assertEqual(r["drifts"][0]["code"], "ip_pin_drift")

    def test_pin_host_mocked(self) -> None:
        with patch("chronoforge.egress.resolve_host_ips", return_value=["8.8.8.8"]):
            first = pin_host("example.com")
            self.assertTrue(first["ok"])
            self.assertEqual(first["pin_map"]["example.com"], ["8.8.8.8"])
            second = pin_host("example.com", pinned=first["pin_map"])
            self.assertTrue(second["ok"])
        with patch("chronoforge.egress.resolve_host_ips", return_value=["1.1.1.1"]):
            drift = pin_host("example.com", pinned={"example.com": ["8.8.8.8"]})
            self.assertFalse(drift["ok"])
            self.assertEqual(drift["code"], "ip_pin_drift")

    def test_egress_pin_compare_cli(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pinned = Path(tmp) / "pin.json"
            actual = Path(tmp) / "act.json"
            pinned.write_text(json.dumps({"pin_map": {"h": ["1.1.1.1"]}}), encoding="utf-8")
            actual.write_text(json.dumps({"pin_map": {"h": ["1.1.1.1"]}}), encoding="utf-8")
            code = cli_main(
                ["egress-pin", "h", "--compare-only", "--pinned", str(pinned), "--actual", str(actual)]
            )
            self.assertEqual(code, NO_COUNTEREXAMPLE)
            actual.write_text(json.dumps({"pin_map": {"h": ["2.2.2.2"]}}), encoding="utf-8")
            code2 = cli_main(
                ["egress-pin", "h", "--compare-only", "--pinned", str(pinned), "--actual", str(actual)]
            )
            self.assertEqual(code2, POLICY_EGRESS)


class Wave14EvidenceTarTests(unittest.TestCase):
    def test_pack_verify_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "run"
            root.mkdir()
            (root / "a.txt").write_text("hello", encoding="utf-8")
            (root / "b.json").write_text('{"x":1}\n', encoding="utf-8")
            out1 = Path(tmp) / "evidence.tar"
            out2 = Path(tmp) / "evidence2.tar"
            packed = pack_evidence_tar(root, out=out1)
            self.assertTrue(packed["ok"])
            self.assertFalse(packed["ready"])
            v1 = verify_evidence_tar(out1)
            self.assertTrue(v1["ok"], msg=v1)
            # deterministic: pack twice to outside paths → same tar sha
            packed2 = pack_evidence_tar(root, out=out2)
            self.assertEqual(packed["tar_sha256"], packed2["tar_sha256"])
            code = cli_main(["evidence-verify", str(out1)])
            self.assertEqual(code, NO_COUNTEREXAMPLE)


class Wave14HonestyDocsTests(unittest.TestCase):
    def test_version(self) -> None:
        self.assertEqual(__version__, "0.1.15")

    def test_gap_table_lite(self) -> None:
        rows = {r["id"]: r for r in gap_status_rows()}
        self.assertEqual(rows["disk_durability"]["status"], "lite")
        self.assertEqual(rows["egress_ip_pin"]["status"], "lite")
        self.assertEqual(rows["elle_full_models"]["status"], "lite")
        self.assertEqual(rows["unix_portable_tar"]["status"], "lite")
        self.assertEqual(rows["beginner_faq"]["status"], "closed")
        self.assertIsNone(rows["hypervisor"]["fixed_in"])

    def test_doctor_tips_faq(self) -> None:
        d = doctor_determinism()
        self.assertEqual(d.get("faq"), "docs/FAQ.md")
        self.assertTrue(any("FAQ" in t for t in d.get("tips") or []))

    def test_faq_on_disk(self) -> None:
        root = Path(__file__).resolve().parents[1]
        self.assertTrue((root / "docs" / "FAQ.md").is_file())


if __name__ == "__main__":
    unittest.main()
