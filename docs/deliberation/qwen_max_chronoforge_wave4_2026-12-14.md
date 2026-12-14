# Qwen Max — ChronoForge wave4

**Runner: qwen4-max @ https://token-plan.ap-southeast-1.maas.aliyuncs.com/compatible-mode/v1**

---

# DUP ChronoForge — Wave 4 (0.1.4): packaging + fail-closed контракт

Базовая рамка: `ready=false` всегда в 0.1.4 (критерии готовности не определены → `reason=ready_criteria_undefined`). Никаких утверждений о «корректности системы», никакого L1/блокчейна, внешний аудит не требуется — доверие = локальная воспроизводимость + SHA-256 + honesty-манифест.

---

## MISSED_AFTER_013

### HIGH

| ID | Дыра | Почему больно | Закрытие |
|---|---|---|---|
| H-1 | Нет Windows-пути без Python: только `pip` / `-e .` | Новичок спотыкается о версию Python, PATH, venv, ExecutionPolicy; воронка обрывается до первого `doctor` | INSTALL_SPEC A/B/C, portable zip |
| H-2 | Frozen-рантайм не учтён: `__file__`/`importlib` пути, `_MEIPASS`, plugin-discovery через entry points | В exe команды падают или молча теряют плагины/шаблоны → «работает у меня» | `packaging/launcher.py`, `_frozen.py`, явный реестр плагинов вместо сканирования entry points |
| H-3 | `multiprocessing` без `freeze_support()` (explore / hybrid net воркеры) | В onefile — бесконечное самозапускание exe, зависание, AV-шум | `freeze_support()` первой строкой launcher + тест на 2 воркера |
| H-4 | Детерминизм не защищён от окружения: hash seed, TZ, locale, cwd, абс. пути, wall-clock в bundle | Bundle из pip ≠ bundle из exe; `verify-bundle` не может сравнивать; drift-детектор ловит шум ОС | Канонический NDJSON (sorted keys, относительные пути, без времени/хоста), `runtime.json` отдельно, seed-матрица |
| H-5 | Fail-closed не зафиксирован на границе CLI | Неизвестная команда/внутренняя ошибка/vacuity могут дать 0 → «зелёный» ложный сигнал | Заморозить таблицу exit codes, `unknown→nonzero`, vacuity/drift никогда не 0, `ready=false` в каждом NDJSON-событии |
| H-6 | `verify-bundle` не проверяет продюсера: schema_version, runtime, canonical-hash | Bundle можно подсунуть чужой/несовместимый; проверка даёт ложную уверенность | Манифест bundle + отказ при несовпадении schema/runtime-family |
| H-7 | Нет целостности артефактов и honesty про unsigned exe | SmartScreen/AV трактуются пользователем как «вирус»; нет способа проверить, что скачал | `SHA256SUMS` в zip и в релизе, honesty-блок RU/EN, отказ от UPX |
| H-8 | Rust-скелет не wired, но присутствует в репо/доках | Читатель делает вывод «быстрое ядро на Rust» | `doctor: rust=not_wired`, honesty-манифест, docs-lint на запрещённые формулировки |
| H-9 | `hybrid net` может уйти в реальную сеть по умолчанию | Невоспроизводимость + неожиданный трафик у новичка | Offline-first: sim по умолчанию, реальная сеть только `--allow-real-net`, иначе отдельный nonzero |

### MED

