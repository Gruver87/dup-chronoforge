# Qwen Max — ChronoForge wave15

**Runner: qwen4-max @ https://token-plan.ap-southeast-1.maas.aliyuncs.com/compatible-mode/v1**

---

## PEERS_GAPS

| Peer | Что у них есть | Чего нет у нас после 0.1.14 | Куда |
|---|---|---|---|
| **Elle / Jepsen** | Полный DSG: ww/wr/rw + realtime-edges, G0/G1a/G1b/G1c/G-single/G2-item, recovered vs inferred, `:unknown` как первоклассный вердикт, txn-recovery из op-лога, визуализация цикла | Нет **txn-границ** в модели истории → G0/G-single структурно недостижимы; нет provenance-тегов рёбер; нет realtime; нет G1c/G2; нет визуализации | **w15: txn+DSG-lite G0**, остальное LATER |
| **TigerBeetle VOPR** | Storage fault model: torn, bitrot, misdirected, lost write, latency; checksum-детект; crash/restart-циклы с проверкой recovery; swarm-hub с дедупом по failure hash; coverage-guided seeds; `--lite` | Нет torn/bitflip/misdirected/lost; нет checksum-слоя; нет корпуса сидов и дедупа; нет coverage-guided выбора | **w15: torn-lite**, остальное LATER |
| **FoundationDB sim** | Весь кластер в одном детерминированном процессе, buggify с плотностью, workload-фазы `setup/run/check`, trace-events с severity, quiet-db consistency check | Нет фазового контракта workload (`check()`), нет buggify-density, нет trace-severity pipeline, нет ролей/реплик | LATER (частично: `check_recovery` hook в w15) |
| **Antithesis / OpenThesis** | Full-system детерминизм (VM: clock/net/disk), multiverse-branching из любой точки, coverage-guided explore, «sometimes»/reachability assertions, авто-триаж | fork-lite + caps без explore; нет branch-from-any-op; нет schedule-coverage метрики; нет liveness-проверок; hypervisor вне волны | LATER |
| **Hairspring / faultline / Moonpool / Moirae** | Декларативные fault-программы, управление event-loop/таймерами, интерливинг-перебор, partial-order reduction | Нет order DSL; **нет детерминизма asyncio-планировщика** (критично для Python agent stacks); нет POR | **w15: DSL-lite**, asyncio → первый кандидат w16 |
| **Hypothesis / ddmin** | Shrinking на уровне входа, example DB, `@reproduce_failure`, stateful RuleBasedStateMachine, target() | shrink не покрывает fault-программу; нет example DB; нет stateful-машины для последовательностей tool-calls | **w15: DSL в shrink**, остальное LATER |
| **dup-blackbox / proofpack** | Аттестации/пруф-артефакты | import односторонний, но нет cross-check witness и нет префиксов namespace для `failure_id` | w15 (мелочь в ledger) |

Наше реальное отличие (не переоценивать): MCP-native repro + honesty ledger + cassette для agent tool-calls. Этого у пиров нет. Full-system — не наш класс.

---

## VULNS

**Техн.**
1. **Главная ложная «зелёная»:** при single-op историях (каждая операция = отдельная транзакция) ww-граф — это цепочка внутри ключа, ациклична by construction. G0 не сработает **никогда**. G-single тоже (нужен rw + возврат по ww/wr, невозможно при single-op). Добавить проверки без txn-модели = вечный `ok`.
2. `rw-register`: порядок версий невосстановим → inferred ww-рёбра дают фантомные циклы (FP) или прячут реальные (FN).
3. `cas-register`: ABA (повтор значения) рвёт цепочку; сейчас уникальность предполагается, а не проверяется.
4. `list-append`: порядок = порядок версий только при уникальных элементах; дубликаты ломают вывод молча.
5. Оборванные истории (`invoke` без `ok/fail`, `info`) → сейчас могут дать `ok`; обязаны давать `unknown`.
6. disk-sim: нет torn → recovery-код приложения не тестируется вообще; нет dir-fsync/rename-атомарности → «atomic rename работает» нами не проверялось.
7. **Sim-ложь наоборот:** если `drop_pending`/torn применится к данным после успешного `fsync` — симулятор врёт и генерирует фейковые баги.
8. egress IP-pin: один IP = много хостов; TLS-идентичность не проверена; keep-alive pool, happy-eyeballs IPv6, `HTTP_PROXY`, subprocess-curl, не все адаптеры (`requests`/`httpx`/`aiohttp`) запатчены → тихий реальный трафик.
9. fork-lite: RNG-состояние, FD, курсор кассеты не изолированы → дивергенция; caps hit режет поиск и репортится как «аномалий нет».
10. Непинованные источники недетерминизма: `PYTHONHASHSEED`, `uuid4`, `os.urandom`, `time.monotonic`, `id()`, порядок `os.listdir`, `TZ`/`LC_ALL`, umask, asyncio task order, `__del__`/GC, threads.
11. Redaction **после** хеширования меняет cassette key → replay divergence; секреты в значениях/URL-query/base64/вложенных JSON-строках не ловятся списком имён ключей.
12. ustar: uid/gid/mtime/uname/gname, >100 символов имени (PAX vs GNU), порядок записей, symlinks, non-UTF8 → байтовая нестабильность; `verify` сверяет манифест, порождённый из того же источника — самореференция.
13. shrink не проверяет сохранение `failure_id` → другой баг под тем же хешем; нестабильный shrink ломает дедуп.

