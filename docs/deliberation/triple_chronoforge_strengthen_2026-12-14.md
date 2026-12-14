# Triple — ChronoForge strengthen synthesis

**Runners:** DeepSeek `deepseek-chat` + Qwen Max `qwen4-max` + principal.  
Date: 2026-12-14. Not PASS / not soak.

## Consensus MUST → v0.1.1

1. `doctor` (dual run + first divergence) — both HIGH  
2. Failure `bundle` + fingerprint — both HIGH  
3. Replay self-contained / fail-closed — both HIGH  
4. `VirtualClock.peek_next` / O(k) advance — both  
5. `explain` plain language — both (UX HIGH for beginners)  
6. Docs: purpose / not-for / glossary / beginner RU+EN / honesty matrix — both  
7. Mailbox + partition + crash (minimal first-class) — DeepSeek MUST / Qwen SHOULD→include lite  
8. `explore --seeds N --until-fail` — both SHOULD→include  

## Defer (later)

- Full MCP server  
- HTML Honesty Console  
- Integrated shrink rewriting SeedTree choice tape end-to-end (keep improved witness shrink + minimal-seed search via explore)  
- Disk faults / hypervisor  

## Ship gate

`unittest` green + CLI: doctor / bundle / explain / explore / honesty / run / shrink / lint.
