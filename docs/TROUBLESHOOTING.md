# Troubleshooting (decision table)

`ready=false` is normal. Matching hashes ≠ PASS.

| Symptom | Likely cause | What to do |
|---------|--------------|------------|
| `ready=false` everywhere | Intentional honesty gate | Continue; read `chronoforge honesty --json` → `gaps` |
| `same_trace_hash=true` after a “fix” | Bug still reproduces under same seed | Keep editing; call `chronoforge_repro` again |
| `same_trace_hash=false` / exit 31 | Replay drift (code/env/fingerprint) | Compare `fingerprint_drift`; set `PYTHONHASHSEED=0`; re-run + new bundle |
| Exit 10 on shrink | Counterexample verified | Expected for buggy mutant — not a product PASS |
| Exit 20 / vacuous | Shrink re-exec empty | Check invariant / seed; see EXIT_CODES.md |
| Exit 42 explore | Budget exhausted | Raise `--budget-steps` or narrow seed space |
| Exit 44 `PIN_VIOLATION` | Pin expect mismatch | `case check --format json`; re-pin after intentional change |
| Exit 45 `PLAN_ONLY` | `--plan` / dry_run | Expected — remove `--plan` to execute |
| `next_steps` in JSON | Guidance after nonzero exit | Run the listed commands; not a PASS badge |
| Exit 60 / `USAGE_CONFIG` | Missing path/args | Pass `path` or `--case-id` |
| `blackbox_ref_unresolved` | Ref without path | Resolve to ChronoForge bundle; see BLACKBOX_BRIDGE.md |
| `path_rejected` | `..` / `~` in path | Use relative workspace paths only |
| `case_unknown` | Bad `case_id` | Re-run to register; check `.chronoforge/cases/` |
| `import-blackbox` unresolved | Missing/invalid artifact | Local JSON/JSONL only; default is dry-run |
| MCP has no BlackBox tools | By design — sibling server | Load both MCPs; never merge tool lists |
| Windows UnicodeEncodeError | Old console code page | Use `install.bat` / UTF-8; 0.1.4+ `_configure_stdio` |
| macOS CI not green in matrix | Runner queue honesty | Release gate is ubuntu+windows |

More: [`EXIT_CODES.md`](EXIT_CODES.md) · [`BEGINNER.md`](BEGINNER.md) · [`BLACKBOX_BRIDGE.md`](BLACKBOX_BRIDGE.md).