**Продукт.** 12 строк `lite` читаются как покрытие. `closed` может означать «код есть», а не «детектор стрелял». Docs обещают `pip install`, которого нет → Glama/Serverdex ведут в пустоту. Позиционирование против Antithesis без явного «library-level, не VM-level» = overclaim.

**UX.** Новичок не отличает `unknown` от `ok`. Нет glossary → DSG/ww/rw/shrink_hash/cassette — шум. Нет `explain <exit_code>`. Quickstart, требующий ключей/сети, ломает первый запуск.

**CI/MCP/PyPI/Glama/env/secrets.** Нет clean-venv smoke → не пойманы отсутствующие `package_data` (fixtures/FAQ), entry_points, runtime-импорт dev-зависимостей, `src/`-layout. OIDC-publish без smoke-гейта. MCP: печать логов в stdout ломает stdio JSON-RPC; tools без descriptions/annotations → агент не находит инструмент; нет `doctor`; коллизия имён с blackbox в одном клиенте; неограниченный вывод тула. Glama-манифест, заявляющий TLS-pin/hypervisor = ложная реклама. Envelope-lite не фиксирует locale/tz/umask/FS → «replay ok» только внутри одной машины. Evidence-pack — шеринговый артефакт и вектор утечки ключей.

---

## PURPOSE_TIGHTEN

Нюансы 16–31 (в FAQ/PURPOSE ещё нет):

16. `ok` = «свидетеля нет в пределах исследованного бюджета расписаний», не «корректно».
17. `unknown` — первоклассный вердикт, никогда не сворачивается в `ok`.
18. Классы аномалий требуют txn-границ. Сначала модель границ, потом чекер. Single-op ⇒ `unknown`, не `ok`.
19. Только `proven`-рёбра могут дать вердикт `anomaly`. `inferred` ⇒ максимум `suspect`, никогда `ok`.
20. CAS даёт ww-провенанс; ABA его ломает; уникальность **проверяется**, не предполагается.
21. append-порядок = порядок версий только при уникальных элементах на ключ.
22. wr-ребро строится от писателя **последнего** элемента префикса (остальные выводятся транзитивно через ww) — это правило, а не факт истории.
23. fsync-барьер: после `fsync=ok` torn/drop применять **запрещено**. Сим, портящий подтверждённые данные, производит фейковые баги.
24. torn-lite = только секторный префикс. Не bitflip, не misdirected, не lost write, не reorder. Checksum приложения — ваша зона.
25. dir-fsync / атомарность rename не моделируются; утверждений о них не делаем.
26. IP-pin ≠ идентичность пира: «соединились с разрешённым IP», не «говорили с нужным хостом».
27. Redaction идёт **до** канонизации и хеширования; версия политики redaction — часть replay-контракта и cassette key.
28. Детерминизм evidence-pack — байтовый ustar; `verify` пере-выводит манифест из payload, а не доверяет манифесту.
29. caps hit ⇒ `unknown` + отдельный exit; усечение поиска — заявление о покрытии, не о корректности.
30. Ошибка **симулятора** (нарушен инвариант sim) и аномалия **приложения** — разные exit-коды и разные triage-пути.
31. `ready` — константа `false`, не вычисляемое поле. Никакой порог в v0.1.x его не переключит; `ready_reasons` объясняет, но не гейтит.
32. BlackBox: import односторонний, `failure_id` префиксуется (`cf:` / `bb:`), общего мутабельного состояния нет, merge нет.

