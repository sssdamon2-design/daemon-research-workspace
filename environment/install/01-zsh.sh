#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"

source "$ROOT/environment/versions.env"

ASSETS="$ROOT/environment/assets/zsh"

echo "===== RESTORE ZSH ====="

if ! command -v zsh >/dev/null; then
    if [ "$(id -u)" -eq 0 ]; then
        apt-get update
        apt-get install -y zsh
    else
        sudo apt-get update
        sudo apt-get install -y zsh
    fi
fi

# Verify archived sources
(
    cd "$ASSETS"
    sha256sum -c SHA256SUMS
)

restore_component() {
    local name="$1"
    local dest="$2"
    local commit="$3"

    if [ -e "$dest" ] || [ -L "$dest" ]; then
        if [ -d "$dest/.git" ]; then
            test "$(git -C "$dest" rev-parse HEAD)" = "$commit"
        elif [ -f "$dest/.daemon-source-commit" ]; then
            test "$(cat "$dest/.daemon-source-commit")" = "$commit"
        else
            echo "Existing unmanaged directory: $dest" >&2
            exit 1
        fi

        echo "Already installed: $name"
        return
    fi

    mkdir -p "$(dirname "$dest")"

    local tmp
    tmp=$(mktemp -d "$(dirname "$dest")/.restore.XXXXXX")

    tar -xzf "$ASSETS/$name.tar.gz" -C "$tmp"

    printf '%s\n' "$commit" > "$tmp/.daemon-source-commit"

    mv -T "$tmp" "$dest"

    echo "Restored: $name"
}

restore_component \
    "oh-my-zsh" \
    "$HOME/.oh-my-zsh" \
    "$OH_MY_ZSH_COMMIT"

restore_component \
    "zsh-autosuggestions" \
    "$HOME/.oh-my-zsh/custom/plugins/zsh-autosuggestions" \
    "$ZSH_AUTOSUGGESTIONS_COMMIT"

restore_component \
    "zsh-syntax-highlighting" \
    "$HOME/.oh-my-zsh/custom/plugins/zsh-syntax-highlighting" \
    "$ZSH_SYNTAX_HIGHLIGHTING_COMMIT"

if [ ! -e "$HOME/.zshrc" ] && [ ! -L "$HOME/.zshrc" ]; then
    install -m 644 \
        "$ROOT/environment/config/zshrc" \
        "$HOME/.zshrc"
else
    echo "Existing .zshrc preserved."
fi

zsh --version

echo "===== ZSH RESTORED ====="
