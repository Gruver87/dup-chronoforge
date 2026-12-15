# DeepSeek — ChronoForge wave15

**Runner: deepseek-chat @ https://api.deepseek.com/v1**

---

## PEERS_GAPS

После 0.1.14 у нас есть replay/case/failpoints/disk-lite/egress-lite/evidence-pack. Чего нет у нас, но есть у перечисленных:

- **Antithesis/OpenThesis**: детерминированный планировщик с *управляемым временем* (virtual clock + random seed → полный trace), fault injection как first-class (network partition, clock skew, disk stall), «explore»-режим с покрытием по инвариантам. У нас нет virtual clock, нет explore, нет инвариант-каталога.
- **TigerBeetle VOPR**: state-machine model + hash-chain of state, «simulation is the test suite», VOPR-сиды как артефакт, детерминированный PRNG с явным seed в отчёте. У нас seed есть в case_id, но нет state-hash chain и нет model-checker'а состояний.
- **FoundationDB sim**: симуляция *всего кластера* (диск, сеть, часы, процессы) в одном процессе, buggify, детерминированный replay по seed. У нас disk-sim lite и egress-pin lite — точечные, не единый sim-контур.
- **Hairspring**: property-based + shrinking + детерминированный replay, минимальный witness. У нас shrink_hash есть, но нет *witness-минимализации* как отдельного артефакта (G-single witness).
- **faultline/Moonpool/Moirae**: fault-injection DSL с порядком и зависимостями (before/after/once/nth), fault-матрица. У нас failpoints есть, **order DSL нет** (в LATER).
- **Jepsen/Elle**: модели консистентности (list-append, rw-register, cas-register — у нас lite), **DSG (Dependency Serialization Graph)**, **G0 (dirty write)**, **G1a (aborted read)**, **G1b (intermediate read)**, **G-single (single anti-dependency cycle)**. У нас `elle_full_models status=lite`, эти четыре модели **absent**.
- **Hypothesis/ddmin**: автоматический shrinking с delta-debugging, минимальный контрпример. У нас shrink_hash без ddmin-цикла.
- **dup-blackbox/proofpack**: внешний witness-пакет, независимая проверка. У нас evidence-pack/verify есть, но нет *второго независимого верификатора* (cross-check).

Итого: разрыв не в «есть/нет DST», а в **моделях консистентности (Elle-семейство)**, **order DSL для failpoints**, **virtual clock/explore**, **witness-минимализации**, **едином sim-контуре**.

## VULNS

### Технические
- **disk-sim lite без torn-write/bitflip/reorder** → ложное «зелёное»: тест проходит, но реальный диск может порвать запись. `disk_durability status=lite` честно, но новичок читает «disk-sim есть» как «durability проверена».
- **egress-pin lite без TLS/SPKI pin** → IP-at-connect compare ловит только IP, не сертификат. MITM с тем же IP проходит. Ложное «egress pinned».
- **elle_full_models=lite** → в отчёте `history_coverage` может выглядеть покрытым, хотя DSG/G0/G1a/G1b/G-single absent. Нужно явно `absent` в таблице, не пустая ячейка.
- **unix_portable_tar=lite без binary portable ship** → evidence-pack воспроизводим на POSIX, но не гарантирован между платформами (uid/gid/mtime/PAX). Ложное «portable».
- **failpoint order DSL отсутствует** → failpoints срабатывают, но порядок не контролируется; тест «прошёл» может означать «failpoint не в том порядке».
- **virtual clock отсутствует** → time-dependent баги (timeout, retry, lease) не воспроизводимы детерминированно.
- **shrink_hash без ddmin** → witness не минимален, диагностика хуже, чем у Hypothesis.

### Продукт
- **ready=false** держится, но `history_coverage` и `gap_table` могут читаться как «почти готово». Нужен явный `blocking_for_ready: [elle_dsg, disk_torn, egress_spki, ...]`.
- **case pins** есть, но нет **pin expiry / pin drift detection** — пин может устареть молча.
- **honesty ledger** есть, но нет **ledger diff между версиями** — нельзя увидеть, что 0.1.14 закрыла vs 0.1.13.

