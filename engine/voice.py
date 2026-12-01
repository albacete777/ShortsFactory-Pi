"""Síntesis local con Piper TTS."""
import argparse
import subprocess
import sys
from pathlib import Path

from .common import make_data_dirs


def main():
    parser = argparse.ArgumentParser(description="Texto a voz con Piper.")
    parser.add_argument("texto", help="Texto que se convertirá en voz.")
    parser.add_argument("--model", required=True, help="Ruta al modelo Piper .onnx")
    parser.add_argument("--output", default="voz.wav", help="Nombre del WAV dentro de audio/")
    args = parser.parse_args()

    model = Path(args.model).expanduser()
    if not model.is_file():
        raise SystemExit(f"No existe el modelo de voz: {model}")

    output = make_data_dirs()["audio"] / args.output
    output.parent.mkdir(parents=True, exist_ok=True)

    # La interfaz actual de piper-tts se invoca como módulo Python.
    command = [
        sys.executable, "-m", "piper",
        "-m", str(model),
        "-f", str(output),
        "--", args.texto,
    ]
    try:
        subprocess.run(command, check=True)
    except subprocess.CalledProcessError as exc:
        raise SystemExit(f"Piper no pudo generar el audio (código {exc.returncode}).") from exc

    if not output.is_file() or output.stat().st_size == 0:
        raise SystemExit("Piper terminó, pero no creó un WAV válido.")
    print(f"Audio guardado en USB: {output}")


if __name__ == "__main__":
    main()
