# DeepSeek — ChronoForge wave4

**Runner: deepseek-chat @ https://api.deepseek.com/v1**

---

# DUP ChronoForge v0.1.3 → v0.1.4: установочный кит и дыры

Ниже — разбор строго по запросу. Всё fail-closed: без PASS/soak, `ready=false`, без L1/blockchain, без обязательного внешнего аудита.

---

## MISSED_AFTER_013

Дыры, оставшиеся после 0.1.3. Классификация: **H** = блокирует новичка или ломает контракт, **M** = заметно, **L** = косметика/долг.

### Install UX (главное)
- **H** Нет exe-пути. Windows-новичок обязан: Python → pip → venv → editable install → PATH. Три точки отказа, каждая даёт невнятную ошибку.
- **H** Нет portable-раскладки. Нельзя «распаковал zip → запустил .bat». Нет `Start ChronoForge.bat`, нет `SHA256SUMS`, нет README рядом с бинарём.
- **H** Нет `install.ps1` / `install.bat`. Нет автоматического venv + editable + ярлыка.
- **H** Нет honesty-формулировки про unsigned exe. Пользователь не предупреждён про SmartScreen и отсутствие подписи.
- **M** Нет SHA-256 на релизные артефакты (exe, zip). Сейчас проверить целостность скачанного нельзя.
- **M** README описывает только pip-путь. Нет A/B/C (exe / portable zip / pip).
- **M** Нет `--version` в exe-обёртке, нет проверки, что exe действительно запускает `chronoforge doctor`.
- **L** Нет иконки/имени окна для exe (консольный, но имя процесса `ChronoForge.exe`).

### Продуктовые дыры ядра
- **H** `shrink --verify` не покрыт тестом на «отказ при расхождении» (fail-closed контракт не зафиксирован тестом).
- **H** `verify-bundle` не проверяет SHA256SUMS-манифест бандла (или проверяет частично) — нет явного контракта «манифест обязателен».
- **M** `drift` не имеет порогов/политики в конфиге — только CLI-флаги; воспроизводимость между запусками не гарантирована.
- **M** `vacuity` не различает «пусто» и «не проверялось» в NDJSON-выходе (нет поля `status: skipped|empty|checked`).
- **M** `ChoiceLog` не имеет схемы/версии записи — миграция сломает старые логи.
- **M** `hybrid net` не имеет таймаута по умолчанию и не пишет причину отказа в NDJSON.
- **M** `explore` не ограничивает глубину/размер по умолчанию — на большом репо уходит в долгий прогон без прогресса.
- **M** Rust skeleton не wired и не помечен явно как «не используется» в `--help`/README — путает.
- **L** `honesty.html` не содержит версии и commit-hash сборки.
- **L** exit codes не сведены в единую таблицу в README (сейчас разбросаны).
- **L** `ndjson` не имеет поля `schema_version` в каждой строке.
- **L** `init` не идемпотентен при повторном запуске (перезаписывает или падает — не задокументировано).

### Peer-контекст (DST)
- **M** Нет явной секции «как ChronoForge соотносится с Hairspring/VOPR/faultline/Moonpool/Moirae/OpenThesis» — новичок из DST-сообщества не понимает границу. Достаточно таблицы «что делает / чего не делает».

---

## INSTALL_SPEC

Roomba-like план. Три пути: **A** exe (onefile), **B** portable zip, **C** pip. Все три — в README RU/EN.

### Файлы `scripts/`

```
scripts/
  build_exe.ps1          # PyInstaller onefile → dist\ChronoForge.exe
  build_zip.ps1          # собирает portable zip из dist + README + SHA256SUMS + Start.bat
  install.ps1            # вариант A/B: распаковка/установка + ярлык
  install.bat            # тонкая обёртка: powershell -ExecutionPolicy Bypass -File install.ps1
  make_sha256.ps1        # SHA256SUMS для dist и zip
  smoke_exe.ps1          # запускает exe doctor + verify-bundle на фикстуре, fail-closed
  entrypoint.py          # тонкий __main__ для PyInstaller (импорт chronoforge.cli:main)
```

