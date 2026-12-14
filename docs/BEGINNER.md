# Beginner track (5 minutes)

## What is this?

ChronoForge is a **local flight simulator for agent bugs**.  
Same seed → same timeline. When something breaks, you get a **bundle** you can replay.

It does **not** mean your agent is secure, production-ready, or audited.

## Install

```bash
cd dup-chronoforge
pip install -e .
chronoforge version
```

PowerShell:

```powershell
cd D:\DUP_Projects\dup-chronoforge
pip install -e .
chronoforge version
```

## Five commands

```bash
# 1) honesty — what we model / what we don't
chronoforge honesty --lang en

# 2) healthy run
chronoforge run --seed 42 --out runs/demo --explain

# 3) doctor — same seed twice must match
chronoforge doctor --seed 42 --ci

# 4) catch a bug (built-in mutant)
chronoforge run --seed 7 --buggy --out runs/fail --explain
chronoforge explain runs/fail/bundle.json

# 5) shrink the witness
chronoforge shrink --seed 7 --out runs/fail.min.json
```

## If doctor fails

You have nondeterminism in the harness or agent (`time`, `random`, `uuid4`, bare sockets).  
Run: `chronoforge lint examples/dirty_agent.py`

## Next

- Russian: [`BEGINNER.ru.md`](BEGINNER.ru.md)
- Glossary: [`GLOSSARY.md`](GLOSSARY.md)
- Purpose: [`PURPOSE.md`](PURPOSE.md)
