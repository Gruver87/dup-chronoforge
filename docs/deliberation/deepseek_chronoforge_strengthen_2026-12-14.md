# DeepSeek — ChronoForge strengthen

**Runner: deepseek-chat @ https://api.deepseek.com/v1**

---

## PEER_MATRIX

Честно, без маркетинга. «Есть» = работает как first-class, «частично» = есть зачаток, «нет» = отсутствует.

| Возможность | Antithesis/OpenThesis | Hairspring | TigerBeetle VOPR | FoundationDB sim | faultline/Moonpool/Moirae | ChronoForge v0.1.0 |
|---|---|---|---|---|---|---|
| Virtual clock | да (hypervisor) | да | да | да | да | **да** (но O(delay) advance) |
| Deterministic scheduler + seed tree | да | да | да | да | да | **да** |
| Record/replay cassette | да | да | да | да | частично | **да** (strict) |
| Trace hash | да | да | да | да | частично | **да** |
| Fault injection (timeout/dupe/drop/reorder) | да | да | да | да | да | **да** |
| Network / mailbox / partition first-class | да | да | да | да | да | **нет** |
| Crash/restart task fault | да | да | да | да | да | **нет** |
| Disk / fs faults | да | частично | да | да | частично | **нет** |
| `doctor` (двойной прогон + первая дивергенция) | да | **да** | да (VOPR) | да | частично | **нет** |
| Integrated shrinking по choice-sequence | да | да | да | да | да | **нет** (shrink по send-списку) |
| Seed exploration / fuzz | да | да | да | да | да | **нет** |
| Failure bundle (seed+commit+trace+cassette+invariant) | да | да | **да** (VOPR bundle) | да | частично | **нет** |
| Liveness / starvation / deadlock invariants | да | частично | да | да | частично | **нет** (только orphans) |
| MCP сервер | нет | **да** | нет | нет | нет | **нет** |
| Honesty matrix backends | да | **да** | нет | нет | нет | **нет** |
| HTML / localhost отчёт | да | да | нет | нет | частично | **нет** |
| Plain-language `explain` | нет | частично | нет | нет | нет | **нет** |
| Code/agent fingerprint в cassette | да | да | да (commit) | да | частично | **нет** |
| Beginner track / глоссарий | частично | да | нет | нет | нет | **нет** (EN-only) |
| Hypervisor / KVM | **да** | нет | нет | нет | нет | **нет** (и не будет) |

Вывод: ChronoForge силён в «ядро детерминизма» (clock, seed, cassette, trace, faults, invariants), но проигрывает всем peers в **дисциплине воспроизведения** (doctor, bundle, integrated shrink) и в **сетевой/краш-модели**. Это ровно те дыры, что в pre-scan.

## VULNS

Severity: high = ломает доверие к DST-обещанию; med = больно, но обходимо; low = UX/долг.

**HIGH**

