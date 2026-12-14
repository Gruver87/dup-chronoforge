# Triple — ChronoForge wave6

DeepSeek + Qwen Max + principal. Theme: **cross-platform install** → v0.1.6.

## Consensus MUST

1. `install.sh` (LF, bash strict, venv+pip, doctor smoke, MCP snippet) for Linux/macOS
2. Keep Windows A (`install.bat`) + B (`exe/zip`)
3. Universal C first in docs: `pip` / `uvx --from .` (PyPI when published)
4. CI matrix: ubuntu + windows + macos (fail-fast false)
5. `.gitattributes` (`.sh` LF, `.bat`/`.ps1` CRLF)
6. MCP docs per-OS; doctor reports platform; *nix portable tar → LATER (+ experimental skeleton)

## Explicit non-claim

Linux/macOS portable binary not shipped in 0.1.6. Use pip/uvx/`install.sh`.
