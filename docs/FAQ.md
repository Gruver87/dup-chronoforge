# FAQ — ChronoForge (specialist + newcomer)

`ready` is always **false**. Listings (PyPI / Glama / Serverdex) are distribution, not readiness.

## Newcomer

### What is this for?
Local **deterministic** runs of Python agent stacks: seed + cassette + trace + invariant → a **witness** you can replay. Not a security auditor. Not Antithesis.

### I installed from PyPI — am I “green”?
No. `pip install` only means the wheel installs. Run `chronoforge quickstart` and expect `ready: false`.

### Where do I start in 5 minutes?
[`QUICKSTART.md`](QUICKSTART.md) → `chronoforge quickstart --out ./cf_quickstart`.

### What does `ok: true` mean?
Under the stated model/envelope, **this observation matched**. It is never PASS / soak / audited.

### Why does doctor complain about PYTHONHASHSEED?
Unset hash seed makes some Python collections reorder. Set `PYTHONHASHSEED=0` for stable hashes in CI/docs.

### Can I use it without Cursor MCP?
Yes. CLI is primary: `run`, `doctor`, `shrink`, `repro`, `honesty`. MCP is optional.

### Windows / macOS / Linux?
pip/uvx on all three. CI honesty gate is ubuntu+windows; macOS via pip is fine (runner queue noted in gaps).

## Specialist

### How does ChronoForge relate to Jepsen/Elle?
`history-check` is **Elle-inspired lite**: list-append, rw-register, cas-register, **dsg-g0** (ww-only).  
G1a/G1b/G-single/G2 / realtime / full DSG are **absent**. Run `chronoforge controls` to prove G0 fires.  
`unknown` (exit 49) ≠ `ok` — e.g. single-op history cannot decide G0.

### Status legend (`lite` / `absent` / `open` / `closed`)
| Status | Means |
|--------|--------|
| lite | Subset checked; read `cannot_detect` / absent list |
| absent | Not in code |
| open | Gap not started |
| closed | Scoped code+tests exist — still `ready=false` |

`chronoforge glossary` prints the legend. **lite ≠ pass.**

### Is disk durability real fsync?
No. `disk-sim` models write/flush/`drop_pending`/reopen plus **torn** (sector prefix) with an **fsync barrier** (torn after flush is forbidden in-sim).  
Not bitflip, misdirected, reorder, journaling, FTL, O_DIRECT, mmap, or hypervisor storage.

### Is egress allowlist a security boundary?
No. Hybrid egress is a **policy hint** + cassette. `egress-pin` adds **IP-at-connect** resolve/compare (DNS rebinding class observation).  
Not TLS/SPKI pin, not network namespace, not subprocess containment. Gap `egress_ip_pin` = **lite**.

### What is `evidence-pack`?
Deterministic ustar of a run directory (fixed mtime/uid/gid) + hash verify.  
**Not** a portable binary ship, not attestation. Gap `unix_portable_tar` = **lite** (evidence only).

### Envelope vs fingerprint?
`envelope_hash` (v1 lite) covers hard knobs (PYTHONHASHSEED/TZ/LANG/platform family). Soft fields (cwd/hostname) can differ without hard mismatch. See [`ENVELOPE.md`](ENVELOPE.md).

### Fork / multiverse?
`fork` builds a **plan** with caps (`max_depth` / `max_branches`). Not full explore multiverse. Caps → exit `48`.

### BlackBox / ProofPack?
Sibling products. `import-blackbox` is offline provenance. **No MCP tool merge.** See [`BLACKBOX_BRIDGE.md`](BLACKBOX_BRIDGE.md).

### case_id stability across versions?
Pins live under `.chronoforge/cases/`. Treat case identity as tied to **seed + scenario + ChronoForge version** discipline — do not assume cross-version byte identity without `repro`/`verify-bundle`.

### Exit codes?
Machine-stable integers — see `chronoforge honesty --json` → `exit_codes` and [`EXIT_CODES.md`](EXIT_CODES.md). Agents should branch on codes, not English strings alone.

## Glama / TDQS / Serverdex

Badges and TDQS scores measure **MCP packaging quality**, not DST completeness.  
They never flip `ready` to true.

## Still stuck?

[`TROUBLESHOOTING.md`](TROUBLESHOOTING.md) · [`PURPOSE.md`](PURPOSE.md) · `chronoforge honesty --json` → `gap_table`.
