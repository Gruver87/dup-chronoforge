#!/usr/bin/env bash
# EXPERIMENTAL — not shipped in 0.1.6 releases.
# Future: PyInstaller onefile/onedir → ChronoForge-<ver>-<os>-<arch>.tar.gz + sha256
# glibc / notarization / arm64 are open gaps. Prefer install.sh / pip / uvx today.
set -euo pipefail

echo "build_portable.sh: experimental skeleton — not shipped." >&2
echo "Use ./install.sh or: pip install -e .  (see docs/INSTALL.md)" >&2
exit 70
