#!/usr/bin/env bash
set -Eeuo pipefail
cd "$(dirname "$0")"
if [[ -x .venv/bin/python ]]; then .venv/bin/python -m engine.hardware; else echo "Entorno Python no instalado."; fi
if [[ -f .env ]]; then grep '^SF_DATA_ROOT=' .env | sed 's/^/Configuración: /'; fi
