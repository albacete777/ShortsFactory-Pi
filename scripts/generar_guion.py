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

GUION_SCHEMA = {
    "type": "object",
    "properties": {
        "titulo": {"type": "string"},
        "gancho": {"type": "string"},
        "narracion": {"type": "string"},
        "escenas": {
            "type": "array",
            "minItems": 7,
            "maxItems": 7,
            "items": {
                "type": "object",
                "properties": {
                    "tiempo": {"type": "string", "enum": SCENE_TIMES},
                    "visual": {"type": "string"},
                    "narracion": {"type": "string"}
                },
                "required": ["tiempo", "visual", "narracion"],
                "additionalProperties": False
            }
        },
        "pregunta_final": {"type": "string"},
        "descripcion": {"type": "string"},
        "hashtags": {
            "type": "array",
            "minItems": 3,
            "maxItems": 5,
            "items": {"type": "string"}
        }
    },
    "required": [
        "titulo", "gancho", "narracion", "escenas",
        "pregunta_final", "descripcion", "hashtags"
    ],
    "additionalProperties": False
}


def crear_prompt(tema: str) -> str:
    # Para este tema concreto damos al modelo una escaleta científica verificada
    # para evitar que un modelo pequeño invente cinco variantes de la misma idea.
    if re.search(r"universo|cosmos|espacio", tema, re.IGNORECASE):
        enfoque = """
ESCALERA EDITORIAL OBLIGATORIA PARA LAS CINCO ESCENAS CENTRALES:
1. Materia oscura: observamos sus efectos gravitatorios en galaxias, pero no sabemos qué la compone.
2. Energía oscura: la expansión del universo se acelera; aún no sabemos qué causa esa aceleración.
3. Asimetría materia-antimateria: el universo observable contiene mucha más materia que antimateria; no entendemos del todo por qué.
4. Tensión de Hubble: distintos métodos para medir la expansión actual dan resultados incompatibles; su origen sigue en estudio.
5. Ráfagas rápidas de radio: detectamos pulsos de radio brevísimos y muy energéticos; conocemos algunos posibles orígenes, pero no explicamos todos los casos.
Cada escena central debe tratar SOLO el punto que le corresponde. No sustituyas estos cinco temas por agujeros negros, estrellas o preguntas genéricas.
"""
    else:
        enfoque = """
Elige cinco fenómenos realmente distintos y específicos del tema. Antes de redactar, asigna mentalmente un fenómeno único a cada escena central. No repitas el mismo objeto, causa o pregunta en escenas diferentes.
"""
    return f"""
Eres un guionista y director creativo especializado en YouTube Shorts de divulgación científica.
Crea un Short sobre: {tema}

{enfoque}

REGLAS DE CONTENIDO
- Español natural de España, tono curioso y directo. Sin saludos ni introducciones largas.
- Duración aproximada: 35-45 segundos; objetivo estricto de 85-105 palabras habladas en total. La brevedad tiene prioridad sobre los adornos.
- Incluye exactamente cinco misterios, preguntas o fenómenos DIFERENTES y concretos.
- Si el tema es el universo, elige cinco cuestiones científicas reales que sigan investigándose.
- No uses afirmaciones vagas como "las estrellas son más brillantes de lo esperado".
- No inventes nombres, cifras, descubrimientos ni explicaciones.
- Diferencia lo observado de las hipótesis y deja claro qué se desconoce.
- Cada misterio debe explicar brevemente qué se sabe y qué pregunta sigue sin respuesta.
- Las cinco escenas centrales deben ser claramente distintas: no repitas una pregunta con otras palabras.
- Prohibido usar el mismo fenómeno en dos escenas centrales.
- No uses fórmulas vacías como "sabemos que hay objetos" o "¿qué pasa cuando...?".
- Explica un dato concreto y la incógnita real en cada escena.
- No incluyas frases de relleno ni expresiones como "en la escena 2".
- En los visuales, PROHIBIDO texto, letras, subtítulos, rótulos, carteles o interfaces; describe solo elementos visuales.
- Usa frases cortas, naturales y fáciles de narrar.

ESTRUCTURA OBLIGATORIA
- Devuelve exactamente 7 escenas con los tiempos indicados.
- Escena 1 (0 s): gancho breve que despierte curiosidad, sin contar todavía los cinco puntos.
- Escenas 2 a 6 (3, 9, 15, 21 y 27 s): un misterio distinto por escena. Cada una debe explicar ese misterio y nada de los otros.
- Escena 7 (34 s): cierre y pregunta breve para comentarios.
- Para CADA escena, escribe primero su narración y crea después un visual que represente literalmente esa narración.
- El visual de una escena NO puede ilustrar el contenido de otra. Ejemplo: si la narración habla de agujeros negros, el visual debe mostrar un agujero negro, no una galaxia o un asteroide.
- Describe imágenes cinematográficas verticales 9:16, sin letras, rótulos ni texto incrustado.
- Cada escena debe tener una o dos frases completas. No cortes frases entre escenas.
- PRESUPUESTO OBLIGATORIO DE PALABRAS HABLADAS: escena 1, 8-10 palabras; cada una de las escenas 2 a 6, 14-16 palabras; escena 7, 8-10 palabras. Total previsto: 86-100 palabras.
- Cuenta las palabras de cada escena antes de responder. Si una escena supera su límite, reescríbela más corta. No añadas explicaciones ni detalles secundarios.
- No añadas números de escena a la narración.

IMPORTANTE SOBRE LA NARRACIÓN
- No redactes una narración general para después repartirla.
- La fuente principal son las siete escenas: escribe cada bloque de narración junto a su visual.
- El programa unirá los siete campos "narracion" de las escenas, en orden, para crear la narración completa. No repitas la narración completa en el campo superior: déjalo como cadena vacía.
- El gancho debe coincidir con el texto de la escena 1.
- La pregunta_final debe ser la pregunta de la escena 7.

Devuelve exclusivamente JSON válido, sin Markdown ni explicaciones, con esta estructura:
{{
  "titulo": "Título breve y atractivo",
  "gancho": "Texto hablado de la escena 1",
  "narracion": "",
  "escenas": [
    {{"tiempo": "0", "visual": "Visual exclusivo del gancho", "narracion": "Gancho"}},
    {{"tiempo": "3", "visual": "Visual del misterio 1", "narracion": "Misterio 1 explicado"}},
    {{"tiempo": "9", "visual": "Visual del misterio 2", "narracion": "Misterio 2 explicado"}},
    {{"tiempo": "15", "visual": "Visual del misterio 3", "narracion": "Misterio 3 explicado"}},
    {{"tiempo": "21", "visual": "Visual del misterio 4", "narracion": "Misterio 4 explicado"}},
    {{"tiempo": "27", "visual": "Visual del misterio 5", "narracion": "Misterio 5 explicado"}},
    {{"tiempo": "34", "visual": "Visual del cierre", "narracion": "Pregunta final para comentarios"}}
  ],
  "pregunta_final": "Pregunta de la escena 7",
  "descripcion": "Descripción breve para YouTube",
  "hashtags": ["#Ejemplo1", "#Ejemplo2", "#Ejemplo3"]
}}
""".strip()


