# DeepSeek wave8

Runner: deepseek-chat @ https://api.deepseek.com/v1

# DUP ChronoForge v0.1.7 → v0.1.8: MISSED_AFTER_017 / MUST_WAVE8 / BUILD_SPEC / LATER

Fail-closed. ready=false. Никаких PASS/soak. Никакого внешнего аудита как обязательного гейта. Никакого гипервизора. PyPI — только подготовка (не публикация).

---

## MISSED_AFTER_017

### HIGH

**H1. `cassette-validate` не проверяет контракт `schema_version` между кассетой и текущим ядром.**
Кассета с `schema_version: 0.1.5` проходит валидацию на 0.1.7 молча. Нет `--strict-schema`, нет warning-канала, нет `migrate`-заглушки. Для DST это дыра: детерминизм воспроизведения ломается тихо при смене формата.

**H2. `repro` не фиксирует окружение воспроизведения.**
Нет `repro --emit-env` (python version, platform, package version, hash ядра). Кассета воспроизводима «на бумаге», но не пиннится. `DETERMINISM.md` обещает больше, чем даёт код.

**H3. `explore --budget-steps` не имеет fail-closed семантики при исчерпании.**
При достижении бюджета — что? Молчаливый обрыв? Нет явного `BUDGET_EXHAUSTED` exit-кода в `EXIT_CODES.md` и нет структурированного события в выводе. Это ровно тот класс, где DST-продукт обязан падать громко.

**H4. `shrink vacuity` не покрыт тестом на «ложную вакуумность».**
Есть проверка вакуумности, но нет регрессионного теста, что не-вакуумный кейс не помечается вакуумным (false positive). Без этого shrink — источник ложных удалений.

**H5. MCP: 5 tools без контракта ошибок.**
Нет единого формата `{ok:false, code, message, hint}` для всех 5 tools. Glama files есть, но поведение при невалидном входе не специфицировано — клиент MCP не может отличить «плохой аргумент» от «внутренняя ошибка».

### MED

**M1. `init --force .bak` — коллизия имён.**
Повторный `--force` перезаписывает `.bak` или плодит `.bak.1`? Не специфицировано, нет теста. Пользователь теряет предыдущий бэкап молча.

**M2. Windows install: `.bat`/`.exe`/`.zip` без проверки целостности.**
Нет sha256-манифеста для артефактов. `INSTALL.md` не упоминает верификацию. Для DST-продукта, который обещает детерминизм, установка — слепая зона.

**M3. `contracts.GAPS` — статический список без привязки к версии.**
Нет поля `since`/`fixed_in`. Потребитель не может отфильтровать «что уже закрыто в 0.1.7». GAPS превращается в вечный список.

**M4. CI: macOS не гейт — но и не smoke.**
Очередь runners — понятная причина, но нет `macos-latest` job с `continue-on-error: true` + артефакт лога. Мы не знаем, сломано ли там вообще ничего.

**M5. `EXIT_CODES.md` не синхронизирован с кодом.**
Нет теста, который парсит `EXIT_CODES.md` и сверяет с enum в коде. Дрейф документации неизбежен.

**M6. PEERS: нет сравнительной таблицы «что у нас есть / чего нет» в `PEERS.md`.**
Упомянуты Hairspring, VOPR, Antithesis, faultline, Moonpool, Moirae, Roomba/ProofPack — но без матрицы возможностей. Для beginner это шум, для specialist — отсутствие ориентира.

**M7. `BEGINNER RU/EN` — нет «первого сценария за 5 минут».**
Есть установка, есть MCP, но нет сквозного «установил → init → cassette → validate → repro» с ожидаемым выводом. Beginner застревает на стыке шагов.

### LOW

**L1. `schema_version` в `contracts.GAPS` не отражён.**
GAPS сам не версионирован.

**L2. Нет `--version` единого формата во всех entrypoints (CLI + MCP).**
MCP tool `version` отсутствует среди 5.

**L3. `DETERMINISM.md` не описывает, что НЕ детерминировано.**
Явный список «известных источников недетерминизма» (время, порядок ФС, локаль) — обязателен для честности.

**L4. `PURPOSE.md` не содержит анти-целей.**
«Чего продукт НЕ делает» — критично для DST-позиционирования.

**L5. Нет `CHANGELOG.md`.**
0.1.7 есть, истории нет. Для 0.1.8 — обязательный минимум.

**L6. `install.sh` без `set -euo pipefail`-декларации в docs.**
Поведение при частичном сбое не описано.

**L7. Нет smoke-теста «MCP server стартует и отвечает на ping».**
Glama files есть, но runtime-проверка отсутствует.

---

## MUST_WAVE8 (must на 0.1.8)

Ровно 7 пунктов. Без гипервизора. Без обязательного PyPI publish (только подготовка).

**W1. Fail-closed бюджет `explore --budget-steps`.**
Ввести exit-код `BUDGET_EXHAUSTED` (например, 42), структурированное событие `{"event":"budget_exhausted","steps":N,"budget":M}` в stderr/JSON, обновить `EXIT_CODES.md`. Тест: бюджет 1 → гарантированный exit 42 и событие.

**W2. `cassette-validate --strict-schema` + warning-канал.**
По умолчанию — warning при несовпадении `schema_version` (в stderr, машиночитаемо). С `--strict-schema` — fail-closed с кодом `SCHEMA_MISMATCH`. Тест: кассета 0.1.5 на 0.1.7 → warning; со strict → fail.

