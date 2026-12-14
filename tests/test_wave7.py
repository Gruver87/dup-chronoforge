"""Wave7: contracts, schema_version, repro, cassette validate, init backup."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from chronoforge import __version__
from chronoforge.bundle import BUNDLE_SCHEMA_VERSION, verify_bundle, write_bundle
from chronoforge.cassette import validate_cassette_data, validate_cassette_file
from chronoforge.contracts import GAPS, READY, honesty_payload
from chronoforge.exit_codes import BUNDLE_SCHEMA_UNSUPPORTED, CASSETTE_INVALID, TABLE
from chronoforge.harness import check_run, run_inbox_agent, shrink_failing_inbox
from chronoforge.init_project import init_dir
from chronoforge.mcp_server import _handle

ROOT = Path(__file__).resolve().parents[1]


class TestContracts(unittest.TestCase):
    def test_ready_false(self) -> None:
        self.assertIs(READY, False)
        self.assertFalse(honesty_payload()["ready"])
        self.assertTrue(GAPS)
        self.assertIn(str(BUNDLE_SCHEMA_UNSUPPORTED), honesty_payload()["exit_codes"])

    def test_version_semver(self) -> None:
        parts = __version__.split(".")
        self.assertGreaterEqual(tuple(int(p) for p in parts), (0, 1, 7))


class TestBundleSchema(unittest.TestCase):
    def test_schema_version_written(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            r = run_inbox_agent(seed=1)
            c = check_run(r)
            p = write_bundle(td, seed=1, result=r, check=c)
            data = json.loads(p.read_text(encoding="utf-8"))
            self.assertEqual(data["schema_version"], BUNDLE_SCHEMA_VERSION)
            ver = verify_bundle(data)
            self.assertTrue(ver["ok"])

    def test_unsupported_schema_version(self) -> None:
        ver = verify_bundle({"schema": "dup.chronoforge.bundle/1", "schema_version": 99, "fingerprint": {}})
        self.assertFalse(ver["ok"])
        self.assertTrue(any("schema_version" in i for i in ver["issues"]))


class TestCassetteValidate(unittest.TestCase):
    def test_bad_structure(self) -> None:
        issues = validate_cassette_data({"entries": {"short": {}}})
        self.assertTrue(issues)

    def test_file(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "c.json"
            p.write_text(
                json.dumps(
                    {
                        "schema": "dup.chronoforge.cassette/1",
                        "entries": {
                            "a" * 64: {"kind": "llm", "request": {}, "response": "x"},
                        },
                    }
                ),
                encoding="utf-8",
            )
            rep = validate_cassette_file(p)
            self.assertTrue(rep["ok"])


class TestInitBackup(unittest.TestCase):
    def test_force_backup(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            init_dir(td)
            (Path(td) / "scenario.json").write_text('{"keep":true}\n', encoding="utf-8")
            info = init_dir(td, force=True, backup=True)
            self.assertTrue(info["backed_up"].endswith(".bak") or ".bak" in info["backed_up"])
            baks = list(Path(td).glob("scenario.json.*.bak"))
            self.assertTrue(baks)


class TestShrinkVacuityField(unittest.TestCase):
    def test_verify_includes_vacuity_keys(self) -> None:
        out = shrink_failing_inbox(seed=7, by="send", verify=True)
        self.assertIn("vacuous", out)
        self.assertIn("vacuity", out)
        self.assertTrue(out.get("shrunk"))
        self.assertTrue(out.get("verified"))


class TestMcpHonestyGaps(unittest.TestCase):
    def test_honesty_has_gaps_and_exit(self) -> None:
        res = _handle("chronoforge_honesty", {"lang": "en"})
        body = json.loads(res["content"][0]["text"])
        self.assertIs(body["ready"], False)
        self.assertIn("gaps", body)
        self.assertIn("exit_code", body)
        self.assertIn("exit_name", body)


class TestExitTable(unittest.TestCase):
    def test_new_codes(self) -> None:
        self.assertIn(BUNDLE_SCHEMA_UNSUPPORTED, TABLE)
        self.assertIn(CASSETTE_INVALID, TABLE)


if __name__ == "__main__":
    unittest.main()
