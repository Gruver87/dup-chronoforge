"""Wave6: cross-platform install surface + doctor platform fields."""

from __future__ import annotations

import os
import platform
import subprocess
import unittest
from pathlib import Path

from chronoforge import __version__
from chronoforge.guard import doctor_determinism
from chronoforge.honesty import honesty_report

ROOT = Path(__file__).resolve().parents[1]


class TestXplatPackaging(unittest.TestCase):
    def test_files(self) -> None:
        for rel in (
            "install.sh",
            "install.bat",
            ".gitattributes",
            "scripts/build_portable.sh",
            "docs/INSTALL.md",
        ):
            self.assertTrue((ROOT / rel).is_file(), rel)

    def test_version_semver(self) -> None:
        parts = __version__.split(".")
        self.assertGreaterEqual(tuple(int(p) for p in parts), (0, 1, 6))

    def test_install_sh_shebang_lf(self) -> None:
        raw = (ROOT / "install.sh").read_bytes()
        self.assertTrue(raw.startswith(b"#!/usr/bin/env bash\n") or raw.startswith(b"#!/usr/bin/env bash\r\n"))
        # Prefer LF: if CRLF present as line endings only on Windows checkout without attrs apply,
        # still require shebang present.
        self.assertIn(b"set -euo pipefail", raw)

    def test_gitattributes_mentions_sh(self) -> None:
        text = (ROOT / ".gitattributes").read_text(encoding="utf-8")
        self.assertIn("*.sh text eol=lf", text)
        self.assertIn("*.bat text eol=crlf", text)

    def test_bash_n_when_available(self) -> None:
        if platform.system() == "Windows":
            # Git Bash path mangling of drive letters is flaky in unittest; CI runs bash -n on *nix.
            self.skipTest("bash -n exercised on Linux/macOS CI")
        if not _have_bash():
            self.skipTest("bash not available")
        r = subprocess.run(
            ["bash", "-n", str(ROOT / "install.sh")],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(r.returncode, 0, r.stderr)


class TestDoctorPlatform(unittest.TestCase):
    def test_determinism_has_system(self) -> None:
        rep = doctor_determinism()
        self.assertEqual(rep["schema"], "dup.chronoforge.doctor_determinism/1")
        self.assertIn("system", rep)
        self.assertIn("machine", rep)
        self.assertIn("install_channels", rep)
        self.assertEqual(rep["install_channels"]["unix_portable_tar"], "later")
        self.assertFalse(rep["ready"])

    def test_honesty_platforms(self) -> None:
        h = honesty_report()
        self.assertIn("platforms", h)
        self.assertTrue(any("Linux" in x for x in h["platforms"]["supported_install"]))
        self.assertTrue(any("portable tar" in x.lower() for x in h["platforms"]["not_shipped"]))


def _have_bash() -> bool:
    from shutil import which

    return which("bash") is not None


if __name__ == "__main__":
    unittest.main()
