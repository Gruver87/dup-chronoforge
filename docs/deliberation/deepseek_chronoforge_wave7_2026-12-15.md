# DeepSeek wave7

Runner: deepseek-chat @ https://api.deepseek.com/v1

# DUP ChronoForge v0.1.6 → v0.1.7: разбор дыр и волна 7

Стиль DUP: коротко, по делу, fail-closed, без PASS/soak. Всё, что не доказано тестом — `ready=false`.

---

## MISSED_AFTER_016

### HIGH

**H1. `shrink --verify` не покрывает vacuity-инвариант на пустом/вырожденном кассете.**
Сейчас `vacuity` есть как отдельная команда, но `shrink --verify` может пройти на кассете, где все события — no-op (нулевые дельты, одинаковые timestamps). Формально «shrink сошёлся», фактически — ничего не проверено. Нужно: `shrink --verify` обязан прогонять vacuity-чек и падать с отдельным exit code, если кассета вырождена. Иначе MCP `shrink_verify` возвращает `ok=true` на пустышке — это ровно тот класс лжи, против которого продукт.

**H2. `bundle` не фиксирует версию схемы и не проверяет её при `verify_bundle`.**
Bundle — это артефакт для передачи между машинами/агентами. Если завтра схема изменится, старый bundle либо молча примется, либо упадёт с невнятной ошибкой. Нужно: поле `schema_version` в манифесте bundle, `verify_bundle` fail-closed на неизвестной версии, и явный `bundle --schema` для печати. Это дешёво и закрывает целый класс «дрейф формата».

**H3. MCP `honesty` не отражает `ready` и не перечисляет незакрытые gaps.**
Сейчас honesty — это, по сути, декларация. Но MCP-клиент (Claude/Grok/Glama) не видит машинночитаемого `ready=false` и списка known-gaps. Нужно: `honesty` возвращает структуру `{ready: bool, version, gaps: [...], determinism: {...}, exit_codes: {...}}`, где `gaps` — тот же список, что в PEERS gaps, но в JSON. Тогда агент-потребитель не сможет «случайно» принять ChronoForge за готовый продукт.

**H4. `doctor` не проверяет целостность установки (hash бинарей/скриптов) и не детектит «полу-установку».**
`install.sh`/`install.bat` могут оставить частичное состояние (скачан exe, но не распакован; PATH прописан, но бинарь отсутствует). `doctor` сейчас проверяет окружение, но не «свою» установку. Нужно: манифест установки (`install_manifest.json` с версией и sha256 артефактов), `doctor` сверяет и падает с явным кодом `INSTALL_CORRUPT`.

### MED

**M1. Exit codes не полностью задокументированы в MCP-ответах.**
`EXIT_CODES.md` есть, но MCP-инструменты возвращают `ok/error` без числового кода. Агент не может отличить «vacuity fail» от «bundle corrupt» без парсинга строки. Нужно: в каждом MCP-ответе поле `exit_code` (int) + `exit_name` (str), синхронно с `EXIT_CODES.md`. Тест: таблица код→имя в одном месте, из неё генерится и doc, и MCP-схема.

**M2. `explore` не имеет бюджета и не детерминирован по порядку обхода.**
`explore` — это, по сути, fuzz/поиск. Без `--seed` и `--budget` (число шагов/время) он недетерминирован, а значит противоречит DETERMINISM.md. Нужно: `--seed` (обязателен для воспроизводимости), `--budget-steps N`, `--budget-ms T`, и запись seed+budget в вывод. Без seed — fail-closed с подсказкой.

**M3. `cassette` не валидирует монотонность vtime при загрузке.**
Кассета с немонотонными timestamp'ами сейчас, вероятно, принимается и «чинится» молча. Нужно: строгий режим `cassette validate` (и автоматически в `shrink --verify`), который падает на немонотонности, дублях id, дырах в последовательности. Отдельный exit code `CASSETTE_INVALID`.

**M4. CI: macOS queued — нет таймаута и нет «мягкого» отчёта.**
Честно написано, что macOS иногда долго в очереди. Но нет `timeout-minutes` на job и нет артефакта «macOS skipped due to queue» — из-за этого PR может висеть сутки. Нужно: `timeout-minutes: 30` на macOS job, и при таймауте — job помечается `neutral`/`skipped` с записью в summary, а не «красный». Плюс отдельный `ci-status.json` артефакт с матрицей.

