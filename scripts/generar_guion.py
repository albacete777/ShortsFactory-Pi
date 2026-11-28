#!/usr/bin/env python3
"""Genera guiones estructurados para Shorts usando Ollama y guarda todo en el USB."""

import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path

import requests

PROJECT_DIR = Path(__file__).resolve().parents[1]
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

from engine.common import ensure_usb_storage  # noqa: E402

MODEL = os.getenv("SF_WRITER_MODEL", "qwen2.5:3b")
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
SCENE_TIMES = ["0", "3", "9", "15", "21", "27", "34"]


def crear_prompt(tema: str) -> str:
    return f"""
Eres un guionista profesional especializado en YouTube Shorts educativos.
Crea un guion original sobre este tema: {tema}

OBJETIVO
- Vídeo vertical 9:16 de aproximadamente 35-45 segundos.
- Español natural de España.
- Gancho inmediato en los primeros 2 segundos; no saludes.
- Incluye exactamente cinco hechos, misterios o ideas diferentes.
- Cada punto debe aportar información nueva y concreta.
- No inventes datos científicos, históricos ni estadísticos.
- Distingue claramente los hechos demostrados de las hipótesis.
- Si no estás seguro de un dato, omítelo.
- Narración ágil, frases breves y sin relleno.
- La narración completa debe tener aproximadamente 85-105 palabras.
- Termina con una pregunta que invite a comentar.

ESCENAS
- Devuelve exactamente 7 escenas.
- Escena 1: gancho.
- Escenas 2 a 6: los cinco contenidos, uno por escena.
- Escena 7: cierre con la pregunta final.
- Usa estos tiempos, en segundos: {", ".join(SCENE_TIMES)}.
- Cada descripción visual debe representar lo que se narra en esa escena.
- Imágenes cinematográficas, verticales 9:16, sin texto incrustado.

El campo "narracion" debe reunir el texto hablado de todas las escenas en el orden correcto.
El campo "gancho" debe coincidir con la narración de la primera escena.
El campo "pregunta_final" debe aparecer en la narración de la última escena.
Incluye entre 3 y 5 hashtags relevantes, cada uno empezando por #.

Devuelve exclusivamente un objeto JSON válido, sin Markdown ni explicaciones, con esta estructura:
{{
  "titulo": "Título breve y atractivo",
  "gancho": "Frase inicial",
  "narracion": "Narración completa del vídeo",
  "escenas": [
    {{"tiempo": "0", "visual": "Descripción visual", "narracion": "Texto hablado"}},
    {{"tiempo": "3", "visual": "Descripción visual", "narracion": "Texto hablado"}},
    {{"tiempo": "9", "visual": "Descripción visual", "narracion": "Texto hablado"}},
    {{"tiempo": "15", "visual": "Descripción visual", "narracion": "Texto hablado"}},
    {{"tiempo": "21", "visual": "Descripción visual", "narracion": "Texto hablado"}},
    {{"tiempo": "27", "visual": "Descripción visual", "narracion": "Texto hablado"}},
    {{"tiempo": "34", "visual": "Descripción visual", "narracion": "Texto hablado"}}
  ],
  "pregunta_final": "Pregunta para los comentarios",
  "descripcion": "Descripción breve para YouTube",
  "hashtags": ["#Ejemplo1", "#Ejemplo2", "#Ejemplo3"]
}}
""".strip()


def normalizar_guion(guion: dict) -> dict:
    """Repara narraciones de escena omitidas usando la narración completa."""
    if not isinstance(guion, dict):
        raise ValueError("Ollama no devolvió un objeto JSON")

    escenas = guion.get("escenas")
    if not isinstance(escenas, list) or len(escenas) != 7:
        return guion

    # Si todas las escenas tienen narración, respetamos el desglose de Qwen.
    faltan_narraciones = any(
        not isinstance(escena, dict)
        or not isinstance(escena.get("narracion"), str)
        or not escena["narracion"].strip()
        for escena in escenas
    )
    if not faltan_narraciones:
        return guion

    narracion_completa = guion.get("narracion", "")
    if not isinstance(narracion_completa, str) or not narracion_completa.strip():
        # Último recurso: reconstruir desde el gancho, las escenas y la pregunta.
        partes = [guion.get("gancho", "")]
        partes.extend(
            escena.get("narracion", "")
            for escena in escenas
            if isinstance(escena, dict)
        )
        partes.append(guion.get("pregunta_final", ""))
        narracion_completa = " ".join(
            parte.strip() for parte in partes
            if isinstance(parte, str) and parte.strip()
        )

    palabras = narracion_completa.split()
    if len(palabras) < 7:
        raise ValueError(
            "La narración completa es demasiado corta para repartirla entre 7 escenas"
        )

    # Reparte las palabras en siete bloques consecutivos y no vacíos.
    base, resto = divmod(len(palabras), 7)
    cursor = 0
    for indice, escena in enumerate(escenas):
        cantidad = base + (1 if indice < resto else 0)
        escena["narracion"] = " ".join(palabras[cursor:cursor + cantidad])
        cursor += cantidad

    return guion