| ID | Дыра | Закрытие |
|---|---|---|
| M-1 | `doctor` не знает Windows: cp866/cp1251, UTF-8 mode, длина путей, OneDrive-редирект, read-only cwd, AV-локи `_MEI*`, frozen-режим | 10 новых проверок + `doctor --json` со `schema_version` |
| M-2 | Консольный вывод может упасть на `UnicodeEncodeError` (кириллический профиль, `→`, box-drawing) | `--python-option "X utf8"`, `reconfigure(newline="\n")`, `--ascii` fallback |
| M-3 | Нет lock-файла зависимостей и provenance сборки | `requirements-lock.txt` (hashes), `build-provenance.json` (Python/PyInstaller/OS/deps hashes) внутри exe и zip |
| M-4 | Тесты гоняются по исходникам, не по артефакту | `smoke_exe.ps1` по `dist\ChronoForge.exe` — блокирующий гейт публикации zip |
| M-5 | Нет uninstall/чистого отката для пути A | `uninstall_windows.ps1`: venv, ярлык, PATH-правки, `%LOCALAPPDATA%\DUP\ChronoForge` |
| M-6 | `shrink --verify` без бюджета и без детерминированного tie-break | `--budget-steps/--budget-seconds`, стабильный порядок редукций, `minimal_verified.json` |
| M-7 | `honesty.html` написан руками → дрейфует от возможностей | Генерация из `capabilities.json` (единый источник), тест «claims == capabilities» |
| M-8 | Нет версии схемы NDJSON/ChoiceLog и правил миграции | `schema_version` обязателен, незнакомая версия → fail-closed |
| M-9 | Portable-режим не определён: куда пишутся данные | Маркер `.portable` → всё в `.\work\`, ноль записей вне папки (audit-hook тест) |

### LOW

- LOW-1: нет version-resource/иконки/`FileDescription` → exe выглядит подозрительно.
- LOW-2: `.bat`/`.ps1` без `.gitattributes` (`eol=crlf`) — LF-батник ломается.
- LOW-3: `Start.bat` без `pause` при ошибке — окно исчезает, ошибки не видно.
- LOW-4: в zip нет `LICENSE`/`NOTICE`/third-party (PyInstaller bootloader).
- LOW-5: `--version` медленный из-за onefile-распаковки; нет ожидания «1–3 с на первый запуск» в README.
- LOW-6: нет таблицы exit codes и RU/EN паритета в beginner docs; нет «что делать, если AV удалил файл».

---

## INSTALL_SPEC

### Файлы `scripts/` и packaging

```
scripts/
  common.ps1                 # Write-Log, Assert-Exit, Resolve-Python, Get-Sha256, Set-CfEnv
  install_windows.ps1        # путь A: per-user venv + ярлык + doctor
  install.bat                # тонкая обёртка A (Bypass, NoProfile, pause)
  build_exe.ps1              # путь B: PyInstaller onefile
  make_portable_zip.ps1      # раскладка zip + SHA256SUMS
  smoke_exe.ps1              # ОБЯЗАТЕЛЬНЫЙ гейт по артефакту
  uninstall_windows.ps1
packaging/
  launcher.py                # entrypoint для PyInstaller
  chronoforge.spec           # воспроизводимая сборка (spec вместо длинной CLI)
  version_info.txt           # 0.1.4, DUP ChronoForge, ProductName/FileDescription
  chronoforge.ico
  third_party/NOTICE
src/dup_chronoforge/
  _frozen.py                 # is_frozen(), resource_path(), cf_home(), portable detection
  capabilities.json          # источник honesty.html и doctor
  __main__.py                # python -m dup_chronoforge
```

`packaging/launcher.py` (порядок критичен):

```python
import multiprocessing, os, sys
if __name__ == "__main__":
    multiprocessing.freeze_support()          # H-3, до любого импорта пакета
    os.environ.setdefault("PYTHONUTF8", "1")  # для дочерних процессов
    os.environ.setdefault("PYTHONHASHSEED", "0")
    os.environ.setdefault("PYTHONDONTWRITEBYTECODE", "1")
    os.environ.setdefault("TZ", "UTC")
    for s in (sys.stdout, sys.stderr):
        try: s.reconfigure(encoding="utf-8", errors="strict", newline="\n")
        except Exception: pass
    from dup_chronoforge.cli import main
    sys.exit(main(sys.argv[1:]))              # main никогда не возвращает None
