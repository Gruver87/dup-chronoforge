# DeepSeek — ChronoForge wave13

**Runner: deepseek-chat @ https://api.deepseek.com/v1**

---

## PEERS_GAPS

| peer | что есть у peer | чего нет / слабо у ChronoForge | severity |
|---|---|---|---|
| Antithesis / OpenThesis | детерминированная VM-среда, fault injection на уровне сети/диска, воспроизводимость по seed | нет VM-контура; fault injection только failpoints в процессе; нет сетевого envelope | high (hypervisor — LATER) |
| TigerBeetle VOPR | симулятор с полным контролем времени/сети/диска, state-machine проверки | нет контролируемого времени/сети; disk_durability только заявлен как gap | high |
| FoundationDB sim | детерминированный планировщик + сеть + диск, «simulated cluster» | нет кластерной симуляции; fork-lite без сетевого слоя | high |
| Hairspring | детерминированный runtime-контроль (tokio), детект недетерминизма | нет runtime-детектора недетерминизма в Python-процессе (только replay) | med |
| faultline / Moonpool / Moirae | fault-инъекции + проверка инвариантов, отчётность | failpoints есть, но нет систематического покрытия инъекций по типам (net/fs/clock) | med |
| Jepsen / Elle | полноценные модели консистентности (list-append, rw-register, и др.), checker | history-check lite только list-append+rw-register; elle_full_models — gap | high |
| Hypothesis / ddmin | shrink + property-based генерация | shrink_verify есть, но нет property-генераторов сценариев | med |
| dup-blackbox / proofpack | sibling evidence bundle | нет единого «portable evidence» формата между sibling'ами (только import-blackbox) | med |

## VULNS

**Технические**
- `disk_durability` заявлен gap, но в honesty/doctor может читаться как «почти есть» — риск overclaim. severity: high.
- `elle_full_models` — history-check lite может быть воспринят как Elle. severity: high.
- `multiverse_caps` — fork-lite без явных лимитов ветвлений → OOM/зависание на «много вселенных». severity: med.
- `varied_env_envelope` — determinism envelope не фиксирует env (PYTHONHASHSEED, TZ, locale, LANG, SOURCE_DATE_EPOCH, umask, cwd). severity: med.
- `egress_ip_pin` — нет фиксации/детекта сетевого egress в прогоне; replay может «сойтись» случайно. severity: med.
- `rust_accel` — отсутствует, но и не обещан; риск, что docs намекают на скорость. severity: low.
- `unix_portable_tar` — evidence bundle tar может быть не переносим (mtime/uid/gid/PAX). severity: med.
- `macos_ci_queue` — CI только Linux; macOS-путь не проверен. severity: low.

**Продуктовые**
- `ready=false` в honesty — но нет единого места, где перечислены ВСЕ открытые gaps с severity и «почему не в этой волне». severity: med.
- `next_steps` есть, но не привязан к severity/волне. severity: low.
- Нет `doctor`-проверки «твой env соответствует envelope» (PYTHONHASHSEED и т.п.). severity: med.

**UX**
- После PyPI/Glama/Serverdex — три точки входа; нет единого «5-минутного» пути. severity: med.
- `chronoforge_run` / `shrink_verify` / `verify_bundle` — новичок не знает, с чего начать. severity: med.
- Ошибки MCP-инструментов: не всегда понятно, что чинить (env? bundle? case_id?). severity: med.
- `honesty` / `honesty_ledger` — жаргон без примера вывода в docs. severity: low.

**Настройки / технологический контур**
- CI: publish.yml есть, но нет job'а «smoke install from PyPI + MCP handshake» на чистой машине. severity: high (для доверия к дистрибуции).
- MCP: нет контракт-теста «список инструментов + схемы аргументов стабильны» между версиями. severity: med.
- PyPI: нет проверки, что wheel содержит нужные data-файлы (schemas, docs). severity: med.
- env: determinism envelope не документирован как «обязательные переменные». severity: med.
- secret hygiene: cassette key redaction есть, но нет теста «redaction не пропускает ключи в bundle». severity: med.
- install paths: нет проверки «pip install в чистый venv + запуск doctor» в CI. severity: high.
- egress: нет детекта «прогон ходил в сеть» → replay-ложноположительный. severity: med.