`entrypoint.py` — единственная точка входа для PyInstaller, чтобы не тащить `setup.py`-магию:

```python
# scripts/entrypoint.py
import sys
from chronoforge.cli import main
if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
```

### PyInstaller args (в `build_exe.ps1`)

```
pyinstaller --onefile --name ChronoForge `
  --console `
  --clean --noconfirm `
  --distpath dist --workpath build --specpath build `
  --collect-submodules chronoforge `
  --add-data "chronoforge/honesty.html;chronoforge" `
  --add-data "README.md;." `
  scripts/entrypoint.py
```

Заметки:
- `--console` (не `--windowed`): CLI-инструмент, нужен stdout/exit code.
- `--onefile` — как Roomba; медленный старт приемлем, зато один файл.
- `--add-data` для `honesty.html` и README, чтобы exe был самодостаточен.
- Никаких `--uac-admin`, никаких сетевых вызовов при старте.
- Версия в имя не вшивается: `ChronoForge.exe`, версия — из `--version`.

### Launcher: `Start ChronoForge.bat`

```bat
@echo off
setlocal
cd /d "%~dp0"
if not exist "ChronoForge.exe" (
  echo ChronoForge.exe not found next to this .bat
  exit /b 2
)
"ChronoForge.exe" %*
set RC=%ERRORLEVEL%
endlocal & exit /b %RC%
```

Плюс `Start ChronoForge (doctor).bat` — вызывает `ChronoForge.exe doctor` и оставляет окно (`pause`) — для новичка это «первый запуск».

### Zip layout (portable folder)

```
ChronoForge-0.1.4-win64.zip
├─ ChronoForge.exe
├─ Start ChronoForge.bat
├─ Start ChronoForge (doctor).bat
├─ README.md
├─ README.ru.md
├─ SHA256SUMS
├─ LICENSE
└─ honesty.html
```

`SHA256SUMS` — формат `sha256sum`-совместимый (`<hex>  <filename>`), покрывает **все** файлы zip, кроме самого `SHA256SUMS`. Отдельный `ChronoForge-0.1.4-win64.zip.sha256` рядом с zip на релизной странице.

### Honesty wording (unsigned exe)

В README (RU/EN) и в `honesty.html`, дословно:

> **Unsigned binary.** `ChronoForge.exe` собран PyInstaller и **не подписан** код-сертификатом. Windows SmartScreen может показать предупреждение «Unknown publisher». Это ожидаемо. Проверьте `SHA256SUMS` перед запуском. Мы не просим отключать SmartScreen и не предлагаем «Run anyway» как норму. Если хеш не совпал — не запускайте.

> **No network at startup.** exe не делает сетевых вызовов при старте и не требует прав администратора. `hybrid net` — только по явной команде.

> **Not a security boundary.** ChronoForge — инструмент проверки консистентности и честности артефактов, не песочница и не аттестация. `ready=false` по умолчанию.

### README A/B/C (RU и EN, одинаковый скелет)

**A. exe (рекомендуется новичку)**
1. Скачать `ChronoForge-0.1.4-win64.zip` и `.sha256`.
2. Проверить хеш: `certutil -hashfile ChronoForge-0.1.4-win64.zip SHA256`.
3. Распаковать, запустить `Start ChronoForge (doctor).bat`.
4. SmartScreen → «Подробнее» → сверить хеш → запустить.

**B. Portable folder (без установки)**
- То же, что A, но без ярлыка: живёте в распакованной папке. Обновление = заменить папку.

**C. pip (для разработчиков)**
```
py -3.11 -m venv .venv
.venv\Scripts\activate
pip install -e .
chronoforge doctor
```
Или `scripts\install.bat` — делает то же + ярлык на `chronoforge doctor`.

### `install.ps1` (вариант A/B)

Поведение (fail-closed):
1. Проверить `SHA256SUMS` рядом с exe/zip; при несовпадении — `exit 3`, ничего не ставить.
2. Скопировать в `%LOCALAPPDATA%\ChronoForge\` (portable-режим — в текущую папку).
3. Создать ярлык `ChronoForge (doctor).lnk` в `%APPDATA%\Microsoft\Windows\Start Menu\Programs\ChronoForge\`.
4. Запустить `ChronoForge.exe doctor`; если exit ≠ 0 — сообщить и `exit 4`.
5. Никаких `Set-ExecutionPolicy` глобально; только `-ExecutionPolicy Bypass` на один вызов из `install.bat`.

---

## MUST_WAVE4

Одна сборка (v0.1.4). Install kit обязателен + продуктовые must. Всё — с тестами и fail-closed.

### Install kit (обязательно)
1. **M4-1** `scripts/build_exe.ps1` + `entrypoint.py` → `dist\ChronoForge.exe`; `smoke_exe.ps1` гоняет `doctor` и `verify-bundle` на фикстуре, падает при exit ≠ 0.
2. **M4-2** `scripts/build_zip.ps1` → portable zip по layout выше + `SHA256SUMS` + внешний `.sha256`.
3. **M4-3** `scripts/install.ps1` + `install.bat` — проверка хеша, копирование, ярлык, smoke `doctor`.
4. **M4-4** README RU/EN с путями A/B/C и honesty-формулировкой про unsigned exe.

### Продуктовые must (3–6)
5. **M4-5** `verify-bundle` требует `SHA256SUMS` в бандле; отсутствие/несовпадение → exit ≠ 0, NDJSON-строка `{"event":"verify_bundle","status":"fail","reason":"..."}`. Тест на оба исхода.
6. **M4-6** `shrink --verify` — тест на отказ при расхождении (fail-closed контракт зафиксирован). NDJSON `status: ok|fail`.
7. **M4-7** `vacuity` в NDJSON: поле `status: checked|empty|skipped` + `reason`. Тест на три ветки.
8. **M4-8** `ndjson`: `schema_version` в каждой строке (`"schema_version":"1"`); `ChoiceLog` — версия записи в заголовке. Тест на парсинг старой и новой.
9. **M4-9** `--version` печатает `chronoforge <ver> (commit <hash|unknown>)`; `honesty.html` содержит ту же версию/commit. Тест: `--version` в exe и в pip совпадает.

Итого 9 must. Если нужно ужать до 6 — режем M4-8 (schema_version) и M4-9 (commit в honesty) в LATER, оставляя M4-1..M4-7.

---

## BUILD_SPEC

### Файлы (дерево изменений v0.1.4)

```
scripts/
  entrypoint.py
  build_exe.ps1
  build_zip.ps1
  install.ps1
  install.bat
  make_sha256.ps1
  smoke_exe.ps1
