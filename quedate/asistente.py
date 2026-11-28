"""Asistente para el director o tutor: preguntas en lenguaje natural que Gemini responde
llamando a funciones sobre los datos del colegio (function calling)."""
import pandas as pd

from . import gemini
from .datos import Colegio

_ctx: dict = {}  # colegio y tabla de riesgo actuales (las herramientas los leen de aquí)


def preparar(col: Colegio, riesgo: pd.DataFrame) -> None:
    _ctx["col"], _ctx["riesgo"] = col, riesgo


# ---------- Herramientas ----------

def listar_estudiantes_en_riesgo(seccion: str = "", nivel_minimo: str = "medio") -> dict:
    """Lista los estudiantes en riesgo de dejar el colegio, ordenados del más al menos urgente.

    Args:
        seccion: sección a filtrar, por ejemplo "3A". Vacío = todas.
        nivel_minimo: "alto" o "medio".
    """
    r = _ctx["riesgo"]
    niveles = ["alto"] if nivel_minimo == "alto" else ["alto", "medio"]
    r = r[r["nivel"].isin(niveles)]
    if seccion:
        r = r[r["seccion"].str.upper() == seccion.upper()]
    return {"estudiantes": [{"id": x.id, "nombre": x.nombre, "seccion": x.seccion, "puntaje": int(x.puntaje),
                             "principal_factor": x.factores[0]["texto"] if x.factores else ""}
                            for x in r.itertuples()]}


def ver_estudiante(nombre_o_id: str) -> dict:
    """Devuelve el detalle de un estudiante: puntaje, factores de riesgo, indicadores y observaciones.

    Args:
        nombre_o_id: nombre (o parte) o id como "A012".
    """
    col, r = _ctx["col"], _ctx["riesgo"]
    aid = col.buscar(nombre_o_id)
    if not aid:
        return {"error": f"No encontré a '{nombre_o_id}'"}
    fila = r[r["id"] == aid].iloc[0]
    obs = col.observaciones[col.observaciones["alumno_id"] == aid]
    return {"nombre": fila.nombre, "seccion": fila.seccion, "puntaje": int(fila.puntaje), "nivel": fila.nivel,
            "factores": [f["texto"] for f in fila.factores], "indicadores": fila.indicadores,
            "observaciones": [f"Semana {o.semana}: {o.texto}" for o in obs.itertuples()]}


def resumen_por_seccion() -> dict:
    """Compara las secciones: cuántos estudiantes hay en cada nivel de riesgo y los factores más comunes."""
    r = _ctx["riesgo"]
    out = {}
    for sec, g in r.groupby("seccion"):
        tipos = pd.Series([f["tipo"] for fs in g["factores"] for f in fs]).value_counts().to_dict()
        out[sec] = {"total": len(g), **g["nivel"].value_counts().to_dict(), "factores_por_tipo": tipos}
    return out


def buscar_en_observaciones(palabra: str) -> dict:
    """Busca una palabra en todas las observaciones de tutores y docentes (por ejemplo "mercado" o "recreo").

    Args:
        palabra: texto a buscar.
    """
    col = _ctx["col"]
    o = col.observaciones[col.observaciones["texto"].str.contains(palabra, case=False, regex=False)]
    nombres = col.alumnos.set_index("id")["nombre"]
    return {"resultados": [{"estudiante": nombres[x.alumno_id], "semana": int(x.semana), "texto": x.texto}
                           for x in o.itertuples()]}


HERRAMIENTAS = [listar_estudiantes_en_riesgo, ver_estudiante, resumen_por_seccion, buscar_en_observaciones]

INSTRUCCIONES = """Eres el asistente de Quédate para directores y tutores de un colegio peruano.
Responde SOLO con datos que obtengas llamando a las herramientas; si no hay datos, dilo.
Sé breve y concreto, usa listas cortas. Los factores son señales a confirmar, no diagnósticos."""


def nuevo_chat():
    if not gemini.disponible():
        return None
    from google.genai import types
    return gemini.cliente().chats.create(
        model=gemini.MODELO,
        config=types.GenerateContentConfig(system_instruction=INSTRUCCIONES, tools=HERRAMIENTAS, temperature=0.2))


def preguntar(chat, pregunta: str) -> str:
    if chat is not None:
        import time
        for intento in range(3):
            try:
                return chat.send_message(pregunta).text
            except Exception as e:  # noqa: BLE001
                if not gemini._reintentable(e):
                    break
                time.sleep(2 * (intento + 1))
        return "_(Gemini está saturado; respuesta de respaldo)_\n\n" + _demo(pregunta)
    return _demo(pregunta)


def _demo(pregunta: str) -> str:
    """Sin API key: enruta por palabras clave para mostrar qué herramienta se usaría."""
    p = pregunta.lower()
    if "sección" in p or "seccion" in p or "compar" in p:
        datos = resumen_por_seccion()
        return "_(modo demo · resumen_por_seccion)_\n\n" + "\n".join(
            f"- **{s}**: {d.get('alto', 0)} en riesgo alto, {d.get('medio', 0)} medio, de {d['total']}" for s, d in datos.items())
    for palabra in ["mercado", "recreo", "hermano", "pasaje", "apodo", "casa", "dormido"]:
        if palabra in p:
            res = buscar_en_observaciones(palabra)["resultados"]
            return f"_(modo demo · buscar_en_observaciones('{palabra}'))_\n\n" + (
                "\n".join(f"- {r['estudiante']} (sem. {r['semana']}): {r['texto']}" for r in res) or "Sin resultados.")
    est = listar_estudiantes_en_riesgo(nivel_minimo="alto")["estudiantes"][:5]
    return "_(modo demo · listar_estudiantes_en_riesgo)_\n\n" + "\n".join(
        f"- {e['nombre']} ({e['seccion']}, {e['puntaje']} pts): {e['principal_factor']}" for e in est)
