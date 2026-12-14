# Qwen Max wave6

Runner: qwen4-max @ https://token-plan.ap-southeast-1.maas.aliyuncs.com/compatible-mode/v1

# DUP ChronoForge — XPLAT-волна 0.1.6

Статус: **ready=false**. Ниже — спека, не результат. Ни одного PASS/soak-утверждения: матрица ещё не запускалась, артефакты не собирались. Windows exe/zip **остаются** (A/B не трогаем, только помечаем платформенную область). Я — архитектор пакета, не DeepSeek и не Qwen Max; их ревью — внешние слоты, verdict'ы не выдумываю.

---

## MISSED_AFTER_015

### HIGH

| ID | Дыра | Почему high | Fail-closed поведение до фикса |
|---|---|---|---|
| H1 | Нет `install.sh`, нет *nix-точки входа; README/INSTALL Windows-first | Ядро портируемо, но продукт **фактически Windows-only**: Linux/mac-пользователь не имеет документированного пути «скачал → работает» | `doctor` на не-Windows обязан печатать `platform_support=unverified`, `ready=false`, а не молча «ok» |
| H2 | CI только `ubuntu-latest` | Зелёный CI = доказательство **одной** платформы. Windows exe-путь и macOS не доказаны ничем; `ubuntu-latest` ещё и плавающий таргет | `honesty` должен отдавать `ci_platform_coverage=[linux]` и gap по win/mac; любые «works everywhere» в docs — блокирующий дрейф |
| H3 | Нет `.gitattributes` / `.editorconfig` | `core.autocrlf=true` на машине Windows-разработчика вшивает CRLF в `.sh` → `bad interpreter: /bin/bash^M`; CRLF в `.bat` с `goto`/метками ломает часть сценариев; EOL-дрейф меняет байты → **sha256 бандла нестабилен между платформами** | `verify_bundle` не должен зависеть от EOL манифеста; hygiene-гейт падает на CRLF в `.sh` |
| H4 | Path separators / FS-семантика | Захардкоженные `\`/`os.path.join` с диском, `:` в именах артефактов (нелегально на Win), case-insensitive macOS vs case-sensitive Linux (`Bundle.json` ≠ `bundle.json`), 260-символьный лимит Win, зарезервированные `CON/NUL/aux`, пробелы и кириллица в `%USERPROFILE%` | нормализация путей в манифесте: только `/`, сортировка, без абсолютов/дисков; иначе `verify_bundle` кросс-платформенно лжёт |
| H5 | PyInstaller-артефакты платформенно-нативны, в docs это не сказано | exe **нельзя** собрать на Linux (кросс-компиляции нет). Linux-бинарь с ubuntu-24.04 не пойдёт на glibc 2.31; musl/Alpine не покрыт; mac arm64 ≠ x86_64, universal2 не по умолчанию; unsigned → Gatekeeper quarantine; onefile распаковывается в `/tmp` → `noexec /tmp` убивает запуск; Defender FP на onefile | явная матрица «supported / tested / gap», без обещания «exe для всех» |
| H6 | MCP на Linux/mac Cursor не описан | `~/.cursor/mcp.json` vs Win-путь; `python` vs `python3`; GUI-приложение на mac **не наследует shell PATH** → `uvx not found`; на Win нужен `cmd /c uvx …`, на *nix — нет; относительные пути к venv не резолвятся | `doctor --mcp` печатает резолвленный абсолютный command + готовый JSON, иначе `ready=false` |
| H7 | MCP stdio framing | любой `print()` в **stdout** ломает JSON-RPC; логи должны идти в stderr; CRLF-фрейминг и `\r` в payload на Win; буферизация (`-u`/`PYTHONUNBUFFERED`) → клиент «висит» | handshake-тест `initialize` + `tools/list` на каждой OS; при провале — не публиковать MCP-инструкцию |

### MED

- **M1** Shebang/exec-bit: нет `#!/usr/bin/env bash`, git-режим `100644` вместо `100755`; **zip не хранит exec-bit и симлинки** → для *nix обязателен `tar.gz`.
- **M2** `PYTHONHASHSEED` не документирован; и это не лекарство: seed не убирает недетерминизм от `time`/`uuid`/`os.listdir`/`tempfile`/абсолютных путей. Правильный must — детерминизм **независим** от seed (тест), пиннинг — страховка.
- **M3** `python` / `python3` / `py` launcher; активация venv `Scripts\activate.bat` vs `bin/activate`; в docs только Win-команды.
- **M4** `doctor` не репортит платформу: os/arch/python/libc/hashseed/PATH-резолв `uvx`/writable cache dir/наличие exe-or-binary.
- **M5** Каталоги состояния: `%LOCALAPPDATA%` vs `$XDG_CACHE_HOME`/`~/.cache` vs `~/Library/Caches`; запись рядом с бинарём в `/opt` или `Program Files` → traceback вместо честного отказа.
- **M6** Кодировки: `open()` без `encoding="utf-8"`; cp1251/cp866 консоль Win vs UTF-8 Linux; `LANG=C`; `newline=""` для csv; emoji в `.bat` без `chcp 65001`.
- **M7** Упаковка недетерминирована: mtime/uid/gid/порядок в tar, mtime в zip → sha256 разный на каждой сборке; `sha256sum -c` формат vs `certutil`.
- **M8** Нет гейта «docs обещают платформу, которой нет в CI»; нет upload артефактов, нет python-матрицы (3.10 vs 3.13), нет `fail-fast: false`.
- **M9** `install.bat` не идемпотентен, нет `pause` при ошибке (double-click пользователь не видит причину), нет ненулевых exit-кодов; ps1-варианта нет для сред с политикой выполнения.

