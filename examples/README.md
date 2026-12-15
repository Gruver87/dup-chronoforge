# ChronoForge examples — 5 багов из README

Перед запуском: `export PYTHONHASHSEED=0` (PowerShell: `$env:PYTHONHASHSEED=0`).

Ожидаемые ненулевые коды (это не «сломался CLI»):

- `10` — найден контрпример (`run` / `shrink` / `repro` на buggy)
- `46` — anomaly в `history-check` (например G0 / G-ryw)

## 1. Двойная отправка (`no_double_send`)

```bash
chronoforge run --seed 7 --buggy --out runs/ex01 --explain --format json
chronoforge shrink --seed 7 --by send --verify --out runs/ex01.min.json
chronoforge repro runs/ex01 --emit-script
chronoforge verify-bundle runs/ex01/bundle.json
```

## 2. Зацикливание / нет прогресса (`no_starvation`)

Встроенный inbox-агент при инварианте `no_starvation` показывает «зависший» spawn без прогресса в окне событий:

```bash
chronoforge run --seed 5 --invariant no_starvation --out runs/ex02 --format json
```

## 3. Таймаут (инъекция сбоя)

```bash
chronoforge run --seed 1 --chaos timeout=1.0 --out runs/ex03 --format json
```

В `runs/ex03/trace.json` появятся события `fault.timeout` (модель отказа, не живой TCP).

## 4. `SILENT_GREEN` / расхождение при одном сиде

Два прогона с одним сидом должны совпасть:

```bash
chronoforge doctor --seed 42 --ci
```

`same_trace_hash=true` / `ok=true` = детерминизм harness на этом сиде, не «продукт готов».

## 5. Неверный порядок вызовов (история)

Файлы в `examples/histories/`:

```bash
chronoforge history-check examples/histories/rw_order_anomaly.json --model rw-register
chronoforge history-check examples/histories/g0_cycle.json --model dsg-g0
```

## Прочее в этой папке

| Файл | Зачем |
|------|--------|
| `inbox_agent.py` | «чистый» агент для `chronoforge lint` |
| `dirty_agent.py` | агент с wall-clock — lint должен ругаться |
| `cursor-mcp.json` | пример MCP для Cursor |
