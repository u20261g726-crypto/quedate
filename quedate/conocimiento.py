"""RAG: recupera los fragmentos de la base de conocimiento más útiles para un caso."""
import math
import re
from functools import lru_cache
from pathlib import Path

from . import gemini

ARCHIVO = Path(__file__).resolve().parent.parent / "data" / "conocimiento.md"


@lru_cache
def fragmentos() -> list[dict]:
    texto = ARCHIVO.read_text(encoding="utf-8")
    partes = re.split(r"^## ", texto, flags=re.M)[1:]
    return [{"titulo": p.splitlines()[0].strip(), "texto": "## " + p.strip()} for p in partes]


def _coseno(a, b):
    num = sum(x * y for x, y in zip(a, b))
    return num / (math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b)) + 1e-9)


def _embed(textos: list[str], tarea: str) -> list[list[float]]:
    from google.genai import types
    r = gemini.cliente().models.embed_content(model=gemini.MODELO_EMBEDDINGS, contents=textos,
                                             config=types.EmbedContentConfig(task_type=tarea))
    return [e.values for e in r.embeddings]


@lru_cache
def _vectores_base() -> tuple:
    return tuple(tuple(v) for v in _embed([f["texto"] for f in fragmentos()], "RETRIEVAL_DOCUMENT"))


def _palabras(t: str) -> set:
    return {w for w in re.findall(r"[a-záéíóúñ]{4,}", t.lower())}


def buscar(consulta: str, k: int = 3) -> list[dict]:
    """Devuelve los k fragmentos más parecidos a la consulta (embeddings o, sin API, palabras en común)."""
    frs = fragmentos()
    if gemini.disponible():
        try:
            q = _embed([consulta], "RETRIEVAL_QUERY")[0]
            puntajes = [_coseno(q, v) for v in _vectores_base()]
        except Exception:
            puntajes = None
    else:
        puntajes = None
    if puntajes is None:
        pq = _palabras(consulta)
        puntajes = [len(pq & _palabras(f["texto"])) for f in frs]
    orden = sorted(range(len(frs)), key=lambda i: puntajes[i], reverse=True)[:k]
    return [frs[i] for i in orden]
