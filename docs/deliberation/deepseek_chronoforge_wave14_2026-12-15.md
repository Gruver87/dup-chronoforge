# DeepSeek — ChronoForge wave14

**Runner: deepseek-chat @ https://api.deepseek.com/v1**

---

## PEERS_GAPS

- **Antithesis/OpenThesis**: у них — детерминированный hypervisor + полный контроль времени/сети/диска. У нас — process-level sim без hypervisor. Gap: нет syscall-перехвата, нет детерминированного планировщика потоков. Честно: наш DST — «application-level determinism», не «machine-level».
- **TigerBeetle VOPR**: у них — VOPR как first-class CLI с seed→replay и встроенной моделью storage. У нас replay_contract_v1 есть, но storage-модель (disk_durability) — только в LATER. Gap: нет «crash → reopen → verify» как отдельного примитива.
- **FoundationDB sim**: у них — sim-часы и детерминированный network в одном бинаре. У нас sim-часы есть (fork-lite), но egress pin — только host allowlist, без IP-at-connect. Gap: DNS rebinding / resolved-IP drift не покрыты.
- **Hairspring**: у них — property-based + shrinking как ядро. У нас shrink_hash + failure_id есть, но нет полного Elle-модельного checker'а (cas-register/DSG). Gap: elle_full_models.
- **faultline/Moonpool/Moirae**: у них — fault injection как декларативный DSL. У нас failpoints есть, но нет «fault schedule» с детерминированным порядком срабатывания. Gap: порядок failpoints не pinned в case.
- **Jepsen/Elle**: у них — полный набор моделей (list-append, rw-register, cas-register, DSG). У нас — history-check lite (list-append + rw-register). Gap: cas-register и DSG-lite.
- **Hypothesis/ddmin**: у них — shrinking как библиотека. У нас shrink_hash есть, но нет «minimal reproducer» как отдельного артефакта. Gap: shrink → minimal case file.
- **dup-blackbox/proofpack**: sibling, no merge. Gap: нет явного «handoff contract» между chronoforge case и blackbox proofpack (только import-blackbox). Нужен явный `case → proofpack bundle` контракт (не merge, а bridge).

## VULNS

**Технические:**
- `disk_durability` отсутствует: crash/reopen не моделируется, значит «durable write» в тестах — фикция. Любой агент, который пишет в файл и ждёт durability, получит ложный PASS.
- `egress_ip_pin` только host allowlist: DNS rebinding и resolved-IP drift не ловятся. Тест «allowlist example.com» пройдёт, даже если резолвится в 127.0.0.1.
- `elle_full_models`: cas-register и DSG не проверяются. History с CAS-операциями может пройти list-append/rw-register checker и дать ложный PASS.
- `history_coverage table` показывает gap, но нет машинного «coverage gate» — CI не падает, если покрытие ниже порога.
- `failpoints` без pinned order: два запуска с одинаковым seed могут сработать failpoints в разном порядке → недетерминизм, который replay_contract_v1 не ловит.
- `shrink_hash` есть, но minimal reproducer не сохраняется как отдельный файл → специалист не может «взять один кейс и отдать в blackbox».
- `unix_portable_tar`: evidence есть, но не portable — на macOS/Linux tar может отличаться (xattrs, uid/gid, mtime). Evidence не воспроизводим между машинами.
- `varied_env_envelope` status=lite: envelope v1 lite не покрывает разные Python-версии / разные ОС / разные locale. Тест «прошёл на 3.11» может не пройти на 3.12.
- `multiverse_caps` lite: fork caps (max_depth/branches) есть, но нет «multiverse» — параллельных веток с разными seed в одном прогоне.

**Продуктовые:**
- `ready=false` в honesty ledger есть, но нет явного «что именно не ready» в machine-readable виде (только human). Новичок не поймёт, что именно gap.
- `next_steps` есть, но не привязан к конкретному failure_id → специалист не видит «вот этот fail → вот этот next_step».
- `gap_table open|lite|closed` — статическая таблица, не генерируется из кода. Риск: таблица врёт, код уже закрыл gap.
- Нет `chronoforge doctor` — новичок не может проверить окружение (Python version, tar, DNS, disk) перед запуском.

**UX:**
- Quickstart есть, но нет «что делать, если quickstart упал» — нет troubleshooting.
- Нет FAQ после Glama TDQS: «почему ready=false», «что такое lite», «чем chronoforge отличается от blackbox», «почему нет hypervisor».
- MCP TDQS descriptions есть, но нет примеров вызова для новичка (только schema).
- Нет «one-command demo» — новичок должен собрать case вручную.

