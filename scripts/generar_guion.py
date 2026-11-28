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
- Cada punto debe aportar información nueva, concreta y relacionada con el tema.
- Prioriza hechos conocidos y preguntas científicas reales; no inventes descubrimientos.
- Distingue claramente lo observado, lo demostrado y lo que sigue siendo una hipótesis.
- No presentes especulaciones como hechos. Si no estás seguro, omite ese dato.
- Evita afirmaciones absurdas o imposibles y tópicos sin explicación.
- No uses frases de relleno como "En la escena 1", "En la escena final" o "Hoy te presentamos".
- Narración ágil, frases completas, breves y fáciles de pronunciar.
- La narración completa debe tener aproximadamente 85-105 palabras.
- Termina con una pregunta que invite a comentar.

ESCENAS Y COHERENCIA (MUY IMPORTANTE)
- Devuelve exactamente 7 escenas.
- Escena 1: gancho.
- Escenas 2 a 6: un contenido diferente por escena, en el mismo orden en que aparece en la narración.
- Escena 7: cierre con la pregunta final.
- Cada escena debe contener una o dos frases completas. Nunca cortes una frase por la mitad.
- La narración de cada escena debe ser una parte literal y consecutiva de "narracion".
- Al concatenar las siete narraciones de escena, en orden, debe reconstruirse "narracion" sin añadir ni quitar palabras.
- El campo "visual" debe ilustrar exactamente el contenido hablado en ESA escena; no mezcles temas.
- Visuales cinematográficos, verticales 9:16, sin texto incrustado.
- Usa estos tiempos, en segundos: {", ".join(SCENE_TIMES)}.

El campo "gancho" debe coincidir literalmente con el inicio de la primera escena.
El campo "pregunta_final" debe coincidir con la pregunta de la última escena.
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


def dividir_en_oraciones(texto: str) -> list[str]:
    """Divide el texto por finales de oración, sin cortar frases por palabras."""
    texto = re.sub(r"\s+", " ", texto).strip()
    if not texto:
        return []
    partes = re.split(r"(?<=[.!?])\s+", texto)
    return [parte.strip() for parte in partes if parte.strip()]


def repartir_oraciones(texto: str, cantidad: int = 7) -> list[str]:
    """Reparte oraciones completas en bloques equilibrados y consecutivos."""
    oraciones = dividir_en_oraciones(texto)
    if len(oraciones) < cantidad:
        raise ValueError(
            f"La narración completa debe tener al menos {cantidad} frases para "
            "asignar una o más frases completas a cada escena"
        )

    grupos = []
    cursor = 0
    for indice in range(cantidad):
        grupos_restantes = cantidad - indice
        oraciones_restantes = len(oraciones) - cursor
        minimo = 1
        maximo = oraciones_restantes - (grupos_restantes - 1)
        objetivo = sum(len(x.split()) for x in oraciones[cursor:]) / grupos_restantes
        mejor_fin = cursor + minimo
        mejor_diferencia = float("inf")

        for fin in range(cursor + minimo, cursor + maximo + 1):
            palabras = sum(len(x.split()) for x in oraciones[cursor:fin])
            diferencia = abs(palabras - objetivo)
            if diferencia < mejor_diferencia:
                mejor_diferencia = diferencia
                mejor_fin = fin

        grupos.append(" ".join(oraciones[cursor:mejor_fin]))
        cursor = mejor_fin

    return grupos


def normalizar_guion(guion: dict) -> dict:
    """Reconstruye el desglose de escenas a partir de la narración completa."""
    if not isinstance(guion, dict):
        raise ValueError("Ollama no devolvió un objeto JSON")

    escenas = guion.get("escenas")
    if not isinstance(escenas, list) or len(escenas) != 7:
        return guion

    narracion = guion.get("narracion", "")
    if not isinstance(narracion, str) or not narracion.strip():
        raise ValueError("La narración completa está vacía")

    bloques = repartir_oraciones(narracion, 7)
    for indice, (escena, tiempo, bloque) in enumerate(
        zip(escenas, SCENE_TIMES, bloques), start=1
    ):
        if not isinstance(escena, dict):
            raise ValueError(f"La escena {indice} no es un objeto JSON")
        escena["tiempo"] = tiempo
        escena["narracion"] = bloque

    # Mantiene los campos auxiliares alineados con el texto que realmente se narra.
    guion["gancho"] = bloques[0]
    guion["pregunta_final"] = bloques[-1]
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
                "temperature": 0.3,
                "num_ctx": 4096,
                "num_predict": 1600,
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
