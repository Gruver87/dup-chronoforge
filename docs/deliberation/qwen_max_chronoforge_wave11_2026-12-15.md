# Qwen Max wave11

Runner: qwen4-max @ https://token-plan.ap-southeast-1.maas.aliyuncs.com/compatible-mode/v1

## PEERS_GAPS

Сравниваю механику, не лозунги. Приоритет = насколько дыра позволяет нам выдать вердикт, которого нет по факту.

**Antithesis**
- **high** — навигация по «мультивселенной»: форк с префикса выборов, альтернативная ветка, сравнение веток. У нас есть shrink--verify и cassettes, но нет «поверни в выборе №N и посмотри».
- **high** — авто-триаж/дедуп: «3 уникальных дефекта», а не 400 падений. Registry есть, промоушен/склейка ручные.
- **med** — метрики покрытия/новизны пространства решений. Vacuity есть, «что реально исследовано» — нет.
- **med** — reachability-свойства («иногда должно случиться»). Наш слой — always-инварианты; bounded liveness отсутствует.
- **low** — full-system детерминизм под гипервизором, реализм диска/сети (уже GAPS: hypervisor, disk_durability). Hosted-дашборд закрывается локальным offline-отчётом на 80%.

**FoundationDB simulation**
- **high** — самопроверка детерминизма: повторный прогон того же seed как ошибка, а не как «повезло». У нас repeat есть, расхождение не классифицируется.
- **high** — buggify/каталог возмущений как версионированный контракт (delay/reorder/drop/dup/skew). Scheduler есть, каталог не оформлен.
- **med** — разделение патологий: deadlock/stall vs livelock vs исчерпание бюджета. У нас риск «всё это timeout».
- **med** — машиночитаемый trace с стабильными id событий и severity (ChoiceLog частично).
- **low** — throughput/regression gate симуляции.

**Jepsen/Elle**
- **high** — отдельный слой checker'ов истории: именованные аномалии (G0/G1a/G1b/G1c/G2-item), witness-цикл, версия чекера. У нас инварианты внутри теста, post-hoc анализа нет.
- **high** — честная недостаточность истории: нет конкуренции → нечего проверять (vacuous), неизвестная операция → unresolved. У нас vacuity есть, но не для history-моделей.
- **med** — nemesis-каталог (halves/partition/clock). Локусно доступно только логическое.
- **med** — timeline-визуализация истории/латентности. Bundle есть, картинки нет.
- **low** — реальные узлы/сеть/процессы.

**Hypothesis + stateful**
- **high** — rule-based stateful модель + shrink по последовательности правил. У нас shrink по choices, модельного слоя нет. **Крупнейшая оставшаяся дыра.**
- **med** — health checks генератора: filter rejection, assume-голодание, too_slow, data_too_large. Budget 42 есть, диагностики «генератор вырожден» нет.
- **med** — БД найденных падений и авто-переиспользование. Registry есть, петли «нашёл → закрепил → проверяю всегда» нет.
- **low** — `target()`-направленный поиск, pytest-плагин.

**Temporal replay**
- **high** — replay-совместимость как контракт: versioned patch-маркеры + корпус golden histories в CI (наш `replay_contract_v1` открыт).
- **high** — точная классификация nondeterminism error с указанием расходящейся команды и индекса.
- **med** — лимиты/сегментация истории для длинных прогонов (аналог continue-as-new).
- **low** — worker versioning/sticky: не наш домен.

**Playwright / cassette tooling (VCR-класс)**
- **high** — offline trace viewer с таймлайном и «шагом назад». У нас только JSON — beginner не читает ChoiceLog.
- **med** — record modes + unmatched interaction как ошибка + отчёт неиспользованных взаимодействий.
- **med** — scrub секретов перед шарингом артефакта.
- **med** — scaffolding (`init`, шаблоны) и переход «ошибка → конкретный якорь документации».
- **low** — quarantine/retry с честной маркировкой; шардинг воркеров (нам важнее детерминизм).

**Наши дыры, которых у peers как класса нет**
- **high** — provenance бандла: hash-chain манифест, детект подмены, связка с honesty ledger.
- **high** — `repro_scope`: чем именно доказан повтор (same_host / same_os / cross_os). Сейчас риск заявить cross-OS повтор без evidence.
- **med** — дрейф CLI↔MCP↔EXIT_CODES: синхронизация есть, но не порождается из одного реестра.

## MUST_WAVE11

