#!/usr/bin/env bash

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

export PATH="$HOME/.local/bin:$PATH"

MODE="${1:---help}"

INSTALL="$ROOT/environment/install"

echo "========================================"
echo " daemon Research Workspace V1.0"
echo "========================================"

run_module() {
    echo
    echo ">>> Running: $1"
    bash "$INSTALL/$1"
}

case "$MODE" in

    --full)

        run_module 00-base.sh

        run_module 01-zsh.sh

        run_module 02-editor-tools.sh

        run_module 03-nvim-plugins.sh

        run_module 04-recorder.sh

        run_module 05-notebook.sh

        echo
        echo "===== FULL CORE WORKSPACE RESTORED ====="
        echo "Start shell: zsh"
        echo "Start editor: NVIM_APPNAME=nvim-vimarsh nvim"
        echo "Set DEEPSEEK_API_KEY before submitting research tasks."
        ;;

    --recorder-only)

        run_module 04-recorder.sh
        run_module 05-notebook.sh

        echo "Research Recorder setup completed."
        ;;

    --editor-only)

        run_module 00-base.sh
        run_module 02-editor-tools.sh
        run_module 03-nvim-plugins.sh

        echo "Editor setup completed."
        ;;

    --shell-only)

        run_module 01-zsh.sh

        echo "Shell setup completed."
        ;;

    --help)

        echo "Usage:"
        echo "  bash bootstrap.sh --full"
        echo "  bash bootstrap.sh --recorder-only"
        echo "  bash bootstrap.sh --editor-only"
        echo "  bash bootstrap.sh --shell-only"
        echo
        echo "Optional Mason tools and DSH integration are not included yet."
        ;;

    *)

        echo "Unsupported mode: $MODE"
        exit 1
        ;;

esac
