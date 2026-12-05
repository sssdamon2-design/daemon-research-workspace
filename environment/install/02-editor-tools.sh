#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"

source "$ROOT/environment/versions.env"

ASSETS="$ROOT/environment/assets/editor"

export PATH="$HOME/.local/bin:$PATH"

echo "===== RESTORE EDITOR TOOLS ====="

# Platform compatibility
test "$(uname -s)" = "Linux"
test "$(uname -m)" = "$CPU_ARCH"

ACTUAL_GLIBC=$(getconf GNU_LIBC_VERSION | awk '{print $2}')

if [ "$(printf '%s\n' "$GLIBC_VERSION" "$ACTUAL_GLIBC" |
        sort -V | head -n 1)" != "$GLIBC_VERSION" ]; then
    echo "GLIBC $GLIBC_VERSION or newer required." >&2
    exit 1
fi

# Verify archives
(
    cd "$ASSETS"
    sha256sum -c SHA256SUMS
)

TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT

mkdir -p "$TMP/nvim" "$TMP/tools" "$TMP/site"

tar -xzf "$ASSETS/neovim.tar.gz" \
    -C "$TMP/nvim"

tar -xzf "$ASSETS/compiler-tools.tar.gz" \
    -C "$TMP/tools"

tar -xzf "$ASSETS/parsers.tar.gz" \
    -C "$TMP/site"

mkdir -p "$HOME/.local/bin"
mkdir -p "$HOME/.local/opt"

restore_dir() {
    local src="$1"
    local dst="$2"

    if [ -e "$dst" ] || [ -L "$dst" ]; then
        diff -qr "$src" "$dst"
        echo "Already restored: $dst"
    else
        mkdir -p "$(dirname "$dst")"
        mv -T "$src" "$dst"
        echo "Restored: $dst"
    fi
}

restore_binary() {
    local src="$1"
    local dst="$2"

    if [ -e "$dst" ] || [ -L "$dst" ]; then
        cmp "$src" "$dst"
        echo "Already restored: $dst"
    else
        install -m 755 "$src" "$dst"
        echo "Restored: $dst"
    fi
}

# Restore Neovim
NVIM_DEST="$HOME/.local/opt/nvim-v$NEOVIM_VERSION"

restore_dir "$TMP/nvim" "$NVIM_DEST"

if [ -e "$HOME/.local/bin/nvim" ] ||
   [ -L "$HOME/.local/bin/nvim" ]; then

    test "$(readlink -f "$HOME/.local/bin/nvim")" \
        = "$NVIM_DEST/bin/nvim"

else
    ln -s "$NVIM_DEST/bin/nvim" \
        "$HOME/.local/bin/nvim"
fi

# Restore compiler tools
restore_binary \
    "$TMP/tools/tree-sitter" \
    "$HOME/.local/bin/tree-sitter"

restore_binary \
    "$TMP/tools/mlir-lsp" \
    "$HOME/.local/bin/mlir-lsp"

# Restore compiled parsers
restore_dir \
    "$TMP/site/parser" \
    "$HOME/.local/share/nvim-vimarsh/site/parser"

# Verify binaries
echo "===== VERSION CHECK ====="

nvim --version | sed -n '1,3p'

tree-sitter --version

mlir-lsp --version

echo "===== EDITOR TOOLS RESTORED ====="