---

## MUST_WAVE15

Одна сборка **0.1.15**, локально, без hypervisor. Порядок: 1 → 2 → 3 → 5 → 6 → 4 → 7 → 8.

### 1. txn_envelope v1 + DSG-lite (ww/wr/rw) + G0
**Что:** группировка операций в транзакции (`txn_id`, `begin/commit/abort`, паринг `invoke/ok/fail/info`); построение per-key порядка версий (append-префиксы, CAS-цепочки); материализация ww/wr/rw с тегом `proven|inferred|ambiguous`; поиск циклов **только по ww** (Tarjan SCC) → `G0` со свидетелем-списком операций.
**Зачем:** без txn-границ любой Elle-чекер — вечная зелёная. Это фундамент, а не «ещё одна галочка».
**Файлы:** `history/txn.py`, `history/versions.py`, `elle/dsg.py`, `elle/g0.py`, `elle/witness.py`, `history/coverage.py` (+колонки `ww_order`, `provenance`, `txn_model`), `fixtures/anomalies/g0_cas_2txn.json`, `fixtures/ok/sequential_2txn.json`, `fixtures/unknown/single_op.json`.
**Exit:** `0` ok · `5` G0 proven · `6` unknown (single-op / ABA / дубликаты append / оборванная история) · `4` replay divergence.
**Не соврать:** `G1a/G1b/G1c/G-single/G2 = absent`, `mixed_cycle_search = absent`; rw-рёбра строятся, но в поиск цикла не идут. Single-op fixture обязан вернуть `6`, а не `0`. `ready=false` + `reason: txn_model_partial`.

### 2. Controls + mutation gate («чекер обязан уметь стрелять»)
**Что:** `chronoforge controls run` — positive (G0 обязан сработать), negative (не сработать), unknown (single-op), плюс 5 мутантов чекера: убрать ww-рёбра, убрать txn-группировку, `unknown→ok`, игнор ABA, игнор оборванных invoke. Каждый мутант обязан быть **пойман**.
**Зачем:** это единственный механизм, отличающий «детектор есть» от «детектор работает».
**Файлы:** `elle/controls.py`, `tests/test_controls_mutation.py`, `ledger/controls.json`.
**Exit:** `0` все контроли ведут себя как заявлено · `11` positive не выстрелил / мутант не пойман.
**Не соврать:** `last_fired_build` пишется только при реальном срабатывании; при `11` публикация блокируется.

### 3. disk torn-write lite + fsync-барьер
**Что:** секторная гранулярность (`sector_size ∈ {512,4096}`), torn = целочисленный префикс секторов из seeded RNG, остальные секторы сохраняют **старые** байты; `fsync/fdatasync=ok` делает pending durable атомарно и запрещает torn для них; `close` не durability. Инварианты sim: `no_torn_after_fsync_ok`, `sector_aligned`, `durable_monotonic`, `reopen_reads_only_durable`. Hook `check_recovery(path)` для приложения.
**Зачем:** без torn весь recovery-код агента (журналы, кассеты, snapshot) не проверен ничем.
**Файлы:** `disk/torn.py`, `disk/sector.py`, `disk/durability.py`, `tests/test_torn.py`, `fixtures/disk/torn_journal.json`.
**Exit:** `5` приложение не восстановилось · `6` неизвестно · `13` нарушен инвариант **симулятора**.
**Не соврать:** `cannot_detect: [bitflip, misdirected, lost_write, reorder, dir_fsync, rename_atomicity, mmap_aliasing, fsync_error_injection]`. `torn_events[]` с seed/offset/sectors — в evidence-pack.