```

Hash seed **в процессе** уже не изменить — поэтому детерминизм обеспечивается не env, а кодом: все итерации по `set`/`dict` в продуктовых путях — `sorted()`. Обязательный тест-матрица `PYTHONHASHSEED=0,1,42,random` (MUST-4). Опциональный `--pin-seed` делает один re-exec (документированная цена: двойная распаковка onefile).

### PyInstaller args (в `build_exe.ps1`, через spec)

```
pyinstaller --noconfirm --clean --onefile --console --noupx `
  --name ChronoForge `
  --distpath dist --workpath build\pyi --specpath packaging `
  --paths src `
  --python-option "X utf8" --python-option u `
  --collect-submodules dup_chronoforge `
  --collect-data dup_chronoforge `
  --add-data "src/dup_chronoforge/templates;dup_chronoforge/templates" `
  --add-data "src/dup_chronoforge/capabilities.json;dup_chronoforge" `
  --add-data "LICENSE;." --add-data "NOTICE;." `
  --version-file packaging\version_info.txt `
  --icon packaging\chronoforge.ico `
  --exclude-module tkinter --exclude-module matplotlib --exclude-module pytest `
  packaging\launcher.py
```

Правила: `--noupx` (AV-ложняки), без `--runtime-tmpdir` (портативность/мультизапуск), без `--windowed`, никаких сетевых хуков. Плагины — только явный реестр импортов (H-2), `--hidden-import` для каждого. Пины: Python 3.12.x x64, `pyinstaller==6.*` (точный пин в lock), сборка на `windows-latest`.

### Zip layout (portable, ноль установки)

```
ChronoForge-0.1.4-win-x64-portable.zip
└── ChronoForge-0.1.4-win-x64\
    ├── ChronoForge.exe
    ├── Start ChronoForge.bat
    ├── README-FIRST.txt          # 5 строк: распакуй → двойной клик → что значит ready=false
    ├── README.ru.md  README.en.md
    ├── honesty.html              # сгенерирован из capabilities.json
    ├── SHA256SUMS                # все файлы каталога, кроме себя
    ├── build-provenance.json
    ├── LICENSE  NOTICE
    ├── .portable                 # маркер: данные только в .\work\
    ├── examples\quickstart\
    └── docs\exit-codes.md  docs\install.md  docs\troubleshooting.md
```

`Start ChronoForge.bat`: `chcp 65001` → `setlocal` → `cd /d "%~dp0"` → `set CF_HOME=%~dp0work` → `ChronoForge.exe doctor --json` → при 0: `init` → `explore` → `bundle` → `verify-bundle` → открыть `honesty.html`; при любом nonzero: печать кода + ссылка на `docs\exit-codes.md`, **без** открытия отчёта, `pause` всегда.

### Honesty wording (unsigned exe) — RU/EN, в README, honesty.html, README-FIRST

