#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"

source "$ROOT/environment/versions.env"

echo "===== BASE ENVIRONMENT CHECK ====="

test "$(uname -s)" = "Linux"
test "$(uname -m)" = "$CPU_ARCH"

ACTUAL_GLIBC=$(getconf GNU_LIBC_VERSION | awk '{print $2}')

if [ "$(printf '%s\n' "$GLIBC_VERSION" "$ACTUAL_GLIBC" |
        sort -V | head -n 1)" != "$GLIBC_VERSION" ]; then
    echo "GLIBC $GLIBC_VERSION or newer required." >&2
    exit 1
fi

"${PYTHON_BIN:-python3}" -c '
import sys
assert sys.version_info[:2] == (3, 11), "Python 3.11 required"
print("Python:", sys.version)
'

echo "GLIBC: $ACTUAL_GLIBC"

MISSING=()

check_package() {
    if ! command -v "$1" >/dev/null; then
        MISSING+=("$2")
    fi
}

check_package git git
check_package curl curl
check_package zsh zsh
check_package rg ripgrep
check_package fdfind fd-find
check_package unzip unzip
check_package xz xz-utils
check_package make make
check_package gcc gcc
check_package g++ g++

if [ "${#MISSING[@]}" -gt 0 ]; then

    echo "Missing system packages: ${MISSING[*]}"

    if [ "$(id -u)" -eq 0 ]; then
        apt-get update
        apt-get install -y "${MISSING[@]}"
    else
        sudo apt-get update
        sudo apt-get install -y "${MISSING[@]}"
    fi

fi

mkdir -p "$HOME/.local/bin"

if ! command -v fd >/dev/null; then
    ln -s "$(command -v fdfind)" "$HOME/.local/bin/fd"
fi

echo "===== BASE ENVIRONMENT READY ====="
