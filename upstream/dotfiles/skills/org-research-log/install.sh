#!/usr/bin/env bash
set -euo pipefail
src="$(cd "$(dirname "$0")" && pwd -P)"
venv="$HOME/.local/share/org-research-log/venv"
book="$HOME/org/research-log"
agents=()
history=false
while (($#)); do
  case "$1" in
    --git-notebook) history=true ;;
    codex) agents+=("$HOME/.agents/skills") ;;
    claude) agents+=("$HOME/.claude/skills") ;;
    antigravity) agents+=("$HOME/.gemini/config/skills") ;;
    *) echo "Usage: $0 [codex] [claude] [antigravity] [--git-notebook]" >&2; exit 2 ;;
  esac
  shift
done
if ((${#agents[@]} == 0)); then agents+=("$HOME/.agents/skills" "$HOME/.claude/skills"); fi
link() {
  mkdir -p "$(dirname "$2")"
  if [[ "$1" -ef "$2" ]]; then return; fi
  ln -sT "$1" "$2" 2>/dev/null || { # BSD ln has no -T
    [[ ! -e "$2" && ! -L "$2" ]] && ln -s "$1" "$2" || { echo "Conflicting install path: $2" >&2; return 1; }
  }
}
if command -v uv >/dev/null; then
  [[ -x "$venv/bin/python" ]] || uv venv --python 3.11 "$venv"
  uv pip install --python "$venv/bin/python" -r "$src/requirements.txt"
else
  [[ -x "$venv/bin/python" ]] || python3 -m venv "$venv"
  "$venv/bin/python" -m pip install -r "$src/requirements.txt"
fi
for dir in "${agents[@]}"; do link "$src" "$dir/org-research-log"; done
link "$src/scripts/handoff.py" "$HOME/.local/bin/org-research-log"
if "$history"; then
  mkdir -p "$book"
  git -C "$book" rev-parse --git-dir >/dev/null 2>&1 || git -C "$book" init -q
  git -C "$book" config --local researchlog.autocommit true
  if [[ -f "$book/note-log.org" ]]; then
    PYTHONPATH="$src/scripts" "$venv/bin/python" -c 'from pathlib import Path; from history import checkpoint; import sys; checkpoint(Path(sys.argv[1]))' "$book/note-log.org"
  fi
fi