> **EXE не подписан.** Windows SmartScreen может показать «Неизвестный издатель» — это ожидаемо для неподписанной сборки, а не признак вируса. Сверьте SHA-256 с `SHA256SUMS` и релизом.
> **Антивирусы** иногда ложно срабатывают на PyInstaller onefile. Если файл удалён/заблокирован — используйте путь C (`pip`) или onedir-вариант; это не требует отключения защиты.
> **Что делает инструмент:** ищет нарушения в *заданных вами* сценариях. Отсутствие находок ≠ доказательство корректности. `ready=false` — по умолчанию и всегда в 0.1.4.
> **Rust-скелет не подключён**, рантайм — Python. **Нет блокчейна/L1**, нет обязательного внешнего аудита.
> **Пиры DST** (Hairspring, VOPR, faultline, Moonpool, Moirae, OpenThesis) — независимые проекты; они не сертифицируют ChronoForge.
> Первый запуск onefile: 1–3 с (распаковка во временный каталог). Portable-режим пишет только в `.\work\`.

### README A/B/C

- **A — `install.bat` / `install_windows.ps1`**: нужен Python 3.11/3.12 x64 и распакованный исходник; per-user venv в `%LOCALAPPDATA%\DUP\ChronoForge\venv`, `pip install .` (не `-e .` по умолчанию), ярлык в меню «Пуск», `doctor` в конце, лог в `%LOCALAPPDATA%\DUP\ChronoForge\install.log`, без прав администратора, без правок системного PATH.
- **B — portable zip / exe (рекомендуем новичку, Python не нужен)**: распаковать в путь без кириллицы/пробелов (или любой — тесты покрывают оба), двойной клик `Start ChronoForge.bat`.
- **C — `pip install dup-chronoforge==0.1.4`** (или из исходников) для CI/разработчиков.
- В каждом README: таблица exit codes, «`ready=false` — это норма», troubleshooting (SmartScreen, AV, cp1251, длинный путь, OneDrive, ExecutionPolicy), uninstall, RU/EN паритет.

---

## MUST_WAVE4

Одна сборка = install kit + 6 продуктовых must. Не выполнено хоть одно → артефакт не публикуется, `ready=false`.

| ID | Must | Критерий закрытия (проверяемый) |
|---|---|---|
| **W4-0** | **Install kit (обязателен)** | A/B/C файлы + portable zip + `SHA256SUMS` + honesty-блок + `smoke_exe.ps1` зелёный на чистой Windows VM: не-админ, путь с пробелом, путь с кириллицей; zip распакован и запущен двойным кликом |
| W4-1 | Fail-closed контракт v1 | Таблица exit codes заморожена в `docs/exit-codes.md`; unknown command / internal error / vacuity / drift / schema-mismatch → ненулевые; `ready:false` + `reason` в каждом NDJSON; `--require-ready` всегда ненулевой в 0.1.4 |
| W4-2 | Кросс-рантайм равенство bundle | Один seed+сценарий: canonical-часть bundle из pip и из exe **байт-в-байт** равна; `runtime.json` отделён; `verify-bundle` отказывает при несовпадении `schema_version`/продюсера |
| W4-3 | Инвариантность к окружению | Матрица `PYTHONHASHSEED=0,1,42,random` × TZ × locale × cwd даёт идентичный canonical-hash; hostile-пути (пробел, кириллица, >200 симв., read-only, OneDrive-like) — без падений и без записей вне `CF_HOME` |
| W4-4 | Honesty из манифеста | `honesty.html` и `doctor` генерируются из `capabilities.json`; `rust=not_wired`, `l1=absent`, `signed=false`, `ready=false`; docs-lint падает на запрещённых формулировках («доказано», «гарантирует», «Rust-ядро») |
| W4-5 | Offline-first hybrid net | Реальная сеть запрещена по умолчанию, отдельный код отказа; `--allow-real-net` требует явного флага и пишется в bundle; тест подтверждает отсутствие сокетов в дефолтном прогоне |
| W4-6 | Детерминированный `shrink --verify` | Стабильный tie-break, бюджет `--budget-steps/--budget-seconds`, при исчерпании — отдельный код и `minimal_verified=false`, а не «успех» |

---

## BUILD_SPEC

### Команды (PowerShell, из корня репо)

```powershell
# 0) окружение сборки
py -3.12 -m venv .venv-build
.\.venv-build\Scripts\python -m pip install -U pip
.\.venv-build\Scripts\pip install -r requirements-lock.txt --require-hashes
.\.venv-build\Scripts\pip install -e .[dev]

# 1) исходные тесты (до сборки)
.\.venv-build\Scripts\pytest -q tests --junitxml build\tests-source.xml

# 2) honesty + provenance
.\.venv-build\Scripts\python -m dup_chronoforge.tools.render_honesty `
  --capabilities src\dup_chronoforge\capabilities.json --out build\honesty.html
.\.venv-build\Scripts\python -m dup_chronoforge.tools.provenance --out build\build-provenance.json

# 3) exe
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\build_exe.ps1 -Version 0.1.4

# 4) гейт по артефакту (блокирующий)
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\smoke_exe.ps1 -Exe dist\ChronoForge.exe

# 5) zip + хэши
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\make_portable_zip.ps1 -Version 0.1.4

# 6) путь A на чистой машине
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\install_windows.ps1 -Source .
```

### `smoke_exe.ps1` — сценарий (каждый шаг с ожидаемым кодом)

