#!/usr/bin/env bash
# ChronoForge — one-shot install for Linux / macOS (Roomba-style sibling of install.bat)
# ready=false · not PASS · not soak
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

if [[ ! -f "$ROOT/pyproject.toml" ]]; then
  echo "Cannot find project root (pyproject.toml)." >&2
  exit 60
fi

echo "============================================================"
echo " ChronoForge — Unix install (Linux / macOS)"
echo "============================================================"
echo "Folder: $ROOT"
echo "ready=false · not PASS · not soak"

find_python() {
  local c
  for c in python3 python; do
    if command -v "$c" >/dev/null 2>&1; then
      if "$c" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)'; then
        echo "$c"
        return 0
      fi
    fi
  done
  return 1
}

PY="$(find_python || true)"
if [[ -z "${PY}" ]]; then
  echo "Python 3.11+ not found. Install python3 (>=3.11) and retry." >&2
  echo "Or: pipx/uvx after publishing — see docs/INSTALL.md" >&2
  exit 60
fi

VER="$("$PY" -c 'import sys; print("%d.%d"%sys.version_info[:2])')"
echo "Python: $PY ($VER)"

export PYTHONHASHSEED=0

VENV="$ROOT/.venv"
if [[ ! -d "$VENV" ]]; then
  echo "Creating venv: $VENV"
  "$PY" -m venv "$VENV"
fi

# shellcheck disable=SC1091
source "$VENV/bin/activate"
python -m pip install --upgrade pip
python -m pip install -e "$ROOT"

BIN="$VENV/bin/chronoforge"
if [[ ! -x "$BIN" ]]; then
  echo "chronoforge entry missing after pip install" >&2
  exit 2
fi

WRAPPER="$ROOT/chronoforge.sh"
cat >"$WRAPPER" <<EOF
#!/usr/bin/env bash
set -euo pipefail
export PYTHONHASHSEED=0
exec "$BIN" "\$@"
EOF
chmod +x "$WRAPPER"

echo ""
echo "Smoke: doctor --seed 42"
"$BIN" doctor --seed 42 >/dev/null
"$BIN" mcp --selftest

echo ""
echo "OK. Try:"
echo "  ./chronoforge.sh doctor --seed 42"
echo "  ./chronoforge.sh honesty --lang ru"
echo "  ./chronoforge.sh mcp --selftest"
echo ""
echo "MCP (Cursor on Linux/mac) — paste into mcp.json:"
cat <<EOF
{
  "mcpServers": {
    "chronoforge": {
      "command": "$BIN",
      "args": ["mcp"]
    }
  }
}
EOF
echo ""
echo "Docs: docs/INSTALL.md · docs/MCP.md · docs/BEGINNER.md"
echo "Windows portable exe/zip remains supported; *nix portable tar = LATER."
exit 0
