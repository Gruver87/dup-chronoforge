"""PyInstaller entrypoint — ChronoForge CLI without requiring `python -m`."""

from __future__ import annotations

import sys

from chronoforge.cli import main

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