**CI/MCP/PyPI/Glama/env/secrets:**
- PyPI OIDC есть, но нет `pip install dup-chronoforge==0.1.13` smoke-test в CI (trusted publishing может сломаться молча).
- Glama Dockerfile docs есть, но нет CI-проверки, что Dockerfile собирается.
- MCP TDQS: нет CI-проверки, что descriptions не разошлись с реальными tool schemas.
- Env: нет явного `CHRONOFORGE_SEED` / `CHRONOFORGE_CASE_DIR` контракта — новичок не знает, где искать case.
- Secrets: cassette key redaction есть, но нет CI-проверки, что redaction не пропускает `Authorization: Bearer` в cassette.
- `import-blackbox`: нет проверки, что blackbox proofpack schema не изменился (version pin).

## PURPOSE_TIGHTEN

Мельчайшие нюансы, ещё не в docs:

- **«Determinism» — это не «одинаковый output», а «одинаковый порядок событий»**. Docs должны явно сказать: chronoforge гарантирует порядок failpoints/forks/cassette, а не байтовый output.
- **`case_id` — это не hash содержимого, а hash (seed + case spec + chronoforge version)**. Если версия меняется — case_id меняется. Docs должны это сказать, иначе специалист будет ждать стабильный case_id между версиями.
- **`shrink_hash` — это hash минимального reproducer, а не исходного failure**. Docs: shrink_hash ≠ failure_id.
- **`lite` — это не «недоделано», а «покрыто частично, с явным gap в gap_table»**. Docs: lite ≠ broken.
- **`ready=false` — это не «сломано», а «есть открытые gaps, перечисленные в gap_table»**. Docs: ready=false — это честность, не баг.
- **`fork-lite` — это не параллелизм, а детерминированное ветвление с pinned order**. Docs: fork-lite не использует threads.
- **`cassette` — это не «запись HTTP», а «запись egress с redaction»**. Docs: cassette не гарантирует, что redaction покрывает все секреты — только известные паттерны.
- **`envelope v1 lite` — это не «полный envelope», а «минимальный контракт для replay»**. Docs: envelope v1 lite не покрывает env vars, только case spec.
- **`history_coverage table` — это не «покрытие кода», а «покрытие моделей»**. Docs: coverage table показывает, какие Elle-модели проверяются, а не какие строки кода.
- **`gap_table` — это не «roadmap», а «честный список открытых gaps»**. Docs: gap_table не обещает сроков.
- **`next_steps` — это не «TODO», а «машинно-читаемые рекомендации»**. Docs: next_steps не гарантирует, что шаг закроет gap.
- **`import-blackbox` — это не merge, а bridge**. Docs: chronoforge и blackbox — разные MCP, bridge только для case → proofpack.
- **`failpoints` — это не «точки отказа», а «точки инъекции с pinned order»**. Docs: failpoints без pinned order — недетерминированы.
- **`egress allowlist` — это не «security boundary», а «policy hint»**. Docs: allowlist не защищает от DNS rebinding (до egress_ip_pin).
- **`disk_durability` отсутствует — значит «durable write» в тестах не проверяется**. Docs: не пишите тесты на durability до sim lite.
- **`MCP TDQS` — это не «сертификация», а «описание tool schemas»**. Docs: TDQS не гарантирует, что tool работает.
- **`Glama Dockerfile` — это не «production image», а «demo image»**. Docs: Dockerfile не для prod.
- **`PyPI OIDC` — это не «подпись», а «trusted publishing»**. Docs: OIDC не гарантирует, что wheel не подменён после публикации.

## MUST_WAVE14 — 5–8 пунктов на ОДНУ сборку 0.1.14

Локально, без hypervisor. Каждый пункт: что / зачем / файлы / exit codes / как не соврать ready=false.

### 1. `elle_cas_register_lite`
- **Что**: добавить cas-register checker в history-check (lite). Модель: read/write/CAS, проверка linearizability lite (только sequential consistency + CAS semantics).
- **Зачем**: закрыть gap `elle_full_models` частично (cas-register — самый частый паттерн в agent stacks: compare-and-swap для state).
- **Файлы**: `chronoforge/history_check/cas_register.py`, `chronoforge/history_check/__init__.py`, `tests/test_cas_register.py`, `docs/history_coverage.md` (обновить таблицу: cas-register → lite).
- **Exit codes**: `0` — checker прошёл; `1` — violation найдено (с failure_id + shrink_hash); `2` — checker не смог запуститься (bad history format); `3` — checker не поддерживает операцию (unknown op).
- **ready=false**: в `gap_table` cas-register → `lite`, DSG → `open`. В honesty ledger: `elle_full_models: lite (cas-register only)`. Не писать «elle closed».

