# Install — ChronoForge

`ready=false`. Matching `trace_hash` ≠ PASS / ≠ soak.

## A — Windows one-click (Python on PC)

Double-click `install.bat` in the repo root, or:

```powershell
.\scripts\install_windows.ps1
```

Then:

```bat
Start-ChronoForge.bat doctor --seed 42
Start-ChronoForge.bat honesty --lang ru
```

## B — Portable zip / exe (no Python on target PC)

On a build machine:

```powershell
.\scripts\build_exe.ps1
.\scripts\smoke_exe.ps1
.\scripts\build_zip.ps1
```

Artifacts:

- `dist\ChronoForge.exe`
- `dist\ChronoForge-<version>-win64.zip`
- `dist\ChronoForge-<version>-win64.zip.sha256`

Unpack the zip anywhere → double-click `Start ChronoForge (doctor).bat`.

**Unsigned binary:** PyInstaller one-file is not Authenticode-signed. SmartScreen may warn. Check `SHA256SUMS` inside the zip (`certutil -hashfile … SHA256`). Do not treat AV false-positives as a reason to turn off protection forever.

## C — pip

```bash
pip install -e .
# or: pip install dup-chronoforge   # when published to PyPI
export PYTHONHASHSEED=0
chronoforge doctor --seed 42
```

## MCP (Cursor)

After path A or C:

```bat
chronoforge mcp --selftest
```

Cursor snippet: [`MCP.md`](MCP.md). Glama: [`GLAMA.md`](GLAMA.md).  
Portable zip (path B) is CLI-first; for MCP prefer pip/`chronoforge mcp` so Cursor can spawn stdio cleanly.

## First 60 seconds

See [`BEGINNER.md`](BEGINNER.md) · [`BEGINNER.ru.md`](BEGINNER.ru.md).
