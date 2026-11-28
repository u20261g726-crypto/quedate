"""Estilos y piezas visuales de Quédate (CSS inyectado + HTML pequeño)."""
from html import escape

import streamlit as st

RIESGO = {  # texto, fondo, borde
    "alto": ("#912018", "#FDECEA", "#F4B8B2"),
    "medio": ("#93370D", "#FEF4E6", "#F7CF9C"),
    "bajo": ("#05603A", "#E8F6EE", "#A6DDBF"),
}

CSS = """
<style>
:root { --tinta:#1B1E2E; --suave:#4A4F66; --marca:#2E3A8C; --borde:#DCDFEA; --fondo2:#F0F1F7; }
.block-container { padding-top: 2.2rem; max-width: 1180px; }
h1, h2, h3 { text-wrap: balance; letter-spacing: -0.01em; }
[data-testid="stSidebar"] .q-marca { font-family: Fraunces, serif; font-size: 1.6rem; font-weight: 600;
  color: var(--tinta); margin: 0 0 .15rem; letter-spacing: -0.01em; }
[data-testid="stSidebar"] .q-lema { color: var(--suave); font-size: .9rem; margin-bottom: 1.2rem; }

/* Encabezado de cada vista */
.q-enc { margin: 0 0 1.4rem; }
.q-enc h1 { margin: 0; padding: 0; }
.q-enc p { color: var(--suave); margin: .35rem 0 0; max-width: 68ch; }

/* Píldora de riesgo */
.q-pill { display:inline-flex; align-items:center; gap:.4rem; padding:.2rem .65rem; border-radius:999px;
  font-size:.82rem; font-weight:600; border:1px solid; vertical-align: middle; }
.q-pill::before { content:""; width:.5rem; height:.5rem; border-radius:50%; background: currentColor; }

/* Cifras del tablero */
.q-cifras { display:flex; flex-wrap:wrap; gap:2.5rem; margin: .4rem 0 1.6rem; padding-bottom:1.2rem;
  border-bottom:1px solid var(--borde); }
.q-cifra b { display:block; font-family: Fraunces, serif; font-size:2.1rem; font-weight:600; line-height:1.1; color: var(--tinta); }
.q-cifra span { color: var(--suave); font-size:.9rem; }
.q-cifra.alto b { color:#B42318; }

/* Ficha del estudiante */
.q-ficha { display:flex; flex-wrap:wrap; align-items:baseline; gap:.6rem 1rem; }
.q-datos { color: var(--suave); font-size:.92rem; margin:.4rem 0 1.4rem; }
.q-puntaje { font-family: Fraunces, serif; font-size:3rem; font-weight:600; line-height:1; color: var(--tinta); }
.q-puntaje small { font-family: inherit; font-size:1rem; color: var(--suave); font-weight:500; }
.q-barra { height:.45rem; border-radius:999px; background: var(--fondo2); margin:.7rem 0 1.4rem; overflow:hidden; }
.q-barra > i { display:block; height:100%; border-radius:999px; }

/* Lista de señales */
.q-senales { list-style:none; padding:0; margin:0; }
.q-senales li { display:flex; justify-content:space-between; gap:1rem; padding:.6rem 0;
  border-bottom:1px solid var(--borde); font-size:.93rem; color: var(--tinta); margin:0; }
.q-senales li:last-child { border-bottom:0; }
.q-senales .t { color: var(--suave); font-size:.75rem; text-transform: capitalize; display:block; }
.q-senales .p { font-variant-numeric: tabular-nums; font-weight:600; color: var(--marca); white-space:nowrap; }

/* Causas */
.q-causa { border:1px solid var(--borde); border-radius:.6rem; padding:1rem 1.15rem; margin-bottom:.8rem; background:#fff; }
.q-causa .cab { display:flex; justify-content:space-between; gap:1rem; align-items:center; margin:0 0 .5rem; }
.q-causa .cab b { font-family: Fraunces, serif; font-size:1.12rem; font-weight:600; color: var(--tinta); }
.q-prob { font-size:.8rem; font-weight:600; padding:.2rem .65rem; border-radius:999px; white-space:nowrap;
  color: var(--marca); background:#E6E8F5; }
.q-prob.alta { color:#fff; background: var(--marca); }
.q-causa ul { margin:.2rem 0 .7rem 1.1rem; padding:0; }
.q-causa li { margin:.2rem 0; font-size:.93rem; }
.q-confirmar { background: var(--fondo2); border-radius:.4rem; padding:.55rem .75rem; font-size:.88rem; color: var(--tinta); }
.q-confirmar b { color: var(--marca); }

/* Resumen y alertas */
.q-resumen { font-size:1.08rem; line-height:1.6; max-width:72ch; color: var(--tinta); margin:.2rem 0 1.2rem; }
.q-proteccion { border:1px solid #F4B8B2; background:#FDECEA; color:#912018; border-radius:.6rem;
  padding:.85rem 1rem; font-weight:600; margin-bottom:1rem; }

/* Botón principal */
.stButton > button[kind="primary"], .stButton > button[data-testid="stBaseButton-primary"] {
  font-weight:600; padding:.55rem 1.1rem; transition: background-color .18s cubic-bezier(.22,1,.36,1); }
[data-testid="stMetricValue"] { font-family: Fraunces, serif; }
@media (prefers-reduced-motion: reduce) { * { transition: none !important; } }
</style>
"""


