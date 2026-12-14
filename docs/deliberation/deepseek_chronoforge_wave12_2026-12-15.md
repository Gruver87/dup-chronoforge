# DeepSeek wave12

Runner: deepseek-chat @ https://api.deepseek.com/v1

# DUP ChronoForge — волна 12 (после 0.1.11)

Статус: **ready=false**, fail-closed. Ниже — карта дыр относительно peers, must-волна 12 (локально, без гипервизора, без обязательного PyPI), спека сборки и отложенное. BlackBox — sibling, не merge; peers — ориентиры дыр, не копипаст маркетинга.

---

## PEERS_GAPS

Оценка: **high** = без этого DST-продукт не выдерживает сравнение с классом; **med** = заметная дыра, обходимая; **low** = нишевое.

### high

1. **Deterministic scheduler / interleaving control (vs FoundationDB sim, Antithesis)**
   У нас explore budget 42 и failpoints, но нет явного контроля порядка событий (seeded interleaving, priority, fairness). Без этого «DST» — это seeded fuzz, а не sim. Дыра: нет `schedule_seed` в bundle, нет replay-контракта на порядок событий, нет детекции «тот же seed → тот же trace».
   *Нюанс:* даже с seed нужна фиксация версии планировщика в `replay_contract_version`, иначе апгрейд ядра ломает реплей старых бандлов.

2. **History checker уровня Elle (vs Jepsen/Elle)**
   `elle_history_checker` в GAPS open. Сейчас нет проверки линеаризуемости/транзакционных аномалий по истории операций. Без этого DST ловит падения, но не ловит «тихую» потерю/переупорядочивание.
   *Нюанс:* Elle — про list-append/transactional; нам нужен минимальный **linearizability + read-your-writes + monotonic reads** чекер, а не полный Elle.

3. **Replay fidelity contract (vs Temporal replay)**
   `replay_contract_version=1` есть, но нет **проверки**, что replay даёт бит-в-бит тот же outcome. Нужен `replay_verify`: прогон бандла → сравнение trace-hash и verdict-hash. Сейчас `verify_bundle` проверяет схему, не семантику.
   *Нюанс:* хеш должен быть над канонизированным trace (sorted keys, fixed float repr), иначе ложные расхождения.

4. **Stateful property engine (vs Hypothesis stateful)**
   Есть explore budget, но нет **stateful-машин** (precondition/postcondition/invariant на каждом шаге) как первоклассного API. Vacuity есть — это хорошо, но без инвариантов vacuity ловит только «ничего не выполнилось».
   *Нюанс:* инвариант должен быть **pure** и **serializable** в bundle, иначе replay невозможен.

### med

5. **Cassette record/replay для внешних вызовов (vs Playwright cassette)**
   `cassette strict-schema` есть, но нет **record-режима** с редактированием секретов на этапе записи (emit_env+redacted — про env, не про cassette). Дыра: запись cassette может утащить PII/токены.
   *Нюанс:* redaction-политика должна быть **декларативной** (schema-driven), а не regex-эвристикой.

6. **Shrink determinism и minimality proof (vs Hypothesis shrink)**
   `shrink_verify` есть, но нет **гарантии минимальности** и **детерминизма shrink** (тот же вход → тот же минимальный кейс). Нужен `shrink_hash` в bundle и проверка «shrink идемпотентен».
   *Нюанс:* shrink должен быть **monotone** по размеру и **stable** при повторном запуске на уже минимальном кейсе.

7. **Fork/multiverse (vs Antithesis branching)**
   `fork_multiverse` в GAPS open. Сейчас explore — линейный. Нужен хотя бы **двухветвевой fork** с общим префиксом и diff-отчётом.
   *Нюанс:* fork без детерминированного scheduler (п.1) бесполезен — сначала п.1.

8. **Cross-platform determinism (vs FoundationDB sim на Linux-only)**
   CI ubuntu+windows есть, но нет **проверки, что один и тот же seed даёт один и тот же trace на разных ОС**. Дыра: float repr, path separators, locale.
   *Нюанс:* канонизация trace должна включать **нормализацию путей** и **фиксированную локаль** в replay.

### low

9. **Egress IP pin** (`egress_ip_pin` open) — нишевое, нужно для сетевых сценариев.
10. **Disk durability** (`disk_durability` open) — нужно для crash-consistency, но требует гипервизора/VM, отложено.
11. **Rust accel** (`rust_accel` open) — производительность, не корректность.
12. **Unix portable tar** (`unix_portable_tar` open) — упаковка, не DST.
13. **macOS CI queue** (`macos_ci_queue` open) — инфра, не продукт.
14. **Varied env envelope** (`varied_env_envelope` open) — расширение env-матрицы, не ядро.