### 4. failpoint order DSL lite
**Что:** детерминированная программа расписания, компилируемая в `(seed, op_index)`:
```
stmt := at(op=N) act | after(fp) act | once(fp) act
      | seq(fp>fp[>fp]) | window(a..b) act | deny(fp)
act  := raise(E) | delay(ticks) | drop | torn(sectors)
```
Лимиты: ≤64 stmt, ≤8 fp/case, бюджет развёртки. Программа — часть кейса; ddmin по stmt-списку, `shrink_hash` покрывает канонический текст программы, после shrink обязательна перепроверка `failure_id`.
**Файлы:** `failpoints/dsl.py`, `failpoints/schedule.py`, `failpoints/shrink.py`, `tests/test_dsl.py`.
**Exit:** `2` синтаксис · `7` лимит/бюджет · `5` аномалия · `6` shrink потерял failure_id (`shrink=unstable`, кейс сохраняется неразрезанным).
**Не соврать:** `interleaving_explore=absent`, `POR=absent` — DSL задаёт порядок, но не перебирает пространство.

### 5. MCP doctor + discoverability
**Что:** namespaced-тулы `chronoforge.doctor / .repro / .explain / .glossary / .gaps`; annotations (`readOnlyHint`, `openWorldHint=false`); descriptions содержат семантику exit-кодов и `unknown≠ok`; resources `chronoforge://gap_table|history_coverage|glossary|FAQ|ledger`; логи только в stderr; лимит результата 32KB + флаг усечения; TDQS расширен `ready:false, reasons[], cannot_detect[], controls{}`.
**Файлы:** `mcp/doctor.py`, `mcp/tools.py`, `mcp/resources.py`, `mcp/tdqs.py`, `tests/test_mcp_stdio.py` (построчный парсинг stdout).
**Exit:** `0` · `12` protocol/framing · `3` env mismatch.
**Не соврать:** `doctor` возвращает `ready=false` всегда; это данные, а не ошибка — в description явно «не ретраить».

### 6. CI clean-venv smoke + детерминированная wheel + publish-гейт
**Что:** build sdist+wheel с `SOURCE_DATE_EPOCH` → `twine check` → чистый venv → `pip install dist/*.whl` → `--version`, `doctor --json`, `quickstart --offline`, `controls run`, `evidence-pack verify`, MCP-handshake. Проверка содержимого wheel (FAQ/GLOSSARY/fixtures/controls/py.typed), запрет runtime-импорта dev-зависимостей, две сборки байт-в-байт. Publish `needs: [smoke, controls, determinism]`, после публикации — smoke из индекса.
**Файлы:** `.github/workflows/ci.yml`, `release.yml`, `scripts/smoke_clean_venv.sh`, `tests/test_wheel_contents.py`.
**Exit:** `3` env · `9` evidence/verify · `11` controls · `12` MCP · `13` IO.
**Не соврать:** job зелёный ≠ продукт готов; в отчёте джобы `ready=false`, `scope=wheel_smoke_only`, `platform=linux`, `macos=absent`.

### 7. glossary hooks + explain
**Что:** `chronoforge glossary <term>` и `chronoforge explain <code|anomaly>`; в каждом JSON-вердикте поля `why` (resource-URI) и `explain` (команда); `--human` одна строка: `anomaly=G0 case=… seed=… witness=3 ops | ready=false`. README: 5 команд, оффлайн, без ключей, ≤60 сек.
**Файлы:** `docs/GLOSSARY.md`, `cli/glossary.py`, `cli/explain.py`, `README.md`, `docs/quickstart.md`.
**Exit:** `0` · `2` неизвестный термин (со списком ближайших).
**Не соврать:** каждая glossary-статья для lite-фичи содержит блок «чего это НЕ делает».

### 8. green-gate ledger v2 + secrets canary + env audit
**Что:** схема `gap_table`: `{id, status, cannot_detect[], positive_control, witness_fixture, last_fired_build, exit_codes[]}`; любая `lite|closed` без `last_fired_build == 0.1.15` автоматически понижается до `open`. Canary `CF_CANARY_<rand>` в env/headers/args → скан кассет, evidence-pack, логов, MCP-вывода, shrink-дампов. Envelope фиксирует и **проверяет** `PYTHONHASHSEED/TZ/LC_ALL/umask/python/platform`.
**Файлы:** `ledger/gaps.py`, `ledger/green_gate.py`, `replay/redact.py` (порядок redact→canon→hash), `env/envelope.py`, `tests/test_redaction_canary.py`.
**Exit:** `10` утечка canary (запись пака блокируется) · `11` green-gate · `3` env mismatch (`--allow-env-drift` ⇒ `6`, не `0`).
**Не соврать:** `ready` — константа; `ready_reasons` собираются из ledger; префиксы `cf:`/`bb:` для `failure_id`.

