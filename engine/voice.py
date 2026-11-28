import argparse, shutil, subprocess
from pathlib import Path
from .common import make_data_dirs

def main():
    parser = argparse.ArgumentParser(description="Texto a voz con Piper.")
    parser.add_argument("texto")
    parser.add_argument("--model", required=True, help="Ruta al modelo Piper .onnx")
    parser.add_argument("--output", default="voz.wav")
    args = parser.parse_args()
    piper = shutil.which("piper")
    if not piper: raise SystemExit("No se encuentra Piper. Instálalo para ARM64.")
    model = Path(args.model).expanduser()
    if not model.is_file(): raise SystemExit(f"No existe el modelo: {model}")
    output = make_data_dirs()["audio"] / args.output
    subprocess.run([piper, "--model", str(model), "--output_file", str(output)], input=args.texto, text=True, check=True)
    print(f"Audio guardado en USB: {output}")
if __name__ == "__main__": main()
