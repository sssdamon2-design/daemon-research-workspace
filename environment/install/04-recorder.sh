#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
SKILL="$ROOT/upstream/dotfiles/skills/org-research-log"
VENV="$HOME/.local/share/org-research-log/venv"
LOCK="$ROOT/environment/locks/recorder-requirements.lock.txt"
PYTHON_BIN="${PYTHON_BIN:-python3}"

echo "===== RESTORE RESEARCH RECORDER ====="

"$PYTHON_BIN" -c '
import sys
assert sys.version_info[:2] == (3, 11), "Python 3.11 required"
print("Python:", sys.version)
'

test -x "$SKILL/scripts/handoff.py"
test -f "$SKILL/scripts/recorder.py"
test -f "$LOCK"

safe_link() {
    local src="$1"
    local dst="$2"

    mkdir -p "$(dirname "$dst")"

    if [ -L "$dst" ]; then
        if [ "$(readlink -f "$dst")" = "$(readlink -f "$src")" ]; then
            return
        fi

        echo "Conflicting symbolic link: $dst" >&2
        exit 1
    fi

    if [ -e "$dst" ]; then
        echo "Existing path: $dst" >&2
        exit 1
    fi

    ln -s "$src" "$dst"
}

# Create independent Python environment
if [ ! -x "$VENV/bin/python" ]; then
    mkdir -p "$(dirname "$VENV")"
    "$PYTHON_BIN" -m venv "$VENV"
fi

"$VENV/bin/python" -c '
import sys
assert sys.version_info[:2] == (3, 11), "Recorder venv requires Python 3.11"
'

WHEEL_ASSETS="$ROOT/environment/assets/python"

if [ -f "$WHEEL_ASSETS/recorder-wheels.tar.gz" ]; then

    (
        cd "$WHEEL_ASSETS"
        sha256sum -c SHA256SUMS
    )

    WHEEL_TMP=$(mktemp -d)
    trap 'rm -rf "$WHEEL_TMP"' EXIT

    tar -xzf "$WHEEL_ASSETS/recorder-wheels.tar.gz" \
        -C "$WHEEL_TMP"

    "$VENV/bin/python" -m pip install \
        --no-index \
        --find-links "$WHEEL_TMP" \
        --only-binary=:all: \
        -r "$LOCK"

else

    echo "Wheel archive missing; using configured package index."

    "$VENV/bin/python" -m pip install -r "$LOCK"

fi
"$VENV/bin/python" -m pip check

# Restore CLI and Agent Skills
safe_link "$SKILL/scripts/handoff.py" \
    "$HOME/.local/bin/org-research-log"

safe_link "$SKILL" \
    "$HOME/.agents/skills/org-research-log"

safe_link "$SKILL" \
    "$HOME/.claude/skills/org-research-log"

# Restore backend configuration without credentials
CONFIG="$HOME/.config/org-research-log/backend.json"

mkdir -p "$(dirname "$CONFIG")"

if [ ! -e "$CONFIG" ]; then
    install -m 600 \
        "$ROOT/research-recorder/backend.example.json" \
        "$CONFIG"
else
    echo "Existing backend configuration preserved."
fi

# Validate Python imports
PYTHONPATH="$SKILL/scripts" \
"$VENV/bin/python" - <<'PY'
import dspy
import recorder
import capture
import backend
import history

assert dspy.__version__ == "3.5.0"

print("DSPy:", dspy.__version__)
print("Recorder:", recorder.__file__)
print("All recorder imports passed.")
PY

echo "===== RECORDER RESTORED ====="
