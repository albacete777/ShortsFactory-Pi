#!/usr/bin/env bash
set -Eeuo pipefail
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_DIR"
echo "== ShortsFactory-Pi: instalador ARM64 =="
ARCH="$(uname -m)"
if [[ "$ARCH" != "aarch64" ]]; then
  echo "ERROR: se requiere Raspberry Pi OS de 64 bits (aarch64). Detectado: $ARCH"; exit 1
fi
if ! command -v apt-get >/dev/null 2>&1; then echo "ERROR: se requiere Debian/Raspberry Pi OS con apt."; exit 1; fi
echo "[1/5] Instalando dependencias del sistema..."
sudo apt-get update
sudo apt-get install -y --no-install-recommends python3 python3-venv python3-pip python3-yaml ffmpeg git curl ca-certificates util-linux
echo "[2/5] Detectando RAM..."
MEM_KB="$(awk '/MemTotal/ {print $2}' /proc/meminfo)"
MEM_GB="$((MEM_KB / 1024 / 1024))"
if (( MEM_GB >= 13 )); then PROFILE="16gb"; MODEL="llama3.2:3b"; else PROFILE="8gb"; MODEL="llama3.2:1b"; fi
echo "RAM: ${MEM_GB} GiB; perfil: $PROFILE; modelo sugerido: $MODEL"
echo "[3/5] Configurando pendrive USB..."
read -r -p "Punto de montaje del pendrive (ej. /media/pi/MI_USB): " USB_MOUNT
if [[ -z "$USB_MOUNT" || ! -d "$USB_MOUNT" ]]; then echo "ERROR: el punto de montaje no existe."; exit 1; fi
USB_SOURCE="$(findmnt -n -o SOURCE --target "$USB_MOUNT" || true)"
if [[ -z "$USB_SOURCE" ]]; then echo "ERROR: la ruta no está montada."; exit 1; fi
PKNAME="$(lsblk -no PKNAME "$USB_SOURCE" 2>/dev/null | head -n1 | tr -d ' ')"
BASEDEV="${PKNAME:-$(basename "$USB_SOURCE")}"
TRAN="$(lsblk -no TRAN "/dev/$BASEDEV" 2>/dev/null | head -n1 | tr -d ' ')"
RM="$(lsblk -no RM "/dev/$BASEDEV" 2>/dev/null | head -n1 | tr -d ' ')"
if [[ "$TRAN" != "usb" && "$RM" != "1" ]]; then echo "ERROR: no se pudo verificar que $USB_SOURCE sea USB extraíble. No se escribirá."; exit 1; fi
DATA_ROOT="$USB_MOUNT/ShortsFactory-Pi-data"
mkdir -p "$DATA_ROOT"
if [[ ! -w "$DATA_ROOT" ]]; then echo "ERROR: sin permisos de escritura en $DATA_ROOT"; exit 1; fi
echo "[4/5] Creando entorno Python..."
python3 -m venv --system-site-packages .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -r requirements.txt
echo "[5/5] Guardando configuración..."
if [[ ! -f .env ]]; then
cat > .env <<EOF
SF_DATA_ROOT=$DATA_ROOT
OLLAMA_URL=http://127.0.0.1:11434
OLLAMA_MODEL=$MODEL
VIDEO_WIDTH=720
VIDEO_HEIGHT=1280
VIDEO_FPS=30
EOF
else echo "Ya existe .env; no se sobrescribe."; fi
mkdir -p "$DATA_ROOT"/{scripts,audio,videos,assets,logs,tmp}
chmod +x start.sh status.sh shortsfactory scripts/generar_guion.py
echo "Instalación base completada. Datos USB: $DATA_ROOT. Perfil: $PROFILE"
echo "Inicia el proyecto con: ./shortsfactory"
echo "Comprueba el sistema: ./status.sh"
