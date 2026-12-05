#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

export PATH="$HOME/.local/bin:$PATH"

MODE="${1:---help}"

echo "========================================"
echo " daemon Research Workspace V1.0"
echo "========================================"

case "$MODE" in
    --recorder-only)

        if [ "$(uname -s)" != "Linux" ]; then
            echo "Linux or WSL required."
            exit 1
        fi

        bash "$ROOT/environment/install/04-recorder.sh"
        bash "$ROOT/environment/install/05-notebook.sh"

        echo
        echo "Research Recorder setup completed."
        echo "Configure DEEPSEEK_API_KEY before submitting tasks."
        ;;

    --help)
        echo "Usage:"
        echo "  bash bootstrap.sh --recorder-only"
        echo
        echo "Full development environment support is planned."
        ;;

    *)
        echo "Unsupported mode: $MODE"
        exit 1
        ;;
esac