def normalizar_guion(guion: dict) -> dict:
    """Construye la narración completa desde los bloques de escena."""
    if not isinstance(guion, dict):
        raise ValueError("Ollama no devolvió un objeto JSON")

    escenas = guion.get("escenas")
    if not isinstance(escenas, list) or len(escenas) != 7:
        raise ValueError("El guion debe contener exactamente 7 escenas")

    narraciones = []
    for indice, (escena, tiempo) in enumerate(
        zip(escenas, SCENE_TIMES), start=1
    ):
        if not isinstance(escena, dict):
            raise ValueError(f"La escena {indice} no es un objeto JSON")
        texto = escena.get("narracion")
        if not isinstance(texto, str) or not texto.strip():
            raise ValueError(f"Falta narración en la escena {indice}")
        visual = escena.get("visual")
        if not isinstance(visual, str) or not visual.strip():
            raise ValueError(f"Falta descripción visual en la escena {indice}")
        escena["tiempo"] = tiempo
        escena["narracion"] = re.sub(r"\s+", " ", texto).strip()
        narraciones.append(escena["narracion"])

    guion["narracion"] = " ".join(narraciones)
    guion["gancho"] = escenas[0]["narracion"]
    guion["pregunta_final"] = escenas[6]["narracion"]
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
        if escena["tiempo"] != tiempo:
            raise ValueError(
                f"Tiempo incorrecto en escena {indice}: "
                f"se esperaba {tiempo} y llegó {escena['tiempo']}"
            )
        if not escena["visual"].strip() or not escena["narracion"].strip():
            raise ValueError(f"La escena {indice} tiene campos vacíos")

    narracion_escenas = " ".join(escena["narracion"] for escena in escenas)
    if guion["narracion"] != narracion_escenas:
        raise ValueError("La narración completa no coincide con la unión de las escenas")
    if guion["gancho"] != escenas[0]["narracion"]:
        raise ValueError("El gancho no coincide con la escena 1")
    if guion["pregunta_final"] != escenas[6]["narracion"]:
        raise ValueError("La pregunta final no coincide con la escena 7")

    palabras = len(guion["narracion"].split())
    if not 70 <= palabras <= 115:
        raise ValueError(
            f"La narración tiene {palabras} palabras; se esperaban entre 70 y 115"
        )

    hashtags = guion["hashtags"]
    if not isinstance(hashtags, list) or not 3 <= len(hashtags) <= 5:
        raise ValueError("Debe incluir entre 3 y 5 hashtags")
    if any(not isinstance(tag, str) or not tag.startswith("#") for tag in hashtags):
        raise ValueError("Todos los hashtags deben ser textos que empiecen por #")


