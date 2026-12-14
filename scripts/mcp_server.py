#!/usr/bin/env python3
"""ChronoForge MCP stdio entry (Glama / Cursor / uvx-friendly)."""

from __future__ import annotations

import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_SRC = _ROOT / "src"
if _SRC.is_dir() and str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from chronoforge.mcp_server import run_stdio, selftest  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if "--selftest" in args:
        return selftest()
    return run_stdio()


if __name__ == "__main__":
    raise SystemExit(main())
