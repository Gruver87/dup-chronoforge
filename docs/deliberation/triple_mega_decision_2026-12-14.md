# Triple decision — mega flagship

Date: 2026-12-14. Not PASS / not soak.

## Runners (real)

- DeepSeek: `deepseek-chat @ https://api.deepseek.com/v1`
- Qwen Max: `qwen4-max @ https://token-plan.ap-southeast-1.maas.aliyuncs.com/compatible-mode/v1`
- Principal: Composer (lead)

## Vote

| Member | Winner |
|--------|--------|
| DeepSeek | A CHRONOFORGE |
| Qwen Max | A CHRONOFORGE |
| Principal | A CHRONOFORGE |

**Selected:** `dup-chronoforge` — deterministic agent-stack simulator (virtual time, seeded scheduler, LLM cassettes, schedule shrinking). Local. No external audit required to launch.

## Build order

Follow DeepSeek+Qwen BUILD_SPEC intersection: vtime → sched → cassette → trace → faults → shrink → props → CLI → examples → tests.
