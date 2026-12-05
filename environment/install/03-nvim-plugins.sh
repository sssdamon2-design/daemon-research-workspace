#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"

ASSETS="$ROOT/environment/assets/nvim-plugins"
DATA="$HOME/.local/share/nvim-vimarsh"
CONFIG="$HOME/.config/nvim-vimarsh"

export PATH="$HOME/.local/bin:$PATH"

echo "===== RESTORE NEOVIM PLUGINS ====="

(
    cd "$ASSETS"
    sha256sum -c SHA256SUMS
    sha256sum -c RUNTIME-SHA256SUMS
)

TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT

tar -xzf "$ASSETS/plugin-runtime.tar.gz" -C "$TMP"

mkdir -p "$DATA/lazy" "$DATA/site"

# Restore individual plugin repositories
for src in "$TMP/lazy"/*; do
    name=$(basename "$src")
    dst="$DATA/lazy/$name"

    if [ -e "$dst" ]; then
        test "$(git -C "$src" rev-parse HEAD)" \
           = "$(git -C "$dst" rev-parse HEAD)"

        echo "Already installed: $name"
    else
        mv "$src" "$dst"
        echo "Restored: $name"
    fi
done

# Restore parser metadata and query files
for name in queries parser-info; do
    if [ ! -e "$DATA/site/$name" ]; then
        cp -a "$TMP/site/$name" "$DATA/site/$name"
    else
        echo "Existing $name preserved."
    fi
done

# Restore configuration without overwriting user files
if [ ! -e "$CONFIG" ] && [ ! -L "$CONFIG" ]; then

    mkdir -p "$(dirname "$CONFIG")"

    cp -a "$ROOT/upstream/dotfiles/nvim.conf" "$CONFIG"

    cp "$ROOT/environment/locks/lazy-lock.json" \
        "$CONFIG/lazy-lock.json"

    # Adapt only the restored configuration
    python3 - "$CONFIG" <<'PY'
import sys
from pathlib import Path

config = Path(sys.argv[1])

def replace(path, old, new):
    p = config / path
    text = p.read_text()

    assert text.count(old) == 1, f"Unexpected configuration: {path}"

    p.write_text(text.replace(old, new, 1))

# Disable automatic plugin downloads in offline mode
replace(
    "lua/lazy-plugins.lua",
    "}, {\n  ui = {",
    """}, {
  install = { missing = vim.env.DAEMON_ONLINE_TOOLS == '1' },
  checker = { enabled = false },
  ui = {"""
)

# Use archived parsers by default
replace(
    "lua/custom/plugins/treesitter.lua",
    "require('nvim-treesitter').install(parsers)",
    """if vim.env.DAEMON_ONLINE_TOOLS == '1' then
        require('nvim-treesitter').install(parsers)
      end"""
)

# Avoid Mason registry refresh and automatic tool downloads
replace(
    "lua/kickstart/plugins/lspconfig.lua",
    "require('mason-tool-installer').setup { ensure_installed = ensure_installed }",
    """if vim.env.DAEMON_ONLINE_TOOLS == '1' then
        require('mason-tool-installer').setup { ensure_installed = ensure_installed }
      end"""
)

replace(
    "lua/kickstart/plugins/lspconfig.lua",
    """require('mason-lspconfig').setup {
        ensure_installed = {}, -- mason-tool-installer handles installation above
        automatic_enable = false,
      }""",
    """if vim.env.DAEMON_ONLINE_TOOLS == '1' then
        require('mason-lspconfig').setup {
          ensure_installed = {},
          automatic_enable = false,
        }
      end"""
)

print("Portable configuration created")
PY

else
    echo "Existing Neovim configuration preserved."
fi

# Verify all plugin commits
python3 - "$ROOT" "$DATA" <<'PY'
import sys
import json
import subprocess
from pathlib import Path

root = Path(sys.argv[1])
data = Path(sys.argv[2])

lock = json.loads(
    (root / "environment/locks/lazy-lock.json").read_text()
)

for name, info in lock.items():
    repo = data / "lazy" / name

    commit = subprocess.check_output(
        ["git", "-C", str(repo), "rev-parse", "HEAD"],
        text=True
    ).strip()

    assert commit == info["commit"], name

print("Verified plugins:", len(lock))
PY

echo "===== NEOVIM PLUGINS RESTORED ====="