## PURPOSE_TIGHTEN

- **Для кого:** Python-разработчики агентных стеков, которым нужен локальный детерминированный replay + shrink + evidence bundle без VM/кластера.
- **Не для кого:** те, кому нужна сетевая/дисковая симуляция уровня Antithesis/FoundationDB; те, кто ждёт полный Elle; те, кто ждёт Rust-скорость.
- Нюанс 1: «детерминизм» = детерминизм в пределах зафиксированного envelope (env + seed + cassette), а не «абсолютный». Это должно быть в первой строке docs.
- Нюанс 2: `ready=false` — не баг, а контракт; docs должны показывать пример вывода `honesty` с открытыми gaps.
- Нюанс 3: `case_id` стабилен только при неизменном envelope; смена env → новый case_id. Явно в docs.
- Нюанс 4: `shrink_verify` не гарантирует минимальность, только «уменьшили и перепроверили». Формулировка в docs.
- Нюанс 5: `import-blackbox` — импорт evidence, не слияние продуктов; sibling'ы остаются отдельными MCP.
- Нюанс 6: `fork-lite` — ограниченное ветвление; лимиты должны быть в docs и в ошибке.
- Нюанс 7: `egress` — ChronoForge не «изолирует» сеть, а фиксирует/детектит; формулировка честная.
- Нюанс 8: `disk_durability` — вне волны; docs не должны намекать на покрытие.
- Нюанс 9: `elle_full_models` — history-check lite покрывает только list-append+rw-register; таблица покрытия в docs.
- Нюанс 10: macOS — «не проверено в CI», а не «не поддерживается».

## MUST_WAVE13

1. **env envelope v1 (фиксация + doctor-проверка)**
   - что: модуль `envelope.py` — собирает и хэширует PYTHONHASHSEED, TZ, LANG, LC_ALL, SOURCE_DATE_EPOCH, umask, cwd-rel, python version; `doctor` сверяет текущий env с envelope из case.
   - зачем: закрыть `varied_env_envelope` lite; убрать ложные replay-совпадения.
   - файлы: `chronoforge/envelope.py`, `chronoforge/doctor.py`, `tests/test_envelope.py`, `docs/envelope.md`.
   - exit codes: `0` ok, `2` env mismatch, `3` envelope отсутствует в case.
   - ready=false: `honesty` перечисляет `varied_env_envelope: lite (env hash only, no net/disk)`.

2. **multiverse caps lite**
   - что: лимиты на fork-lite: max ветвей (default 8), max глубина, max суммарное время; превышение → явная ошибка.
   - зачем: закрыть `multiverse_caps` lite; предотвратить OOM.
   - файлы: `chronoforge/fork.py`, `chronoforge/limits.py`, `tests/test_fork_caps.py`, `docs/fork.md`.
   - exit codes: `0` ok, `4` cap exceeded.
   - ready=false: `honesty` → `multiverse_caps: lite (branch/depth/time caps, no scheduler)`.

3. **egress pin lite (детект, не изоляция)**
   - что: в прогоне фиксируется факт сетевого обращения (monkeypatch socket/urllib на уровне процесса) → флаг `egress_detected` в evidence; replay с egress → предупреждение.
   - зачем: закрыть `egress_ip_pin` lite; честно «детектим, не блокируем».
   - файлы: `chronoforge/egress.py`, `chronoforge/run.py`, `tests/test_egress.py`, `docs/egress.md`.
   - exit codes: `0` ok, `5` egress detected в replay.
   - ready=false: `honesty` → `egress_ip_pin: lite (detect only, no isolation)`.

