"""Cliente de Gemini. Si no hay API key, la app funciona en modo demo."""
import os

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

MODELO = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
# Modelos de respaldo si el principal está saturado (error 503) o no existe
MODELOS = [m.strip() for m in os.getenv("GEMINI_MODELS", MODELO).split(",") if m.strip()]
MODELO_EMBEDDINGS = os.getenv("GEMINI_EMBED_MODEL", "gemini-embedding-001")
_client = None


def disponible() -> bool:
    return bool(os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY"))


def cliente():
    global _client
    if _client is None:
        from google import genai
        _client = genai.Client()  # lee GEMINI_API_KEY del entorno
    return _client


def _reintentable(e: Exception) -> bool:
    t = str(e)
    return any(c in t for c in ("503", "UNAVAILABLE", "429", "RESOURCE_EXHAUSTED", "404", "NOT_FOUND", "500", "overloaded"))


def generar(contents, config=None):
    """generate_content con reintentos: prueba cada modelo de MODELOS hasta 2 veces."""
    import time
    ultimo = None
    for modelo in MODELOS:
        for intento in range(2):
            try:
                return cliente().models.generate_content(model=modelo, contents=contents, config=config)
            except Exception as e:  # noqa: BLE001
                if not _reintentable(e):
                    raise
                ultimo = e
                time.sleep(1.5 * (intento + 1))
    raise ultimo
