# DeepSeek wave6

Runner: deepseek-chat @ https://api.deepseek.com/v1

# DUP ChronoForge v0.1.5 → 0.1.6: кросс-платформенный DST-пакет

Ниже — разбор дыр после 0.1.5, спецификация установки A/B/C/D, must-волна 6, build-спек и отложенное. Всё в fail-closed логике: если платформа не подтверждена тестом — она не «поддерживается», а «экспериментальна».

---

## MISSED_AFTER_015

### HIGH

**H1. Нет `install.sh` — Linux/mac пользователь упирается в `install.bat`.**
README/INSTALL начинаются с Windows-пути. На *nix пользователь либо читает `.bat` (бессмысленно), либо догадывается про `pip install -e .`. Это блокер «работает не только на Windows».

**H2. CI только `ubuntu-latest` — регрессии на Windows/macOS не ловятся.**
Ядро Python-only, но: path separators в тестах/бандлах, line endings в фикстурах, `os.path` vs `pathlib`, `PYTHONHASHSEED`-зависимые снапшоты — всё это тихо ломается на других ОС. Нет matrix → нет доказательства кросс-платформенности.

**H3. Нет portable-артефакта для *nix (tar.gz + sha256).**
Windows получил exe/zip, *nix — ничего. Либо честно «pip only on *nix» в README, либо `build_portable.sh`. Сейчас — молчание, что читается как «не поддерживается».

**H4. README/INSTALL звучат Windows-first.**
Первый экран — `install.bat`, exe, zip. Пользователь Linux/macOS делает вывод «это Windows-тул» и уходит. Нужна нейтральная структура: «Universal (pip/uvx)» первым блоком, Windows-пути — ниже как convenience.

**H5. MCP на Linux Cursor не задокументирован.**
Cursor на Linux/macOS конфигурируется через `~/.cursor/mcp.json` (или аналог), команда запуска — `uvx dup-chronoforge mcp` или `python -m ...`. Сейчас, судя по всему, инструкция только под Windows-путь к exe. Это ломает primary-сценарий (MCP) на *nix.

### MED

**M1. Shebang и права на `install.sh`.**
Без `#!/usr/bin/env bash` + `set -euo pipefail` + `chmod +x` в git (mode 100755) скрипт либо не запустится, либо проглотит ошибку. Нужен явный `git update-index --chmod=+x`.

**M2. Line endings: `.gitattributes`.**
`.bat`/`.ps1` должны быть CRLF, `.sh` — LF, фикстуры бандлов — LF. Без `.gitattributes` git на Windows может закоммитить CRLF в `.sh` → `bad interpreter: /bin/bash^M`. Классическая дыра.

