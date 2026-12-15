# Triple — ChronoForge wave15

DeepSeek (`deepseek-chat`) + Qwen Max (`qwen4-max`) + principal.  
Theme: **DSG-G0 lite + disk torn + failpoint order DSL + secret scan + glossary/explain + controls + smoke** → v0.1.15.

## Consensus MUST (scoped)

1. **dsg_g0_lite** — txn boundaries (`txn_id` / begin/commit) + ww-only cycle → G0 witness; single-op → `unknown` (not ok); G1a/G1b/G-single/G2 absent
2. **disk_torn_lite** — sector-prefix torn on unflushed write; **fsync barrier** (no torn after flush); bitflip/reorder LATER
3. **failpoint_order_dsl_lite** — `before`/`after`/`once`/`nth` parse + order check against event list
4. **evidence_secret_scan_lite** — regex/heuristic scan on pack+verify (block on hit)
5. **glossary_explain_faq** — status legend; `chronoforge glossary` / `explain`; PURPOSE 16–24
6. **controls_g0** — positive G0 / negative sequential / unknown single-op fixtures (`chronoforge controls`)
7. **smoke_clean_venv** — local script install wheel + version/doctor (CI job LATER)

## Deferred

hypervisor, G-single/mixed cycles, TLS/SPKI, bitflip/reorder, full failpoint explore/POR,
Glama network doctor, asyncio scheduler, ddmin, Rust, macos CI, binary portable ship.
