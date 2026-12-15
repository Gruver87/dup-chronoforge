<p align="center">
  <a href="https://github.com/Gruver87/dup-chronoforge">
    <img src="https://raw.githubusercontent.com/Gruver87/Gruver87/main/assets/card-dup-chronoforge.png" alt="dup-chronoforge — Deterministic Agent Simulator" width="880" />
  </a>
</p>

# DUP ChronoForge

[![PyPI](https://img.shields.io/pypi/v/dup-chronoforge.svg)](https://pypi.org/project/dup-chronoforge/)
[![Glama](https://glama.ai/mcp/servers/Gruver87/dup-chronoforge/badges/card.svg)](https://glama.ai/mcp/servers/Gruver87/dup-chronoforge)
[![Serverdex](https://serverdex.io/brand/badge.svg)](https://serverdex.io/server/io-github-gruver87-dup-chronoforge?utm_source=badge)

**Поймай и воспроизведи плавающий баг в своём AI-агенте (Cursor, LangGraph, MCP) по одному сиду, сожми сценарий и получи готовый `repro` за минуту.**

ChronoForge — детерминированный симулятор для отладки логики AI-агентов: виртуальное время, seeded-планировщик, cassette для LLM/инструментов, shrink минимизирует падающий сценарий, `repro` повторяет его одной командой.

## Что ловит

- **Логические гонки** вызовов инструментов
- **Зацикливания** (агент бесконечно дергает один tool)
- **Двойные отправки** (`no_double_send`)
- **Кривую обработку таймаутов**
- **Тихие сбои** (`SILENT_GREEN` — агент сломал состояние, exit 0, «готово»)

## Установка

```bash
pip install dup-chronoforge
export PYTHONHASHSEED=0   # PowerShell: $env:PYTHONHASHSEED=0
```

## Honesty Console (offline)

| Русский | English |
|---------|---------|
| ![пульт RU](docs/console/console-ru.png) | ![console EN](docs/console/console-en.png) |

```bash
chronoforge console --out docs/honesty.html --lang en
chronoforge console --out docs/honesty-ru.html --lang ru
```

Подробнее: [`docs/CONSOLE.md`](docs/CONSOLE.md). `ready=false` всегда.

## Быстрый старт (5 минут)

```bash
chronoforge quickstart --out ./cf_quickstart
chronoforge doctor --determinism
```

## 5 багов AI-агентов, которые ловит ChronoForge

### 1. Двойная отправка

```bash
chronoforge run --seed 7 --buggy --out runs/fail --explain --format json
chronoforge shrink --seed 7 --by send --verify --out runs/fail.min.json
chronoforge repro runs/fail --emit-script
chronoforge verify-bundle runs/fail/bundle.json
```

Exit `10` на `run` / `shrink` / `repro` здесь ожидаем: найден контрпример (баг), не сбой CLI.

### 2. Зацикливание на вызове инструмента

Ловится через проверку живости (агент не должен бесконечно вызывать один инструмент); сценарий можно сжать через `shrink`.

### 3. Кривая обработка таймаута

Таймаут моделируется через инъекцию сбоя; проверяется, что агент обработал отказ корректно.

### 4. `SILENT_GREEN`

Ловится через проверку инвариантов и двойной прогон с одним сидом (результаты должны совпасть).

### 5. Неверный порядок вызовов

Проверяется через анализ истории вызовов и инварианты. Подробнее — [`docs/ADVANCED_CLI.md`](docs/ADVANCED_CLI.md).

## Как записать cassette за 2 минуты

```bash
chronoforge init --dir ./my-sim
chronoforge run --seed 1 --cassette runs/record/cassette.json --out runs/record
chronoforge run --seed 1 --cassette runs/record/cassette.json --replay-cassette --out runs/replay
chronoforge verify-bundle runs/replay/bundle.json
```

Подробнее: [`docs/CASSETTE.md`](docs/CASSETTE.md).

## Как вставить `repro` в CI

```yaml
# .github/workflows/chronoforge-repro.yml
name: ChronoForge Repro
on: [push, pull_request]
jobs:
  repro:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.11"
      - run: pip install dup-chronoforge
      - run: chronoforge repro runs/fail
      - run: chronoforge verify-bundle runs/fail/bundle.json
```

Подробнее: [`docs/CI.md`](docs/CI.md).

## MCP (Cursor / Claude Desktop)

```json
{
  "mcpServers": {
    "chronoforge": {
      "command": "chronoforge",
      "args": ["mcp"]
    }
  }
}
```

5 инструментов: `run`, `shrink_verify`, `verify_bundle`, `doctor`, `repro`.

`chronoforge mcp --selftest` и JSON с `"ready": false` — ожидаемо (не «сломанный продукт»).

## Ключевые CLI-команды

| Команда | Что делает |
|---------|------------|
| `chronoforge quickstart` | Демо за 5 минут |
| `chronoforge init` | Каркас сценария |
| `chronoforge run` | Запуск сценария |
| `chronoforge shrink` | Сжать падающий сценарий |
| `chronoforge verify-bundle` | Проверить bundle |
| `chronoforge doctor` | Проверить детерминизм |
| `chronoforge repro` | Повторить сохранённый прогон |
| `chronoforge mcp` | MCP-сервер |
| `chronoforge console` | Offline honesty.html (EN/RU) |

Остальные команды — в [`docs/ADVANCED_CLI.md`](docs/ADVANCED_CLI.md).

## Что ChronoForge НЕ ловит

- Реальный TCP/TLS
- Потоки ОС
- Гипервизор (Antithesis-класс VM)
- Wall-clock / NTP

Подробнее: [`docs/LIMITS.md`](docs/LIMITS.md).

## Документация

- [`examples/README.md`](examples/README.md) — 5 багов, копипаст-команды
- [`docs/QUICKSTART.md`](docs/QUICKSTART.md) — быстрый старт
- [`docs/CASSETTE.md`](docs/CASSETTE.md) — cassette
- [`docs/CI.md`](docs/CI.md) — repro в CI
- [`docs/ADVANCED_CLI.md`](docs/ADVANCED_CLI.md) — расширенный CLI
- [`docs/LIMITS.md`](docs/LIMITS.md) — границы модели
- [`docs/MCP.md`](docs/MCP.md) — MCP
- [`docs/INSTALL.md`](docs/INSTALL.md) — установка

## Лицензия

MIT — [`LICENSE`](LICENSE).
