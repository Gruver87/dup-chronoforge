# Qwen Max — ChronoForge strengthen

**Runner: qwen4-max @ https://token-plan.ap-southeast-1.maas.aliyuncs.com/compatible-mode/v1**

---

## PEER_MATRIX

Легенда: `+` есть (по публичному описанию/докладам), `±` частично/иная форма, `?` нет проверенных данных — не выдумываю, `—` нет у нас.
Колонка CF — состояние v0.1.0 до этой сборки.

| Возможность | Antithesis / OpenThesis | Hairspring | faultline (Go) | Moonpool (Rust) | Moirae (TS) | TB VOPR | FDB sim | Hypothesis | **ChronoForge v0.1.0** |
|---|---|---|---|---|---|---|---|---|---|
| Детерминизм уровня процесса/языка | `+` (весь стек, hypervisor) | `+` | `+` | `+` | `+` | `+` | `+` | `+` (в рамках теста) | `±` in-proc asyncio, границы не закрыты fail-closed |
| Виртуальные часы | `+` | `+` | `+` | `+` | `+` | `+` | `+` | `—` | `+`, но `advance(1)` O(delay), нет `peek_next` |
| Seed → воспроизводимость | `+` | `+` | `+` | `+` | `+` | `+` seed+commit | `+` | `+` | `±` seed есть, fingerprint кода нет |
| Doctor / двойной прогон на недетерминизм | `±` (внутр. триаж) | `+` | `?` | `?` | `?` | `±` | `±` | `—` | `—` **дыра #1** |
| Integrated shrinking по choice-sequence | `±` | `+` (shrink) | `?` | `?` | `?` | `—` (seed-level) | `—` | `+` эталон | `—` ddmin по send-списку (некорректная база) |
| Replay-бандл (seed+commit+trace+cassette) | `+` | `+` | `?` | `?` | `?` | `+` | `+` | `±` example DB | `—` артефакты рассыпаны |
| Автономный поиск падений (explore/fuzz) | `+` | `±` | `?` | `?` | `?` | `+` VOPR loop | `+` Joshua | `+` | `—` |
| Сеть/партиции как first-class | `+` | `±` backends | `?` | `?` | `?` | `+` network faults | `+` | `—` | `—` FaultInjector поверх effect, не link |
| Crash/restart процесса/таска | `+` | `?` | `?` | `?` | `?` | `+` replica restart | `+` | `—` | `—` |
| Disk/IO faults | `+` | `±` | `?` | `?` | `?` | `+` | `+` | `—` | `—` (и не заявляем) |
| Liveness / deadlock / starvation | `+` | `?` | `?` | `?` | `?` | `+` | `+` | `—` | `—` только orphans |
| Coverage/feedback-guided поиск | `+` | `?` | `?` | `?` | `?` | `±` | `±` | `+` | `—` |
| MCP для агентов | `?` | `+` | `?` | `?` | `?` | `—` | `—` | `—` | `—` |
| Plain-language explain / отчёт | `+` триаж-репорты | `±` | `?` | `?` | `?` | `—` | `—` | `±` repr примера | `—` |
| Honesty matrix бэкендов | `±` | `+` | `?` | `?` | `?` | `n/a` | `n/a` | `n/a` | `—` |
| Локальность, zero-infra, pip install | `—` (коммерч./тяжёлый) | `+` | `+` | `+` | `+` | `±` (Zig-стек) | `—` (тяжёлый) | `+` | `+` **наше преимущество** |
| Python agent stack нативно | `±` (любой код, но дорого) | `?` | `—` | `—` | `—` | `—` | `—` | `+` | `+` **наша ниша** |

Честный вывод: мы не конкурент hypervisor-детерминизму и не VOPR по глубине fault-модели. Мы — **локальный, дешёвый, воспроизводимый DST для Python-агентов**, и сейчас у нас худшая в классе дисциплина воспроизводимости (нет doctor, нет bundle, нет fingerprint) и **некорректная база шринка**. Это чинится в первую очередь, всё остальное — потом.

---

## VULNS

### Технические (ядро)

