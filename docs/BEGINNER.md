# Beginner track (5 minutes)

## What is this?

ChronoForge is a **local flight simulator for agent bugs**.  
Same seed → same timeline. When something breaks, you get a **bundle** you can replay.

It does **not** mean your agent is secure, production-ready, or audited.

### If you see `ready=false`

That is **normal and intentional**. ChronoForge never claims PASS / soak / audited.  
`ready=false` means “observation only” — the tools still work (`run`, `doctor`, `shrink --verify`, `repro`).  
List of known limits: `chronoforge honesty --json` → `gaps`, or [`PEERS.md`](PEERS.md).

## Install

| OS | One command |
|----|-------------|
| Linux / macOS | `./install.sh` then `./chronoforge.sh version` |
| Windows | `install.bat` then `Start-ChronoForge.bat version` |
| Any | `pip install -e .` then `chronoforge version` |

Full paths (incl. Windows exe/zip): [`INSTALL.md`](INSTALL.md).

```bash
cd dup-chronoforge
pip install -e .          # or ./install.sh on Linux/mac
export PYTHONHASHSEED=0
chronoforge version
```

PowerShell:

```powershell
cd D:\DUP_Projects\dup-chronoforge
pip install -e .
$env:PYTHONHASHSEED=0
chronoforge version
# or: .\scripts\install_windows.ps1
```

## Five-minute path (expected)

```bash
export PYTHONHASHSEED=0
pip install -e .                 # or ./install.sh on Linux/mac
chronoforge honesty --lang en    # ready=false is normal
chronoforge doctor --seed 42     # same_trace_hash=true
chronoforge run --seed 7 --buggy --out runs/fail
chronoforge shrink --seed 7 --by send --verify --out runs/fail.min.json
# expect exit 10 = COUNTEREXAMPLE_VERIFIED (bug found ≠ PASS)
chronoforge verify-bundle runs/fail/bundle.json
chronoforge repro runs/fail --emit-env
# note case_id in JSON → chronoforge repro --case-id <id>
chronoforge import-blackbox --artifact path/to/recording.jsonl   # dry-run
chronoforge case pin <case_id> --expect fail
chronoforge case check
chronoforge explore --plan --buggy
chronoforge repro runs/fail --emit-script
chronoforge history-check path/to/history.json --model rw-register
chronoforge fork runs/fail --at 1 --choose alt
chronoforge mcp --selftest
# In Cursor after a code fix: MCP tool chronoforge_repro { "path": "runs/fail" }
# BlackBox (optional sibling MCP): docs/BLACKBOX_BRIDGE.md — do not merge tools
# Stuck? docs/TROUBLESHOOTING.md — JSON also has next_steps
```

## Five commands

```bash
export PYTHONHASHSEED=0

# 0) scaffold (optional)
chronoforge init --dir ./my-sim

# 0b) MCP self-test (optional; Cursor uses `chronoforge mcp`)
chronoforge mcp --selftest

# 1) honesty — what we model / what we don't
chronoforge honesty --lang en
chronoforge doctor --determinism

# 2) healthy run
chronoforge run --seed 42 --out runs/demo --explain

# 3) doctor — same seed twice must match
chronoforge doctor --seed 42 --ci

# 4) catch a bug (built-in mutant)
chronoforge run --seed 7 --buggy --out runs/fail --explain
chronoforge explain runs/fail/bundle.json

# 5) shrink + verify the witness
chronoforge shrink --seed 7 --verify --out runs/fail.min.json
chronoforge verify-bundle runs/fail/bundle.json
chronoforge repro runs/fail --emit-env
```

## If doctor fails

You have nondeterminism in the harness or agent (`time`, `random`, `uuid4`, bare sockets).  
Run: `chronoforge lint examples/dirty_agent.py`

## Next

- Russian: [`BEGINNER.ru.md`](BEGINNER.ru.md)
- Glossary: [`GLOSSARY.md`](GLOSSARY.md)
- Purpose: [`PURPOSE.md`](PURPOSE.md)