def aplicar() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


def pill(nivel: str) -> str:
    t, f, b = RIESGO[nivel]
    return f'<span class="q-pill" style="color:{t};background:{f};border-color:{b}">Riesgo {nivel}</span>'


def encabezado(titulo: str, sub: str = "") -> None:
    st.markdown(f'<div class="q-enc"><h1>{escape(titulo)}</h1>{f"<p>{escape(sub)}</p>" if sub else ""}</div>',
                unsafe_allow_html=True)


def cifras(items: list[tuple[str, str, str]]) -> None:
    """items: (valor, etiqueta, clase extra)."""
    html = "".join(f'<div class="q-cifra {c}"><b>{escape(v)}</b><span>{escape(e)}</span></div>' for v, e, c in items)
    st.markdown(f'<div class="q-cifras">{html}</div>', unsafe_allow_html=True)


def ficha(nombre: str, nivel: str, datos: str) -> None:
    st.markdown(f'<div class="q-ficha"><h1 style="margin:0;padding:0">{escape(nombre)}</h1>{pill(nivel)}</div>'
                f'<div class="q-datos">{escape(datos)}</div>', unsafe_allow_html=True)


def puntaje(valor: int, nivel: str) -> None:
    color = {"alto": "#B42318", "medio": "#B54708", "bajo": "#067647"}[nivel]
    st.markdown(f'<div class="q-puntaje">{valor}<small> / 100 puntos de riesgo</small></div>'
                f'<div class="q-barra"><i style="width:{valor}%;background:{color}"></i></div>', unsafe_allow_html=True)


def senales(factores: list[dict]) -> None:
    if not factores:
        st.markdown('<ul class="q-senales"><li>Sin señales de alerta</li></ul>', unsafe_allow_html=True)
        return
    filas = "".join(f'<li><span><span class="t">{escape(f["tipo"])}</span>{escape(f["texto"])}</span>'
                    f'<span class="p">+{f["puntos"]}</span></li>' for f in factores)
    st.markdown(f'<ul class="q-senales">{filas}</ul>', unsafe_allow_html=True)


def causa(factor: str, probabilidad: str, evidencias: list[str], confirmar: str) -> None:
    ev = "".join(f"<li>{escape(e)}</li>" for e in evidencias)
    st.markdown(f'<div class="q-causa"><div class="cab"><b>{escape(factor)}</b>'
                f'<span class="q-prob {escape(probabilidad)}">Probabilidad {escape(probabilidad)}</span></div>'
                f'<ul>{ev}</ul><div class="q-confirmar"><b>Confirmar:</b> {escape(confirmar)}</div></div>',
                unsafe_allow_html=True)


def resumen(texto: str) -> None:
    st.markdown(f'<p class="q-resumen">{escape(texto)}</p>', unsafe_allow_html=True)


def proteccion() -> None:
    st.markdown('<div class="q-proteccion">Hay indicios que requieren activar hoy el protocolo de protección. '
                'Comunicar a dirección.</div>', unsafe_allow_html=True)