Ноль новых runtime-зависимостей (stdlib), всё работает в Install A/B/C/D, без гипервизора, без PyPI. Каждый пункт при отсутствии evidence даёт `unresolved`/`ready=false`, никогда не «зелено».

- **M1. Entropy guard + determinism probe.** Guard запрещённых источников энтропии внутри DST-контура + двойной прогон одного seed со сравнением канонических digest'ов и первым расхождением. `runs<2` → `unresolved`, не «det».
- **M2. Failure fingerprint + триаж.** Стабильный `failure_id`, дедуп, авто-промоушен shrink-кейса в registry, счётчики повторов, `new_since`. Коллизия id с разным содержимым → fail-closed.
- **M3. Fork с префикса выборов (multiverse-lite).** `fork --at N --choose K` → дочерний бандл с `parent_bundle_digest`/`fork_point`; ASCII-дерево выборов. Несовместимый префикс → `unresolved`, не «другой баг».
- **M4. Replay strict (срез replay_contract_v1).** `cf.patch(id, max_version)` в ChoiceLog, таксономия расхождений, корпус golden cassettes как CI-гейт, `replay_contract_version=1`. Cross-OS пара без evidence → `unresolved`.
- **M5. History-checker слой (Elle-lite, 2 модели).** `kv-register` + `append`: именованные аномалии, witness-цикл, `checker_version`. Нет конкуренции → `vacuous`; неизвестная операция/обрезанная история → `unresolved`. Прочие модели — не поддерживаются явно.
- **M6. Патологии + bounded liveness + здоровье генератора + coverage-lite.** `stall` (нет runnable, wait-for цикл) ≠ `livelock_suspect` (unresolved) ≠ `budget_exhausted` (42). `eventually(pred).within_steps` → свидетель или `witness_missing`. Метрики: filter rejection, assume-голодание, гистограмма классов выборов, frontier, классы переключений.
- **M7. Объяснимость и parity.** `explain` (код/аномалия → текст + next_action + якорь TROUBLESHOOTING), `view` (детерминированный offline HTML, без CDN), `init --template kv|queue`, единый `command_registry` как источник CLI+MCP+EXIT_CODES.
- **M8. Provenance и诚实-границы.** Манифест с sha256 по файлам + `bundle_digest`, hash-chain ledger (`prev_hash`), `scrub --check` (не мутирует оригинал), `repro_scope` с списком evidence. `doctor.ready` поднимается только по evidence, CI green его не поднимает.

## BUILD_SPEC

### Файлы
```
chronoforge/dst/entropy_guard.py        # SOURCES, guard_version=1, leak record
chronoforge/dst/determinism.py          # canonical digest, first_divergence
chronoforge/dst/pathology.py            # wait-for graph, progress metric, coverage-lite
chronoforge/dst/obligations.py          # eventually/within_steps, witness
chronoforge/dst/fork.py                 # prefix override, fork_point
chronoforge/replay/strict.py            # divergence taxonomy
chronoforge/replay/patches.py           # cf.patch registry, patch_map
chronoforge/checkers/{__init__,history_schema,kv_register,append,witness}.py
chronoforge/triage/{fingerprint,registry_ext}.py
chronoforge/bundle/{manifest,scrub,repro_scope}.py
chronoforge/ux/{explain,view,init_templates}.py
chronoforge/ux/templates/report.html    # string.Template, без внешних ссылок
chronoforge/schema/command_registry.py  # единственный источник CLI+MCP+codes
docs/{EXIT_CODES,REPLAY_CONTRACT,CHECKERS,TRIAGE,BUNDLE_MANIFEST,UX_BEGINNER,UX_SPECIALIST,PEERS_GAPS}.md
tests/replay_corpus/                    # ≥6 golden cassettes (kv, queue, lock, fault, win-made, unix-made)
tests/fixtures/histories/               # ручно размеченные G0/G1a/G1b/G1c/G2-item + clean + truncated
```

### CLI / MCP
| CLI | MCP | примечание |
|---|---|---|
| `determinism --case ID --runs 2 [--probe-only]` | `determinism_probe` | dry_run, case_id, path reject |
| `triage [--unique] [--since REF]`, `cases promote/dedupe` | `triage` | авто-промоушен только с `--commit` |
| `fork --bundle P --at N --choose K [--budget B] [--out D]` | `fork_choice` | `blackbox_ref` без path → unresolved |
| `replay --bundle P --strict [--patch-map F]` | `repro` + `strict`,`patch_map`,`repro_scope` | расширение существующего |
| `check-history --model kv-register\|append --history F` | `check_history` | `checker_version` в ответе |
| `explain CODE\|FAILURE_ID [--lang ru\|en]` | `explain` | без сети |
| `bundle seal`, `bundle scrub --check` | `seal_bundle` (`scrub_check=true`) | `verify_bundle` + `manifest_strict` |
| `view --bundle P --out F.html [--ascii]` | — | `cli_only: artifact_writer` |
| `init --template kv\|queue` | — | `cli_only: scaffolding` |