def _consultar_ollama(prompt: str) -> dict:
    """Solicita a Ollama un JSON que cumpla el esquema del guion."""
    respuesta = requests.post(
        f"{OLLAMA_URL}/api/generate",
        json={
            "model": MODEL,
            "prompt": prompt,
            "stream": False,
            "format": GUION_SCHEMA,
            "options": {
                "temperature": 0.2,
                "num_ctx": 4096,
                "num_predict": 1800,
            },
        },
        timeout=600,
    )
    respuesta.raise_for_status()
    contenido = respuesta.json().get("response", "")
    if not contenido.strip():
        raise ValueError("Ollama devolvió una respuesta vacía")
    return normalizar_guion(json.loads(contenido))


def generar_guion(tema: str) -> dict:
    """Genera el guion y hace una segunda pasada si excede el límite hablado."""
    guion = _consultar_ollama(crear_prompt(tema))
    palabras = len(guion["narracion"].split())

    # Los modelos pequeños no siempre obedecen el presupuesto de palabras.
    # En vez de rechazar el trabajo o cortar frases mecánicamente, pedimos
    # una reescritura completa y breve conservando las siete escenas.
    if palabras > 115:
        prompt_breve = f"""
Reescribe el siguiente guion para un YouTube Short. La versión recibida tiene
{palabras} palabras habladas y debe quedar entre 85 y 105 palabras en total.

REGLAS INNEGOCIABLES:
- Devuelve exactamente las mismas 7 escenas y los tiempos 0, 3, 9, 15, 21, 27 y 34.
- Conserva los cinco misterios distintos, uno en cada escena de la 2 a la 6.
- No elimines ningún misterio ni inventes datos.
- Mantén en cada escena la idea científica esencial: qué observamos y qué sigue sin saberse.
- Reescribe con frases completas y naturales; no cortes frases ni elimines palabras sueltas.
- Presupuesto por escena: escena 1, máximo 10 palabras; escenas 2 a 6, máximo 15 palabras cada una; escena 7, máximo 10 palabras.
- La suma de las siete narraciones debe quedar entre 85 y 105 palabras.
- Conserva los visuales si siguen representando literalmente la narración; si hace falta, ajústalos sin incluir texto, letras, subtítulos ni rótulos.
- El campo superior "narracion" debe quedar vacío. "gancho" debe coincidir con la escena 1 y "pregunta_final" con la escena 7.
- No añadas explicaciones ni comentarios. Devuelve solo JSON válido conforme al esquema.

GUION QUE DEBES REESCRIBIR:
${JSON.stringify(guion, null, 2)}
""".strip()
        guion = _consultar_ollama(prompt_breve)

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
