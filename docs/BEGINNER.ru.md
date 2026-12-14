# Трек новичка (5 минут)

## Что это?

ChronoForge — **локальный симулятор багов агентных стеков**.  
Один и тот же seed → одна и та же временная линия. Упал — получаешь **bundle**, который можно воспроизвести.

Это **не** значит, что агент безопасен, готов к продy или прошёл аудит.

### Если видите `ready=false`

Так и должно быть. ChronoForge никогда не заявляет PASS / soak / audit.  
`ready=false` = «только наблюдение» — команды при этом работают (`run`, `doctor`, `shrink --verify`, `repro`).  
Список ограничений: `chronoforge honesty --json` → `gaps` или [`PEERS.md`](PEERS.md).

## Установка

| ОС | Одна команда |
|----|--------------|
| Linux / macOS | `./install.sh` → `./chronoforge.sh version` |
| Windows | `install.bat` → `Start-ChronoForge.bat version` |
| Любая | `pip install -e .` → `chronoforge version` |

Полные пути (включая Windows exe/zip): [`INSTALL.md`](INSTALL.md).

```powershell
cd D:\DUP_Projects\dup-chronoforge
pip install -e .
$env:PYTHONHASHSEED=0
chronoforge version
# или: .\scripts\install_windows.ps1
# Linux/mac: ./install.sh
```

## Пять минут (ожидаемое)

```powershell
$env:PYTHONHASHSEED=0
pip install -e .
chronoforge honesty --lang ru          # ready=false — норма
chronoforge doctor --seed 42
chronoforge run --seed 7 --buggy --out runs/fail
chronoforge shrink --seed 7 --by send --verify --out runs/fail.min.json
# exit 10 = COUNTEREXAMPLE_VERIFIED (баг найден ≠ PASS)
chronoforge verify-bundle runs/fail/bundle.json
chronoforge repro runs/fail --emit-env
chronoforge mcp --selftest
```

## Пять команд

```powershell
# 0) MCP (для Cursor): chronoforge mcp --selftest
# 1) честная матрица — что моделируем / чего нет
chronoforge honesty --lang ru

# 2) здоровый прогон
chronoforge run --seed 42 --out runs/demo --explain --lang ru

# 3) doctor — два прогона с одним seed должны совпасть
chronoforge doctor --seed 42 --ci --lang ru

# 4) поймать баг (встроенный мутант double-send)
chronoforge run --seed 7 --buggy --out runs/fail --explain --lang ru
chronoforge explain runs/fail/bundle.json --lang ru

# 5) сжать свидетель (send или choice)
chronoforge shrink --seed 7 --by send --out runs/fail.min.json
chronoforge console --out docs/honesty.html
```

Сеть по умолчанию **локальная** (`--net local`). Выход наружу — только явный hybrid (см. `docs/NET_POLICY.md`).

## Если doctor красный

Сначала ищите недетерминизм (`time` / `random` / `uuid4` / живые сокеты):

```powershell
chronoforge lint examples/dirty_agent.py
```

## Дальше

- EN: [`BEGINNER.md`](BEGINNER.md)
- Глоссарий: [`GLOSSARY.md`](GLOSSARY.md)
- Назначение: [`PURPOSE.md`](PURPOSE.md)