| ID | Дыра | Sev | Конкретный отказ | Куда чинить |
|---|---|---|---|---|
| T1 | Shrink мутирует список `effect.send`, а не choice-поток | **high** | Мутант невалиден (агент физически не может так себя вести), но классифицируется как «не упало» → ddmin выкидывает load-bearing события → «минимальный» witness невоспроизводим и lying | `shrink/tape.py` |
| T2 | Replay fail-open: при отсутствии/несовпадении cassette тихо уходит в fresh-record | **high** | «Реплей подтвердил» на другом исполнении. Прямое нарушение fail-closed | `cli.replay`, `record/bundle.py` |
| T3 | Нет code/agent fingerprint в артефакте | **high** | Replay на изменённом коде даёт «то же падение» или «не упало» без пометки drift | `record/bundle.py` |
| T4 | Нет doctor: нельзя отличить баг агента от недетерминизма харнесса | **high** | Ложные witness'ы от `set`-итерации, `uuid4`, `time.time`, `PYTHONHASHSEED`; их шринкают и репортят как баги продукта | `doctor/` |
| T5 | Boundary lint не покрывает реальные источники энтропии | **high** | `random.*` глобальный, `os.urandom`, `hash(str)`, итерация `set`, `asyncio.sleep`, `ThreadPoolExecutor`, `datetime.now` | `check/lint.py` |
| T6 | `VirtualClock.advance(1)` в цикле | **high** | O(delay) → бюджет шагов кончается раньше симуляции → «нет witness» вместо «не досчитали». Ложь через умолчание | `core/clock.py` |
| T7 | Seed из `run.json` парсится неоднозначно (int/hex/str) | **high** | Тот же «seed» даёт другое дерево → невоспроизводимость при копипасте | `core/seed.py`, `cli` |
| T8 | Приоритет при spawn = rand вне записанного choice | med | Порядок ready-heap зависит от нерасписанной энтропии; replay расходится молча | `core/sched.py` |
| T9 | Коллизии label в SeedTree | med | Два узла с одним label → один поток, скрытая корреляция, шринк «залипает» | `core/seed.py` |
| T10 | `trace_hash` без канонизации (float, порядок ключей, non-UTF8) | med | Ложные дивергенции в doctor и ложные совпадения при разных трейсах | `trace/log.py` |
| T11 | Нет liveness/deadlock/starvation | med | Весь класс «агент завис/голодает» невидим; no_double_send создаёт ложное ощущение покрытия | `check/invariants.py` |
| T12 | Запись артефактов неатомарна | med | Падение посреди run → полу-бандл, который replay принимает | `record/bundle.py` |
| T13 | Нет crash/restart и stable-store границы | med | Retry-логика агентов не проверяется на потерю in-memory состояния | `faults/`, `core/world.py` |
| T14 | Сеть не first-class (drop/dupe/reorder на effect, не на link) | med | Нельзя выразить partition, асимметричную задержку, inbox-очередь; fault-модель уже реального мира | `net/` |
| T15 | Нет budget/вердикта «inconclusive» | med | Исчерпание бюджета выглядит как чистый прогон | `core/world.py`, exit codes |

### Продуктовые / UX

| ID | Дыра | Sev | Эффект |
|---|---|---|---|
| P1 | Нет единого failure bundle | **high** | Witness нельзя передать коллеге/агенту; «упало у меня» |
| P2 | Нет `explain` | **high** | Новичок видит JSON-трейс и уходит; порог входа > 30 мин |
| P3 | Docs EN-only, нет «для кого / не для кого», нет PowerShell | **high** | RU-аудитория и Windows-новички отваливаются на первом шаге |
| P4 | Нет honesty matrix бэкендов | med | Пользователь думает, что покрыты threads/real IO/disk. Завышенные ожидания = главный репутационный риск |
| P5 | Нет MCP | med | Агенты не могут сами запускать/триажить; peers уже умеют |
| P6 | Нет HTML/localhost-отчёта | low | Шаринг witness'а = пересылка папки |
| P7 | Нет explore | med | Продукт «проверяет заданный сценарий», а не «ищет падения» — ценность ниже заявленной |
| P8 | Нет стабильного API/схемы | med | Первый же рефактор ломает сценарии пользователей |

---

## PURPOSE