### LOW

- **L1** Первый экран README: «Windows-first» → OS-нейтральный, 3 квикстарта по 3 строки.
- **L2** Нет заметок `chmod +x`, `xattr -dr com.apple.quarantine` (честно: бинарь **не подписан**, не «отключите безопасность»).
- **L3** Нет `shellcheck`/`shfmt`, `.editorconfig`.
- **L4** Кавычки/пробелы в `.bat` (`%~dp0` с трейлинг `\`), `setlocal enabledelayedexpansion`, BOM: `.bat` — **без** BOM (cmd спотыкается), `.ps1` с не-ASCII — UTF-8 **с** BOM для PS 5.1.
- **L5** Имя `ChronoForge` на Linux неудобно набирать → бинарь `chronoforge` (lowercase), display-name остаётся ChronoForge; Win `ChronoForge.exe` сохраняем.
- **L6** Нет uninstall-раздела, LICENSE/NOTICE внутри tar, паритета `--help` между bat/exe/pip/binary.
- **L7** **DST-ирония как реальная мелочь**: локальные DST-переходы (fold/gap) в таймстампах → только UTC ISO-8601 `Z` в бандле; имя файла — без `:`.
- **L8** Нет `--version`-паритета и кодов возврата по контракту.

### Реестр gaps (в `honesty`, не в маркетинг)

`G-01` win-arm64 · `G-02` linux-arm64 · `G-03` musl/Alpine · `G-04` macos-x86_64 · `G-05` py3.14 · `G-06` PyPI-публикация (если не в волне) · `G-07` подпись/нотаризация · `G-08` glibc-floor ниже 2.35 · `G-09` portable tar на *nix (если SHOULD slipped) · `G-10` внешние ревью DeepSeek/Qwen Max — pending.

---

## XPLAT_INSTALL_SPEC

Принцип DUP: **один движок, четыре двери**. Доказанная дверь — primary для своей аудитории; недоказанная помечена gap, а не «поддерживается».

### A — Windows `.bat` / `.ps1` (KEEP, beginner)

- `install.bat` остаётся primary double-click. Правки только аддитивные: `setlocal`, `%~dp0`, ASCII-only + `chcp 65001` для вывода, детект `py -3` → `python`, создание `.venv`, `pip install .`, `doctor`, печать MCP-JSON в файл, **`pause` при ошибке**, ненулевой exit.
- `install.ps1` — convenience для политик/CI: та же логика, `-ExecutionPolicy Bypass -File`, UTF-8 BOM если не-ASCII.
- Никакого admin, никаких записей в `Program Files`. Идемпотентность: повторный запуск → exit 0.
- CRLF, `.gitattributes` фиксирует.

### B — Windows `.exe` / `.zip` (KEEP, лёгкая установка)

- `build_exe.bat` → PyInstaller onefile → `dist/ChronoForge.exe`.
- `smoke_exe.bat` → `--version`, `doctor --json`, `run --seed 1 --steps 32`, `verify_bundle` — все exit 0, иначе сборка падает.
- Имя артефакта с платформой: `dup-chronoforge-0.1.6-win-x64.zip` + `.sha256`.
- Честные сноски в INSTALL: unsigned; Defender FP возможен; **exe только Windows**, собирается только на Windows-runner; кросс-компиляции нет.
- Ничего не удаляем, не «deprecated».

### C — pip / uvx universal (primary для *nix и специалистов, стиль ProofPack/Faultline)

```
[pipx|uv tool] install dup-chronoforge      # CLI
uvx --from dup-chronoforge chronoforge doctor
uvx --from dup-chronoforge chronoforge-mcp  # MCP stdio, primary
```

- `pyproject.toml`: `requires-python = ">=3.10"`, ноль платформенных зависимостей, wheel `py3-none-any` + sdist, console_scripts `chronoforge` и `chronoforge-mcp`.
- **Развилка честно**: если PyPI-публикация не входит в 0.1.6 — C документируется как `pip install git+https://github.com/Gruver87/dup-chronoforge@v0.1.6` и `uvx --from git+…`, а `G-06` остаётся открытым; `uvx dup-chronoforge` в docs **не пишем**, пока пакета нет в индексе.
- MCP-конфиг: Win — `command: "cmd", args: ["/c","uvx","--from","dup-chronoforge","chronoforge-mcp"]`; Linux/mac — прямой `uvx` **абсолютным путём** (GUI PATH caveat).

### D — Linux/mac: `install.sh` (MUST) + `build_portable.sh` (SHOULD, gated)

**D1 MUST:** `install.sh` — LF, `0755`, `#!/usr/bin/env bash`, `set -euo pipefail`, детект `python3 >= 3.10`, `.venv`, `pip install .`, `doctor`, печать MCP-JSON с абсолютными путями, без `sudo`, XDG-пути, идемпотентность.

**D2 SHOULD:** `build_portable.sh` — PyInstaller onefile **на нативной OS** → `dist/chronoforge` → нормализованный `tar.gz` + `.sha256`.

**Правило решения (без вкусовщины):** D2 входит в must 0.1.6 **только если** CI собирает и смоукает его на `ubuntu-22.04` **и** `macos-14`, с sha256 и `doctor` exit 0. Иначе — автоматический даунгрейд до честной формулировки в README/INSTALL:

> «Linux/macOS: поддерживается установка через pip/uvx и `install.sh`. Portable-бинарь для *nix пока не выпускается (gap G-09). Windows portable exe/zip — есть.»

и запись `G-09` в `honesty`. Docs и код меняются **одним коммитом** — дрейф запрещён.

Почему D2 не must по умолчанию: glibc-floor, musl, mac-арки, quarantine, `noexec /tmp` — это отдельная поверхность отказов, а не «ещё один PyInstaller».

---

## MUST_WAVE6 (0.1.6)

Кросс-платформенная установка обязательна + 5 смежных. Всё fail-closed.

**W6-1 · XPLAT_INSTALL (обязательный).** `install.sh` (LF/0755) + A сохранён + C задокументирован per-OS + README/INSTALL OS-нейтральны, D-развилка решена по правилу выше.
*Приёмка:* чистый runner `ubuntu-22.04`, `macos-14`, `windows-2022`: install → `doctor` → `run --seed 1 --steps 32` → `verify_bundle`, все exit 0; повторный install exit 0; `install.sh` под `bash -n` + `shellcheck` чист.

**W6-2 · CI matrix + coverage-гейт.** OS × Python, `fail-fast: false`, per-OS install-smoke, upload артефактов, job `hygiene`, job `cross-verify`. Гейт: множество платформ, заявленных в docs, ⊆ множества, реально покрытых CI; иначе — fail. `honesty.ci_platform_coverage` заполняется из фактов матрицы, не из README.

**W6-3 · EOL / shebang / exec-bit.** `.gitattributes` + `.editorconfig`; `*.sh text eol=lf`, `*.bat/*.ps1 text eol=crlf`, `*.py text eol=lf`; проверка режима `100755` у `.sh`; отсутствие CRLF в `.sh`; отсутствие BOM в `.bat`; `shellcheck` в CI.

**W6-4 · Path/encoding/UTC гигиена.** `pathlib` везде, ноль захардкоженных разделителей, `encoding="utf-8"` явно, UTC `Z`, безопасные имена файлов, манифест бандла — `/`-пути, сортировка, без абсолютов/дисков/mtime.
*Приёмка:* бандл, собранный на Linux, верифицируется на Windows и macOS (и обратно) — **байт-в-байт тот же sha256** при одном seed.

**W6-5 · MCP per-OS.** `docs/MCP.md` с тремя JSON (Win/mac/Linux, Cursor + Claude Desktop), `cmd /c` на Win, абсолютный `uvx` на mac, `doctor --mcp` печатает резолвленную команду; логи только в stderr.
*Приёмка:* subprocess-handshake `initialize` + `tools/list` на каждой OS, ровно 5 инструментов: `run`, `shrink_verify`, `verify_bundle`, `doctor`, `honesty`.

**W6-6 · Determinism scope + platform report.** `doctor`/`honesty` отдают os/arch/python/libc/hashseed/exit-code-контракт/список gaps. Тест: sha бандла **инвариантен** к `PYTHONHASHSEED=0|1|random` (провалился — чиним порядок итераций, а не доки). `docs/DETERMINISM.md`: что входит в область детерминизма, что нет, `PYTHONHASHSEED=0` — страховка воспроизводимости, не безопасность.

Коды возврата (единый контракт): `0` ok · `2` usage · `3` environment/unsupported platform · `4` verification failed · `5` internal. Неизвестная платформа → `3` + `ready=false`, не traceback.

---

## BUILD_SPEC

### Файлы

```
.gitattributes                      NEW  eol-правила
.editorconfig                       NEW
install.bat                         KEEP (+pause, exit-коды, chcp)
install.ps1                         NEW  convenience, CRLF
install.sh                          NEW  LF 0755
build_exe.bat / smoke_exe.bat       KEEP
build_portable.sh                   SHOULD LF 0755
tools/pack.py                       NEW  детерминированный zip/tar.gz + sha256
tools/check_platform_hygiene.py     NEW  eol/bom/exec-bit/backslash/encoding
tools/mcp_handshake.py              NEW  initialize + tools/list
docs/INSTALL.md                     REWRITE  A/B/C/D per-OS
docs/MCP.md                         NEW
docs/PLATFORM_MATRIX.md             NEW  supported | tested-in-CI | gap
docs/DETERMINISM.md                 NEW
README.md                           REWRITE  OS-нейтральный первый экран
src/chronoforge/paths.py            NEW  нормализация путей манифеста
src/chronoforge/fsio.py             NEW  utf-8 io, XDG/LOCALAPPDATA cache
src/chronoforge/clock.py            NEW  UTC Z, safe filenames
src/chronoforge/platform_report.py  NEW  doctor/honesty payload
tests/…                             NEW  см. ниже
.github/workflows/ci.yml            REWRITE matrix
```

### Команды

```bash
# C — universal (после публикации; иначе git+https, gap G-06)
uv tool install dup-chronoforge
uvx --from dup-chronoforge chronoforge doctor --json
uvx --from dup-chronoforge chronoforge-mcp

# D1 — Linux/mac
chmod +x install.sh && ./install.sh
. .venv/bin/activate && chronoforge run --seed 1 --steps 32 && chronoforge verify_bundle out/

# D2 — SHOULD, только на нативной OS
./build_portable.sh          # → dist/chronoforge, dist/*-linux-x86_64.tar.gz(+.sha256)

# B — Windows, только на Windows
build_exe.bat && smoke_exe.bat
```

`install.sh` — каркас:

```bash
#!/usr/bin/env bash
set -euo pipefail
PY="${PYTHON:-python3}"
command -v "$PY" >/dev/null || { echo "python3 not found" >&2; exit 3; }
"$PY" -c 'import sys; sys.exit(0 if sys.version_info>=(3,10) else 3)' \
  || { echo "need Python >=3.10" >&2; exit 3; }
[ -d .venv ] || "$PY" -m venv .venv
. .venv/bin/activate
python -m pip install -q --upgrade pip
python -m pip install -q .
chronoforge doctor --json || exit 3
chronoforge doctor --mcp > mcp.config.json
echo "ok: activate with 'source .venv/bin/activate'; MCP snippet in mcp.config.json"
```

`tools/pack.py` — нормализация (иначе sha256 врёт):

```python
# tar: сортировка, без mtime/uid/gid/имён владельца
with tarfile.open(out, "w:gz", format=tarfile.PAX_FORMAT) as t:
    for p in sorted(files):
        ti = t.gettarinfo(p, arcname=rel_posix(p))
        ti.mtime = 0; ti.uid = ti.gid = 0; ti.uname = ti.gname = ""
        ti.mode = 0o755 if is_exec(p) else 0o644
        t.addfile(ti, open(p, "rb"))
# sha256: формат sha256sum -c ("<hex>  <name>\n"), совместим с certutil-проверкой в docs
```

### Тесты (unittest, без миграции на pytest в этой волне)

| Тест |	Assert |
|---|---|
| `test_hygiene` | нет CRLF в `.sh`, нет BOM в `.bat`, `.sh` = 0755, нет `\`-литералов путей вне allowlist |
| `test_paths` | манифест: только `/`, сортировка, без абсолютов/дисков/`:` в именах |
| `test_bundle_portability` | закоммиченный golden-бандл верифицируется на всех OS; CI cross-verify артефактами |
| `test_hashseed_invariance` | sha бандла одинаков при `PYTHONHASHSEED=0/1/random` |
| `test_utf8_io` | `LANG=C`, `PYTHONUTF8=0`, cp1251-консоль → без краша |
| `test_cli_parity` | `chronoforge --version` == `python -m chronoforge --version` == exe/binary |
| `test_mcp_stdio` | handshake, 5 инструментов, stdout без посторонних строк |
| `test_install_idempotent` | второй install → exit 0 |
| `test_readonly_cwd` | запуск из read-only каталога → exit 3 + внятное сообщение, не traceback |
| `test_nasty_paths` | tmpdir с пробелами + кириллицей + длиной >200 → работает |
| `test_utc_filenames` | нет локальных DST-fold/gap в таймстампах, только `Z` |

### CI matrix

```yaml
jobs:
  hygiene:
    runs-on: ubuntu-22.04
    steps: [checkout, setup-python 3.12, shellcheck, tools/check_platform_hygiene.py]

  core:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-22.04, windows-2022, macos-14]
        python: ["3.10", "3.12", "3.13"]
        include:
          - {os: ubuntu-24.04, python: "3.12"}
          - {os: macos-13,   python: "3.12"}   # x86_64, SHOULD-строка
    runs-on: ${{ matrix.os }}
    steps:
      - checkout / setup-python ${{ matrix.python }}
      - pip install -e .[dev]
      - python -m unittest discover -s tests -v
      - install-smoke: install.sh (unix) | install.bat (win)   # дважды, идемпотентность
      - chronoforge doctor --json / run --seed 1 --steps 32 / verify_bundle
      - python tools/mcp_handshake.py
      - upload bundle artifact

  exe-win:      # B, KEEP
    runs-on: windows-2022
    steps: [build_exe.bat, smoke_exe.bat, pack zip+sha256, upload]

  portable-nix: # D2, SHOULD; continue-on-error ЗАПРЕЩЁН — либо must, либо выключен с gap
    strategy: {matrix: {os: [ubuntu-22.04, macos-14]}}
    steps: [build_portable.sh, ./dist/chronoforge doctor, run+verify, tar+sha256, upload]

  cross-verify:
    needs: [core]
    strategy: {matrix: {os: [windows-2022, macos-14, ubuntu-22.04]}}
    steps: [download bundle from linux, verify_bundle, compare sha256]

  docs-gate:
    steps: [assert docs_platforms ⊆ ci_platforms, assert honesty gaps == PLATFORM_MATRIX gaps]