Все новые MCP-инструменты наследуют: `dry_run`, `repeat`, `emit_env` с redacted именами, `case_id`, path reject, `schema_version`, `EXIT_CODES` mapping.

### Exit codes (резерв 43–51, один PR в EXIT_CODES.md)
```
43 NONDETERMINISM        47 WITNESS_MISSING (unresolved)
44 ENTROPY_LEAK          48 STALL (violation)
45 CASE_CONFLICT         49 BUNDLE_TAMPER
46 REPLAY_DIVERGENCE     50 REDACTION_LEAK
                         51 FORK_PREFIX_MISMATCH (unresolved)
```
Аномалия чекера → существующий violation-код; неизвестная операция/недостаточная история → существующий unresolved; вырожденность → существующий vacuity; бюджет → 42. Новые коды не плодим там, где семантика уже есть. Тест запрещает два смысла на один номер.

### Тесты
- `test_entropy_guard_leaks.py` — параметризация: `time.time`, `monotonic` вне VirtualClock, `random.*`, `os.urandom`, `uuid4`, `datetime.now`, `socket.gethostbyname`, `hash(str)`-порядок, `set`-итерация, `Thread`, `multiprocessing` → 44 с `leak_source`/`stack_top`/`choice_index`.
- `test_determinism_double_run.py` — идентичный seed → равный digest; инъекция leak → 43 с `first_divergence_index`; `runs=1` → unresolved.
- `test_fingerprint_stability.py` — id не меняется от tempdir/hostname/времени/пути; меняется от invariant_id/сигнатуры; конфликт → 45; Win case-collision → 45.
- `test_fork_prefix.py` — форк в каждом индексе golden-кассеты; `--choose` вне диапазона → 2; несовместимый префикс → 51; повторный форк → тот же digest.
- `test_replay_strict_corpus.py` — все классы расхождений; неизвестный patch → 46; cross-OS пара → unresolved + `repro_scope=cross_os`.
- `test_checkers_known_anomalies.py` — каждая размеченная аномалия найдена с циклом; clean без конкуренции → vacuous; truncated → unresolved.
- `test_pathology_stall.py` / `test_obligations_bounded.py` — deadlock → 48 с циклом; livelock → unresolved; бюджет остаётся 42; свидетель vs `witness_missing` vs vacuous не схлопываются.
- `test_bundle_manifest_tamper.py` — флип байта / удалённый / незаявленный файл → 49; `--lenient` в verify запрещён.
- `test_scrub_leak.py` — фейковые токены (bearer, AWS-подобный, PEM-заголовок, conn-string, высокоэнтропийный base64) → 50; оригинал не изменён.
- `test_cli_mcp_parity.py` — генерируется из `command_registry`: каждый CLI имеет инструмент или явный `cli_only`; каждый код документирован и достижим тестом; `--json` несёт `schema_version`.
- `test_view_offline.py` — нет `http(s)://`/`<script src`, экранирование SUT-строк, байт-в-байт детерминизм HTML, лимит размера.
- `test_explain_coverage.py` — каждый код/аномалия имеет `next_action` и существующий якорь docs (линкер якорей).
- `test_windows_nuances.py` (windows gate) — CRLF-digest, `os.replace` при открытом хэндле, cp1251 stdout, `CTRL_C_EVENT`, long path → unresolved.
- `test_beginner_5min.py` — чистый venv: `init → run → triage → explain`, socket-guard блокирует сеть, 0 кейсов → `ready=false`.

### doctor / ready gate
```json
{"ready": false,
 "determinism_probe": {"status":"unresolved","runs":0},
 "entropy_guard": {"guard_version":1,"enabled":true},
 "replay_contract_version": 1,
 "checker_versions": {"kv-register":1,"append":1},
 "triage": {"unique":0,"occurrences":0},
 "bundle_manifest": {"manifest_version":1,"sealed":false},
 "scrub": {"redaction_version":1,"last_check":"unresolved"},
 "repro_scope": {"claimed":"same_host","evidence":[]},
 "cli_mcp_parity": {"ok":false,"cli_only":["view","init"]},
 "blackbox_bridge": {"bridge_contract_version":1}}
```
`ready=true` только при: probe ok (runs≥2, same_host) + корпус replay ok + self-test чекеров ok + манифест sealed + scrub ok + parity ok + нет незакрытых obligations + нет suite из одних vacuous. CI green ≠ ready.