**Миссия (1 абзац).** dup-chronoforge — локальный детерминированный симулятор для Python agent stacks: он даёт агенту виртуальное время, seeded планировщик и управляемые сбои (timeout/dupe/drop/reorder), записывает каждый недетерминированный выбор в воспроизводимую ленту и, когда инвариант нарушен, выдаёт **минимальный воспроизводимый witness-бандл** (seed + commit + fingerprint + cassette + trace + choices + объяснение на человеческом языке). Мы не доказываем корректность — мы делаем падения дешёвыми, повторяемыми и пересылаемыми. Отсутствие witness — это факт о нашем поиске, а не свойство вашего агента; поэтому `ready` всегда `false`, а зелёного вердикта в CLI не существует.

**Для кого:**
- Инженер Python-агента (LLM-оркестратор, tool-calling, retry/queue/inbox), у которого «иногда дублируется отправка» и «иногда зависает».
- Команда, которой нужен регресс на конкретный инцидент: один seed в CI вместо флаки-теста.
- Агент-разработчик (LLM), которому нужен машинный контракт: `--json`, exit codes, bundle, MCP.
- Исследователь DST, которому нужна дешёвая песочница без инфраструктуры.

**Для кого НЕ:**
- Тем, кто ищет доказательство отсутствия багов / формальную верификацию / сертификацию.
- Тем, кому нужен детерминизм нативных расширений, threads, CUDA, реального сокета, БД, ФС — мы этого не симулируем и **отказываемся запускать**, а не притворяемся.
- Тем, у кого баг живёт в реальной сети/железе/таймингах ОС (нужен hypervisor-класс, не мы).
- Тем, кому нужен load/stress/latency-бенчмарк: виртуальное время не измеряет производительность.
- Продакшн-рантайм, оркестратор, мониторинг. Это тест-харнесс.

**Anti-goals:** не выдавать «корректно»; не гнаться за строками покрытия; не поддерживать threads/processes/real-IO «на честном слове»; не клонировать Antithesis; не расти в блокчейн/L1/консенсус; не требовать внешнего аудита для релиза; не делать GUI-платформу; не автофиксить код агента; не расширять fault-модель быстрее, чем растёт способность её воспроизвести (doctor+bundle — предпосылка любой новой фичи).

---

## STRENGTHEN_PLAN

Одна интенсивная сборка. Порядок волн — по зависимостям, не по желанию. sizes: S ≤ ~1 файл, M ≈ 2–4 файла, L ≈ подсистема.

### MUST (волна 1 → 3)

| # | Задача | Size | Закрывает | Критерий готовности (проверяемый) |
|---|---|---|---|---|
| M1 | **ChoiceTape**: весь недетерминизм через `world.choose(label, kind, ...)`; лента в `choices.jsonl`; forced-replay с `ChoiceMismatch` → вердикт `invalid` | L | T1,T8,T9 | Ни одного прямого `rng.*` вне `choose`; grep-тест + lint-правило на ядро |
| M2 | **VirtualClock**: heap таймеров, `peek_next()`, `advance_to_next()`, `advance(dt)` O(k log n), `run_until_quiescent(budget)` | M | T6 | Бенч: 10^6 виртуальных мс с 10 таймерами < 10^4 pop-операций; `advance(1)`-цикл удалён из ядра и примеров |
| M3 | **Bundle v1** (`cf-bundle/1`): атомарная запись (`tmp`+`rename`), manifest с fingerprint, JSON Schema, `bundle verify` | L | T3,T12,P1 | `verify` ловит подмену любого файла; прерванный run не оставляет валидный бандл |
| M4 | **Replay artifact-first, fail-closed**: всё из manifest; отсутствующая cassette → exit 4; fingerprint mismatch → вердикт `drift`, exit 3; `--override` логируется в manifest | M | T2,T7 | Тесты: подмена кода, удаление cassette, seed из строки/hex — все дают отказ, не «реплей ok» |
| M5 | **Doctor**: двойной in-proc прогон + `--cross-process` (PYTHONHASHSEED 0/1/random), первая дивергенция со структурным diff и эвристикой источника | L | T4,T10 | Намеренно недетерминированный агент → doctor exit 3 с указанием шага и подозрения (`set-iteration`/`wall-clock`/`unrecorded-choice`) |
| M6 | **Integrated shrink по ленте**: ddmin по чанкам + per-entry минимизация + structural (удаление spawn-поддеревьев); accept только при том же invariant id и валидной ленте | L | T1 | На демо-баге: минимальный witness ≤ N choices, повторный replay минимума даёт тот же `trace_hash`; невалидные кандидаты никогда не считаются успехом |
| M7 | **Liveness-инварианты**: `no_deadlock` (кворесценция + `scenario.done()`), `no_starvation(virtual_ms)`, `bounded_progress` как метрика (не инвариант, по умолчанию off) | M | T11 | Демо-deadlock сценарий даёт witness; честный «не досчитали» → `inconclusive`, exit 5 |
| M8 | **Boundary lint v2** + honesty matrix в коде: запрет `random/os.urandom/uuid4/time.time/datetime.now/asyncio.sleep/threads/subprocess/socket/set-iter` в зоне агента; отказ вместо тихой деградации | M | T5,P4 | Каждый запрещённый паттерн имеет тест-фикстуру; `lint --json` машинный |
| M9 | **explain** (RU+EN): шаблон на инвариант + слайс трейса + load-bearing choices из шринка + команда повтора + honesty-футер | M | P2 | Новичок по `explain.md` понимает падение без чтения трейса (проверка на 3 демо) |
| M10 | **Beginner docs RU/EN**: для кого/не для кого, глоссарий, quickstart 4 команды, bash+PowerShell, FAQ «почему нет зелёного вердикта» | M | P3 | Проход quickstart «с нуля» на Windows PowerShell и Linux по документу, без устных пояснений |
| M11 | **Exit-code/вердикт контракт**: `no_witness / witness / drift / invalid / inconclusive / error`, `ready:false` во всех выводах, `--json` на каждой команде | S | T15,P8 | Таблица кодов в docs + CI-тест на каждый код |

