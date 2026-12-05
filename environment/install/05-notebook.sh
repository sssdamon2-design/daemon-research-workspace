#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"

NOTEBOOK="$ROOT/research-log"
LINK="$HOME/org/research-log"

echo "===== RESTORE RESEARCH NOTEBOOK ====="

test -f "$NOTEBOOK/note-log.org"

git -C "$ROOT" rev-parse --is-inside-work-tree >/dev/null

mkdir -p "$NOTEBOOK/notes"
mkdir -p "$HOME/org"

if [ -L "$LINK" ]; then
    if [ "$(readlink -f "$LINK")" != "$(readlink -f "$NOTEBOOK")" ]; then
        echo "Conflicting notebook link: $LINK" >&2
        exit 1
    fi
elif [ -e "$LINK" ]; then
    echo "Existing notebook must be migrated manually." >&2
    exit 1
else
    ln -s "$NOTEBOOK" "$LINK"
fi

if ! git -C "$ROOT" config --local --get user.name >/dev/null; then
    git -C "$ROOT" config --local user.name "daemon"
fi

if ! git -C "$ROOT" config --local --get user.email >/dev/null; then
    git -C "$ROOT" config --local user.email "daemon@localhost"
fi

git -C "$ROOT" config --local researchlog.autocommit true

echo "Notebook:"
readlink -f "$LINK"

echo "Git root:"
git -C "$LINK" rev-parse --show-toplevel

echo "Automatic commit:"
git -C "$ROOT" config --local --get researchlog.autocommit

echo "===== NOTEBOOK RESTORED ====="