**M5. `install.sh` не идемпотентен при повторном запуске и не пишет manifest.**
Повторный запуск может задублировать PATH-записи или оставить старый бинарь рядом с новым. Нужно: идемпотентность (проверка версии перед скачиванием), запись `install_manifest.json` (см. H4), `--dry-run` и `--uninstall` (хотя бы для *nix; для Win — LATER).

**M6. `hybrid egress+SSRF` не логирует решения в машиночитаемом виде.**
Есть ChoiceLog, но SSRF-решения (allow/deny + причина) не попадают в него структурно. Нужно: каждая SSRF-проверка пишет запись `{ts, host, ip, verdict, reason, rule_id}` в ChoiceLog; тест на «deny по private-IP» и «deny по metadata-endpoint» с проверкой записи.

### LOW

**L1. `BEGINNER RU/EN` не содержит раздела «что делать, если MCP вернул ready=false».**
Новичок увидит `ready=false` и решит, что продукт сломан. Нужен абзац: «это нормально, вот список gaps, вот что уже работает».

**L2. `PURPOSE.md` не связан с `PEERS gaps` перекрёстными ссылками.**
Читатель не понимает, зачем продукт, если у него gaps. Нужно: в PURPOSE — раздел «Чего сознательно нет» со ссылкой на gaps.

**L3. `DETERMINISM.md` не описывает, что именно НЕ детерминировано (и почему это ок).**
Честность требует явного списка: сеть (egress), время (wall-clock в логах), порядок файловой системы. Иначе документ читается как «всё детерминировано», что неправда.

**L4. `doctor` не печатает версию Python/ОС в машиночитаемом виде.**
Есть человекочитаемый вывод, нет `--json`. Для CI и багрепортов нужен `doctor --json`.

**L5. `init --force` не делает бэкап перезаписываемого.**
`--force` молча сносит. Нужно: `--force` создаёт `.bak` рядом (или `--force --no-backup` для явного отказа). Мелочь, но снижает боль.

**L6. MCP-сервер не логирует входящие вызовы (audit trail).**
Для отладки интеграций нужен `--log-calls` (stderr, JSONL). Без него агент-разработчик слеп.

**L7. `install.bat` не проверяет наличие PowerShell/curl и не даёт внятной ошибки.**
На голой Windows без curl — непонятная ошибка. Нужно: preflight-проверка и сообщение «нужен curl или PowerShell 5+».

**L8. Нет `CHANGELOG.md`.**
Версии есть, истории нет. Для 0.1.7 — завести, с 0.1.6 как первой записью.

---

## MUST_WAVE7 (0.1.7, одна сборка, 7 пунктов)

Все реализуемы без гипервизора и без обязательной публикации в PyPI. PyPI — только подготовка файлов (`pyproject.toml` + `dist/` в артефактах CI, публикация — LATER).

**W1. Vacuity в `shrink --verify` + отдельный exit code.**
`shrink --verify` вызывает vacuity-чек; вырожденная кассета → `EXIT_VACUOUS` (новый код, синхронно в `EXIT_CODES.md` и MCP). Закрывает H1.

**W2. `schema_version` в bundle + fail-closed `verify_bundle`.**
Манифест bundle получает `schema_version: "1"`; `verify_bundle` падает на неизвестной версии с `EXIT_SCHEMA_UNSUPPORTED`. `bundle --schema` печатает текущую. Закрывает H2.

**W3. MCP `honesty` → структурированный JSON с `ready`, `gaps`, `exit_codes`.**
Единый источник правды: `chronoforge/contracts.py` (или аналог) с `READY=False`, `GAPS=[...]`, `EXIT_CODES={...}`. Из него генерируются: MCP-ответ `honesty`, `EXIT_CODES.md` (через скрипт `tools/gen_exit_codes.py`), и поле `exit_code`/`exit_name` в каждом MCP-ответе. Закрывает H3 + M1 одним движением.

**W4. `install_manifest.json` + `doctor` integrity-check + `doctor --json`.**
`install.sh`/`install.bat` пишут manifest (версия, sha256 артефактов, дата, ОС). `doctor` сверяет, при расхождении — `EXIT_INSTALL_CORRUPT`. `doctor --json` — машиночитаемый вывод. Закрывает H4 + L4.

**W5. `explore --seed` (обязателен) + `--budget-steps`/`--budget-ms`.**
Без `--seed` — fail-closed с подсказкой. Seed и budget пишутся в вывод и в ChoiceLog. Закрывает M2.