### SHOULD (если волна MUST закрыта)

| # | Задача | Size | Зачем |
|---|---|---|---|
| S1 | **explore v0**: бюджетный поиск по seed-пространству от meta-seed, дедуп по failure signature (invariant id + нормализованный хвост trace), корпус witness-бандлов, `--max-runs/--max-steps` | L | Дыра #4; сам поиск детерминирован и воспроизводим |
| S2 | **net v0**: `Link`/`Mailbox`/`PartitionMatrix` как first-class; латентность/dupe/drop/reorder переезжают с effect на link; inbox агента через mailbox | L | Дыра #5; без этого fault-модель уже реальности |
| S3 | **crash/restart task fault** + `stable_store` boundary (`persist()/recover()`), in-memory теряется | M | Дыра #6; главный класс retry-багов |
| S4 | **Static HTML report** (`report.html` в бандле, без сервера; `chronoforge report --serve` = localhost) | M | Дыра #15, шаринг |
| S5 | **MCP server (read-only)**: tools `run/replay/doctor/shrink/explain/lint/bundle_inspect`, запись только в workspace, fail-closed на неизвестный scenario | M | Дыра #8 |
| S6 | **Scheduler docs**: политика prio при spawn как явный choice, порядок `(prio, seq)`, fairness-гарантии и их отсутствие | S | Дыра #14 |
| S7 | **API stability**: `chronoforge.api` с `__all__`, deprecation-политика 0.1.x, golden bundles в fixtures | M | Спец-пакет |

### LATER (не в эту сборку)

Coverage/feedback-guided explore · multiverse/branch replay (варьирование одного choice с сохранением префикса) · disk/FS fault model · multi-node sim и репликация · MCP write-tools · plugin entrypoints для сторонних инвариантов/линков · trace-diff визуализация · record-адаптеры для реальных LLM/HTTP-вызовов · CI-ферма параллельного explore.

---

## BEGINNER_PACK

Цель: **5 минут, 4 команды, первый witness на экране, объяснение по-русски.**

1. `pip install -e .` (или `pip install dup-chronoforge`) — без Docker, без БД, без сети.
2. `chronoforge init demo` — создаёт `demo/scenario.py` с built-in inbox-агентом и **намеренным багом**: retry по таймауту без дедупликации.
3. `chronoforge run demo --seed 1` — виртуальное время, FaultInjector задерживает ответ, агент шлёт дважды → инвариант `no_double_send` нарушен. Печать:
   ```
   verdict: witness   invariant: no_double_send   ready: false
   bundle: runs/2f9c…/   seed: 0x01   steps: 148   virtual: 3.2s
   далее: chronoforge explain runs/2f9c…
   ```