### Мельчайшие нюансы (закрываем в этой волне)
1. Digest — по каноническому JSON: `sort_keys`, LF, `ensure_ascii=False`, запрет NaN/Infinity, различение int/float. Иначе CRLF на Windows даёт ложные 43/46.
2. `PYTHONHASHSEED` в `emit_env`; обходы, влияющие на choices, только через `sorted`.
3. Порядок вставки `dict` после I/O нормализуется до digest.
4. `monotonic` на Windows ~15.6 ms — все таймауты в тиках VirtualClock; guard ловит monotonic вне clock.
5. `os.replace` на Windows падает при открытом хэндле → детерминированный bounded retry вне DST-контура; `fsync` каталога только POSIX.
6. Long path >260: короткая нормализованная форма `case_id` + хэш-суффикс; невозможно → unresolved, не тихий skip.
7. Case-insensitive FS: `case_id` → NFC + lower, иначе коллизия на Win/mac.
8. stdout принудительно UTF-8 (`reconfigure`/`PYTHONIOENCODING`), иначе ru-`explain` ломает MCP-фрейминг.
9. MCP stdio: один JSON на строку, без BOM, `\n` не `\r\n`, прогресс только в stderr.
10. `CTRL_C_EVENT`/SIGINT → существующий interrupted-код + запись `interrupted` в ledger; на SIGTERM не полагаемся.
11. DST single-process: создание процесса/потока → 44 (spawn vs fork не «объясняем», а запрещаем).
12. `locale.setlocale` запрещён; числа — `repr`/`.17g`.
13. В манифесте пути всегда `/`; native только при доступе — иначе ложный 49 cross-OS.
14. `TZ`/naive `datetime.now` → guard; в бандле только тики.
15. Path reject расширяем: symlink/junction escape, `..`, UNC `\\srv\share`, drive-relative `C:foo`.
16. Scrub: значения по паттернам, не только имена; `redaction_version` в манифесте; сомнение → 50; результат — sibling `.scrubbed/`.
17. HTML: экранирование SUT-строк (локальный XSS реален), без шрифтов/CDN, детерминированные байты.
18. `--repeat 2` — минимальное evidence для `same_host`, не «доказанный детерминизм».
19. Registry: lock-файл `O_EXCL` + stale detection (Win-совместимо); конфликт → unresolved, не потеря записи.
20. Инвариант: nonzero exit никогда не сопровождается `verdict=ok` в JSON.
21. Любой skip внутри DST-контура попадает в отчёт как unresolved; CI не выдаёт green-claim по skip'ам.

### Порядок посадки
M1 → M2 → M8 → M4 → M3 → M5 → M6 → M7. Если волна не влезает: M5/M6 уезжают целиком, а не Half-реализацией с «зеленым» выводом. Каждый слитый пункт обязан оставить `doctor.ready=false`, пока его evidence не собрано.

## LATER

- **stateful rule DSL + shrink по правилам** — первый кандидат wave12; крупнейшая дыра против Hypothesis, но тянет за собой модельный слой и новую семантику vacuity.
- **Каталог возмущений как контракт (`fault_catalog_version`)** и nemesis-подобные сценарии — после M1/M4, иначе возмущения нечем воспроизводить.
- **`target()`-направленный поиск, POR/систематическое сокращение перемежений** — нужен coverage-фундамент M6.
- **Cassette record modes + unused interactions, quarantine/retry с честной маркировкой** — отдельно от replay-контракта.
- **Сегментация ChoiceLog / лимиты истории, perf-regression baselines** — до появления длинных прогонов преждевременно.
- **Открытые GAPS без изменений**: hypervisor, disk_durability, rust_accel, unix_portable_tar, egress_ip_pin, macos_ci_queue, varied_env_envelope (полный). Cross-OS повтор остаётся `unresolved`, пока нет реального evidence-матрицы.
- **Подпись/аттестация артефактов (SBOM, внешние подписи), PyPI publish, hosted-UI, pytest-плагин, multi-process детерминизм** — вне локального контура волны.
- **BlackBox** — остаётся sibling. Никакого merge; только bridge-контракт v1 и `unresolved` при отсутствии path. Конформанс-негативы к мосту добавляем в M8-тестах, не в продукт.