**W6. `cassette validate` + строгая проверка в `shrink --verify`.**
Монотонность vtime, уникальность id, непрерывность последовательности. Нарушение → `EXIT_CASSETTE_INVALID`. Закрывает M3.

**W7. CI: `timeout-minutes` на macOS + `ci-status.json` + `CHANGELOG.md` + `DETERMINISM.md` раздел «что НЕ детерминировано».**
Таймаут 30 мин, при таймауте — `neutral` + запись в summary. Артефакт `ci-status.json` с матрицей (os, status, duration). `CHANGELOG.md` заводится с 0.1.6. `DETERMINISM.md` дополняется явным списком недетерминированного (сеть, wall-clock в логах, порядок ФС). Закрывает M4 + L3 + L8.

**Почему именно эти 7:** W1–W3 закрывают класс «продукт врёт о своей готовности» (vacuity, schema, honesty) — это ядро DUP-позиции. W4–W6 закрывают DX/детерминизм-дыры, которые видны пользователю в первые 10 минут. W7 — гигиена CI и честность документации. Всё — без новых зависимостей, без гипервизора, без PyPI.

**Явно НЕ в 0.1.7:** Rust wiring, *nix portable tar, `--uninstall` для Win, SSRF-логирование в ChoiceLog (M6 — в 0.1.8, потому что требует изменения формата ChoiceLog и миграции тестов), `init --force` бэкап (L5 — 0.1.8), MCP `--log-calls` (L6 — 0.1.8).

---

## BUILD_SPEC

### Файлы (новые/изменённые)

```
chronoforge/
  contracts.py            # NEW: READY=False, GAPS, EXIT_CODES (единственный источник правды)
  exit_codes.py           # EDIT: импорт из contracts, добавить EXIT_VACUOUS,
                          #       EXIT_SCHEMA_UNSUPPORTED, EXIT_INSTALL_CORRUPT,
                          #       EXIT_CASSETTE_INVALID
  bundle.py               # EDIT: schema_version в манифесте, проверка в verify
  shrink.py               # EDIT: вызов vacuity + cassette validate перед verify
  cassette.py             # EDIT: validate() — монотонность, уникальность id, непрерывность
  explore.py              # EDIT: --seed обязателен, --budget-steps, --budget-ms
  doctor.py               # EDIT: integrity-check по install_manifest.json, --json
  mcp_server.py           # EDIT: honesty → JSON из contracts; exit_code/exit_name
                          #       в каждом ответе; shrink_verify вызывает vacuity
tools/
  gen_exit_codes.py       # NEW: генерит EXIT_CODES.md из contracts.EXIT_CODES
install.sh                # EDIT: идемпотентность, запись install_manifest.json, --dry-run
install.bat               # EDIT: preflight curl/PowerShell, запись install_manifest.json
.github/workflows/ci.yml  # EDIT: timeout-minutes на macOS, ci-status.json артефакт
CHANGELOG.md              # NEW: 0.1.6 как первая запись
DETERMINISM.md            # EDIT: раздел «Что НЕ детерминировано»
EXIT_CODES.md             # EDIT: генерируется tools/gen_exit_codes.py
docs/BEGINNER_RU.md       # EDIT: раздел «MCP вернул ready=false — что делать»
docs/BEGINNER_EN.md       # EDIT: то же
PURPOSE.md                # EDIT: раздел «Чего сознательно нет» → ссылка на gaps
pyproject.toml            # EDIT: version = "0.1.7" (подготовка, публикация — LATER)
```

### Команды (проверка вручную)

```bash
# W1
chronoforge shrink --verify --cassette tests/fixtures/vacuous.jsonl
# ожидается: exit != 0, exit_name == VACUOUS

# W2
chronoforge bundle --schema            # печатает "1"
chronoforge verify-bundle tests/fixtures/bundle_v999.json
# ожидается: exit != 0, exit_name == SCHEMA_UNSUPPORTED

# W3
chronoforge mcp  # вызвать honesty → JSON с ready=false, gaps[], exit_codes{}
# вызвать любой инструмент → в ответе exit_code (int) + exit_name (str)

# W4
./install.sh --dry-run                 # ничего не пишет, печатает план
./install.sh                           # пишет install_manifest.json
chronoforge doctor --json              # валидный JSON, exit 0
# подменить sha256 в manifest → doctor → exit != 0, INSTALL_CORRUPT

# W5
chronoforge explore                    # fail-closed: "нужен --seed"
chronoforge explore --seed 42 --budget-steps 100
# вывод содержит seed=42, budget_steps=100

# W6
chronoforge cassette validate tests/fixtures/nonmonotonic.jsonl
# ожидается: exit != 0, CASSETTE_INVALID

# W7
# CI: macOS job имеет timeout-minutes: 30; артефакт ci-status.json присутствует
# CHANGELOG.md существует, первая запись — 0.1.6
# DETERMINISM.md содержит раздел «Что НЕ детерминировано»
```

