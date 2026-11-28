# ShortsFactory-Pi

MVP ARM64 para Raspberry Pi 5. Detecta RAM, exige almacenamiento USB externo y ofrece módulos iniciales de guiones, voz y renderizado vertical.

> Estado: MVP inicial. Aún no publica automáticamente en YouTube. Ollama, Piper y FFmpeg tienen que estar instalados/configurados para usar todos los módulos.

## Almacenamiento seguro

- microSD: Raspberry Pi OS, Git y código del proyecto.
- Pendrive USB: guiones, audio, vídeos, recursos y temporales bajo `ShortsFactory-Pi-data/`.
- El instalador no formatea ni particiona el pendrive.
- El motor cancela las operaciones si no puede verificar el montaje USB.
- Los vídeos y archivos generados no se guardan en el repositorio.

**Importante:** el sistema operativo seguirá escribiendo sus propios registros y cachés en la microSD. Este proyecto evita usarla para los datos de producción.

## Requisitos

- Raspberry Pi 5 con Raspberry Pi OS de 64 bits (`aarch64`).
- Pendrive USB conectado, montado y con permisos de escritura.
- Recomendación: 32 GB libres o más.

## Instalación

```bash
git clone https://github.com/albacete777/ShortsFactory-Pi.git
cd ShortsFactory-Pi
chmod +x install.sh
./install.sh
```

El instalador pedirá el punto de montaje del pendrive, por ejemplo `/media/pi/MI_USB`. No lo formatea.

Después:

```bash
source .venv/bin/activate
python -m engine.hardware
python -m engine.storage
python -m engine.pipeline
python -m engine.writer --format science
```

## Módulos

- `engine.hardware`: arquitectura, modelo Raspberry Pi, RAM y perfil 8/16 GB.
- `engine.storage`: verificación del USB y creación de directorios.
- `engine.writer`: guiones en español con Ollama; plantilla de contingencia si Ollama no responde.
- `engine.voice`: síntesis local mediante Piper.
- `engine.renderer`: vídeo vertical a partir de imagen fija y audio mediante FFmpeg.
- `engine.pipeline`: comprobación previa del entorno.

## Ollama y modelos

El instalador no descarga modelos de IA. Si instalas Ollama, configura su servicio para guardar los modelos en el pendrive mediante la variable `OLLAMA_MODELS`; de lo contrario, por defecto podrían ocupar espacio en la microSD. Consulta la documentación de Ollama y crea un override de systemd apuntando a una carpeta del USB.

## Límites

- No formatea automáticamente el USB.
- No publica ni programa subidas a YouTube.
- No descarga modelos pesados automáticamente.
- No incluye credenciales OAuth.
- Revisa exactitud, licencias y originalidad antes de publicar. No se garantiza monetización ni cumplimiento automático de políticas de YouTube.