### UX
- Новичок не понимает разницу `lite` vs `absent` vs `open` в `gap_table`. Нужен **глоссарий статусов** в FAQ (одна таблица: lite = частично, absent = модели нет, open = не начато).
- `next_steps` есть, но не привязан к `failure_id` — после падения непонятно, какой next_step.
- Нет **quickstart для «первый failing case за 5 минут»** — quickstart есть, но не сценарий «вот падение, вот replay, вот shrink».

### CI/MCP/PyPI/Glama/env/secrets
- **PyPI clean-venv smoke job не было** → `pip install dup-chronoforge` в чистом venv не проверен. Ложное «PyPI OIDC настроен» ≠ «устанавливается».
- **macos_ci_queue open** → macOS не проверен, unix_portable_tar lite может врать на macOS.
- **MCP TDQS** есть, но нет **MCP doctor** — `dup-chronoforge doctor` не проверяет MCP-подключение, Glama/Serverdex reachability, env vars.
- **Glama/Serverdex** — нет health-check в doctor; «зарегистрирован» ≠ «отвечает».
- **secrets**: egress-pin lite не проверяет, что в cassette/evidence не утекли токены (redaction есть в cassette key, но не в evidence-pack). Нужен **secret scan в evidence-pack/verify**.
- **env**: varied_env_envelope lite — нет полной матрицы env (PYTHONHASHSEED, TZ, LANG, LC_ALL). Ложное «детерминизм» при смене TZ.

## PURPOSE_TIGHTEN

Мельчайшие нюансы, ещё не в FAQ/PURPOSE (добавить в 0.1.15):

- **lite ≠ partial pass**: `lite` означает «подмножество проверено, остальное absent», а не «прошло». В отчёте lite-модуль должен печатать `checked: [...] absent: [...]`.
- **absent ≠ skipped**: `absent` — модели нет в коде; `skipped` — есть, но не запущена. Разные причины, разный exit code.
- **ready=false — инвариант, не флаг**: ready не может стать true никаким флагом/ENV; только явным списком закрытых blocking-гейтов в коде.
- **case_id ≠ seed**: case_id — хэш контракта+seed+env; seed — только PRNG. Смена env меняет case_id.
- **shrink_hash ≠ minimal witness**: shrink_hash — идентификатор сжатия, не гарантия минимальности (до ddmin).
- **egress-pin lite = IP only**: не TLS, не SPKI, не DNS. Явно в FAQ.
- **disk-sim lite = write/flush/drop_pending/reopen**: без torn/bitflip/reorder. Явно в FAQ.
- **evidence-pack deterministic ustar**: детерминизм в пределах POSIX; binary portable ship — LATER.
- **MCP ≠ BlackBox**: sibling, no merge; import-blackbox — только импорт, не слияние.
- **history_coverage**: пустая ячейка = absent, не «покрыто». Явная легенда.
- **failpoints без order DSL**: порядок не гарантирован; тест «прошёл» не значит «порядок проверен».
- **PyPI OIDC ≠ install smoke**: OIDC — публикация; установка в clean venv — отдельный гейт (LATER→MUST).
- **Glama/Serverdex ≠ health**: регистрация ≠ доступность; doctor должен пинговать.
- **honesty ledger**: запись «закрыто» требует ссылки на тест+exit code; без ссылки — не закрыто.

## MUST_WAVE15

Одна сборка **0.1.15**, локально, без hypervisor. 7 пунктов.

### 1. Elle DSG-lite (G0 + G-single witness)
- **Что**: добавить модели `G0` (dirty write) и `G-single` (single anti-dependency cycle) как `lite`; `G1a/G1b` — `absent` явно. DSG-lite: построение графа зависимостей из history, поиск G0 и G-single цикла, вывод **witness** (минимальный набор операций).
- **Зачем**: закрыть главный разрыв с Elle/Jepsen; дать специалисту реальную модель, а не заглушку.
- **Файлы**: `chronoforge/elle/dsg_lite.py`, `chronoforge/elle/models.py` (G0, G-single), `chronoforge/elle/witness.py`, `tests/test_elle_dsg_lite.py`, `history_coverage` таблица обновить.
- **Exit codes**: `0` — модель проверена, нарушений нет; `10` — G0 найден; `11` — G-single найден; `12` — модель absent (G1a/G1b); `13` — history невалидна.
- **ready=false**: `elle_full_models` остаётся `lite`; в отчёте `checked: [G0, G-single] absent: [G1a, G1b, DSG-full]`; ready не трогаем.