---

## MUST_WAVE12 (0.1.12, локально, без гипервизора, без обязательного PyPI)

Пять-восемь пунктов, все — локальные, без внешних зависимостей, без PyPI-обязательности.

1. **`schedule_seed` + детерминированный планировщик v1**
   - В bundle: `schedule_seed`, `scheduler_version="v1"`.
   - Планировщик: seeded PRNG (xorshift128+ или splitmix64, зафиксировать в спеке), детерминированный порядок событий, fairness-флаг.
   - Replay: тот же seed + та же версия → тот же trace-hash.
   - Exit code: `46` — scheduler version mismatch при replay.

2. **`replay_verify` (MCP + CLI)**
   - Прогон бандла → сравнение `trace_hash` и `verdict_hash` с записанными.
   - Канонизация trace: sorted keys, fixed float repr (`%.17g`), нормализованные пути, фиксированная локаль (`C`).
   - Exit code: `47` — replay divergence (trace hash mismatch); `48` — verdict mismatch.
   - MCP: `replay_verify(bundle_path, strict=true)`.

3. **Stateful property API (инварианты первого класса)**
   - `@invariant(name, pre, post, pure=True)` — pure-функции, сериализуемые в bundle.
   - Vacuity расширяется: инвариант, который ни разу не проверился → vacuity fail.
   - Bundle: `invariants[]` с хешами.
   - Exit code: `49` — invariant violation; `50` — invariant vacuity.

4. **Минимальный history checker (linearizability + RYW + monotonic reads)**
   - Вход: history JSONL (op, key, value, ts, proc).
   - Проверки: linearizability (Wing-Gong style, bounded), read-your-writes, monotonic reads.
   - Выход: `history_verdict` + контрпример (минимальный).
   - Exit code: `51` — history violation.
   - MCP: `check_history(history_path, model="linearizable|ryw|monotonic")`.
   - *Не Elle целиком* — минимальный чекер, расширяемый позже.

5. **Cassette record-режим с декларативной redaction**
   - `cassette_record(schema, redaction_policy)` — запись с редактированием по схеме (не regex).
   - Политика: `{field: "redact"|"hash"|"drop"}`.
   - Bundle: `cassette_redaction_policy_hash`.
   - Exit code: `52` — redaction policy violation (незаредактированное поле в cassette).
   - MCP: `cassette_record`, `cassette_verify`.

6. **Shrink determinism + minimality proof**
   - `shrink_hash` в bundle; повторный shrink на минимальном кейсе → тот же хеш (идемпотентность).
   - Monotone: размер не растёт.
   - Exit code: `53` — shrink non-determinism; `54` — shrink non-minimal (можно уменьшить).
   - MCP: `shrink_verify` расширяется флагом `check_minimality=true`.

7. **Cross-platform trace determinism check**
   - `trace_canonicalize(trace)` — нормализация путей, локали, float repr.
   - CI job: прогон одного seed на ubuntu+windows → сравнение `trace_hash`.
   - Exit code: `55` — cross-platform trace divergence.
   - CLI: `chronoforge trace-canonicalize <trace> --out <canon>`.

8. **Двухветвевой fork (минимальный multiverse)**
   - `fork(seed, branch_a, branch_b)` — общий префикс, две ветви, diff-отчёт.
   - Требует п.1 (детерминированный scheduler).
   - Bundle: `fork_parent_seed`, `fork_branches[]`.
   - Exit code: `56` — fork divergence (ожидаемо) vs `57` — fork non-determinism (баг).
   - MCP: `fork_run(seed, branches=2)`.

**Итого: 8 пунктов.** Все локальные, без гипервизора, без обязательного PyPI (только stdlib + существующие зависимости). Exit codes 46–57 — новые, не конфликтуют с 44/45.

---

## BUILD_SPEC

### Файлы

```
chronoforge/
  scheduler/
    __init__.py
    prng.py              # splitmix64, xorshift128+ (зафиксировать)
    v1.py                # scheduler_version="v1", fairness, order
  replay/
    verify.py            # replay_verify: trace_hash, verdict_hash
    canonical.py         # trace_canonicalize: paths, locale, float
  invariants/
    api.py               # @invariant, pure-check, serialization
    vacuity.py           # расширение vacuity на инварианты
  history/
    checker.py           # linearizable, ryw, monotonic
    counterexample.py    # минимальный контрпример
  cassette/
    record.py            # record-режим
    redaction.py         # декларативная политика
  shrink/
    determinism.py       # shrink_hash, идемпотентность
    minimality.py        # monotone check
  fork/
    multiverse.py        # двухветвевой fork, diff
  bundle/
    schema_v2.py         # schedule_seed, scheduler_version, invariants[], fork_*
```