chronoforge/
  cli.py            # + --version, + schema_version в ndjson
  verify_bundle.py  # + обязательный SHA256SUMS, fail-closed
  shrink.py         # + verify-контракт, ndjson status
  vacuity.py        # + status checked|empty|skipped
  choicelog.py      # + schema_version в заголовке
  honesty.html      # + версия/commit
tests/
  test_verify_bundle_manifest.py
  test_shrink_verify_fail.py
  test_vacuity_status.py
  test_ndjson_schema_version.py
  test_version_consistency.py
  fixtures/bundle_ok/
  fixtures/bundle_bad_hash/
README.md
README.ru.md
SHA256SUMS          # генерируется build_zip.ps1
```

### Команды (Windows, PowerShell)

```powershell
# 1. venv + editable (для разработки и pip-пути)
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e .[dev]

# 2. тесты ядра (fail-closed: любой fail → стоп)
pytest -q

# 3. сборка exe
powershell -ExecutionPolicy Bypass -File scripts\build_exe.ps1

# 4. smoke exe (обязателен до zip)
powershell -ExecutionPolicy Bypass -File scripts\smoke_exe.ps1

# 5. portable zip + SHA256SUMS + внешний .sha256
powershell -ExecutionPolicy Bypass -File scripts\build_zip.ps1

