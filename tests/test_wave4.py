"""Wave4: Windows pack surface, init --force, shrink --verify negative path."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from chronoforge import __version__
from chronoforge import harness as H
from chronoforge.init_project import init_dir

ROOT = Path(__file__).resolve().parents[1]


class TestPackSurface(unittest.TestCase):
    def test_install_scripts_exist(self) -> None:
        for rel in (
            "install.bat",
            "scripts/install_windows.ps1",
            "scripts/build_exe.ps1",
            "scripts/smoke_exe.ps1",
            "scripts/build_zip.ps1",
            "scripts/entrypoint.py",
            "scripts/launcher.py",
            "docs/INSTALL.md",
            "docs/PEERS.md",
        ):
            self.assertTrue((ROOT / rel).is_file(), f"missing {rel}")

    def test_version_semver(self) -> None:
        parts = __version__.split(".")
        self.assertEqual(len(parts), 3)
        self.assertTrue(all(p.isdigit() for p in parts))


class TestInitForce(unittest.TestCase):
    def test_skip_without_force(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            init_dir(td)
            (Path(td) / "scenario.json").write_text('{"keep":true}\n', encoding="utf-8")
            info = init_dir(td, force=False)
            self.assertIn("scenario.json", info["skipped"])
            body = (Path(td) / "scenario.json").read_text(encoding="utf-8")
            self.assertIn("keep", body)

    def test_overwrite_with_force(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            init_dir(td)
            (Path(td) / "scenario.json").write_text('{"keep":true}\n', encoding="utf-8")
            info = init_dir(td, force=True)
            self.assertIn("scenario.json", info["written"])
            body = (Path(td) / "scenario.json").read_text(encoding="utf-8")
            self.assertNotIn('"keep"', body)


class TestShrinkVerifyNegative(unittest.TestCase):
    def test_verify_mismatch_sets_verified_false(self) -> None:
        """If re-exec hash differs, verified must be false (fail-closed)."""
        real_run = H.run_inbox_agent
        calls = {"n": 0}

        def flaky_run(**kw):
            calls["n"] += 1
            r = real_run(**kw)
            if calls["n"] >= 2:
                r = dict(r)
                r["trace_hash"] = "0" * 64
            return r

        with mock.patch.object(H, "run_inbox_agent", side_effect=flaky_run):
            out = H.shrink_failing_inbox(seed=7, by="send", verify=True)
        self.assertTrue(out.get("shrunk"))
        self.assertFalse(out.get("verified"))
        self.assertIn("verify", out)
        self.assertFalse(out["verify"]["trace_hash_match"])


class TestStdoutUtf8(unittest.TestCase):
    def test_emit_survives_cp_console(self) -> None:
        from chronoforge.cli import _emit, _safe_print
        import argparse

        _safe_print("trace_hash ≠ PASS")
        ns = argparse.Namespace(format="json")
        _emit(ns, {"honesty": "Vacuous green ≠ coverage", "ready": False})


if __name__ == "__main__":
    unittest.main()
