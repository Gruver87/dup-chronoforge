# Changelog

## 0.1.1 — 2026-12-14

Strengthen wave (DeepSeek + Qwen Max + principal peer-gap audit):

- `doctor` — dual-run determinism + first divergence (`--ci`)
- `bundle.json` + fingerprint hand-off; `chronoforge bundle`
- `explain` EN/RU for check / doctor / bundle
- `explore` seed search (`--until-fail` default)
- `honesty` matrix CLI
- `VirtualClock.peek_next` / `advance_to` (no O(delay) spin)
- `SimNetwork` mailbox + partition; fault `crash`
- Docs: BEGINNER EN/RU, GLOSSARY, PURPOSE; README accessibility table
- Replay reads `bundle.json` self-contained

Not PASS. Not soak. Local DST only.

## 0.1.0 — 2026-12-14

Initial public kernel: vtime, sched, cassette, trace, faults, shrink, props, lint, CLI.