```

Никаких `|| true`, `continue-on-error`, «PASS» в выводах. Плавающие `*-latest` не используем.

---

## LATER (0.1.7+)

- **Упаковка/дистрибуция:** PyPI trusted publishing + `uv.lock`-пины; scoop/winget; Homebrew tap; Docker-образ; Nix; AppImage (с честным glibc-floor).
- **Подпись:** Authenticode для exe, codesign + нотаризация для mac (снимает quarantine-боль честно, а не инструкцией «отключите Gatekeeper»); SBOM + provenance attestations.
- **Платформы:** linux-arm64, musl/Alpine, macos universal2, windows-arm64, py3.14 — каждая со своим CI-слотом и снятием соответствующего gap.
- **UX:** `doctor --fix`, shell-completions (bash/zsh/fish/pwsh), man-page, RU/EN docs, `--help`-паритет, uninstall-скрипты, детерминированный zip-mtime.
- **MCP:** HTTP/SSE-транспорт, версионирование tool-схем, `chronoforge-mcp --print-config` для автогенерации конфигов IDE.
- **Детерминизм:** полный декартов cross-verify (все OS × все py), fuzz-порядок FS-обхода, регресс-корпус shrink-кейсов.

**Peers/gaps (внешние слоты, verdict'ы не подделаны):**
`DeepSeek` → платформенная/CI-часть: glibc-floor, mac-арки, PyInstaller onefile/`noexec /tmp`, детерминизм tar/zip, кросс-verify.
`Qwen Max` → beginner-UX и корректность MCP-конфигов per-OS, формулировки README/INSTALL, честность D-развилки.
До их ответов `G-10` открыт; моё архитектурное предложение не считается ревью.

**Итог:** 0.1.6 = W6-1…W6-6, D2 по правилу решения, A/B сохранены. Пока матрица не отработала и артефакты не проверены — **ready=false**, статус «cross-platform» не заявляется, gaps публикуются как есть.
