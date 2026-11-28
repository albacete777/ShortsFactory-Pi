#!/usr/bin/env bash
set -Eeuo pipefail
cd "$(dirname "$0")"
if [[ ! -x .venv/bin/python ]]; then echo "Ejecuta primero ./install.sh"; exit 1; fi
exec .venv/bin/python -m engine.pipeline "$@"
