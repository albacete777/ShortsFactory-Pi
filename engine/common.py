from pathlib import Path
from dotenv import load_dotenv
import os
import subprocess

PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")

def data_root() -> Path:
    raw = os.getenv("SF_DATA_ROOT", "").strip()
    if not raw:
        raise RuntimeError("SF_DATA_ROOT no está configurado. Ejecuta ./install.sh.")
    path = Path(raw).expanduser().resolve()
    if not path.exists():
        raise RuntimeError(f"No existe el almacenamiento configurado: {path}")
    return path

def _mount_for(path: Path):
    best = None
    with open("/proc/mounts", encoding="utf-8") as f:
        for line in f:
            parts = line.split()
            if len(parts) < 3: continue
            mountpoint = parts[1].replace("\\040", " ")
            try: resolved = Path(mountpoint).resolve()
            except Exception: continue
            if path == resolved or resolved in path.parents:
                if best is None or len(str(resolved)) > len(str(best[0])):
                    best = (resolved, parts[0])
    return best

def ensure_usb_storage() -> Path:
    path = data_root()
    mounted = _mount_for(path)
    if not mounted:
        raise RuntimeError("La carpeta de datos no está en un punto de montaje. Operación cancelada.")
    mountpoint, source = mounted
    try:
        # Resuelve particiones a su dispositivo padre (p.ej. sda1 -> sda).
        parent = subprocess.check_output(["lsblk", "-no", "PKNAME", source], text=True, stderr=subprocess.DEVNULL).strip()
        device = "/dev/" + (parent if parent else Path(source).name)
        tran = subprocess.check_output(["lsblk", "-no", "TRAN", device], text=True, stderr=subprocess.DEVNULL).strip()
        removable = subprocess.check_output(["lsblk", "-no", "RM", device], text=True, stderr=subprocess.DEVNULL).strip()
    except Exception as exc:
        raise RuntimeError(f"No se pudo verificar el dispositivo USB ({source}): {exc}") from exc
    if tran != "usb" and removable != "1":
        raise RuntimeError(f"El destino {path} no parece estar en un USB extraíble (origen {source}). Operación cancelada.")
    return path

def make_data_dirs() -> dict:
    root = ensure_usb_storage()
    dirs = {name: root / name for name in ("scripts", "audio", "videos", "assets", "logs", "tmp")}
    for p in dirs.values(): p.mkdir(parents=True, exist_ok=True)
    return dirs