### 2. Disk torn-write lite
- **Что**: добавить режим `torn` в disk-sim: запись рвётся на границе сектора (частичная запись), `reopen` видит半-запись. Без bitflip/reorder (LATER).
- **Зачем**: закрыть ложное «disk-sim есть = durability проверена».
- **Файлы**: `chronoforge/disk_sim/torn.py`, `chronoforge/disk_sim/modes.py`, `tests/test_disk_torn.py`, `disk_durability` статус → `lite+torn`.
- **Exit codes**: `0` — torn обработан корректно; `20` — torn привёл к потере данных без детекта; `21` — torn режим не поддержан.
- **ready=false**: `disk_durability` остаётся `lite`; в отчёте `checked: [write, flush, drop_pending, reopen, torn] absent: [bitflip, reorder]`.

### 3. Failpoint order DSL (lite)
- **Что**: синтаксис `before:<fp>`, `after:<fp>`, `once`, `nth:<k>` в failpoint-конфиге; валидатор порядка.
- **Зачем**: закрыть дыру «порядок не контролируется»; паритет с faultline/Moonpool.
- **Файлы**: `chronoforge/failpoints/dsl.py`, `chronoforge/failpoints/order.py`, `tests/test_failpoint_dsl.py`.
- **Exit codes**: `0` — порядок соблюдён; `30` — порядок нарушен; `31` — DSL не распарсен.
- **ready=false**: `failpoint_order_dsl` → `lite`; в gap_table `open→lite`, не `closed`.

### 4. MCP doctor + Glama/Serverdex health
- **Что**: `dup-chronoforge doctor` проверяет: MCP-подключение, Glama reachability, Serverdex reachability, env vars (PYTHONHASHSEED, TZ, LANG), PyPI install smoke (в чистом venv, локально).
- **Зачем**: discoverability + честный health; «зарегистрирован» ≠ «отвечает».
- **Файлы**: `chronoforge/doctor.py`, `chronoforge/mcp/health.py`, `tests/test_doctor.py`, `Makefile` target `smoke-venv`.
- **Exit codes**: `0` — все проверки ок; `40` — MCP недоступен; `41` — Glama/Serverdex недоступен; `42` — env нестабилен; `43` — clean-venv install failed.
- **ready=false**: doctor печатает `ready=false` всегда; health — отдельный отчёт, не влияет на ready.

### 5. Evidence-pack secret scan
- **Что**: `evidence-pack/verify` сканирует содержимое на токены/ключи (regex + entropy), redaction в cassette key расширить на evidence.
- **Зачем**: закрыть утечку секретов в артефактах.
- **Файлы**: `chronoforge/evidence/scan.py`, `chronoforge/evidence/verify.py`, `tests/test_evidence_scan.py`.
- **Exit codes**: `0` — чисто; `50` — найден секрет; `51` — scan не запущен.
- **ready=false**: `evidence_secret_scan` → `lite`; при находке — `blocking_for_ready` включает `secret_leak`.

### 6. Glossary + status legend в FAQ
- **Что**: таблица статусов `lite|absent|open|closed` с определениями; легенда `history_coverage` (пустая ячейка = absent); раздел «lite ≠ pass».
- **Зачем**: UX для новичка; убрать ложное «зелёное».
- **Файлы**: `FAQ.md`, `PURPOSE.md` (nuances 16–20), `docs/glossary.md`.
- **Exit codes**: n/a (документация); но `doctor` проверяет наличие glossary.
- **ready=false**: документация не меняет ready; в FAQ явно «ready=false by design».

### 7. Quickstart «первый failing case за 5 минут»
- **Что**: сценарий: запустить пример → получить failure_id → replay → shrink → next_step. Привязать `next_steps` к `failure_id`.
- **Зачем**: UX для новичка; показать ценность DST.
- **Файлы**: `examples/quickstart_fail.py`, `docs/quickstart.md`, `chronoforge/next_steps.py` (link to failure_id).
- **Exit codes**: `0` — сценарий прошёл; `60` — replay не совпал; `61` — shrink не дал witness.
- **ready=false**: quickstart печатает `ready=false`; пример намеренно падает, чтобы показать replay.