- **V1. Нет `doctor`.** Нет способа за один шаг доказать «этот seed детерминирован». Без него любой witness — на честном слове. (pre-scan #1)
- **V2. Shrink не integrated.** Shrink по списку send-событий мутанта, а не по choice-sequence сида. Результат: минимальный witness не воспроизводится тем же seed → нарушено главное свойство DST. (pre-scan #3)
- **V3. Replay CLI не самодостаточен.** Не всегда грузит cassette/scenario из run-артефакта; seed из `run.json` парсится криво. Replay — это контракт, он сломан. (pre-scan #2)
- **V4. Нет failure bundle.** Нет единого артефакта (seed+commit+trace+cassette+invariant+git). Без него witness нельзя передать коллеге/в CI. (pre-scan #12)
- **V5. Cassette без fingerprint.** Нет версии agent/code fingerprint в артефакте → replay «прошёл», а код другой. Молчаливый false-green. (pre-scan #11)
- **V6. Нет crash/restart task fault.** DST без crash-модели — это не DST для agent stacks, где рестарт агента — базовый сценарий. (pre-scan #6)
- **V7. Нет network/mailbox/partition.** Агентные стеки — это сообщения. Без first-class mailbox и partition нельзя выразить половину реальных багов. (pre-scan #5)

**MED**

- **V8. Нет explore/fuzz.** Один seed — не поиск. Нет «прогнать N сидов, найти первый падёж». (pre-scan #4)
- **V9. Liveness/starvation/deadlock не покрыты.** Только orphans. Голодание агента в очереди не поймается. (pre-scan #13)
- **V10. VirtualClock.advance(1) в цикле — O(delay).** На больших задержках симуляция квадратично тормозит; нет `peek_next`. (pre-scan #10)
- **V11. Scheduler priority — rand при spawn, без docs.** Порядок ready heap (prio, seq) ок, но не описан → пользователь не может предсказать поведение. (pre-scan #14)
- **V12. Нет MCP.** Агенты не могут сами запускать DST. Для «agent stacks» это продуктовый разрыв. (pre-scan #8)
- **V13. Нет `explain`.** Новичок видит «invariant violated: no_double_send», не понимает почему. (pre-scan #7)

**LOW**

- **V14. Docs EN-only, нет «для кого / не для кого», глоссария, PowerShell путей, beginner track.** (pre-scan #9)
- **V15. Нет Honesty Console / HTML.** Нет быстрого «что реально проверено, что нет». (pre-scan #15)
- **V16. Нет honesty matrix backends.** Не заявлено явно, что ChronoForge НЕ проверяет (реальный network, реальный fs, реальный OS scheduler).

## PURPOSE

**Для кого.** Python-разработчики агентных стеков (inbox-агенты, tool-calling, очереди сообщений, ретраи), которым нужно **локально, без hypervisor и без облака** воспроизводимо ловить баги: double-send, orphans, budget overrun, deadlock, starvation, поведение под timeout/dupe/drop/reorder/crash. Также — CI-инженеры, которым нужен детерминированный witness в артефакте, и DST-специалисты, которым нужен предсказуемый API и стабильная схема bundle.

**Для кого НЕТ.** Не для проверки реального сетевого стека, реальной ФС, реального OS-планировщика, реальных внешних API. Не для production-мониторинга. Не для замены Antithesis/OpenThesis на уровне hypervisor. Не для языков кроме Python (в v0.1). Не для «доказательства корректности» — только для поиска и воспроизведения падений.

**Миссия (1 абзац).** ChronoForge даёт Python-агентным стекам детерминированную песочницу, в которой любой баг — это **seed + choice-sequence + cassette + trace_hash + invariant**, воспроизводимый на другой машине одной командой `chronoforge replay <bundle>`, а честность обеспечивается fail-closed: если replay не совпал по trace_hash или fingerprint — это ошибка, а не «ну наверное ок». Мы не прячем, что не моделируем (hypervisor, реальная сеть, реальный диск), и всегда возвращаем `ready: false` в отчётах, пока инвариант не доказан на конкретном seed.

**Anti-goals.**
- Не строить hypervisor/KVM/VM-изоляцию.
- Не заявлять «проверено в production».
- Не делать «магический» fuzz без воспроизводимого witness.
- Не скрывать ограничения за зелёными галочками.
- Не заменять `doctor` «надеждой на детерминизм».
- Не вводить L1/blockchain/токены.
- Не требовать внешнего аудита для базового доверия — доверие через воспроизводимость.

## STRENGTHEN_PLAN

Одна интенсивная сборка. Всё реализуемо на чистом Python, без hypervisor/KVM.

**MUST (ядро доверия — без этого v0.1.1 нельзя называть DST)**

1. **`chronoforge doctor <seed|run.json>`** — двойной прогон, сравнение trace_hash, отчёт первой дивергенции (event index, поле, expected/actual). Exit code fail-closed. (V1)
2. **Integrated shrink по choice-sequence.** Shrinker работает на `SeedTree` choice-sequence, а не на send-списке. Результат — новый seed, который воспроизводит минимальный witness. Проверка: `doctor` на уменьшенном seed проходит. (V2)
3. **Replay CLI v2.** `chronoforge replay <run_dir|bundle.json>` — самодостаточно грузит scenario+cassette+seed+fingerprint. `run.json` schema v1 с явными полями `seed`, `choice_seq_hash`, `cassette_path`, `trace_hash`, `agent_fingerprint`, `git_commit`. Fail-closed при несовпадении fingerprint. (V3, V5)
4. **Failure bundle.** `chronoforge bundle <run_dir>` → `bundle.json` + `cassette.jsonl` + `trace.jsonl` + `invariant.json` + `git.txt`. Схема версионируется (`bundle_schema: 1`). (V4)
5. **Cassette fingerprint.** В cassette header: `agent_fingerprint` (hash исходников агента + scenario), `chronoforge_version`, `python_version`. Replay сверяет. (V5)
6. **Crash/restart task fault.** `FaultInjector.crash(task_id, at_event)` + `restart(task_id, delay)`. Инвариант: после restart задача не теряет inbox-сообщения (или явно фиксирует потерю как orphan). (V6)
7. **Mailbox + partition first-class.** `SimNetwork` с `send/recv/partition/heal`, детерминированный порядок доставки, `partition` как fault. Инварианты: `no_message_loss`, `no_duplicate_delivery` (отдельно от `no_double_send`). (V7)
8. **`chronoforge explain <bundle>`** — plain-language: «Агент A отправил сообщение дважды, потому что timeout на шаге 3 сработал до ack; инвариант no_double_send нарушен на событии 42». (V13)
9. **Docs: «для кого / не для кого», глоссарий, PowerShell пути, beginner track.** (V14)
10. **Honesty matrix в README + `chronoforge honesty`** — таблица «что моделируем / что нет» (network: simulated only; fs: none; OS scheduler: none; hypervisor: none). (V16)

**SHOULD (сильно поднимает ценность, но не блокирует v0.1.1)**

11. **`chronoforge explore --seeds N --until-fail`** — прогон N сидов, останов на первом падении, авто-bundle. (V8)
12. **Liveness invariants:** `no_starvation(task, max_wait)`, `no_deadlock(cycle_detect)`. (V9)
13. **`VirtualClock.peek_next()` + jump-to-next-event.** Убрать O(delay). (V10)
14. **Scheduler docs + `--scheduler-policy` (prio/seq/fifo).** (V11)
15. **MCP сервер (stdio):** tools `run`, `replay`, `doctor`, `shrink`, `explain`, `bundle`. Read-only по умолчанию, fail-closed. (V12)
16. **HTML report (localhost, статика):** seed, trace_hash, invariant, первая дивергенция, ссылки на bundle. (V15)

**LATER (после v0.1.1)**

17. Disk/fs fault model (виртуальный fs с latency/error).
18. Multi-agent scenario DSL.
19. Backends honesty matrix (in-memory / subprocess / future).
20. `chronoforge diff <bundleA> <bundleB>` — сравнение двух падений.

## BEGINNER_PACK

Цель: за 5 минут новичок получает **первый witness** и понимает, что произошло.

1. **`pip install dup-chronoforge`** → `chronoforge init demo` создаёт `demo/` с inbox-агентом и scenario.
2. **`chronoforge run demo --seed 1`** → зелёный прогон, печатает `trace_hash`, `ready: false` (честно: один seed — не доказательство).
3. **`chronoforge doctor demo --seed 1`** → «детерминизм подтверждён: два прогона совпали по trace_hash».
4. **`chronoforge run demo --seed 42 --fault timeout`** → падение, авто-bundle в `runs/<id>/`.
5. **`chronoforge explain runs/<id>/bundle.json`** → plain-language: «на событии 7 агент отправил дважды, потому что timeout сработал до ack; инвариант no_double_send».
6. **`chronoforge shrink runs/<id>/bundle.json`** → минимальный seed, `doctor` на нём зелёный.
7. **`chronoforge replay runs/<id>/bundle.json`** → воспроизводит то же падение на другой машине.

Docs: `docs/beginner/quickstart.md` (EN + RU), `docs/glossary.md` (seed, choice-sequence, cassette, trace_hash, invariant, witness, bundle, fail-closed, ready:false), PowerShell-варианты всех команд, раздел «для кого / не для кого» в `README.md` первой строкой.

Критерий готовности: новый человек без DST-опыта проходит 7 шагов и может объяснить своими словами, что такое witness и почему `ready: false`.

## SPECIALIST_PACK

Что нужно senior DST-инженеру, чтобы доверять ChronoForge в CI.

1. **API stability.** `chronoforge.api` с явным `__all__`, semver-политикой: `VirtualClock`, `SeedTree`, `Scheduler`, `Cassette`, `TraceLog`, `FaultInjector`, `Invariant`, `Bundle`. Всё остальное — internal. Deprecation policy в `docs/api_stability.md`.
2. **Bundle schema v1** (`docs/bundle_schema.md`): JSON Schema, поля `bundle_schema`, `seed`, `choice_seq_hash`, `cassette_path`, `trace_hash`, `agent_fingerprint`, `chronoforge_version`, `python_version`, `git_commit`, `invariant`, `first_divergence`. Fail-closed при неизвестной версии.
3. **CI-контракт.** `chronoforge doctor --ci` → exit 0 только если двойной прогон совпал и fingerprint совпал. `chronoforge replay --ci` → exit 0 только если trace_hash совпал. GitHub Actions пример в `docs/ci.md`.
4. **Determinism guarantees doc** (`docs/determinism.md`): что именно детерминировано (порядок событий, порядок доставки, порядок ready heap), что НЕ детерминировано (Python hash seed — фиксируется, время ОС — не читается, random — только через SeedTree). Явный запрет `random`/`time` в агентах + lint-правило.
5. **Invariant API.** Пользовательские инварианты: `@invariant("name")` с доступом к trace и state. Встроенные: `no_double_send`, `no_orphans`, `budget`, `no_message_loss`, `no_duplicate_delivery`, `no_starvation`, `no_deadlock`.
6. **Shrink contract.** `shrink(bundle) -> bundle'` с гарантией: `doctor(bundle'.seed)` зелёный, `replay(bundle')` воспроизводит тот же invariant. Property-тест на shrinker в CI.
7. **MCP сервер** (stdio, JSON-RPC): tools `run`, `replay`, `doctor`, `shrink`, `explain`, `bundle`; resources `bundle://<id>`; fail-closed, read-only по умолчанию, явный `--allow-write` для `run`.
8. **Honesty matrix** в `docs/honesty.md`: таблица «моделируем / не моделируем / как проверено». `chronoforge honesty` печатает её.
9. **Repro на другой машине:** `chronoforge replay bundle.json` проверяет `python_version` (warn при mismatch), `agent_fingerprint` (fail при mismatch), `chronoforge_version` (fail при major mismatch).
10. **Benchmarks:** `chronoforge bench` — время на 10k событий, O(1) advance после `peek_next`.

## BUILD_SPEC

Конкретика для MUST-списка. Модули, команды, файлы docs.

**Модули (`chronoforge/`)**

- `doctor.py` — `run_twice(scenario, seed) -> DoctorReport`; `first_divergence(trace_a, trace_b) -> Divergence(index, field, expected, actual)`; CLI `doctor`.
- `shrink.py` — переписать: `shrink_choice_seq(seed_tree, predicate) -> Seed`; ddmin по choice-sequence; пост-проверка `doctor` на результате. Удалить shrink по send-списку.
- `bundle.py` — `Bundle` dataclass, `write_bundle(run_dir) -> Path`, `read_bundle(path) -> Bundle`, `verify_bundle(bundle) -> VerifyResult` (fingerprint, trace_hash, schema). JSON Schema в `schemas/bundle_v1.json`.
- `cassette.py` — добавить header: `agent_fingerprint`, `chronoforge_version`, `python_version`, `scenario_hash`. `Cassette.verify_fingerprint(agent_src) -> bool`.
- `fingerprint.py` — `agent_fingerprint(paths) -> str` (sha256 отсортированных исходников + scenario).
- `faults.py` — добавить `crash(task_id, at_event)`, `restart(task_id, delay)`; `FaultInjector` API стабилен.
- `network.py` — `SimNetwork`: `send(from, to, msg)`, `recv(task_id)`, `partition(a, b)`, `heal(a, b)`; детерминированный порядок; интеграция с `Scheduler` и `VirtualClock`.
- `invariants.py` — добавить `no_message_loss`, `no_duplicate_delivery`; `@invariant` декоратор; реестр.
- `explain.py` — `explain(bundle) -> str`; шаблоны plain-language по типу инварианта; ссылка на событие и поле.
- `honesty.py` — `HONESTY_MATRIX` (dict), `render() -> str`; CLI `honesty`.
- `cli.py` — команды: `run`, `replay`, `doctor`, `shrink`, `bundle`, `explain`, `honesty`, `lint`. Все с `--ci` (fail-closed exit codes) и `--json`.
- `run_artifact.py` — `run.json` schema v1: `seed`, `choice_seq_hash`, `cassette_path`, `trace_hash`, `agent_fingerprint`, `git_commit`, `chronoforge_version`, `python_version`. Парсер seed — строгий (int, не строка с мусором).

**CLI (must)**

```
chronoforge run <scenario> --seed N [--fault ...] [--ci] [--json]
chronoforge replay <run_dir|bundle.json> [--ci] [--json]
chronoforge doctor <scenario|run.json> --seed N [--ci] [--json]
chronoforge shrink <bundle.json> [--ci] [--json]
chronoforge bundle <run_dir> [--out PATH]
chronoforge explain <bundle.json>
chronoforge honesty [--json]
chronoforge lint <scenario>
```

Exit codes: `0` ok, `1` invariant violated, `2` determinism/fingerprint mismatch (fail-closed), `3` usage error.

**Docs (`docs/`)**

- `README.md` — первая строка: «для кого / не для кого»; honesty matrix; `ready: false` объяснение.
- `docs/beginner/quickstart.md` — 7 шагов, EN + RU, PowerShell варианты.
- `docs/glossary.md` — seed, choice-sequence, cassette, trace_hash, invariant, witness, bundle, fail-closed, ready:false, partition, crash.
- `docs/bundle_schema.md` — JSON Schema v1 + пример.
- `docs/determinism.md` — что детерминировано / что нет; запрет `random`/`time`.
- `docs/api_stability.md` — semver, `__all__`, deprecation.
- `docs/ci.md` — GitHub Actions пример с `doctor --ci` и `replay --ci`.
- `docs/honesty.md` — таблица «моделируем / не моделируем / как проверено».
- `docs/explain.md` — примеры вывода `explain` для каждого инварианта.

**Тесты (must)**

- `tests/test_doctor.py` — двойной прогон совпадает; искусственная дивергенция ловится с правильным index/field.
- `tests/test_shrink.py` — property: `doctor(shrink(b).seed)` зелёный; `replay(shrink(b))` воспроизводит invariant; размер choice-seq ≤ исходного.
- `tests/test_bundle.py` — round-trip, schema validation, fingerprint mismatch → exit 2.
- `tests/test_replay.py` — replay из bundle без исходного run_dir; seed парсится строго.
- `tests/test_network.py` — partition/heal, no_message_loss, no_duplicate_delivery.
- `tests/test_crash.py` — crash/restart, orphan detection.
- `tests/test_explain.py` — снапшоты plain-language вывода.

**Критерий готовности сборки:** `doctor` + integrated shrink + bundle + replay v2 + fingerprint + crash + network + explain + honesty + docs проходят на demo-сценарии; `chronoforge honesty` печатает матрицу; `ready: false` присутствует во всех отчётах; ни одна команда не возвращает exit 0 при несовпадении fingerprint или trace_hash.
