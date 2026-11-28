"""El porqué: Gemini lee los datos y las observaciones, usa la base de conocimiento (RAG)
y devuelve un análisis estructurado (JSON) con causas, evidencias y un plan."""
import json
from typing import Literal, Optional

from pydantic import BaseModel, Field

from . import conocimiento, gemini
from .datos import Colegio

FACTORES = ["Trabajo adolescente", "Problemas familiares o en el hogar", "Bajo rendimiento y repitencia",
            "Convivencia escolar y acoso (bullying)", "Responsabilidades de cuidado en casa",
            "Distancia, transporte y costos", "Embarazo o paternidad adolescente",
            "Desmotivación y falta de proyecto de vida"]


class Causa(BaseModel):
    factor: str = Field(description=f"Uno de: {', '.join(FACTORES)}")
    probabilidad: Literal["alta", "media", "baja"]
    evidencias: list[str] = Field(description="Datos u observaciones concretas que lo sugieren, citadas")
    que_confirmar: str = Field(description="Qué debe preguntar o verificar el tutor, porque es una hipótesis")


class Accion(BaseModel):
    responsable: Literal["Tutor(a)", "Docente", "Dirección", "Psicología", "Familia"]
    accion: str
    cuando: str = Field(description="Ej.: 'lunes', 'esta semana', 'en 15 días'")


class Analisis(BaseModel):
    resumen: str = Field(description="2 frases: qué está pasando con el estudiante, en lenguaje simple")
    causas: list[Causa] = Field(description="De 1 a 3 causas probables, la más probable primero")
    plan_semana: list[Accion] = Field(description="3 a 5 acciones concretas")
    derivacion: Optional[str] = Field(None, description="A quién derivar si corresponde (DEMUNA, SíseVe, psicología, centro de salud), o null")
    alerta_proteccion: bool = Field(description="True si hay indicios de violencia o vulneración de derechos que requieren protocolo inmediato")
    mensaje_familia: str = Field(description="Mensaje de WhatsApp para el apoderado. Su urgencia depende del nivel de riesgo (ver reglas)")


INSTRUCCIONES = """Eres un especialista en tutoría y continuidad educativa de secundaria en el Perú.
Analizas a un estudiante en riesgo de dejar el colegio para que su tutor sepa POR QUÉ y QUÉ HACER esta semana.
Reglas:
- Basa cada causa en evidencias concretas de los datos o de las observaciones. Cítalas.
- Son hipótesis, no diagnósticos: di siempre qué debe confirmar el tutor conversando.
- No inventes datos que no estén en el expediente.
- Usa las orientaciones de la base de conocimiento para el plan.
- Si hay indicios de violencia o maltrato, alerta_proteccion = true y el plan empieza por activar el protocolo.
- Mensaje a la familia (WhatsApp, máximo 5 líneas, firmado por "Tutoría de [grado y sección]"):
  * Riesgo ALTO: urgente pero cálido. Menciona 1 o 2 hechos verificables del colegio (por ejemplo, cuántas faltas o
    tardanzas tuvo en las últimas semanas o que dejó de entregar tareas), pide reunirse en los próximos 2 días con dos
    opciones concretas de día y hora, ofrece una llamada si no puede venir y pide confirmación hoy.
  * Riesgo MEDIO: cordial; menciona un hecho concreto y pide reunirse esta semana.
  * Siempre: no culpar ni alarmar, no mencionar sospechas ni causas sensibles (trabajo, problemas en casa, acoso,
    embarazo, violencia) ni la palabra "deserción"; transmitir que el colegio quiere ayudar.
- Escribe en español peruano sencillo."""


def expediente(col: Colegio, fila: dict) -> dict:
    """Todo lo que se sabe del estudiante, listo para enviarlo al modelo."""
    a = col.alumno(fila["id"])
    obs = col.observaciones[col.observaciones["alumno_id"] == fila["id"]].sort_values("semana")
    return {
        "estudiante": {"nombre": a["nombre"], "grado": a["grado"], "seccion": a["seccion"], "edad": int(a["edad"]),
                       "repitio_grado": a["repitio_grado"], "lengua_materna": a["lengua_materna"],
                       "tiempo_al_colegio_min": int(a["tiempo_al_colegio_min"])},
        "puntaje_riesgo": int(fila["puntaje"]), "nivel": fila["nivel"],
        "factores_detectados": [f["texto"] for f in fila["factores"]],
        "indicadores": fila["indicadores"],
        "observaciones": [f"Semana {r.semana} ({r.autor}): {r.texto}" for r in obs.itertuples()],
    }