## BEGINNER_PACK

- **Что такое DST**: детерминированный replay по seed+env; case_id = хэш контракта.
- **Первый запуск**: `pip install dup-chronoforge` → `dup-chronoforge quickstart` → увидеть failure_id → `replay` → `shrink`.
- **Статусы**: `lite` = частично, `absent` = модели нет, `open` = не начато, `closed` = закрыто с тестом+exit code.
- **ready=false**: всегда; это инвариант, не баг.
- **Где смотреть**: `gap_table`, `history_coverage`, `honesty ledger`.
- **Чего НЕ ждать**: hypervisor, TLS pin, torn-write (пока lite), Elle G1a/G1b (absent).
- **MCP**: sibling BlackBox, no merge; `doctor` проверяет подключение.
- **Глоссарий**: `docs/glossary.md` — читать первым.

## SPECIALIST_PACK

- **Elle-модели**: G0, G-single — lite; G1a/G1b/DSG-full — absent; witness — минимальный набор операций.
- **Disk-sim**: write/flush/drop_pending/reopen/torn — lite; bitflip/reorder — LATER.
- **Egress-pin**: IP-at-connect only; TLS/SPKI — LATER.
- **Failpoints**: order DSL lite (before/after/once/nth); без DSL порядок не гарантирован.
- **Evidence-pack**: deterministic ustar; secret scan lite; binary portable ship — LATER.
- **Virtual clock**: отсутствует; time-dependent баги не воспроизводимы детерминированно — LATER.
- **Explore-режим**: отсутствует; только replay по seed — LATER.
- **ddmin**: shrink_hash без ddmin; witness не минимален — LATER.
- **Cross-check**: evidence-pack/verify без второго независимого верификатора — LATER.
- **Exit codes**: 0/10/11/12/13 (Elle), 20/21 (disk), 30/31 (failpoint), 40–43 (doctor), 50/51 (secret), 60/61 (quickstart).
- **ready=false**: инвариант; blocking_for_ready — явный список в отчёте.

## BUILD_SPEC

- **Версия**: 0.1.15, локально, без push/PyPI (ждут «залей»).
- **Сборка**: `make build` → `dist/dup_chronoforge-0.1.15-*.whl`; `make smoke-venv` → clean venv install + import + doctor.
- **Тесты**: `pytest tests/` — все exit codes покрыты; `tests/test_elle_dsg_lite.py`, `test_disk_torn.py`, `test_failpoint_dsl.py`, `test_doctor.py`, `test_evidence_scan.py`, `test_quickstart_fail.py`.
- **Артефакты**: `evidence-pack` с secret scan; `history_coverage` обновлён; `gap_table` обновлён (open→lite для failpoint_order_dsl, elle_dsg, disk_torn).
- **Документация**: `FAQ.md` (nuances 16–20), `PURPOSE.md`, `docs/glossary.md`, `docs/quickstart.md`.
- **MCP**: doctor проверяет MCP/Glama/Serverdex; health — отдельный отчёт.
- **ready=false**: во всех отчётах; `blocking_for_ready` — явный список.
- **Не входит**: hypervisor, TLS/SPKI, bitflip/reorder, G1a/G1b, virtual clock, explore, ddmin, cross-check, Rust, macOS CI, binary portable ship.

## LATER

- **hypervisor** (high) — вне волны.
- **elle_full_models**: G1a/G1b/DSG-full — после DSG-lite.
- **disk_durability**: bitflip/reorder — после torn-write lite.
- **egress_ip_pin**: TLS/SPKI pin, sandbox — после IP-at-connect.
- **unix_portable_tar**: binary portable ship — после deterministic ustar.
- **rust_accel** (open).
- **macos_ci_queue** (open).
- **varied_env_envelope / multiverse_caps**: full matrix / full explore.
- **virtual clock** — для time-dependent багов.
- **explore-режим** — паритет с Antithesis.
- **ddmin** — минимальный witness.
- **cross-check** — второй независимый верификатор evidence-pack.
- **pin expiry / pin drift** — для case pins.
- **ledger diff** — между версиями.
- **PyPI clean-venv smoke job** — в CI (локально в 0.1.15, CI — LATER).