### CLI

```
chronoforge replay-verify <bundle> [--strict]
chronoforge trace-canonicalize <trace> --out <canon>
chronoforge check-history <history.jsonl> --model linearizable|ryw|monotonic
chronoforge cassette-record --schema <s> --policy <p> --out <c>
chronoforge shrink-verify <case> --check-minimality
chronoforge fork-run --seed <s> --branches 2
```

### MCP (расширение существующего сервера)

- `replay_verify(bundle_path, strict=true)`
- `check_history(history_path, model)`
- `cassette_record(schema_path, policy_path, out_path)`
- `cassette_verify(cassette_path, policy_path)`
- `shrink_verify(case_id, check_minimality=true)` — расширение существующего
- `fork_run(seed, branches=2)`
- `trace_canonicalize(trace_path, out_path)`

Все MCP-вызовы: `dry_run`, `repeat`, `emit_env+redacted`, `case_id`, `path reject` — сохраняются.

### Тесты

- `tests/scheduler/test_determinism.py` — тот же seed → тот же trace (100 итераций).
- `tests/replay/test_verify.py` — divergence detection, canonicalization edge cases (float, path, locale).
- `tests/invariants/test_vacuity.py` — инвариант не проверился → vacuity fail.
- `tests/history/test_checker.py` — известные аномалии (lost update, stale read) → violation.
- `tests/cassette/test_redaction.py` — незаредактированное поле → exit 52.
- `tests/shrink/test_minimality.py` — идемпотентность, monotone.
- `tests/fork/test_multiverse.py` — diff-отчёт, non-determinism detection.
- `tests/ci/test_cross_platform.py` — ubuntu+windows trace_hash equality (CI job).

### Exit codes (новые)

| Код | Значение |
|-----|----------|
| 46 | scheduler version mismatch |
| 47 | replay trace divergence |
| 48 | replay verdict mismatch |
| 49 | invariant violation |
| 50 | invariant vacuity |
| 51 | history violation |
| 52 | cassette redaction violation |
| 53 | shrink non-determinism |
| 54 | shrink non-minimal |
| 55 | cross-platform trace divergence |
| 56 | fork divergence (ожидаемо) |
| 57 | fork non-determinism (баг) |

Существующие 44 (pin/check), 45 (plan_v1) — не трогаем.

### Bundle schema v2

```json
{
  "schema_version": 2,
  "replay_contract_version": 1,
  "schedule_seed": 12345,
  "scheduler_version": "v1",
  "trace_hash": "sha256:...",
  "verdict_hash": "sha256:...",
  "invariants": [{"name": "...", "hash": "..."}],
  "shrink_hash": "sha256:...",
  "cassette_redaction_policy_hash": "sha256:...",
  "fork_parent_seed": null,
  "fork_branches": []
}
```

Обратная совместимость: schema v1 читается, но `replay_verify` требует v2 (fail-closed, exit 47).

---

## LATER

- **Elle-полный history checker** — после минимального (п.4), если появится спрос на transactional-аномалии.
- **Fork N-ветвевой + merge-отчёт** — после двухветвевого.
- **Disk durability / crash-consistency** — требует гипервизора/VM, вне локальной волны.
- **Hypervisor** — отдельный трек, не в 0.1.x.
- **Rust accel** — после стабилизации scheduler v1 (иначе оптимизируем нестабильное).
- **Egress IP pin** — для сетевых сценариев, отдельная волна.
- **Unix portable tar** — упаковка, низкий приоритет.
- **macOS CI queue** — инфра, не продукт.
- **Varied env envelope** — расширение матрицы, не ядро.
- **BlackBox bridge** — sibling, не merge; интеграция только через `import-blackbox` CLI, без слияния кода.
- **PyPI-публикация** — опционально, не блокер.

---

**Итог:** волна 12 закрывает 4 high-дыры (scheduler, replay fidelity, stateful invariants, минимальный history checker) и 4 med (cassette redaction, shrink determinism, cross-platform, fork). Всё локально, fail-closed, ready=false до прохождения CI на ubuntu+windows и зелёного `replay_verify` на эталонных бандлах.
