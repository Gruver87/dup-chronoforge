# Install — ChronoForge

`ready=false`. Matching `trace_hash` ≠ PASS / ≠ soak.

Works on **Linux, macOS, and Windows**. Pick one path.

## C — Universal (pip / uvx) — recommended everywhere

```bash
# from a checkout
pip install -e .
# or, when published to PyPI:
#   pip install dup-chronoforge
#   uvx --from dup-chronoforge chronoforge doctor

export PYTHONHASHSEED=0   # PowerShell: $env:PYTHONHASHSEED=0
chronoforge doctor --seed 42
chronoforge honesty
chronoforge mcp --selftest
```

One-liner from git (no global install required if you use a venv):

```bash
git clone https://github.com/Gruver87/dup-chronoforge.git
cd dup-chronoforge && ./install.sh          # Linux / macOS
# Windows: install.bat
```

## D — Linux / macOS one-shot

```bash
chmod +x install.sh   # if needed
./install.sh
./chronoforge.sh doctor --seed 42
```

Creates `.venv`, editable install, wrapper `chronoforge.sh`, prints Cursor MCP JSON with absolute paths.

**Portable tar.gz for *nix:** not shipped in 0.1.6 (glibc / notarization gaps). Skeleton: `scripts/build_portable.sh` (exits 70). Use pip/`install.sh`.

## A — Windows one-click (Python on PC)

Double-click `install.bat`, or:

```powershell
.\scripts\install_windows.ps1
.\Start-ChronoForge.bat doctor --seed 42
```

## B — Windows portable zip / exe (no Python on target)

On a Windows build machine:

```powershell
.\scripts\build_exe.ps1
.\scripts\smoke_exe.ps1
.\scripts\build_zip.ps1
```

Artifacts: `dist\ChronoForge.exe`, `ChronoForge-<ver>-win64.zip` + `.sha256`.

**Unsigned binary:** SmartScreen may warn — verify SHA256. Do not disable protection as a habit.

## MCP (Cursor)

| OS | Snippet |
|----|---------|
| Any (after pip/install.sh) | `"command": "chronoforge", "args": ["mcp"]` |
| Linux/mac (venv from install.sh) | absolute path to `.venv/bin/chronoforge` + `["mcp"]` |
| Windows | `chronoforge` on PATH after install.bat, or `python scripts/mcp_server.py` |

Full examples: [`MCP.md`](MCP.md).

## First 60 seconds

[`BEGINNER.md`](BEGINNER.md) · [`BEGINNER.ru.md`](BEGINNER.ru.md).
