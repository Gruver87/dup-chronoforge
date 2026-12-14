# Triple — ChronoForge wave2 synthesis

Runners: DeepSeek + Qwen Max + principal. Not PASS / not soak.

## MUST ship as 0.1.2

1. Hybrid net: `--net local|hybrid|replay`, deny-by-default egress, SSRF filter, allowlist, egress cassette  
2. Offline/runtime guard: socket patch fail-closed in local/replay  
3. ChoiceLog + shrink `--by choice` (minimal integrated)  
4. Liveness invariants: starvation / quiescence hooks + explain  
5. Rust crate skeleton + Python accel fallback (`doctor` reports backend)  
6. `honesty.html` single-file + EXIT_CODES / NET_POLICY docs  

## Later

MCP, disk faults full, coverage-guided explore, real PyO3 wheels in CI.
