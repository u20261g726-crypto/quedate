"""Puntaje de riesgo transparente: cada punto tiene una razón que el docente puede verificar."""
import pandas as pd

from .datos import Colegio

VENTANA = 4  # semanas recientes vs. primeras semanas


def _factores_alumno(sem: pd.DataFrame, notas: pd.DataFrame, a: pd.Series) -> tuple[int, list[dict], dict]:
    sem = sem.sort_values("semana")
    ini, rec = sem.head(VENTANA), sem.tail(VENTANA)
    asis_ini = ini["dias_asistidos"].sum() / ini["dias_lectivos"].sum()
    asis_rec = rec["dias_asistidos"].sum() / rec["dias_lectivos"].sum()
    ind = {
        "asistencia_inicial": round(asis_ini * 100), "asistencia_reciente": round(asis_rec * 100),
        "faltas_lunes_recientes": int(rec["falto_lunes"].sum()),
        "tardanzas_inicial": round(ini["tardanzas"].mean(), 1), "tardanzas_reciente": round(rec["tardanzas"].mean(), 1),
        "tareas_inicial": round(ini["tareas_entregadas_pct"].mean()), "tareas_reciente": round(rec["tareas_entregadas_pct"].mean()),
        "participacion_inicial": round(ini["participacion_1a5"].mean(), 1), "participacion_reciente": round(rec["participacion_1a5"].mean(), 1),
        "incidencias_recientes": int(rec["incidencias_conducta"].sum()),
    }
    por_bim = notas.groupby("bimestre")["nota"].mean()
    ultimo = notas[notas["bimestre"] == notas["bimestre"].max()]
    ind["promedio_primer_bimestre"] = round(por_bim.iloc[0], 1)
    ind["promedio_ultimo_bimestre"] = round(por_bim.iloc[-1], 1)
    ind["cursos_desaprobados"] = ultimo.loc[ultimo["nota"] < 11, "curso"].tolist()

    f = []  # (puntos, tipo, texto)
    if asis_rec < 0.70:
        f.append((30, "asistencia", f"Asistencia reciente muy baja: {ind['asistencia_reciente']}%"))
    elif asis_rec < 0.85:
        f.append((20, "asistencia", f"Asistencia reciente baja: {ind['asistencia_reciente']}%"))
    if asis_ini - asis_rec >= 0.10:
        f.append((15, "asistencia", f"La asistencia cayó de {ind['asistencia_inicial']}% a {ind['asistencia_reciente']}%"))
    if ind["faltas_lunes_recientes"] >= 2:
        f.append((8, "asistencia", f"Faltó {ind['faltas_lunes_recientes']} lunes en las últimas {VENTANA} semanas"))
    if ind["tardanzas_reciente"] - ind["tardanzas_inicial"] >= 1:
        f.append((8, "comportamiento", f"Tardanzas subieron de {ind['tardanzas_inicial']} a {ind['tardanzas_reciente']} por semana"))
    if ind["tareas_inicial"] - ind["tareas_reciente"] >= 20:
        f.append((10, "comportamiento", f"Entrega de tareas bajó de {ind['tareas_inicial']}% a {ind['tareas_reciente']}%"))
    if ind["participacion_inicial"] - ind["participacion_reciente"] >= 1:
        f.append((8, "comportamiento", f"Participación bajó de {ind['participacion_inicial']} a {ind['participacion_reciente']} (escala 1-5)"))
    if ind["incidencias_recientes"] >= 2:
        f.append((8, "comportamiento", f"{ind['incidencias_recientes']} incidencias de conducta en las últimas {VENTANA} semanas"))
    if ind["promedio_primer_bimestre"] - ind["promedio_ultimo_bimestre"] >= 2:
        f.append((10, "académico", f"Promedio bajó de {ind['promedio_primer_bimestre']} a {ind['promedio_ultimo_bimestre']}"))
    n = len(ind["cursos_desaprobados"])
    if n:
        f.append((12 if n >= 2 else 6, "académico", f"Desaprueba {n} curso(s): {', '.join(ind['cursos_desaprobados'])}"))
    if str(a["repitio_grado"]).lower().startswith("s"):
        f.append((6, "contexto", "Repitió de grado"))
    if int(a["edad"]) >= 16:
        f.append((4, "contexto", f"Extraedad para el grado ({a['edad']} años)"))
    if int(a["tiempo_al_colegio_min"]) >= 45:
        f.append((4, "contexto", f"Demora {a['tiempo_al_colegio_min']} min en llegar al colegio"))

    puntaje = min(100, sum(p for p, _, _ in f))
    factores = [{"puntos": p, "tipo": t, "texto": x} for p, t, x in sorted(f, reverse=True)]
    return puntaje, factores, ind


def nivel(puntaje: int) -> str:
    return "alto" if puntaje >= 50 else "medio" if puntaje >= 25 else "bajo"


def calcular(col: Colegio) -> pd.DataFrame:
    filas = []
    for _, a in col.alumnos.iterrows():
        sem = col.semanal[col.semanal["alumno_id"] == a["id"]]
        notas = col.notas[col.notas["alumno_id"] == a["id"]]
        if sem.empty or notas.empty:
            continue
        p, factores, ind = _factores_alumno(sem, notas, a)
        filas.append({"id": a["id"], "nombre": a["nombre"], "seccion": a["seccion"], "puntaje": p,
                      "nivel": nivel(p), "factores": factores, "indicadores": ind,
                      "n_observaciones": int((col.observaciones["alumno_id"] == a["id"]).sum())})
    return pd.DataFrame(filas).sort_values("puntaje", ascending=False).reset_index(drop=True)
