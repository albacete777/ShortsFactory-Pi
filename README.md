# ShortsFactory-Pi

MVP ARM64 para Raspberry Pi 5. Detecta RAM, exige almacenamiento USB externo y ofrece módulos iniciales de guiones, voz y renderizado vertical.

> Estado: MVP inicial. Aún no publica automáticamente en YouTube. Ollama, Piper y FFmpeg tienen que estar instalados/configurados para usar todos los módulos.

## Almacenamiento seguro

- microSD: Raspberry Pi OS, Git y código del proyecto.
- Pendrive USB: guiones, audio, vídeos, recursos, temporales y modelos de Ollama bajo `ShortsFactory-Pi-data/`.
- El instalador no formatea ni particiona el pendrive.
- El motor cancela las operaciones si no puede verificar el montaje USB.
- Los vídeos y archivos generados no se guardan en el repositorio.

**Importante:** el sistema operativo seguirá escribiendo sus propios registros y cachés en la microSD. Este proyecto evita usarla para los datos de producción. No desconectes el USB mientras Ollama o el proyecto estén trabajando.

## Requisitos

- Raspberry Pi 5 con Raspberry Pi OS de 64 bits (`aarch64`).
- Pendrive USB conectado, montado y con permisos de escritura.
- Recomendación: 32 GB libres o más.
- Ollama instalado para generar guiones con el modelo local. El lanzador puede omitir Ollama si no está instalado.

## Instalación

```bash
git clone https://github.com/albacete777/ShortsFactory-Pi.git
cd ShortsFactory-Pi
chmod +x install.sh
./install.sh
```

El instalador pedirá el punto de montaje del pendrive, por ejemplo `/media/pi/MI_USB`. No lo formatea. Crea el entorno Python y guarda la ruta de datos en `.env`.

## Inicio automático con un comando

Después de la instalación, inicia ShortsFactory-Pi así:

```bash
chmod +x shortsfactory
./shortsfactory
```

El lanzador realiza estas tareas en orden:

1. Comprueba que la carpeta de datos está realmente montada en un dispositivo USB extraíble.
2. Comprueba que el usuario del servicio Ollama puede escribir en la carpeta de modelos del USB.
3. Crea un archivo independiente de configuración de systemd para que Ollama espere al montaje del USB y use esa carpeta para sus modelos. No sobrescribe otros archivos de configuración de Ollama.
4. Habilita y reinicia el servicio Ollama, y espera a que responda su API local.
5. Ejecuta `start.sh`, que realiza las comprobaciones previas del hardware y del almacenamiento.

Si el pendrive no está conectado o montado, el lanzador se detiene antes de iniciar Ollama. Si vuelves a conectar un USB que se había desconectado, ejecuta de nuevo `./shortsfactory`.

**Nota:** el inicio actual ejecuta las comprobaciones previas del proyecto; todavía no genera por sí solo un vídeo terminado ni publica en YouTube.

## Configuración editable del lanzador

Edita este archivo con cualquier editor de texto:

```bash
nano config/launcher.conf
```

Parámetros disponibles:

| Parámetro | Función |
|---|---|
| `OLLAMA_SERVICE` | Nombre del servicio systemd de Ollama. |
| `OLLAMA_MODELS_SUBDIR` | Carpeta de modelos dentro de `SF_DATA_ROOT`. |
| `OLLAMA_AUTOCONFIGURE` | `1` configura e inicia Ollama; `0` omite esa parte. |
| `OLLAMA_START_TIMEOUT` | Tiempo máximo de espera de la API, en segundos. |
| `OLLAMA_URL` | Dirección de la API local de Ollama. |
| `RUN_PREFLIGHT` | `1` ejecuta las comprobaciones del proyecto al terminar; `0` solo prepara e inicia Ollama. |

La ruta raíz de los datos se configura durante la instalación y se guarda en `.env` como `SF_DATA_ROOT`. No hace falta duplicarla en `launcher.conf`.

El lanzador requiere permisos de administrador para configurar systemd. Si el usuario `ollama` no tiene permisos de escritura en el USB, muestra un error y no cambia los permisos del dispositivo automáticamente: ajusta el montaje del USB para permitir escritura al usuario o grupo del servicio Ollama.

## Uso manual de módulos

También puedes ejecutar los módulos por separado:

```bash
source .venv/bin/activate
python -m engine.hardware
python -m engine.storage
python -m engine.pipeline
python -m engine.writer --format science
python scripts/generar_guion.py
```

## Módulos

- `engine.hardware`: arquitectura, modelo Raspberry Pi, RAM y perfil 8/16 GB.
- `engine.storage`: verificación del USB y creación de directorios.
- `engine.writer`: guiones en español con Ollama; plantilla de contingencia si Ollama no responde.
- `engine.voice`: síntesis local mediante Piper.
- `engine.renderer`: vídeo vertical a partir de imagen fija y audio mediante FFmpeg.
- `engine.pipeline`: comprobación previa del entorno.

## Ollama y modelos

El instalador no descarga modelos de IA. Instala Ollama siguiendo su documentación oficial y descarga el modelo que quieras utilizar. Al ejecutar `./shortsfactory`, el lanzador configura el servicio para guardar los modelos en `$SF_DATA_ROOT/ollama` (o en la subcarpeta indicada en `config/launcher.conf`).

Para que Ollama pueda arrancar también durante el inicio del sistema, el pendrive debe estar configurado para montarse automáticamente, por ejemplo mediante una entrada UUID en `/etc/fstab`. El lanzador no modifica `/etc/fstab`, no formatea el USB y no cambia sus opciones de montaje.

Si el USB se conecta después de haber arrancado la Raspberry Pi, ejecuta `./shortsfactory` para volver a iniciar Ollama una vez montado.

## Límites

- No formatea automáticamente el USB ni modifica `/etc/fstab`.
- No publica ni programa subidas a YouTube.
- No descarga modelos pesados automáticamente.
- No incluye credenciales OAuth.
- Revisa exactitud, licencias y originalidad antes de publicar. No se garantiza monetización ni cumplimiento automático de políticas de YouTube.