def validar_guion(guion: dict) -> None:
    campos = ("titulo", "gancho", "narracion", "escenas",
              "pregunta_final", "descripcion", "hashtags")
    for campo in campos:
        if campo not in guion:
            raise ValueError(f"Falta el campo obligatorio: {campo}")

    for campo in ("titulo", "gancho", "narracion", "pregunta_final", "descripcion"):
        if not isinstance(guion[campo], str) or not guion[campo].strip():
            raise ValueError(f"El campo {campo} debe ser texto no vacío")

    escenas = guion["escenas"]
    if not isinstance(escenas, list) or len(escenas) != 7:
        raise ValueError("El guion debe contener exactamente 7 escenas")

    for indice, (escena, tiempo) in enumerate(zip(escenas, SCENE_TIMES), start=1):
        if not isinstance(escena, dict):
            raise ValueError(f"La escena {indice} no es un objeto JSON")
        for campo in ("tiempo", "visual", "narracion"):
            if not isinstance(escena.get(campo), str) or not escena[campo].strip():
                raise ValueError(f"Falta {campo} o está vacío en la escena {indice}")
        if escena["tiempo"] != tiempo:
            raise ValueError(
                f"Tiempo incorrecto en escena {indice}: "
                f"se esperaba {tiempo} y llegó {escena['tiempo']}"
            )

    hashtags = guion["hashtags"]
    if not isinstance(hashtags, list) or not 3 <= len(hashtags) <= 5:
        raise ValueError("Debe incluir entre 3 y 5 hashtags")
    if any(not isinstance(tag, str) or not tag.startswith("#") for tag in hashtags):
        raise ValueError("Todos los hashtags deben ser textos que empiecen por #")


def generar_guion(tema: str) -> dict:
    respuesta = requests.post(
        f"{OLLAMA_URL}/api/generate",
        json={
            "model": MODEL,
            "prompt": crear_prompt(tema),
            "stream": False,
            "format": "json",
            "options": {
                "temperature": 0.4,
                "num_ctx": 4096,
                "num_predict": 1200,
            },
        },
        timeout=600,
    )
    respuesta.raise_for_status()
    contenido = respuesta.json().get("response", "")
    if not contenido.strip():
        raise ValueError("Ollama devolvió una respuesta vacía")
    guion = json.loads(contenido)
    guion = normalizar_guion(guion)
    validar_guion(guion)
    return guion


def guardar_guion(tema: str, guion: dict) -> Path:
    # ensure_usb_storage cancela la operación si el destino no está en un USB extraíble.
    raiz_usb = ensure_usb_storage()
    carpeta = raiz_usb / "guiones"
    carpeta.mkdir(parents=True, exist_ok=True)

    fecha = datetime.now().strftime("%Y%m%d_%H%M%S")
    slug = re.sub(r"[^a-zA-Z0-9_-]", "_", tema.lower()).strip("_")[:35] or "short"
    archivo = carpeta / f"{fecha}_{slug}.json"
    temporal = archivo.with_suffix(".json.tmp")

    temporal.write_text(
        json.dumps(guion, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    temporal.replace(archivo)
    return archivo


def main() -> int:
    tema = " ".join(sys.argv[1:]).strip()
    if not tema:
        tema = input("¿Sobre qué tema hacemos el Short? ").strip()
    if not tema:
        print("Debes introducir un tema.")
        return 1

    try:
        print(f"\nGenerando guion con {MODEL}...\n")
        guion = generar_guion(tema)
        archivo = guardar_guion(tema, guion)
        print(json.dumps(guion, ensure_ascii=False, indent=2))
        print(f"\nGuion guardado en USB: {archivo}")
        return 0
    except requests.RequestException as exc:
        print(f"Error conectando con Ollama ({OLLAMA_URL}): {exc}")
        return 1
    except (ValueError, KeyError, json.JSONDecodeError) as exc:
        print(f"El guion generado no supera la validación: {exc}")
        print("Vuelve a ejecutar el generador para solicitar otro guion.")
        return 1
    except RuntimeError as exc:
        print(f"Almacenamiento USB no disponible: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