**W3. `repro --emit-env`.**
Вывод JSON: `{python, platform, package_version, core_hash, cwd_hash}`. Детерминированный порядок ключей. Тест: два запуска → идентичный JSON (кроме явно помеченных полей, если появятся).

**W4. MCP: единый контракт ошибок + tool `version`.**
Все 5 tools возвращают `{ok:false, code, message, hint}` при ошибке. Добавить 6-й tool `version` (возвращает `{ok:true, version, schema_version}`). Тест: невалидный аргумент в каждый tool → единый формат.

**W5. `contracts.GAPS` версионирование + `CHANGELOG.md`.**
В GAPS добавить поля `since`, `fixed_in` (nullable). Создать `CHANGELOG.md` с 0.1.7 и 0.1.8. Тест: парсер GAPS валидирует схему записей.

**W6. Синхронизация `EXIT_CODES.md` ↔ код.**
Тест `test_exit_codes_sync.py`: парсит markdown-таблицу и сверяет с enum в коде. Дрейф → fail CI. Включить `BUDGET_EXHAUSTED` и `SCHEMA_MISMATCH`.

**W7. Beginner «5-минутный сценарий» RU/EN + анти-цели в `PURPOSE.md`.**
В `BEGINNER_*.md` — сквозной блок с ожидаемым выводом (install → init → cassette → validate → repro). В `PURPOSE.md` — раздел «Non-goals». В `DETERMINISM.md` — раздел «Known non-determinism sources».

**PyPI-подготовка (не публикация):** `pyproject.toml` с корректными метаданными, `MANIFEST.in`, dry-run `python -m build` в CI как non-gate job. Публикация — LATER.

---

## BUILD_SPEC

### Файлы

```
src/dup_chronoforge/
  exit_codes.py            # + BUDGET_EXHAUSTED=42, SCHEMA_MISMATCH=43
  explore.py               # fail-closed бюджет, событие budget_exhausted
  cassette_validate.py     # --strict-schema, warning-канал
  repro.py                 # --emit-env
  contracts/
    gaps.py                # + since, fixed_in
  mcp/
    server.py              # + tool version
    errors.py              # единый конверт {ok:false, code, message, hint}
docs/
  EXIT_CODES.md            # + 2 кода
  DETERMINISM.md           # + Known non-determinism sources
  PURPOSE.md               # + Non-goals
  BEGINNER_RU.md           # + 5-минутный сценарий
  BEGINNER_EN.md           # + 5-minute scenario
  CHANGELOG.md             # NEW
pyproject.toml             # метаданные для будущего publish (dry-run)
MANIFEST.in                # NEW
tests/
  test_budget_fail_closed.py
  test_schema_strict.py
  test_repro_emit_env.py
  test_mcp_error_envelope.py
  test_mcp_version_tool.py
  test_gaps_schema.py
  test_exit_codes_sync.py
  test_beginner_flow_smoke.py
.github/workflows/ci.yml   # + build dry-run (non-gate), + macos smoke (continue-on-error)
```

### Команды (ожидаемые)

```
dup-chronoforge explore --budget-steps 1 ...        # exit 42, событие в stderr
dup-chronoforge cassette-validate c.json            # warning при mismatch
dup-chronoforge cassette-validate c.json --strict-schema   # exit 43
dup-chronoforge repro --emit-env                    # JSON env
```

MCP:
```
tools/list → 6 tools (5 + version)
tools/call version → {"ok":true,"version":"0.1.8","schema_version":"0.1.8"}
tools/call <any> с плохим аргументом → {"ok":false,"code":"...","message":"...","hint":"..."}
```

### Тесты (обязательные, все fail-closed)

| Тест | Что проверяет | Ожидание |
|---|---|---|
| `test_budget_fail_closed` | бюджет исчерпан | exit 42 + JSON-событие |
| `test_schema_strict` | кассета старой версии | warning; со strict → exit 43 |
| `test_repro_emit_env` | 2 запуска | идентичный JSON |
| `test_mcp_error_envelope` | 5 tools × плохой вход | единый конверт |
| `test_mcp_version_tool` | tool `version` | ok + поля |
| `test_gaps_schema` | записи GAPS | since/fixed_in валидны |
| `test_exit_codes_sync` | md ↔ enum | нет дрейфа |
| `test_beginner_flow_smoke` | сценарий из BEGINNER | exit 0 на каждом шаге |

CI: ubuntu + windows — гейт. macOS — `continue-on-error: true`, лог в артефакт. `python -m build` — non-gate job (PyPI-подготовка).

---

## LATER

- **PyPI publish** (после стабилизации 0.1.8 + ручной проверки метаданных).
- **`*nix portable`** (install без pip, tarball + sha256).
- **`cassette migrate`** (автомиграция схем между версиями).
- **macOS как гейт** (когда очередь runners станет предсказуемой).
- **Матрица PEERS** (Hairspring/VOPR/Antithesis/faultline/Moonpool/Moirae/Roomba) — сравнительная таблица возможностей.
- **`init --force` политика бэкапов** (`.bak.N` vs перезапись) — требует UX-решения.
- **Windows sha256-манифест** артефактов.
- **`repro` полный lock-файл** (зависимости + хеши).
- **MCP ping/health tool** (сверх `version`).
- **`DETERMINISM.md` расширенный** — матрица «операция × детерминизм».
- **`shrink vacuity` false-positive регрессия** — расширенный набор кейсов.
- **`install.sh` строгий режим** — документировать и покрыть тестом.

---

ready=false. Гейт 0.1.8 — только после зелёных W1–W7 в CI (ubuntu+windows) и ручной проверки beginner-сценария. Внешний аудит — не обязателен.
