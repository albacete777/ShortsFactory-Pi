import argparse, shutil, subprocess
from pathlib import Path
from .common import make_data_dirs

def main():
    parser = argparse.ArgumentParser(description="Renderiza vídeo vertical con FFmpeg.")
    parser.add_argument("--background", required=True, help="Imagen de fondo con derechos de uso.")
    parser.add_argument("--audio", required=True, help="Audio WAV/MP3 de narración.")
    parser.add_argument("--output", default="short.mp4")
    args = parser.parse_args()
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg: raise SystemExit("FFmpeg no está instalado.")
    bg, audio = Path(args.background).expanduser(), Path(args.audio).expanduser()
    if not bg.is_file() or not audio.is_file(): raise SystemExit("No se encuentra el fondo o el audio.")
    output = make_data_dirs()["videos"] / args.output
    cmd = [ffmpeg, "-y", "-loop", "1", "-i", str(bg), "-i", str(audio),
           "-vf", "scale=720:1280:force_original_aspect_ratio=increase,crop=720:1280,format=yuv420p",
           "-r", "30", "-c:v", "libx264", "-preset", "ultrafast", "-tune", "stillimage",
           "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", str(output)]
    subprocess.run(cmd, check=True)
    print(f"Vídeo guardado en USB: {output}")
if __name__ == "__main__": main()
