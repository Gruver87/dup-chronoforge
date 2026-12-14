# Wave4 status — implemented locally (not pushed until «залей»)

Consensus MUST from DeepSeek + Qwen Max → **done in working tree + local dist/**.

| Item | Evidence |
|------|----------|
| A `install.bat` / `install_windows.ps1` | on disk |
| B `build_exe` / `smoke_exe` / `build_zip` | `dist/ChronoForge.exe` 7.2 MB; smoke OK; `ChronoForge-0.1.4-win64.zip` + `.sha256` |
| C pip `-e .` + `[pack]` extra | `pyproject.toml` |
| `docs/INSTALL.md` + `PEERS.md` | on disk |
| `init --force` | code + `tests/test_wave4.py` |
| shrink `--verify` negative | mock hash mismatch → `verified=false` |
| UTF-8 console fix | `_configure_stdio` / `_safe_print` — smoke `run` no longer dies on ≠ |
| version | `0.1.4` |
| unittest | **52 OK** (`PYTHONHASHSEED=0`) |

`ready=false`. Not PASS. Not soak. Dist artifacts are local — do not claim GitHub Release until push+tag after «залей».