### 2. `disk_durability_sim_lite`
- **Что**: sim lite для disk durability: block device abstraction (файл-образ), crash/reopen, проверка «write → crash → reopen → read». Без hypervisor, без реального fsync.
- **Зачем**: закрыть gap `disk_durability` частично. Агент, который пишет в файл, может проверить «durable write» в sim.
- **Файлы**: `chronoforge/disk_sim/block_device.py`, `chronoforge/disk_sim/crash_reopen.py`, `tests/test_disk_sim.py`, `docs/disk_durability.md`.
- **Exit codes**: `0` — durable write подтверждён; `1` — write потерян после crash (failure_id + shrink_hash); `2` — sim не смог создать block device (disk full / permission); `3` — crash/reopen не поддержан на платформе.
- **ready=false**: в `gap_table` disk_durability → `lite (sim only, no real fsync)`. В honesty ledger: `disk_durability: lite (sim, not hypervisor)`. Не писать «disk durability closed».

### 3. `egress_ip_pin_lite`
- **Что**: IP-at-connect pin: при egress allowlist резолвить host → IP, pin IP в cassette, при replay проверять, что IP совпадает. DNS rebinding ловится.
- **Зачем**: закрыть gap `egress_ip_pin` частично. Allowlist перестаёт быть «policy hint» и становится «resolved pin».
- **Файлы**: `chronoforge/egress/ip_pin.py`, `chronoforge/egress/cassette.py` (расширить), `tests/test_ip_pin.py`, `docs/egress.md`.
- **Exit codes**: `0` — IP совпал; `1` — IP drift (DNS rebinding detected, failure_id); `2` — DNS resolve failed; `3` — cassette не содержит IP (старый формат).
- **ready=false**: в `gap_table` egress_ip_pin → `lite (IP-at-connect, no TLS pin)`. В honesty ledger: `egress_ip_pin: lite (no cert pin)`. Не писать «egress closed».

### 4. `portable_evidence_tar`
- **Что**: portable evidence tar: фиксированные uid/gid/mtime, no xattrs, deterministic tar (sorted entries, no gzip timestamp). Evidence воспроизводим между macOS/Linux.
- **Зачем**: закрыть gap `unix_portable_tar`. Специалист может отдать evidence в blackbox и получить тот же tar.
- **Файлы**: `chronoforge/evidence/tar.py`, `chronoforge/evidence/__init__.py`, `tests/test_portable_tar.py`, `docs/evidence.md`.
- **Exit codes**: `0` — tar создан, deterministic; `1` — tar не deterministic (diff между двумя запусками); `2` — tar не создан (permission / disk); `3` — платформа не поддерживает (Windows — LATER).
- **ready=false**: в `gap_table` unix_portable_tar → `closed (evidence only, not binary ship)`. В honesty ledger: `unix_portable_tar: closed (evidence, not binary)`. Не писать «binary ship».

### 5. `failpoint_order_pin`
- **Что**: pinned order для failpoints: failpoints срабатывают в детерминированном порядке (по имени + индексу), порядок пишется в case spec, replay проверяет порядок.
- **Зачем**: закрыть недетерминизм failpoints. Два запуска с одинаковым seed → одинаковый порядок.
- **Файлы**: `chronoforge/failpoints/order.py`, `chronoforge/failpoints/__init__.py`, `tests/test_failpoint_order.py`, `docs/failpoints.md`.
- **Exit codes**: `0` — порядок совпал; `1` — порядок drift (failure_id); `2` — failpoint не найден; `3` — case spec не содержит order (старый формат).
- **ready=false**: в `gap_table` failpoints → `closed (order pinned)`. В honesty ledger: `failpoints: closed (order pinned, no schedule DSL)`. Не писать «fault schedule closed».

### 6. `chronoforge_doctor`
- **Что**: CLI `chronoforge doctor`: проверяет Python version, tar, DNS, disk, cassette format, envelope version, gap_table consistency (код vs таблица).
- **Зачем**: новичок может проверить окружение перед запуском. CI может запускать doctor как smoke-test.
- **Файлы**: `chronoforge/cli/doctor.py`, `chronoforge/cli/__init__.py`, `tests/test_doctor.py`, `docs/doctor.md`.
- **Exit codes**: `0` — всё ок; `1` — warning (например, tar не portable); `2` — error (Python version не поддержан); `3` — gap_table расходится с кодом (CI fail).
- **ready=false**: doctor выводит `ready=false` и список gaps. В honesty ledger: `doctor: available, ready=false`. Не писать «doctor guarantees ready».