**M3. Path separators в коде/тестах/бандлах.**
Проверить: `os.path.join` vs `pathlib.Path`, сериализация путей в `verify_bundle`/`shrink_verify` (бандл с `\` не проверится на Linux и наоборот). Нужен нормализованный POSIX-формат в манифестах бандла.

**M4. `PYTHONHASHSEED` не задокументирован.**
DST-ядро детерминировано, но если где-то есть `set`/`dict`-итерация в выводе бандла/хэшах — на разных запусках/ОС хэш поплывёт. Нужно: (а) аудит, (б) `PYTHONHASHSEED=0` в CI и в docs, (в) тест «два прогона → одинаковый sha256 бандла».

**M5. PyInstaller на Linux: onefile + glibc.**
Если делать portable — onefile тащит glibc-зависимость, ломается на старых дистрибутивах. Нужно либо `--onedir` + tar.gz, либо честно «pip only», либо пометка «собрано на Ubuntu 22.04, glibc ≥ 2.35».

**M6. `uvx` не проверен как primary-путь.**
ProofPack/Faultline делают `uvx` primary. Нужно: `pyproject.toml` с корректным `[project.scripts]`, entry-point `dup-chronoforge` и `dup-chronoforge-mcp`, тест `uvx --from . dup-chronoforge --version` в CI.

### LOW

**L1. `doctor` не проверяет ОС/шелл/наличие `uv`.**
Расширить `doctor`: `platform.system()`, `sys.version`, наличие `uv`/`pipx`, предупреждение про `PYTHONHASHSEED`.

**L2. `honesty` не отражает платформенную матрицу.**
Добавить в honesty-вывод: «протестировано на: ubuntu-latest, windows-latest, macos-latest (CI)» vs «не тестировано: …».

**L3. `.gitignore`/`.gitattributes` для `dist/`, `build/`, `*.spec`.**
PyInstaller-мусор не должен попадать в репо.

**L4. Docs: `INSTALL.md` vs `docs/INSTALL.md` — дубль.**
Сейчас `docs/INSTALL.md`; README ссылается — проверить, нет ли рассинхрона.

**L5. Beginner-блок «одна команда».**
Для *nix: `uvx dup-chronoforge doctor` одной строкой. Для Win: `install.bat` одной строкой. Симметрия.

---

## XPLAT_INSTALL_SPEC

Четыре канала, каждый — со своим уровнем поддержки. Fail-closed: канал без CI-теста помечается «experimental».

### A. Windows convenience (KEEP, не трогать логику)
- `install.bat` — как есть, только добавить в шапку `@echo off` + проверку `py -3` / `python`.
- `install.ps1` — опционально, если уже есть; иначе не вводить в 0.1.6 (не раздувать must).
- Статус: **supported**, CI `windows-latest`.

### B. Windows portable exe/zip (KEEP)
- `build_exe.bat`, `smoke`, `zip` — как есть.
- Добавить в zip `README.txt` с одной строкой «запусти `ChronoForge.exe doctor`».
- Статус: **supported**, CI `windows-latest` (smoke).

### C. Universal pip / uvx (PRIMARY на *nix, convenience на Win)
- `pyproject.toml`:
  - `[project.scripts]` → `dup-chronoforge = "dup_chronoforge.cli:main"`, `dup-chronoforge-mcp = "dup_chronoforge.mcp:main"`.
  - `requires-python = ">=3.10"`.
- Команды (в README первым блоком):
  - `uvx dup-chronoforge doctor`
  - `uvx dup-chronoforge mcp`
  - `pipx install dup-chronoforge` (fallback)
- Статус: **supported**, CI matrix все три ОС, тест `uvx --from . dup-chronoforge --version`.

### D. *nix portable — РЕШЕНИЕ: **pip only on *nix в 0.1.6**, portable tar.gz → LATER
Обоснование (честно, fail-closed):
- PyInstaller onefile на Linux = glibc-зависимость, ломается на старых дистрибутивах, требует сборки под каждый target.
- `--onedir` + tar.gz = десятки МБ, дублирует pip-путь, обслуживание matrix-сборок.
- Для DST-инструмента с MCP primary-сценарием `uvx` покрывает 95% *nix-пользователей.
- **В README явно**: «Linux/macOS: `uvx dup-chronoforge …` (pip/uvx). Portable tar.gz — запланировано, см. LATER».
- `build_portable.sh` — **не в must 0.1.6**, скелет в `scripts/` с пометкой `# experimental, not shipped` → LATER.

Итоговая матрица каналов:

| Канал | Win | Linux | macOS | Статус 0.1.6 |
|---|---|---|---|---|
| A `install.bat` | ✅ | — | — | supported |
| B exe/zip | ✅ | — | — | supported |
| C pip/uvx | ✅ | ✅ | ✅ | **primary** |
| D tar.gz | — | ⏳ | ⏳ | LATER (честно в docs) |

---

## MUST_WAVE6 (0.1.6)

Обязательное: кросс-платформенная установка + смежное. 6 пунктов, каждый — с тестом.

1. **`install.sh` + `.gitattributes` + shebang/права.**
   - `#!/usr/bin/env bash`, `set -euo pipefail`, `chmod +x` в git (mode 100755).
   - `.gitattributes`: `*.bat text eol=crlf`, `*.ps1 text eol=crlf`, `*.sh text eol=lf`, `*.py text eol=lf`, `tests/fixtures/** text eol=lf`.
   - Тест: `bash -n install.sh` в CI + запуск в `ubuntu-latest`/`macos-latest`.

2. **CI matrix: `ubuntu-latest`, `windows-latest`, `macos-latest` × Python 3.10/3.12.**
   - Шаги: `pip install -e .[dev]`, `unittest discover`, `uvx --from . dup-chronoforge --version`, `dup-chronoforge doctor`, `dup-chronoforge honesty`.
   - `PYTHONHASHSEED=0` в env.
   - Windows-job дополнительно: `build_exe.bat` + smoke (как сейчас).

3. **`pyproject.toml` entry-points + `uvx` primary.**
   - `[project.scripts]` для CLI и MCP.
   - README: блок «Universal (Linux/macOS/Windows)» первым, `uvx` — первой командой.
   - Тест: `uvx --from . dup-chronoforge-mcp --help` (или `--version`) в CI.

4. **README/INSTALL переписать нейтрально.**
   - Порядок: Universal (uvx/pip) → Windows convenience (bat/exe/zip) → MCP-конфиг для Cursor (Win + Linux/macOS) → Troubleshooting.
   - Явная строка: «Linux/macOS portable tar.gz — LATER; используйте uvx/pip».
   - Beginner-блок: одна команда на платформу.

5. **MCP-конфиг для Cursor на Linux/macOS.**
   - `docs/MCP.md` (или раздел INSTALL): пример `~/.cursor/mcp.json` с `command: "uvx"`, `args: ["dup-chronoforge-mcp"]`; Windows-пример с exe — рядом.
   - Тест: `doctor` печатает путь к рекомендованному конфигу по ОС.

6. **Детерминизм: `PYTHONHASHSEED` + path-normalization.**
   - Аудит `set`/`dict`-итерации в выводе бандла/хэшах; нормализовать пути в манифестах бандла к POSIX (`/`).
   - Тест: два прогона `run`+`verify_bundle` → одинаковый sha256; тест с `PYTHONHASHSEED=0` vs `=1` → одинаковый бандл.
   - Docs: строка про `PYTHONHASHSEED=0` для воспроизводимости.

Смежное (входит в 6): `doctor` расширить (ОС, uv, hashseed), `honesty` — платформенная матрица.

---

## BUILD_SPEC

### Файлы (новые/изменённые)

```
.gitattributes                      # NEW: eol-правила
install.sh                          # NEW: mode 100755, bash strict
pyproject.toml                      # EDIT: [project.scripts], requires-python
README.md                           # EDIT: universal-first
docs/INSTALL.md                     # EDIT: матрица каналов, *nix pip-only
docs/MCP.md                         # NEW: Cursor Win + Linux/macOS
.github/workflows/ci.yml            # EDIT: matrix 3 OS × 2 py
scripts/build_portable.sh           # NEW: скелет, # experimental, not shipped
src/dup_chronoforge/doctor.py       # EDIT: ОС/uv/hashseed
src/dup_chronoforge/honesty.py      # EDIT: платформенная матрица
src/dup_chronoforge/bundle.py       # EDIT: POSIX-нормализация путей (если нужно)
tests/test_xplat.py                 # NEW: path-normalization, hashseed, entry-points
tests/test_install_sh.py            # NEW: bash -n + smoke (skip на Win)
```

### Команды

```bash
# локально (любая ОС)
pip install -e .[dev]
python -m unittest discover -s tests -v
PYTHONHASHSEED=0 python -m unittest discover -s tests -v

# uvx-путь
uvx --from . dup-chronoforge --version
uvx --from . dup-chronoforge doctor
uvx --from . dup-chronoforge honesty

# *nix install.sh
bash -n install.sh
./install.sh --dry-run   # если поддерживаем флаг; иначе — в temp venv

# Windows (как сейчас)
install.bat
build_exe.bat
smoke
zip
```

### CI matrix (`.github/workflows/ci.yml`)

```yaml
strategy:
  fail-fast: false
  matrix:
    os: [ubuntu-latest, windows-latest, macos-latest]
    python: ["3.10", "3.12"]
env:
  PYTHONHASHSEED: "0"
steps:
  - checkout
  - setup-python
  - pip install -e .[dev]
  - python -m unittest discover -s tests -v
  - uvx --from . dup-chronoforge --version
  - uvx --from . dup-chronoforge doctor
  - uvx --from . dup-chronoforge honesty
  - if: runner.os != 'Windows'
    run: bash -n install.sh
  - if: runner.os == 'Windows'
    run: |
      install.bat
      build_exe.bat
      smoke
```

### Тесты (минимум)

- `test_xplat.py::test_bundle_paths_posix` — бандл с вложенными путями → манифест содержит `/`, не `\`.
- `test_xplat.py::test_hashseed_determinism` — `run` дважды при `PYTHONHASHSEED=0` и `=1` → одинаковый sha256.
- `test_xplat.py::test_entrypoints` — `dup-chronoforge --version`, `dup-chronoforge-mcp --version` доступны.
- `test_install_sh.py::test_bash_syntax` — `bash -n install.sh` (skip на Windows).
- `test_doctor.py::test_platform_report` — `doctor` содержит `platform`, `python`, `uv` (или «uv not found»).

### Критерии приёмки 0.1.6 (fail-closed)

- CI зелёный на всех 6 ячейках matrix.
- `uvx --from . dup-chronoforge doctor` работает на ubuntu/macos/windows.
- `install.sh` исполняется на ubuntu/macos (mode 100755 в git).
- README первый блок — universal; Windows-пути ниже.
- `docs/MCP.md` содержит конфиг для Cursor на Linux/macOS и Windows.
- `honesty` печатает платформенную матрицу.
- Два прогона `run` → одинаковый sha256 при разных `PYTHONHASHSEED`.
- Portable tar.gz **не** в 0.1.6; в README явно «LATER».

---

## LATER

- **D. `build_portable.sh` → tar.gz + sha256** (PyInstaller `--onedir`, сборка на Ubuntu 22.04 + macOS-13, glibc-нота). Только после стабилизации pip/uvx-пути и появления запросов.
- **`install.ps1`** — если появится запрос на PowerShell-путь (сейчас `.bat` достаточно).
- **Homebrew tap / apt-репо** — вне scope DST-пакета.
- **CI: `windows-latest` + `macos-latest` для exe/zip smoke** — расширить после 0.1.6 (сейчас smoke только на Win-job).
- **`PYTHONHASHSEED` в рантайме** — если аудит покажет зависимость, зафиксировать в entry-point (сейчас — только docs + CI).
- **`uvx` без сети (offline)** — кэш-стратегия, вне must.
- **Кросс-платформенные фикстуры бандлов** — расширить корпус (сейчас — минимальный набор для path-normalization).
- **`honesty` → машинно-читаемый JSON** — для внешних аудитов, вне must.

---

**Итог по 0.1.6:** кросс-платформенность закрывается каналом C (pip/uvx) как primary + CI matrix 3×2 + `install.sh` + нейтральный README + MCP-доки для *nix. Windows A/B сохраняются без изменений логики. Portable tar.gz — честно LATER, не имитируем поддержку. Fail-closed: канал без CI-теста — не «supported».
