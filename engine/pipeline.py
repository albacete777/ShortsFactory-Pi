"""Pipeline: guion Ollama, imágenes Commons, voz Piper y vídeo FFmpeg."""
import json,re,shutil,subprocess,sys
from pathlib import Path
import requests
from .common import make_data_dirs
from .hardware import main as hardware
from .storage import main as storage
from .visuals import download_all_scenes
ROOT=Path(__file__).resolve().parents[1]
MODEL="es_ES-davefx-medium"
FONT="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

def run(cmd,cwd=None): subprocess.run(cmd,check=True,cwd=cwd)
def slug(s): return re.sub(r"[^a-zA-Z0-9_-]+","_",s).strip("_")[:48] or "short"

def crear_short(tema):
    dirs=make_data_dirs()
    model=dirs["assets"]/"voices"/(MODEL+".onnx")
    if not model.is_file(): raise RuntimeError(f"Falta la voz Piper: {model}. Ejecuta bash scripts/preparar_voz.sh")
    for binary in ("ffmpeg","ffprobe"):
        if not shutil.which(binary): raise RuntimeError(f"No está instalado {binary}.")
    if not Path(FONT).is_file(): raise RuntimeError("Falta DejaVu Sans. Instala fonts-dejavu-core.")
    sys.path.insert(0,str(ROOT/"scripts"))
    from generar_guion import generar_guion,guardar_guion
    print("\n== 1/4 GUION ==")
    guion=generar_guion(tema); json_path=guardar_guion(tema,guion)
    print("\n== 2/4 IMÁGENES ==")
    records=download_all_scenes(guion["escenas"],dirs["assets"])
    work=dirs["tmp"]/"render_short"; work.mkdir(parents=True,exist_ok=True)
    wavs=[]
    print("\n== 3/4 VOZ ==")
    for i,scene in enumerate(guion["escenas"],1):
        wav=work/f"audio_{i:02d}.wav"
        run([sys.executable,"-m","piper","-m",str(model),"-f",str(wav),"--",scene["narracion"]])
        if not wav.is_file() or wav.stat().st_size==0: raise RuntimeError(f"Piper no creó audio para escena {i}.")
        wavs.append(wav)
    print("\n== 4/4 MONTAJE ==")
    parts=[]
    for i,(scene,record,wav) in enumerate(zip(guion["escenas"],records,wavs),1):
        dur=float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","default=nw=1:nk=1",str(wav)],text=True).strip())
        ms=max(1,int(dur*1000)); end=f"00:00:{ms//1000:02d},{ms%1000:03d}"
        srt=work/f"sub_{i:02d}.srt"
        srt.write_text(f"1\n00:00:00,000 --> {end}\n{scene['narracion']}\n",encoding="utf-8")
        part=work/f"parte_{i:02d}.mp4"
        vf=("scale=720:1280:force_original_aspect_ratio=increase,crop=720:1280,"
            f"subtitles={srt.name}:force_style='FontName=DejaVu Sans,FontSize=22,"
            "PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BorderStyle=1,"
            "Outline=3,Shadow=1,Alignment=2,MarginV=90',format=yuv420p")
        run(["ffmpeg","-y","-loop","1","-i",record["local_file"],"-i",str(wav),"-vf",vf,
             "-r","30","-c:v","libx264","-preset","ultrafast","-tune","stillimage",
             "-c:a","aac","-b:a","128k","-shortest","-movflags","+faststart",str(part)],cwd=work)
        parts.append(part)
    listing=work/"concat.txt"
    listing.write_text("".join(f"file '{p.name}'\n" for p in parts),encoding="utf-8")
    output=dirs["videos"]/(slug(guion["titulo"])+".mp4")
    run(["ffmpeg","-y","-f","concat","-safe","0","-i",str(listing),"-c","copy","-movflags","+faststart",str(output)])
    meta={"titulo":guion["titulo"],"descripcion":guion["descripcion"],"hashtags":guion["hashtags"],"guion":str(json_path),"video":str(output),"atribuciones":str(dirs["assets"]/"scenes"/"atribuciones.json")}
    output.with_suffix(".json").write_text(json.dumps(meta,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(f"\nSHORT CREADO: {output}")
    print(f"Metadatos y atribuciones: {output.with_suffix('.json')}")
    return output

def main():
    print("== ShortsFactory-Pi =="); hardware(); storage()
    tema=" ".join(sys.argv[1:]).strip() or input("\n¿Sobre qué tema hacemos el Short? ").strip()
    if not tema: raise SystemExit("No se indicó ningún tema.")
    try: crear_short(tema)
    except (RuntimeError,requests.RequestException,subprocess.CalledProcessError) as exc: raise SystemExit(f"\nNo se pudo completar el Short: {exc}") from exc
if __name__=="__main__": main()