---

## BEGINNER_PACK

**Пять команд, оффлайн, без ключей:**
```
pip install dup-chronoforge==0.1.15
chronoforge doctor --json          # окружение, ready=false и почему
chronoforge quickstart --offline   # демо-кейс за ~60 сек
chronoforge controls run           # доказательство, что детекторы стреляют
chronoforge explain 6              # что значит «unknown»
```

**Словарь на пальцах:** DST — прогон кода в симуляторе, где время/сеть/диск/случайность под контролем · seed — число, задающее весь прогон · replay — повтор того же прогона байт-в-байт · cassette — запись ответов внешних вызовов · failpoint — точка, где мы специально ломаем · shrink — автоматическое упрощение падающего кейса · `failure_id` — отпечаток бага · DSG — граф «кто чьи записи видел» · ww/wr/rw — рёбра «перезаписал / прочитал из / прочитал до» · G0 — цикл из перезаписей (грязная запись) · torn write — диск записал только часть секторов · evidence-pack — папка-артефакт для передачи бага.

**Три вердикта:** `ok` — свидетеля нет в исследованном бюджете · `anomaly` — есть свидетель, вот операции · `unknown` — решить не смогли (и это **не** ok).

**Что можно говорить:** «нашли воспроизводимый баг расписания, вот seed и свидетель». **Что нельзя:** «корректно», «полное покрытие», «готово к бою». `ready=false` — всегда.

**Частые ошибки новичка:** ждать `ok` от single-op истории (получите `unknown` — так и надо); считать IP-pin проверкой TLS; думать, что `fsync` в симе разрешает torn (не разрешает); искать смысл в `lite` без чтения `cannot_detect`.

---

## SPECIALIST_PACK

**Правила вывода рёбер (DSG-lite v1):**

| Ключ | Порядок версий | ww | wr | rw |
|---|---|---|---|---|
| list-append | топосорт по всем наблюденным префиксам; конфликт → `unknown` | из порядка, `proven` | от писателя последнего элемента префикса | к писателю следующего за префиксом элемента |
| cas-register | цепочка `old→new` из успешных CAS, `proven` | из цепочки | по значению; повтор значения → `ambiguous` | к автору следующего CAS от прочитанного значения |
| rw-register | невосстановим | **не строим** | по значению, `inferred`/`ambiguous` | не строим |

G0 = SCC в ww-only графе над txn-нодами; свидетель — упорядоченный список `(txn_id, key, op_index, from_version, to_version)`. Смешанный поиск (rw+ww/wr) в 0.1.15 выключен.

**Positive control:** `T1: cas(k1,null→a); cas(k2,y→b)` и `T2: cas(k2,null→y); cas(k1,a→x)` ⇒ ww `T1→T2` на k1 и `T2→T1` на k2 ⇒ цикл. Negative — те же транзакции последовательно. Blind — single-op ⇒ `6`.

**Torn-модель:** `k ~ U[0,n)` целых секторов персистится, хвост сохраняет старые байты; выбор из `RNG(seed, fp_id, op_index)`. Инварианты sim проверяются отдельно от `check_recovery` приложения — разные exit (13 vs 5).

**Determinism audit checklist:** `PYTHONHASHSEED`, per-case RNG (не глобальный `random`), запрет `uuid4/os.urandom/time.*` вне инъекции, сортировка `os.listdir`, фиксация `TZ/LC_ALL/umask`, отсутствие threads, `__del__`-независимость, canonical JSON (sort_keys, без float-дрейфа), redact→canon→hash.

**Evidence determinism:** ustar, `uid=gid=0`, `uname=gname=""`, `mtime=SOURCE_DATE_EPOCH`, имена ≤100 или явный PAX-профиль, лексикографический порядок, без symlinks, фиксированные права; `verify` пере-выводит манифест из payload.

**Triage:** `failure_id` → `shrink_hash` → перепроверка того же `failure_id` после shrink → `mcp_repro` одной строкой с пином версии и seed → evidence-pack → импорт в blackbox с префиксом `cf:`.

**Сравнение:** Elle — берём provenance-дисциплину и `unknown`, не берём realtime/G2. VOPR — берём torn и crash/reopen-цикл, не берём swarm/checksum-слой. FDB — берём `check()`-фазу, не берём buggify-density. Antithesis — не наш класс, говорим прямо.

