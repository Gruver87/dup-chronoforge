# Limits — что ChronoForge моделирует и чего нет

ChronoForge — **in-process** симулятор логики агента, не гипервизор и не боевой аудит.

## Моделирует (локально)

| Область | Как |
|---------|-----|
| Время | Виртуальные часы, не wall-clock |
| Планировщик | Seeded choices / seed tree |
| LLM / tools | Cassette (запись / строгий replay) |
| Сеть | По умолчанию offline; hybrid — opt-in allowlist |
| Диск | Sim lite (flush / crash / torn), не реальный fsync |
| История | Elle-inspired lite (в т.ч. dsg-g0), не полный Jepsen |

## Не ловит / не утверждает

- Реальный TCP/TLS и сетевые атаки «в проде»
- Потоки ОС / настоящий scheduler
- Гипервизор / VM-класс (Antithesis / VOPR full-system)
- Wall-clock, NTP, «агент безопасен»
- Полный Elle (G1a/G1b/G-single/G2) — см. `history-coverage`
- Binary portable ship (*nix tar бинарника) — pip / install.sh

## Как читать результат

Совпадение `trace_hash` / зелёный `doctor` значит: **эти байты прогона воспроизвелись** при том же сиде и окружении. Это удобно для регресса — это не бейдж «готово к бою».

Карта ограничений и gaps: `chronoforge honesty --json` → `gap_table`.

Peers (для сравнения дисциплины, не клоны): [`PEERS.md`](PEERS.md).