4. **portable evidence tar (unix-portable)**
   - что: `verify_bundle`/экспорт пишет tar с фиксированными mtime=0, uid/gid=0, PAX-format, сортировка путей; тест «tar одинаков на двух машинах».
   - зачем: закрыть `unix_portable_tar` lite; bundle переносим.
   - файлы: `chronoforge/bundle.py`, `tests/test_tar_portable.py`, `docs/bundle.md`.
   - exit codes: `0` ok, `6` tar не портативен (тест).
   - ready=false: `honesty` → `unix_portable_tar: lite (deterministic tar, no cross-OS CI)`.

5. **elle next step (coverage table, не full)**
   - что: явная таблица покрытия history-check: list-append ✅, rw-register ✅, остальные — ❌; `case_check` возвращает покрытие.
   - зачем: закрыть overclaim по `elle_full_models`; честная граница.
   - файлы: `chronoforge/history_check.py`, `chronoforge/case_check.py`, `docs/elle_coverage.md`, `tests/test_elle_coverage.py`.
   - exit codes: `0` ok, `7` модель не покрыта.
   - ready=false: `honesty` → `elle_full_models: partial (list-append, rw-register only)`.

6. **CI: clean-venv install + MCP handshake + wheel contents**
   - что: job `dist-smoke`: pip install из PyPI (или локального wheel), `chronoforge doctor`, MCP handshake (list tools + схемы), проверка наличия schemas/docs в wheel.
   - зачем: закрыть дыру «дистрибуция шире, чем проверено».
   - файлы: `.github/workflows/dist-smoke.yml`, `tests/test_mcp_contract.py`, `tests/test_wheel_contents.py`.
   - exit codes: `0` ok, `8` MCP contract drift, `9` wheel missing files.
   - ready=false: `honesty` → `dist_smoke: ci-only (linux)`.

7. **MCP contract stability + secret redaction test**
   - что: снапшот списка инструментов и JSON-схем аргументов; тест «cassette key redaction не пропускает секреты в bundle» (набор фиктивных ключей).
   - зачем: стабильность MCP + secret hygiene.
   - файлы: `tests/test_mcp_contract.py`, `tests/test_redaction.py`, `chronoforge/redact.py`.
   - exit codes: `0` ok, `8` contract drift, `10` secret leak.
   - ready=false: `honesty` → `secret_hygiene: tested (fixtures only)`.

8. **honesty/doctor: единый список gaps с severity и волной**
   - что: `honesty` выводит таблицу gap | severity | status (open/lite/later) | wave; `doctor` проверяет env + bundle + case_id.
   - зачем: закрыть продуктовую дыру «где все gaps».
   - файлы: `chronoforge/honesty.py`, `chronoforge/doctor.py`, `docs/honesty.md`, `tests/test_honesty_table.py`.
   - exit codes: `0` ok, `2` env mismatch, `3` envelope missing.
   - ready=false: `ready` всегда `false`; таблица — источник правды.

## BEGINNER_PACK

- `README.md`: блок «5 минут» — `pip install dup-chronoforge`, `chronoforge doctor`, `chronoforge run --example`, `chronoforge honesty`. Один экран.
- `docs/quickstart.md`: пошагово с ожидаемым выводом (включая `ready=false` и почему).
- `docs/mcp.md`: как подключить MCP (Claude Desktop / любой MCP-клиент), список инструментов с одной строкой «когда использовать».
- `docs/cli.md`: `chronoforge --help` + примеры exit codes (0/2/3/4/5/6/7/8/9/10).
- `docs/glossary.md`: case_id, envelope, cassette, failpoint, shrink, bundle, honesty — по 1–2 предложения.
- `docs/install.md`: PyPI / GitHub tag / Glama / Serverdex — что это и что выбрать; проверка «pip install в чистый venv».
- `docs/faq.md`: «почему ready=false», «почему replay не сошёлся», «что такое envelope».
- CLI: `chronoforge doctor` печатает человекочитаемый чек-лист (env, bundle, case_id, gaps).
- Ошибки: каждое сообщение содержит «что делать» (например, «запусти doctor», «проверь envelope»).