# 6. проверка установки (на чистой машине/VM)
powershell -ExecutionPolicy Bypass -File scripts\install.ps1
```

### Тесты (обязательные к мержу)

| Тест | Что проверяет | Ожидание |
|---|---|---|
| `test_verify_bundle_manifest` | бандл без `SHA256SUMS` / с битым хешем | exit ≠ 0, NDJSON `status:fail` |
| `test_shrink_verify_fail` | расхождение после shrink | exit ≠ 0, `status:fail` |
| `test_vacuity_status` | пусто / проверено / пропущено | три разных `status` |
| `test_ndjson_schema_version` | каждая строка содержит `schema_version` | парсинг ок |
| `test_version_consistency` | `--version` == honesty.html == zip-имя | совпадает |
| `smoke_exe.ps1` | exe `doctor` + `verify-bundle` на `fixtures/bundle_ok` | exit 0; на `bundle_bad_hash` — exit ≠ 0 |

Правила сборки:
- Любой тест fail → сборка zip не запускается (`build_zip.ps1` вызывает `pytest` и `smoke_exe.ps1` первыми).
- `SHA256SUMS` пересчитывается **после** финальной раскладки zip; zip пересобирается, если хеш exe изменился.
- Никаких сетевых вызовов в build/install/smoke.
- `ready=false` остаётся в honesty.html и в `doctor`-выводе.

### Definition of Done для v0.1.4
- [ ] `pytest -q` зелёный.
- [ ] `smoke_exe.ps1` зелёный на `bundle_ok`, красный на `bundle_bad_hash`.
- [ ] `ChronoForge-0.1.4-win64.zip` + `.sha256` собраны, хеши совпадают.
- [ ] README RU/EN содержат A/B/C и honesty-формулировку.
- [ ] `install.ps1` на чистой VM ставит и создаёт ярлык; при битом хеше — `exit 3`.
- [ ] `--version` в exe и pip совпадает.

---

## LATER

Не входит в v0.1.4, фиксируем как долг:

- **L-1** Подпись exe (code signing cert) — снимает SmartScreen-предупреждение; сейчас honesty-формулировка вместо подписи.
- **L-2** MSI/MSIX-инсталлятор (WiX) — для enterprise-раскатки; portable zip + install.ps1 достаточно для новичка.
- **L-3** Автообновление (winget / scoop manifest) — после стабилизации схемы NDJSON.
- **L-4** `schema_version` в `ChoiceLog` — миграция старых логов (сейчас только заголовок).
- **L-5** `drift` — политика порогов в конфиге (`chronoforge.toml`), а не только CLI-флаги.
- **L-6** `hybrid net` — таймаут по умолчанию и причина отказа в NDJSON.
- **L-7** `explore` — лимиты глубины/размера по умолчанию + прогресс.
- **L-8** Rust skeleton — либо wire, либо явная пометка «experimental, not wired» в `--help` и README.
- **L-9** Таблица exit codes в README (единая).
- **L-10** `init` — идемпотентность и документирование поведения при повторном запуске.
- **L-11** Секция «ChronoForge vs Hairspring/VOPR/faultline/Moonpool/Moirae/OpenThesis» в README — границы и что не делаем.
- **L-12** Иконка/имя окна для exe (косметика).
- **L-13** `honesty.html` — commit-hash и дата сборки (если не вошло в M4-9).

---

**Статус:** `ready=false`. Никаких PASS/soak. Внешний аудит не требуется и не заявляется. L1/blockchain не затрагиваются.
