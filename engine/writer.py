import argparse
import os
import time
import requests
from .common import make_data_dirs
from .hardware import read_ram_gib

PROMPTS = {
    "science": "Escribe un guion original de divulgación científica en español para un Short de 35-50 segundos. Gancho, una idea explicada con rigor y pregunta final. No inventes datos.",
    "stories": "Escribe una microhistoria original en español para un Short de 40-55 segundos, con gancho, tensión y final coherente. No imites historias existentes.",
    "relatable": "Escribe un guion original y cotidiano en español para un Short de 20-35 segundos, con situación reconocible y remate breve. No imites literalmente a creadores."
}
FALLBACK = {
    "science": "¿Sabías que tu cerebro no registra el mundo como una cámara? La percepción combina lo que captan los sentidos con expectativas y experiencias anteriores. Por eso dos personas pueden interpretar una misma escena de forma distinta. La próxima vez que recuerdes algo, pregúntate: ¿qué parte observaste y qué parte completó tu mente?",
    "stories": "Cada noche alguien dejaba una taza de té frente a la puerta del piso vacío. Los vecinos pensaban que era una broma. Una mañana encontraron una nota: «Gracias por no olvidarme». El edificio llevaba años sin hablar del antiguo portero. Aquella tarde, por primera vez, todos dejaron una taza.",
    "relatable": "Dices que vas a mirar el móvil solo un minuto. Abres una notificación, respondes un mensaje y, de repente, estás viendo cómo alguien restaura una silla de 1890. No recuerdas cómo llegaste ahí, pero ahora necesitas saber cómo termina."
}

def generate(fmt):
    ram = read_ram_gib() or 8
    model = os.getenv("OLLAMA_MODEL", "llama3.2:3b" if ram >= 13 else "llama3.2:1b")
    url = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
    try:
        response = requests.post(
            url + "/api/generate",
            json={
                "model": model,
                "prompt": PROMPTS[fmt] + "\nDevuelve solo el texto hablado.",
                "stream": False,
                "options": {"temperature": 0.7, "num_ctx": 2048},
            },
            timeout=240,
        )
        response.raise_for_status()
        result = response.json().get("response", "").strip()
        if not result:
            raise RuntimeError("Ollama devolvió respuesta vacía.")
        return result, model
    except Exception as exc:
        return FALLBACK[fmt] + f"\n\n[CONTINGENCIA: Ollama no disponible: {type(exc).__name__}]", "fallback"

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--format", choices=PROMPTS, default="science")
    args = parser.parse_args()
    dirs = make_data_dirs()
    text, engine = generate(args.format)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    output = dirs["scripts"] / f"{stamp}-{args.format}.txt"
    output.write_text(text + "\n", encoding="utf-8")
    print(f"Guion guardado en USB: {output} (motor: {engine})")

if __name__ == "__main__":
    main()
