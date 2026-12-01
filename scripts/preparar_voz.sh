#!/usr/bin/env bash
set -Eeuo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.."
PYTHON=".venv/bin/python"
PIP=".venv/bin/pip"

if [[ ! -x "$PYTHON" ]]; then
  echo "ERROR: no existe .venv. Ejecuta primero ./install.sh"
  exit 1
fi

# Lee SF_DATA_ROOT con python-dotenv; no se hace source de .env porque la
# ruta del pendrive puede contener espacios.
DATA_ROOT="$("$PYTHON" -c 'from dotenv import dotenv_values; print(dotenv_values(".env").get("SF_DATA_ROOT", ""))')"
if [[ -z "$DATA_ROOT" || ! -d "$DATA_ROOT" ]]; then
  echo "ERROR: SF_DATA_ROOT no existe o no está configurado. Revisa .env."
  exit 1
fi

echo "== Comprobando almacenamiento USB =="
"$PYTHON" -m engine.storage

VOICE_DIR="$DATA_ROOT/assets/voices"
mkdir -p "$VOICE_DIR"
MODEL="$VOICE_DIR/es_ES-davefx-medium.onnx"
CONFIG="$MODEL.json"
BASE_URL="https://huggingface.co/rhasspy/piper-voices/resolve/main/es/es_ES/davefx/medium"

echo "== Instalando Piper TTS en el entorno del proyecto =="
"$PIP" install "piper-tts>=1.8,<2"

download_file() {
  local url="$1"
  local destination="$2"
  if [[ -s "$destination" ]]; then
    echo "Ya existe: $destination"
    return
  fi
  echo "Descargando $(basename "$destination")..."
  curl -fL --retry 3 --connect-timeout 20 "$url" -o "$destination.part"
  mv "$destination.part" "$destination"
}

echo "== Descargando voz española (España) al USB =="
download_file "$BASE_URL/es_ES-davefx-medium.onnx" "$MODEL"
download_file "$BASE_URL/es_ES-davefx-medium.onnx.json" "$CONFIG"

echo "== Verificando Piper =="
"$PYTHON" -m piper --help >/dev/null

echo
echo "Voz preparada correctamente."
echo "Modelo: $MODEL"
echo "Configuración: $CONFIG"
echo "Tamaño del modelo: $(du -h "$MODEL" | cut -f1)"
echo
echo "Prueba de voz:"
echo ""Hola. Esta es la voz de ShortsFactory." | $PYTHON -m piper -m \"$MODEL\" -f \"$DATA_ROOT/audio/prueba_voz.wav\""
