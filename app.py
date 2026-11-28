"""Quédate: alerta temprana de deserción escolar que explica el porqué.

Ejecutar:  streamlit run app.py
"""
import urllib.parse

import pandas as pd
import streamlit as st

from quedate import analisis, asistente, datos, estilo, gemini, riesgo

st.set_page_config(page_title="Quédate", page_icon="🎒", layout="wide")
estilo.aplicar()
COLOR = {"alto": "🔴", "medio": "🟡", "bajo": "🟢"}
NIVEL = {"alto": "Alto", "medio": "Medio", "bajo": "Bajo"}

# ------------------------------------------------------------------ Datos
with st.sidebar:
    st.markdown('<div class="q-marca">Quédate</div><div class="q-lema">Alerta temprana de deserción que explica el porqué.</div>', unsafe_allow_html=True)
    vista = st.radio("Vista", ["Tablero", "Estudiante", "Asistente"])
    with st.expander("Usar mis propios datos (CSV)"):
        subidos = {n: st.file_uploader(f"{n}.csv", type="csv", key=f"up_{n}") for n in datos.COLUMNAS}
    if not gemini.disponible():
        st.info("Modo demo: no hay GEMINI_API_KEY, se usan respuestas de ejemplo.")


@st.cache_data(show_spinner=False)
def _cargar(claves: tuple):
    archivos = {n: f for n, f in subidos.items() if f is not None}
    col = datos.cargar(archivos)
    return col, riesgo.calcular(col)


try:
    col, tabla = _cargar(tuple((n, f.file_id if f else None) for n, f in subidos.items()))
except ValueError as e:
    st.error(str(e))
    st.stop()
asistente.preparar(col, tabla)

# ------------------------------------------------------------------ Tablero
if vista == "Tablero":
    estilo.encabezado("¿Quién necesita apoyo esta semana?",
                      "Estudiantes ordenados por riesgo de dejar el colegio, según asistencia, comportamiento, notas y contexto.")
    secciones = ["Todas"] + sorted(tabla["seccion"].unique())
    sec = st.selectbox("Sección", secciones)
    t = tabla if sec == "Todas" else tabla[tabla["seccion"] == sec]

    estilo.cifras([(str(int((t["nivel"] == "alto").sum())), "en riesgo alto", "alto"),
                   (str(int((t["nivel"] == "medio").sum())), "en riesgo medio", ""),
                   (str(len(t)), "estudiantes en total", "")])

    vista_t = pd.DataFrame({
        "Riesgo": t["nivel"].map(lambda n: f"{COLOR[n]} {NIVEL[n]}"), "Estudiante": t["nombre"], "Sección": t["seccion"], "Puntaje": t["puntaje"],
        "Señal principal": t["factores"].map(lambda f: f[0]["texto"] if f else "—"),
        "Señales": t["factores"].map(len)})
    st.dataframe(vista_t, hide_index=True, width="stretch",
                 column_config={"Puntaje": st.column_config.ProgressColumn(min_value=0, max_value=100, format="%d")})

    en_riesgo = t[t["nivel"] != "bajo"]
    if not en_riesgo.empty:
        st.subheader("Qué tipo de señales predominan")
        tipos = pd.Series([f["tipo"] for fs in en_riesgo["factores"] for f in fs]).value_counts()
        st.bar_chart(tipos, horizontal=True)
    st.caption("El puntaje suma señales verificables (asistencia, comportamiento, notas y contexto). "
               "Abre la vista Estudiante para ver el porqué.")

