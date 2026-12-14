"""Wave3 verdict integrity: vacuity, drift, guard, shrink --verify, init, codes."""

from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from chronoforge.drift import DriftCode, classify_fingerprint, classify_trace
from chronoforge.exit_codes import BUNDLE_TAMPERED, COUNTEREXAMPLE, SHRINK_NOT_REPRODUCIBLE, TABLE
from chronoforge.guard import doctor_determinism
from chronoforge.harness import check_run, run_inbox_agent, shrink_failing_inbox
from chronoforge.init_project import init_dir
from chronoforge.ndjson import SCHEMA, event
from chronoforge.vacuity import VacuityLedger, track_invariant


class TestVacuity(unittest.TestCase):
    def test_vacuous_when_antecedent_false(self) -> None:
        led = VacuityLedger()
        ok = track_invariant(led, "demo", antecedent=False, consequent=lambda: False)
        self.assertTrue(ok)
        fin = led.finalize()
        self.assertTrue(fin["any_vacuous"])

    def test_check_run_has_vacuity(self) -> None:
        r = run_inbox_agent(seed=1)
        c = check_run(r)
        self.assertIn("vacuity", c)
        self.assertIn("records", c["vacuity"])


class TestDrift(unittest.TestCase):
    def test_code_drift(self) -> None:
        a = {"agent_fingerprint": "aaa", "chronoforge_version": "0.1.2"}
        b = {"agent_fingerprint": "bbb", "chronoforge_version": "0.1.2"}
        d = classify_fingerprint(a, b)
        self.assertEqual(d["code"], DriftCode.CODE)

    def test_trace_drift(self) -> None:
        d = classify_trace("a" * 64, "b" * 64)
        self.assertEqual(d["code"], DriftCode.TRACE)


class TestGuard(unittest.TestCase):
    def test_doctor_determinism(self) -> None:
        rep = doctor_determinism()
        self.assertEqual(rep["schema"], "dup.chronoforge.doctor_determinism/1")
        self.assertFalse(rep["ready"])


class TestShrinkVerify(unittest.TestCase):
    def test_verify_true(self) -> None:
        out = shrink_failing_inbox(seed=7, by="send", verify=True)
        self.assertTrue(out["shrunk"])
        self.assertTrue(out.get("verified"))
        self.assertIn("diff", out)


class TestInitVerifyNdjson(unittest.TestCase):
    def test_init(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            info = init_dir(td)
            self.assertTrue((Path(td) / "scenario.json").exists())
            self.assertIn("scenario.json", info["files"])

    def test_ndjson_schema(self) -> None:
        e = event("report", ok=True)
        self.assertEqual(e["schema"], SCHEMA)
        self.assertFalse(e["ready"])

    def test_exit_table(self) -> None:
        self.assertIn(COUNTEREXAMPLE, TABLE)
        self.assertIn(SHRINK_NOT_REPRODUCIBLE, TABLE)
        self.assertIn(BUNDLE_TAMPERED, TABLE)


class TestHashSeedHint(unittest.TestCase):
    def test_warning_when_random(self) -> None:
        with mock.patch.dict(os.environ, {"PYTHONHASHSEED": "random"}, clear=False):
            rep = doctor_determinism()
            self.assertTrue(any("PYTHONHASHSEED" in w for w in rep["guard"]["env_warnings"]))


if __name__ == "__main__":
    unittest.main()
