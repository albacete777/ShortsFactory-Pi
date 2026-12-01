# ShortsFactory-Pi

Generador local de YouTube Shorts para Raspberry Pi 5 (ARM64). Crea guion con Ollama, busca imágenes en Wikimedia Commons, genera voz española con Piper y monta un MP4 vertical subtitulado con FFmpeg.

## Requisitos
- Raspberry Pi OS 64 bits, Python y entorno `.venv`.
- Pendrive USB montado y configurado en `.env` como `SF_DATA_ROOT`.
- Ollama con `qwen2.5:3b` (o variable `SF_WRITER_MODEL`).
- Piper y voz `es_ES-davefx-medium`: `bash scripts/preparar_voz.sh`.
- FFmpeg con filtro `subtitles` (libass), ffprobe y fuente DejaVu Sans (`fonts-dejavu-core`).

## Crear un Short
Desde la raíz del proyecto:
```bash
source .venv/bin/activate
python -m engine.pipeline
```
Escribe el tema cuando lo solicite. También puedes pasarlo como argumento:
```bash
python -m engine.pipeline "5 misterios sorprendentes del universo"
```
Genera siete escenas, descarga una imagen por escena de Wikimedia Commons, sintetiza siete pistas de voz y monta un vídeo 720x1280 H.264/AAC con subtítulos incrustados. MP4, WAV, guiones, imágenes y atribuciones se guardan en el USB.

## Imágenes y licencias
Se guarda `assets/scenes/atribuciones.json` con título de archivo, URL de origen, autor y licencia cuando Wikimedia proporciona esos datos. Comprueba las condiciones de cada archivo y cumple los requisitos de atribución antes de publicar: no todas las imágenes tienen la misma licencia.

## Lanzador y almacenamiento
`./shortsfactory` configura/inicia Ollama y ejecuta el preflight. Para crear el vídeo, usa `python -m engine.pipeline`. El programa comprueba que `SF_DATA_ROOT` esté en un USB extraíble antes de escribir datos. No formatea el USB ni modifica `/etc/fstab`; no desconectes el dispositivo durante el trabajo.

## Límites
No sube ni programa vídeos en YouTube y no genera imágenes originales: obtiene recursos de Wikimedia Commons. Revisa guion, imágenes, atribuciones y resultado antes de publicar.