def analizar(col: Colegio, fila: dict) -> tuple[Analisis, list[dict]]:
    exp = expediente(col, fila)
    consulta = " ".join(exp["factores_detectados"] + exp["observaciones"])
    fragmentos = conocimiento.buscar(consulta, k=3)
    if not gemini.disponible():
        return _demo(exp, fragmentos), fragmentos

    from google.genai import types
    import datetime
    dias = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
    hoy = datetime.date.today()
    contenido = (f"FECHA DE HOY: {dias[hoy.weekday()]} {hoy.isoformat()}. Propón días hábiles (lunes a viernes) "
                 "a partir de mañana y nombra el día correctamente.\n\n"
                 "EXPEDIENTE DEL ESTUDIANTE:\n" + json.dumps(exp, ensure_ascii=False, indent=1) +
                 "\n\nBASE DE CONOCIMIENTO (orientaciones recuperadas):\n" +
                 "\n\n".join(f["texto"] for f in fragmentos))
    try:
        resp = gemini.generar(contenido, types.GenerateContentConfig(
            system_instruction=INSTRUCCIONES, response_mime_type="application/json",
            response_schema=Analisis, temperature=0.3))
        return (resp.parsed or Analisis.model_validate_json(resp.text)), fragmentos
    except Exception as e:  # Gemini saturado o sin internet: respaldo para que la demo no se caiga
        an = _demo(exp, fragmentos)
        an.resumen = f"(Respaldo: Gemini no respondió · {type(e).__name__}: {str(e)[:140]}) " + an.resumen
        return an, fragmentos


# ---------- Modo demo: misma estructura, armada con reglas simples ----------
_PISTAS = {
    "Trabajo adolescente": ["mercado", "dormid", "cargando", "4 a. m", "trabaj", "parada", "lunes"],
    "Problemas familiares o en el hogar": ["casa", "apoderado", "triste", "mala manera", "pelea", "mudando", "abuela"],
    "Bajo rendimiento y repitencia": ["desaprob", "no entiende", "repetir", "blanco", "no sirvo", "desaprueba", "promedio"],
    "Convivencia escolar y acoso (bullying)": ["solo en el recreo", "ríen", "apodo", "cambiarse de sección", "exposición"],
    "Responsabilidades de cuidado en casa": ["hermano", "cuide", "se encarga de la casa", "inicial"],
    "Distancia, transporte y costos": ["cerro", "huaico", "camina", "pasaje", "lluvia", "min en llegar"],
}


def _demo(exp: dict, fragmentos: list[dict]) -> Analisis:
    textos = exp["observaciones"] + exp["factores_detectados"]
    puntos = {f: [t for t in textos if any(p in t.lower() for p in ps)] for f, ps in _PISTAS.items()}
    ranking = sorted(((len(v), f, v) for f, v in puntos.items() if v), reverse=True)[:2]
    if not ranking:
        ranking = [(1, "Desmotivación y falta de proyecto de vida", exp["factores_detectados"][:2])]
    causas = [Causa(factor=f, probabilidad="alta" if i == 0 else "media", evidencias=ev[:3],
                    que_confirmar="Conversar a solas con el estudiante para confirmarlo.")
              for i, (_, f, ev) in enumerate(ranking)]
    nombre = exp["estudiante"]["nombre"].split()[0]
    return Analisis(
        resumen=f"{nombre} muestra {len(exp['factores_detectados'])} señales de alerta. "
                f"La causa más probable es: {causas[0].factor.lower()}.",
        causas=causas,
        plan_semana=[Accion(responsable="Tutor(a)", accion=f"Conversación a solas con {nombre}", cuando="lunes"),
                     Accion(responsable="Familia", accion="Reunión con el apoderado", cuando="esta semana"),
                     Accion(responsable="Docente", accion="Flexibilizar plazos de tareas por dos semanas", cuando="esta semana")],
        derivacion=None, alerta_proteccion=False,
        mensaje_familia=f"Buenas tardes, le saluda el tutor de {nombre}. Nos gustaría conversar con usted "
                        f"esta semana para ver cómo podemos apoyarlo juntos. ¿Qué día le queda mejor? Gracias.")
