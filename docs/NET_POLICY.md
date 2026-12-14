# Network policy — ChronoForge hybrid

Default is **offline-first**.

| Mode | Flag | Behavior |
|------|------|----------|
| local | `--net local` (default) | Sim mailbox only. `OfflineGuard` blocks `socket.connect`. |
| replay | `--net replay` | Cassette only. Never connects. |
| hybrid | `--net hybrid` | Requires `--egress-allow` + `--egress-cassette`. Deny-by-default + SSRF filter. |

## Fail-closed rules

1. `local` / `replay` → any real connect → `EgressDenied` (exit semantics: treat as policy violation).  
2. `hybrid` without allowlist or cassette path → CLI exits 2 before run.  
3. Non-`https` URLs denied.  
4. Literal private / loopback / link-local / metadata IPs denied (`ssrf`).  
5. Denylist wins over allowlist.  

## Honesty

Recorded egress is **live observation**, not a reproducible PASS.  
Replay bundles should prefer `--net local` or `--net replay`.

See also: `chronoforge honesty`, [`PURPOSE.md`](PURPOSE.md).
