# Triple — ChronoForge wave14

DeepSeek (`deepseek-chat`) + Qwen Max (`qwen4-max`) + principal.  
Theme: **cas-register + disk-sim lite + egress IP pin + evidence tar + FAQ** → v0.1.14.

## Consensus MUST (scoped)

1. **elle_cas_register_lite** — history model `cas-register` (RYW + CAS success/fail); coverage table update; DSG full LATER
2. **disk_durability_sim_lite** — in-process block device: write/flush, crash `drop_pending`, reopen + ack-durable check
3. **egress_ip_pin_lite** — record resolved IPs at allowlist check; pin compare helper (not full sandbox)
4. **portable_evidence_tar** — deterministic ustar of a run dir (mtime/uid/gid fixed) + verify hashes
5. **FAQ after Glama/TDQS** — docs/FAQ.md + PURPOSE micro-nuances; doctor already exists (extend tip only)

## Deferred

hypervisor, Elle DSG/G0 full suite, TLS/SPKI pin, rust_accel, binary portable ship, macos CI gate,
full failpoint order DSL, PyPI clean-venv smoke job.