### 7. `faq_after_glama_tdqs`
- **Что**: FAQ для новичка и специалиста: «почему ready=false», «что такое lite», «чем chronoforge отличается от blackbox», «почему нет hypervisor», «что делать, если quickstart упал», «как читать gap_table», «как читать history_coverage».
- **Зачем**: закрыть UX gap после Glama TDQS. Новичок не теряется.
- **Файлы**: `docs/FAQ.md`, `docs/troubleshooting.md`, `README.md` (ссылка на FAQ), `docs/mcp_tdqs_examples.md` (примеры вызова MCP).
- **Exit codes**: N/A (docs). Но CI: `0` — FAQ существует и ссылки валидны; `1` — битые ссылки.
- **ready=false**: в FAQ явно: «ready=false — это честность, не баг». В honesty ledger: `faq: available, ready=false`. Не писать «UX closed».

### 8. `ci_smoke_pypi_glama_mcp`
- **Что**: CI smoke-test: `pip install dup-chronoforge==0.1.14` (trusted publishing), Glama Dockerfile build, MCP TDQS schema vs tool schema diff, cassette redaction check (`Authorization: Bearer` не пропускается).
- **Зачем**: закрыть CI/MCP/PyPI/Glama/env/secrets gaps. Trusted publishing не ломается молча.
- **Файлы**: `.github/workflows/smoke.yml`, `tests/test_ci_smoke.py`, `scripts/check_tdqs_diff.py`, `scripts/check_cassette_redaction.py`.
- **Exit codes**: `0` — все smoke прошли; `1` — pip install failed; `2` — Dockerfile build failed; `3` — TDQS diff; `4` — redaction leak (secrets в cassette).
- **ready=false**: CI выводит `ready=false` и список smoke. В honesty ledger: `ci_smoke: available, ready=false`. Не писать «CI guarantees production».

## BEGINNER_PACK

- **Quickstart**: `pip install dup-chronoforge==0.1.14` → `chronoforge doctor` → `chronoforge demo` (one-command demo: создаёт case, запускает, показывает failure_id + shrink_hash + next_steps).
- **FAQ**: `docs/FAQ.md` — «почему ready=false», «что такое lite», «чем chronoforge отличается от blackbox», «почему нет hypervisor», «что делать, если quickstart упал».
- **Troubleshooting**: `docs/troubleshooting.md` — «doctor вернул 2», «tar не portable», «cassette не содержит IP», «failpoint не найден».
- **MCP TDQS examples**: `docs/mcp_tdqs_examples.md` — примеры вызова каждого tool с ожидаемым output.
- **Gap table**: `docs/gap_table.md` — читать как «честный список», не как «roadmap».
- **History coverage**: `docs/history_coverage.md` — читать как «покрытие моделей», не «покрытие кода».
- **One-command demo**: `chronoforge demo` — создаёт case с failpoint, запускает, показывает failure_id + shrink_hash + next_steps + gap_table.
- **Env contract**: `CHRONOFORGE_SEED`, `CHRONOFORGE_CASE_DIR` — где искать case, как задать seed.

## SPECIALIST_PACK

- **Replay contract v1**: `docs/replay_contract.md` — seed + case spec + chronoforge version → case_id. case_id меняется при смене версии.
- **Shrink**: `shrink_hash` ≠ `failure_id`. Minimal reproducer сохраняется как отдельный файл (`case.min.json`).
- **Failpoints**: pinned order, порядок в case spec, replay проверяет порядок.
- **Egress**: allowlist + IP-at-connect pin + cassette redaction. TLS pin — LATER.
- **Disk durability**: sim lite (block device + crash/reopen), no real fsync. Не писать тесты на durability до hypervisor.
- **Elle models**: list-append + rw-register + cas-register (lite). DSG — LATER.
- **Fork-lite**: детерминированное ветвление, no threads, max_depth/branches caps.
- **Envelope v1 lite**: минимальный контракт для replay, не покрывает env vars.
- **Import-blackbox**: bridge, не merge. case → proofpack bundle (LATER: явный контракт).
- **CI smoke**: pip install, Dockerfile build, TDQS diff, cassette redaction.
- **Doctor**: `chronoforge doctor` — проверка окружения + gap_table consistency.
- **Portable evidence tar**: deterministic tar, uid/gid/mtime fixed, no xattrs. Evidence воспроизводим между macOS/Linux.

## BUILD_SPEC

**Версия**: `0.1.14` (PyPI + GitHub tag v0.1.14 + Glama/Serverdex + MCP TDQS).