## SPECIALIST_PACK

- **Schema:** `schemas/` с версиями (`evidence_v1.json`, `case_v1.json`, `envelope_v1.json`); `verify_bundle` валидирует по схеме; несовпадение версии → явная ошибка.
- **Bundle:** детерминированный tar (mtime=0, uid/gid=0, PAX, сортировка); манифест с хэшами файлов; `verify_bundle` проверяет манифест.
- **CI:** `dist-smoke` (clean venv + MCP handshake + wheel contents) + `contract` (снапшот MCP-схем) + `redaction` (fixtures).
- **MCP stability:** снапшот `tools/list` и JSON-схем; изменение → fail CI; версия контракта в `version` tool.
- **Exit codes:** единая таблица в `docs/cli.md`; стабильны между 0.1.x.
- **honesty:** машиночитаемый вывод (`--json`) с полями `gap`, `severity`, `status`, `wave`; `ready` всегда `false`.
- **case_id:** детерминированный хэш от (envelope_hash, seed, cassette_hash, version); смена любого → новый case_id.
- **import-blackbox:** контракт импорта (какие поля обязательны), тест на sibling-evidence.

## BUILD_SPEC

**Модули**
- `chronoforge/envelope.py` — сбор/хэш env, сравнение.
- `chronoforge/limits.py` — лимиты fork-lite.
- `chronoforge/egress.py` — детект сетевых обращений (monkeypatch).
- `chronoforge/bundle.py` — детерминированный tar + манифест.
- `chronoforge/history_check.py` — таблица покрытия Elle-lite.
- `chronoforge/honesty.py` — таблица gaps (gap/severity/status/wave), `--json`.
- `chronoforge/doctor.py` — чек-лист env/bundle/case_id.
- `chronoforge/redact.py` — redaction + тест-хук.

**Команды**
- `chronoforge doctor [--json]`
- `chronoforge honesty [--json]`
- `chronoforge run --example`
- `chronoforge verify-bundle <path>`
- `chronoforge case-check <case_id>`

**Тесты**
- `test_envelope.py` — mismatch → exit 2.
- `test_fork_caps.py` — cap exceeded → exit 4.
- `test_egress.py` — egress в replay → exit 5.
- `test_tar_portable.py` — tar одинаков на двух прогонах.
- `test_elle_coverage.py` — непокрытая модель → exit 7.
- `test_mcp_contract.py` — снапшот tools/list + схемы.
- `test_wheel_contents.py` — schemas/docs в wheel.
- `test_redaction.py` — фиктивные ключи не утекают.
- `test_honesty_table.py` — ready=false, таблица полная.

**Docs**
- `docs/quickstart.md`, `docs/mcp.md`, `docs/cli.md`, `docs/envelope.md`, `docs/egress.md`, `docs/fork.md`, `docs/bundle.md`, `docs/elle_coverage.md`, `docs/honesty.md`, `docs/faq.md`, `docs/glossary.md`, `docs/install.md`.

**Exit codes (сводно)**
`0` ok · `2` env mismatch · `3` envelope missing · `4` fork cap · `5` egress detected · `6` tar not portable · `7` model not covered · `8` MCP contract drift · `9` wheel missing files · `10` secret leak.

## LATER

- `hypervisor` — вне волны; нужен VM-контур, отдельный продукт/интеграция.
- `disk_durability` full — только lite-детект в этой волне; полная симуляция диска — LATER.
- `elle_full_models` — расширение моделей (list-append/rw-register уже есть); полный Elle — LATER.
- `rust_accel` — не обещаем; LATER.
- `macos_ci_queue` — CI только Linux; macOS — LATER, честно «не проверено».
- `egress_ip_pin` full (изоляция) — LATER; в этой волне только детект.
- `multiverse_caps` full (планировщик) — LATER; в этой волне лимиты.
- Слияние с BlackBox — не планируется; sibling'ы остаются отдельными MCP.