4. `chronoforge explain runs/2f9c…` — текст:
   > **Что случилось.** Агент `inbox` отправил сообщение `m#7` дважды: в 1.20s и в 2.40s виртуального времени.
   > **Что подкрутил мир.** Ответ на первый send был задержан на 1200 мс (choice #17), поэтому у агента сработал retry. Дедупликации по `message_id` нет.
   > **Почему это баг, а не шум.** Инвариант `no_double_send` требует ровно одну отправку на `message_id` при любом расписании. Мир имел право задержать ответ.
   > **Как повторить.** `chronoforge replay runs/2f9c…`
   > **Чего это не доказывает.** Мы нашли одно падение на одном расписании. Отсутствие witness на других seed не означает корректность.

Плюс в пакете:
- `chronoforge doctor demo --seed 1` — «сначала убедись, что твой агент детерминирован»; отдельная страница «doctor красный = чинить агента, не харнесс».
- `chronoforge shrink runs/2f9c…` → минимальная лента (например, 3 choices) + `explain` минимума.
- **Глоссарий** (1 строка на термин): seed, seed-tree, choice/лента, virtual time, cassette, trace_hash, witness, shrink, drift, invalid, inconclusive, `ready:false`.
- **«Для кого / не для кого»** одной страницей (текст из PURPOSE).
- **Honesty matrix**: что симулировано (часы, планировщик, линки, сбои) / что реально (запись артефактов на диск) / что запрещено (threads, сокеты, реальные LLM-вызовы вне cassette).
- **PowerShell-блок** рядом с bash: `.\.venv\Scripts\Activate.ps1`, `chronoforge run demo --seed 1`, пути `runs\2f9c…\`, примечание про `Set-ExecutionPolicy -Scope Process`.
- **FAQ**: «почему нет зелёного вердикта», «почему replay отказался (drift)», «почему exit 5 (inconclusive)», «мой агент использует `random` — что делать» (ответ: `world.choose`).
- Beginners track из 5 уроков: witness → doctor → replay → shrink → свой инвариант.

---

## SPECIALIST_PACK

- **API stability.** Публичная поверхность только `chronoforge.api` (`World, VirtualClock, SeedTree, ChoiceTape, Cassette, Scenario, invariant, effect, Link`), `__all__` зафиксирован, всё остальное `_internal`. Политика: ломающие изменения — только minor с `DeprecationWarning` на один релиз; `cf-bundle/1` читается всеми 0.1.x.
- **Bundle schema.** `schemas/cf-bundle-1.json` (JSON Schema draft 2020-12), поля ниже; `chronoforge bundle verify <path>` проверяет схему + все хэши + fingerprint; `bundle export` → один `.zip` для пересылки; `bundle inspect --json`.
- **Вердикт-контракт и exit codes** (никакого зелёного):
  | code | verdict | смысл |
  |---|---|---|
  | 0 | `no_witness` | падений не найдено **в этом поиске**; не доказательство корректности |
  | 1 | `witness` | инвариант нарушен, бандл записан |
  | 2 | `error` | ошибка конфигурации/сценария |
  | 3 | `drift` | fingerprint/детерминизм не совпали, реплей недействителен |
  | 4 | `refused` | fail-closed отказ: нет cassette/схемы/неподдерживаемый бэкенд |
  | 5 | `inconclusive` | бюджет шагов/времени исчерпан |
- **Determinism CI.** Job `doctor-matrix`: каждый пример × {PYTHONHASHSEED 0/1/random} × {ubuntu, windows, macos} × {py3.10…3.13}; кросс-процессное сравнение `trace_hash`. Красный doctor блокирует релиз.
- **Golden bundles.** В репо лежат 3–5 закоммиченных witness-бандлов с ожидаемыми `trace_hash` и минимальными лентами; CI делает `replay` + `bundle verify` + `shrink` и сверяет минимумы. Это регресс на сам шринк и на схему.
- **Perf budget как измерение, не обещание.** `chronoforge bench` печатает steps/sec и pop-операции часов на фикс-сценарии; результат кладётся в CI-артефакт; регресс >20% — предупреждение. Никаких заявлений о скорости в README без числа из этого прогона.
- **Machine interface.** `--json` на всех командах, стабильные ключи, `schema_version` в каждом выводе; MCP-обёртка над тем же слоем (не над CLI-текстом).
- **Extensibility.** Регистрация своих инвариантов (`@invariant(id=..., severity=...)`), fault-политик и линк-моделей через явный реестр; сторонний инвариант обязан декларировать, какие поля трейса читает (для дедуп-сигнатур в explore).
- **Honesty matrix как код.** `chronoforge.backends()` возвращает структуру `supported / simulated / refused`; при попытке запустить неподдерживаемое — exit 4 с текстом, а не деградация.

---

## BUILD_SPEC

### Дерево (новое/изменённое)

```
dup_chronoforge/
  api.py                     NEW  публичная поверхность, __all__
  core/clock.py              MOD  heap[(deadline,seq,cb)]; peek_next/advance_to_next/advance/run_until_quiescent
  core/choice.py             NEW  ChoiceTape, Choice, ChoiceMismatch, ForcedTape
  core/seed.py               MOD  SeedTree.derive(label) через choose; unique-label assert; parse_seed(str|int|hex)->int
  core/sched.py              MOD  spawn prio = world.choose("spawn.prio", index); ready heap (prio,seq)
  core/world.py              MOD  choose(), quiescence(), budget, verdict, stable_store
  net/link.py                NEW (SHOULD) Link, Mailbox, PartitionMatrix
  faults/injector.py         MOD  timeout/dupe/drop/reorder на link; crash_restart (SHOULD)
  record/cassette.py         MOD  schema_version, code_fingerprint, request_fingerprint, strict fail-closed
  record/bundle.py           NEW  write_atomic/read/verify/export, manifest, fingerprint
  trace/log.py               MOD  canonical_json (sort_keys, float repr, utf-8 strict), step.choice_index
  check/invariants.py        MOD  +no_deadlock, no_starvation; bounded_progress=metric
  check/lint.py              MOD  AST-правила v2 + honesty refusals
  shrink/tape.py             NEW  ddmin_chunks + minimize_entries + structural_subtree; accept-rule
  doctor/doctor.py           NEW  double_run, cross_process, first_divergence, suspect heuristic
  explore/search.py          NEW (SHOULD) meta-seed loop, signature dedupe, corpus
  explain/render.py          NEW  templates_ru/en, trace slice, load-bearing choices
  report/html.py             NEW (SHOULD) static report.html
  mcp/server.py              NEW (SHOULD) read-only tools
  cli.py                     MOD  run/replay/doctor/shrink/explain/lint/init/bundle/report/explore/bench
schemas/cf-bundle-1.json     NEW
tests/golden/…               NEW  3–5 бандлов + ожидаемые hash/минимумы
docs/ru/{index,for-whom,glossary,quickstart,doctor,shrink,bundle,honesty,faq,powershell}.md
docs/en/… (зеркало)
```

### Ключевые сигнатуры

```python
# core/choice.py
@dataclass(frozen=True)
class Choice:
    i: int; label: str; kind: Literal["index","int","bool","bytes"]
    value: int | bool | bytes; bound: int | None; site: str; scope: str  # scope = spawn-subtree id

class ChoiceTape:
    def record(self, c: Choice) -> None: ...
    def forced(self, i: int, label: str, kind: str) -> Choice:  # raise ChoiceMismatch
        ...

# core/world.py
def choose(self, label: str, kind: str, *, bound: int | None = None) -> int | bool: ...
def run(self, scenario, *, max_steps: int, max_virtual_ms: int) -> Verdict: ...
# Verdict: no_witness | witness | drift | invalid | inconclusive | error   (ready всегда False)

# core/clock.py
def peek_next(self) -> int | None: ...
def advance_to_next(self) -> int | None: ...      # O(log n)
def advance(self, dt: int) -> int: ...            # O(k log n), k = сработавших таймеров

# doctor/doctor.py
def double_run(scenario, seed: int) -> DoctorReport   # first_divergence: {step, field, a, b, choice_i, actor, suspect}
def cross_process(scenario, seed: int, hash_seeds=("0","1","random")) -> DoctorReport

# shrink/tape.py
def shrink(bundle: Bundle, *, max_runs: int) -> ShrinkResult
# accept(candidate) iff verdict==witness and invariant_id==target and tape_valid
# invalid / error / no_witness / inconclusive -> reject (никогда не accept)

# record/bundle.py
def write_atomic(run_dir, manifest, files) -> Path      # tmp + os.replace, манифест последним
def verify(path) -> VerifyReport                        # schema + hashes + fingerprint
def fingerprint() -> dict                               # модули агента sha256-tree, версии, python, platform, git{commit,dirty,diff_sha256}
```

### `manifest.json` (`cf-bundle/1`)

```json
{
  "schema_version": "cf-bundle/1",
  "run_id": "2f9c…",
  "ready": false,
  "verdict": "witness",
  "seed": {"root_hex": "0x01", "seed_tree_version": 1, "parse": "hex"},
  "scenario": {"path": "demo/scenario.py", "sha256": "…", "entrypoint": "build", "params": {}},
  "fingerprint": {
    "python": "3.12.3", "platform": "linux-x86_64",
    "packages": {"dup-chronoforge": "0.1.0"},
    "agent_modules_sha256": {"demo/scenario.py": "…"},
    "git": {"commit": "…", "dirty": true, "diff_sha256": "…"}
  },
  "determinism": {"hash_seed": "0", "tz": "UTC", "locale": "C"},
  "budget": {"max_steps": 100000, "max_virtual_ms": 600000, "consumed_steps": 148},
  "hashes": {"trace": "…", "cassette": "…", "choices": "…"},
  "witness": {"invariant": "no_double_send", "step": 91, "actors": ["inbox"], "message_id": "m#7"},
  "overrides": [],
  "files": ["scenario.py","cassette.jsonl","trace.jsonl","choices.jsonl","witness.json","explain.md","env.json"]
}
```

Правило: `created_at` (реальные часы) lives в `env.json` и **не участвует** ни в одном хэше.

### CLI

| Команда | Поведение | Коды |
|---|---|---|
| `init demo` | скаффолд сценария с багом | 0/2 |
| `run <scenario> --seed S [--budget …] [--json]` | пишет бандл атомарно | 0/1/2/4/5 |
| `replay <bundle> [--strict] [--override k=v]` | **всё из манифеста**; нет cassette → 4; fingerprint mismatch → 3 (`drift`), override пишется в манифест | 0/1/2/3/4/5 |
| `doctor <scenario> --seed S [--cross-process]` | двойной прогон, первая дивергенция + suspect | 0/3/2 |
| `shrink <bundle> [--max-runs N]` | шринк ленты, новый минимальный бандл + `shrink_log.json` | 0/1/2/5 |
| `explain <bundle> [--lang ru\|en]` | plain-language из witness | 0/2/4 |
| `lint <path> [--json]` | boundary-правила v2 | 0/1/2 |
| `bundle verify\|inspect\|export <path>` | схема+хэши+fingerprint | 0/3/4 |
| `explore <scenario> --meta-seed M --max-runs N` (SHOULD) | поиск+дедуп, корпус бандлов | 0/1/5 |
| `report <bundle> [--serve]` (SHOULD) | static HTML | 0/4 |
| `bench` | steps/sec, clock pops | 0 |

### Тесты, без которых MUST не считается закрытым

1. `test_no_unrecorded_entropy`: AST-обход ядра — ноль обращений к энтропии вне `core/choice.py`/`core/seed.py`.
2. `test_doctor_catches_set_iteration` / `_wall_clock` / `_uuid4`: по фикстуре на каждый источник, ожидание — exit 3 и корректный `suspect`.
3. `test_replay_refuses_missing_cassette` → 4; `test_replay_drift_on_code_change` → 3.
4. `test_shrink_rejects_invalid_tape`: мутант с `ChoiceMismatch` не принимается ни при каких условиях.
5. `test_shrink_minimum_replays`: минимальный бандл → тот же `trace_hash` и тот же invariant.
6. `test_clock_complexity`: счётчик pop-операций на разреженном времени.
7. `test_deadlock_witness` / `test_inconclusive_on_budget`.
8. `test_bundle_atomicity`: kill посреди записи → `verify` отказывает.
9. `test_golden_bundles`: replay+verify+shrink на закоммиченных бандлах, matrix OS×py×HASHSEED.
10. `test_exit_code_contract`: каждый код воспроизводится фикстурой.

### Definition of done сборки

`doctor` зелёный на всех примерах в matrix; каждый witness — самодостаточный бандл, который `replay` подтверждает на другой машине с тем же commit; `shrink` минимизирует ленту и минимум реплеится; новичок по `docs/ru/quickstart.md` получает и понимает witness за 4 команды; в выводе любой команды `ready: false`, и ни одной формулировки, обещающей корректность.