# ------------------------------------------------------------------ Estudiante
elif vista == "Estudiante":
    opciones = list(tabla["id"])
    etiqueta = {r.id: f"{COLOR[r.nivel]} {r.nombre} · {r.seccion} · {r.puntaje} pts" for r in tabla.itertuples()}
    aid = st.selectbox("Estudiante", opciones, format_func=etiqueta.get)
    fila = tabla[tabla["id"] == aid].iloc[0].to_dict()
    a = col.alumno(aid)

    estilo.ficha(a["nombre"], fila["nivel"],
                 f"{a['grado']} {a['seccion']} · {a['edad']} años · lengua materna: {a['lengua_materna']} · "
                 f"repitió de grado: {a['repitio_grado']} · {a['tiempo_al_colegio_min']} min al colegio")

    izq, der = st.columns([1, 2])
    with izq:
        estilo.puntaje(int(fila["puntaje"]), fila["nivel"])
        st.markdown("**Señales detectadas**")
        estilo.senales(fila["factores"])
    with der:
        sem = col.semanal[col.semanal["alumno_id"] == aid].sort_values("semana").set_index("semana")
        sem = sem.assign(asistencia_pct=sem["dias_asistidos"] / sem["dias_lectivos"] * 100)
        pestañas = st.tabs(["Asistencia", "Comportamiento", "Notas", "Observaciones"])
        with pestañas[0]:
            st.line_chart(sem[["asistencia_pct"]], y_label="% asistencia", x_label="semana")
        with pestañas[1]:
            st.line_chart(sem[["tardanzas", "participacion_1a5", "incidencias_conducta"]], x_label="semana")
            st.line_chart(sem[["tareas_entregadas_pct"]], y_label="% tareas", x_label="semana")
        with pestañas[2]:
            n = col.notas[col.notas["alumno_id"] == aid].pivot(index="bimestre", columns="curso", values="nota")
            st.line_chart(n, y_label="nota (0-20)", x_label="bimestre")
        with pestañas[3]:
            obs = col.observaciones[col.observaciones["alumno_id"] == aid].sort_values("semana")
            for o in obs.itertuples():
                st.markdown(f"**Semana {o.semana}** · {o.autor}: {o.texto}")
            if obs.empty:
                st.write("Sin observaciones.")

    st.divider()
    if st.button("¿Por qué? Analizar con Gemini", type="primary", icon=":material/psychology_alt:"):
        with st.spinner("Analizando datos, comportamiento y observaciones…"):
            try:
                st.session_state[f"an_{aid}"] = analisis.analizar(col, fila)
            except Exception as e:
                st.error(f"No se pudo contactar a Gemini ({type(e).__name__}: {e}).")

    if f"an_{aid}" in st.session_state:
        an, frs = st.session_state[f"an_{aid}"]
        if an.alerta_proteccion:
            estilo.proteccion()
        st.subheader("Lo que está pasando")
        estilo.resumen(an.resumen)
        st.subheader("Causas probables")
        st.caption("Son hipótesis basadas en los datos. El tutor las confirma conversando.")
        for c in an.causas:
            estilo.causa(c.factor, c.probabilidad, c.evidencias, c.que_confirmar)
        st.subheader("Plan para esta semana")
        st.table(pd.DataFrame([x.model_dump() for x in an.plan_semana]).rename(
            columns={"responsable": "Quién", "accion": "Qué", "cuando": "Cuándo"}))
        if an.derivacion:
            st.info(f"Derivación: {an.derivacion}")
        st.subheader("Mensaje para la familia")
        msg = st.text_area("Puedes editarlo antes de enviarlo", an.mensaje_familia, height=110)
        st.link_button("Abrir en WhatsApp",
                       f"https://wa.me/51{a['apoderado_telefono']}?text={urllib.parse.quote(msg)}")
        with st.expander("Orientaciones usadas (RAG)"):
            for f in frs:
                st.markdown(f["texto"])

# ------------------------------------------------------------------ Asistente
else:
    estilo.encabezado("Pregúntale a Quédate", "Consulta los datos del colegio en lenguaje natural.")
    st.caption("Ejemplos: «¿Quiénes están en riesgo alto en 3B?», «Compara las secciones», "
               "«¿Alguien mencionó el mercado?», «¿Qué le pasa a Renzo?»")
    if "chat" not in st.session_state:
        st.session_state.chat = asistente.nuevo_chat()
        st.session_state.historial = []
    for rol, texto in st.session_state.historial:
        st.chat_message(rol).markdown(texto)
    if pregunta := st.chat_input("Escribe tu pregunta"):
        st.chat_message("user").markdown(pregunta)
        with st.spinner("Consultando los datos…"):
            try:
                respuesta = asistente.preguntar(st.session_state.chat, pregunta)
            except Exception as e:
                respuesta = f"No se pudo contactar a Gemini ({type(e).__name__})."
        st.chat_message("assistant").markdown(respuesta)
        st.session_state.historial += [("user", pregunta), ("assistant", respuesta)]