**Состав сборки** (8 пунктов MUST_WAVE14):
1. `elle_cas_register_lite` — cas-register checker (lite).
2. `disk_durability_sim_lite` — block device + crash/reopen (sim lite).
3. `egress_ip_pin_lite` — IP-at-connect pin + cassette.
4. `portable_evidence_tar` — deterministic tar.
5. `failpoint_order_pin` — pinned order failpoints.
6. `chronoforge_doctor` — CLI doctor.
7. `faq_after_glama_tdqs` — FAQ + troubleshooting + MCP examples.
8. `ci_smoke_pypi_glama_mcp` — CI smoke (pip, Dockerfile, TDQS diff, redaction).

**Порядок сборки**:
1. `failpoint_order_pin` (база для детерминизма).
2. `elle_cas_register_lite` (history-check).
3. `disk_durability_sim_lite` (disk sim).
4. `egress_ip_pin_lite` (egress).
5. `portable_evidence_tar` (evidence).
6. `chronoforge_doctor` (CLI).
7. `faq_after_glama_tdqs` (docs).
8. `ci_smoke_pypi_glama_mcp` (CI).

**Exit codes (сводно)**:
- `0` — успех.
- `1` — violation / drift / failure (с failure_id + shrink_hash).
- `2` — окружение / permission / disk / DNS.
- `3` — неподдерживаемая операция / платформа / старый формат.
- `4` — redaction leak (secrets в cassette).

**ready=false (сводно)**:
- В honesty ledger: `elle_full_models: lite (cas-register only)`, `disk_durability: lite (sim, not hypervisor)`, `egress_ip_pin: lite (no cert pin)`, `unix_portable_tar: closed (evidence, not binary)`, `failpoints: closed (order pinned, no schedule DSL)`, `doctor: available, ready=false`, `faq: available, ready=false`, `ci_smoke: available, ready=false`.
- В gap_table: cas-register → `lite`, DSG → `open`, disk_durability → `lite (sim only)`, egress_ip_pin → `lite (IP-at-connect, no TLS pin)`, unix_portable_tar → `closed (evidence only)`, failpoints → `closed (order pinned)`, hypervisor → `open`, rust_accel → `open`, macos_ci_queue → `open`, varied_env_envelope → `lite`, multiverse_caps → `lite`.
- В README: `ready=false` — это честность, не баг. Список gaps — в gap_table.

**Не входит в 0.1.14** (LATER):
- hypervisor (вне волны).
- rust_accel.
- macos_ci_queue.
- varied_env_envelope full matrix.
- multiverse_caps full explore.
- DSG full model.
- TLS cert pin.
- real fsync (disk durability full).
- fault schedule DSL.
- case → proofpack bundle contract (bridge, не merge).

**CI**:
- `pip install dup-chronoforge==0.1.14` (trusted publishing).
- Glama Dockerfile build.
- MCP TDQS schema vs tool schema diff.
- Cassette redaction check (`Authorization: Bearer` не пропускается).
- `chronoforge doctor` smoke.
- `chronoforge demo` smoke.
- Portable tar determinism check (два запуска → одинаковый tar).

**Docs**:
- `docs/FAQ.md`, `docs/troubleshooting.md`, `docs/mcp_tdqs_examples.md`.
- `docs/disk_durability.md`, `docs/egress.md`, `docs/evidence.md`, `docs/failpoints.md`, `docs/doctor.md`.
- `docs/history_coverage.md` (обновить: cas-register → lite).
- `docs/gap_table.md` (обновить: cas-register → lite, disk_durability → lite, egress_ip_pin → lite, unix_portable_tar → closed, failpoints → closed).
- `README.md` (ссылка на FAQ, ready=false, gap_table).

## LATER

- **hypervisor** — вне волны. Не обещать.
- **rust_accel** — не раздувать. LATER.
- **macos_ci_queue** — low. LATER.
- **varied_env_envelope full matrix** — lite сейчас, full LATER.
- **multiverse_caps full explore** — lite сейчас, full LATER.
- **DSG full model** — после cas-register lite. LATER.
- **TLS cert pin** — после IP-at-connect pin. LATER.
- **real fsync (disk durability full)** — после hypervisor. LATER.
- **fault schedule DSL** — после pinned order. LATER.
- **case → proofpack bundle contract** — bridge, не merge. LATER.
- **Windows portable tar** — LATER.
- **coverage gate (CI fail при низком покрытии)** — LATER.
- **machine-readable ready=false** — LATER (сейчас human + gap_table).
- **next_steps привязать к failure_id** — LATER.
- **gap_table генерировать из кода** — LATER (сейчас статическая + doctor проверяет consistency).
- **import-blackbox schema version pin** — LATER.
- **one-command demo** — в 0.1.14 (beginner pack), но расширенный demo — LATER.