1. `--version` → 0, строка `0.1.4`; 2. `doctor --json` → 0, есть `schema_version`, `rust=not_wired`, `frozen=true`; 3. `init` в `work\smoke` → 0; 4. `explore --seed 7` → 0; 5. `bundle` → 0; 6. `verify-bundle` → 0; 7. `verify-bundle` с испорченным байтом → ожидаемый nonzero (W4-2); 8. `vacuity`-кейс → ненулевой (W4-1); 9. неизвестная команда → ненулевой; 10. попытка реальной сети без флага → код отказа (W4-5); 11. `explore --workers 2` → 0 (H-3); 12. повтор шагов 4–6 в пути с кириллицей и пробелом → тот же canonical-hash. Отчёт: `build\smoke-report.ndjson`. Любое расхождение → exit 1, zip не публикуется.

### Тесты (pytest, id → must)

```
tests/test_exit_codes.py::table_frozen_and_unknown_nonzero        W4-1
tests/test_fail_closed.py::vacuity_drift_never_zero               W4-1
tests/test_fail_closed.py::ready_false_all_events                 W4-1
tests/test_ndjson_schema.py::version_required_unknown_rejected    W4-1
tests/test_bundle_canonical.py::pip_vs_exe_byte_equal             W4-2
tests/test_verify_bundle.py::producer_schema_mismatch_rejected    W4-2
tests/test_env_matrix.py::hashseed_tz_locale_invariance           W4-3
tests/test_windows_paths.py::hostile_paths[space|cyrillic|long|ro] W4-3
tests/test_portable.py::no_writes_outside_cf_home (audit hook)    W4-3
tests/test_honesty_manifest.py::claims_match_capabilities         W4-4
tests/test_docs_lint.py::forbidden_claims_absent                  W4-4
tests/test_net_offline.py::real_net_denied_by_default             W4-5
tests/test_shrink.py::deterministic_order_and_budget_exhausted    W4-6
tests/test_frozen.py::resource_path_and_plugin_registry           H-2
tests/test_zip_layout.py::required_files_and_sha256sums           W4-0
```

### CI (`.github/workflows/wave4.yml`)

`windows-latest`: шаги 0→5 выше; отдельный job «clean-user» (не-админ, копия zip в `C:\Users\runner\Тест Папка\`); загрузка `dist/ChronoForge.exe`, zip, `SHA256SUMS`, `smoke-report.ndjson`, `build-provenance.json` как артефактов. Публикация релиза — только после зелёного smoke-гейта; тело релиза содержит honesty-блок и SHA-256 zip.

### Предлагаемая таблица кодов (зафиксировать; существующие не переназначать молча)

`0` выполнено, находок нет (**не** готовность) · `2` usage · `3` найдено нарушение · `4` vacuity · `5` drift · `6` verify-bundle mismatch · `7` окружение/doctor блокирует · `8` реальная сеть запрещена · `9` внутренняя ошибка · `10` бюджет/таймаут · `11` несовместимая schema_version. Конфликт с текущими кодами → алиасы + запись в CHANGELOG, без тихой замены.

---

## LATER

- Code signing (EV/OV) и onedir-вариант как основной для AV-чувствительных сред; отправка FP-репортов вендорам — по желанию, не гейт.
- Scoop/winget/choco манифесты, MSIX, embeddable-Python инсталлятор (путь A без установленного Python), автообновление с проверкой SHA-256.
- macOS/Linux packaging, ARM64, Python 3.13, кросс-машинная воспроизводимость сборки (две сборки → сравнение хэшей).
- SBOM (CycloneDX) + attestation provenance; опциональная внешняя проверка — не обязательна для релиза.
- Wiring Rust-скелета (тогда — обновить `capabilities.json`, honesty и добавить parity-тесты Python↔Rust).
- GUI/трей-лончер, интерактивный визард сценариев, локализация сообщений CLI.
- Формат обмена bundle/ChoiceLog с пирами DST (Hairspring, VOPR, faultline, Moonpool, Moirae, OpenThesis) — версионируемый контракт, без взаимной сертификации.
- Определение критериев `ready=true` (отдельная волна, с явной спецификацией и fail-closed по умолчанию до неё).