---

## BUILD_SPEC

Пути от корня репо; при `src/`-layout сохранить маппинг.

**Версия:** `0.1.14 → 0.1.15`, `replay_contract_v1` не ломается; новые схемы аддитивны: `chronoforge.report.v1`, `dsg.v1`, `torn.v1`, `dsl.v1`, `gap_table.v2`, `tdqs.v2`.

**Exit codes (единая таблица, документируется в `explain`):**

| Код | Значение |
|---|---|
| 0 | ok (свидетеля нет; ready=false всё равно) |
| 2 | usage / синтаксис DSL / неизвестный термин |
| 3 | env / envelope mismatch |
| 4 | replay divergence |
| 5 | аномалия приложения (proven witness) |
| 6 | unknown — решить нельзя (fail-closed) |
| 7 | caps / бюджет поиска / лимит DSL |
| 8 | egress / pin violation |
| 9 | evidence-pack / verify |
| 10 | secrets canary leak |
| 11 | controls / green-gate (детектор слеп) |
| 12 | MCP protocol / framing |
| 13 | внутренняя ошибка симулятора (нарушен sim-инвариант) |
| 14 | timeout / deadlock планировщика |

**Гейты сборки (все локальные):** controls+mutation → torn-инварианты → DSL determinism (2 прогона одного seed байт-в-байт) → evidence-pack двойная сборка → canary-скан → clean-venv smoke → green-gate ledger. Любой `11`/`10`/`9` блокирует публикацию.

**Артефакты:** sdist, wheel (детерминированная), `evidence-pack` демо-кейса G0 и torn, `controls.json`, обновлённые `gap_table` / `history_coverage` / `FAQ` (16–32) / `GLOSSARY.md` / `PURPOSE.md`.

**gap_table после сборки:** `elle_full_models: lite` (G0 present, G1a/G1b/G1c/G-single/G2 absent, txn_model partial) · `disk_durability: lite` (torn present; bitflip/misdirected/lost/reorder/dir_fsync absent) · `failpoint_order_dsl: lite` · `mcp_discoverability: closed` (positive control: handshake+doctor) · `pypi_clean_venv_smoke: closed` · `glossary_hooks: closed` · `egress_ip_pin: lite` (без изменений) · `unix_portable_tar: lite` · `rust_accel / macos_ci / hypervisor / multiverse_full: open`.

**Cut-line (честно):** ядро — 1, 2, 3, 5, 6. Если не влезает — 4 и 7 урезаются до parse+explain без shrink-интеграции, 8 урезается до canary+green-gate без env-enforce (тогда env-строка остаётся `lite`, а не `closed`). Пункт 2 не урезается никогда.

**Не делаем в 0.1.15:** hypervisor/KVM, Rust, macOS-очередь, TLS/SPKI, bitflip/reorder, полный Elle, multiverse-explore, asyncio-планировщик.

**Release:** build → все локальные гейты → OIDC publish → post-publish smoke из индекса → при провале yank и откат версии, без «починим в 0.1.16 молча».

---

## LATER

1. **asyncio/trio/anyio детерминизм планировщика** — первый кандидат на wave16 (для Python agent stacks ценнее полного Elle).
2. Elle full: txn-recovery, G1a/G1b/G1c, G-single поверх mixed-графа, G2-item/predicate, realtime-edges, уровни изоляции, визуализация циклов.
3. disk: bitflip, misdirected, lost write, reorder, fsync error injection, dir-fsync и rename-атомарность, mmap/page-cache aliasing, checksum-слой.
4. egress: TLS/SPKI pin, sandbox (netns/seccomp/landlock), subprocess-перехват, pool/keep-alive-инвалидация.
5. multiverse full explore + POR + coverage-guided seeds + корпус с дедупом по `failure_id` (VOPR-hub-подобный, локальный).
6. stateful rule-machine для последовательностей tool-calls + example DB + `reproduce_failure`-блоб.
7. liveness / «sometimes»-assertions, schedule-coverage метрика, branch-from-any-op.
8. varied_env_envelope full matrix, macOS CI queue, binary portable ship, rust_accel (только по замеренному узкому месту).
9. Cross-check witness с dup-blackbox/proofpack, общий формат аттестаций без merge.
10. Hypervisor — вне волны, отдельное решение с отдельным классом заявлений.

`ready=false`. Всегда.