### Тесты (pytest, без гипервизора)

```
tests/
  test_contracts.py           # READY=False, GAPS непуст, EXIT_CODES согласован с exit_codes.py
  test_exit_codes_gen.py      # gen_exit_codes.py → EXIT_CODES.md совпадает с закоммиченным
  test_shrink_vacuity.py      # vacuous cassette → EXIT_VACUOUS; нормальная → ok
  test_bundle_schema.py       # schema_version в манифесте; неизвестная → EXIT_SCHEMA_UNSUPPORTED
  test_mcp_honesty.py         # honesty возвращает ready=false, gaps[], exit_codes{}
  test_mcp_exit_code.py       # каждый инструмент возвращает exit_code + exit_name
  test_doctor_integrity.py    # manifest ок → 0; sha256 mismatch → EXIT_INSTALL_CORRUPT
  test_doctor_json.py         # doctor --json парсится, содержит version/os/python
  test_explore_seed.py        # без seed → fail-closed; с seed → детерминированный вывод
  test_explore_budget.py      # budget-steps ограничивает число шагов
  test_cassette_validate.py   # немонотонность, дубль id, дыра → CASSETTE_INVALID
  test_install_manifest.py    # install.sh --dry-run не пишет; реальный — пишет manifest
  test_ci_status_schema.py    # схема ci-status.json (если файл есть в артефактах)
```

Все тесты — fail-closed: если фикстура отсутствует, тест падает, а не скипается. Никаких `pytest.skip` на «macOS недоступен» — macOS-специфика только в CI, локально тесты платформонезависимы.

### Definition of Done для 0.1.7

- `contracts.py` — единственный источник `READY`, `GAPS`, `EXIT_CODES`; `EXIT_CODES.md` генерится и проверяется тестом на расхождение.
- `shrink --verify` на вырожденной кассете → `EXIT_VACUOUS`; на нормальной → 0.
- `verify_bundle` на неизвестной `schema_version` → `EXIT_SCHEMA_UNSUPPORTED`.
- MCP `honesty` возвращает `ready=false` и непустой `gaps`; каждый MCP-ответ содержит `exit_code` + `exit_name`.
- `doctor --json` валиден; при подмене sha256 в `install_manifest.json` → `EXIT_INSTALL_CORRUPT`.
- `explore` без `--seed` → fail-closed; с `--seed` — воспроизводим (два запуска дают идентичный вывод).
- `cassette validate` ловит немонотонность/дубли/дыры.
- CI: macOS job с `timeout-minutes: 30`; артефакт `ci-status.json`; `CHANGELOG.md` и обновлённый `DETERMINISM.md` в репо.
- `ready=false` остаётся; в `honesty` и `PURPOSE.md` явно перечислены gaps.

---

## LATER

- **Rust wiring** — скелет есть, не подключён. Отдельная волна, не в 0.1.7.
- **\*nix portable tar** — упаковка без зависимостей; после стабилизации manifest-формата (W4).
- **PyPI публикация** — только подготовка `pyproject.toml` + `dist/` в CI-артефактах в 0.1.7; сама публикация — после ручного ревью.
- **M6 (SSRF-логирование в ChoiceLog)** — требует изменения формата ChoiceLog и миграции тестов; 0.1.8.
- **L5 (`init --force` бэкап)** — 0.1.8.
- **L6 (MCP `--log-calls`)** — 0.1.8.
- **`install.bat --uninstall`** — Windows-специфика, после стабилизации manifest.
- **`explore` как fuzz-движок с покрытием** — сейчас только seed+budget; полноценный coverage-guided — LATER.
- **Внешний аудит** — не предлагается и не требуется; позиция DUP: честность через машинночитаемые контракты (`ready=false`, `gaps[]`), а не через стороннюю печать.
