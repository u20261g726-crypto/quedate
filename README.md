# 🎒 Quédate

**Alerta temprana de deserción escolar que explica por qué cada estudiante está en riesgo y qué hacer esta semana.**

Equipo 16 · JarvisLab · Hackathon **Build with Gemini** · Ingeniería UPC · Eje A: Educación en el Perú.
Integrantes:
Franco Luciano Chacón Pérez - U20261G791
Manuel Enrique Abate Ruiz - U20261G180
Frank Anthony Ccochachi Araujo - U20261G726

## El problema
Un estudiante no deja el colegio de un día para otro: antes falta los lunes, llega tarde, deja de entregar tareas, baja sus notas o cambia su conducta. Los tutores ven esas señales sueltas y, con 30 o más alumnos por sección, es difícil unirlas a tiempo. El Minedu ya tiene **Alerta Escuela**, que indica *quién* está en riesgo con un color. Quédate lo complementa: explica *por qué* y propone *qué hacer*.

## La solución
1. **Detecta**: un puntaje de riesgo transparente (cada punto tiene una razón verificable) a partir de asistencia, comportamiento, notas y contexto.
2. **Explica**: Gemini lee los datos y las observaciones del tutor y da las causas probables con evidencias citadas y qué confirmar.
3. **Actúa**: plan de la semana (quién, qué, cuándo) y mensaje para la familia, listo para enviar por WhatsApp. El tono del mensaje depende del riesgo: urgente si es alto (hechos concretos, reunión en 2 días), cordial si es medio, y nunca menciona sospechas ni causas sensibles.

## Cómo usamos Gemini
| Bloque | Dónde |
| --- | --- |
| **RAG** con embeddings sobre una guía de factores de riesgo | `quedate/conocimiento.py`, `data/conocimiento.md` |
| **Function calling** (4 herramientas sobre los datos del colegio) | `quedate/asistente.py` |
| **Salida estructurada (JSON)** con esquema Pydantic | `quedate/analisis.py` |
| **Agente en Gemini Enterprise** (Agent Designer, con Knowledge) | `docs/agente_gemini_enterprise.md` |

## Validación con datos reales
Con el dataset UCI 697 (4,424 estudiantes reales) comprobamos que sumar señales simples anticipa la deserción:

| Señales | Desertó |
| --- | --- |
| 0 | 8.6 % |
| 1 | 32.9 % |
| 2 | 62.7 % |
| 3 | 87.8 % |
| 4 o 5 | 97.7 % |

AUC = 0.82. Son datos de **educación superior en Portugal**, no de colegios peruanos: los usamos para validar el enfoque. Detalle en `docs/validacion_datos_reales.txt`.

## Datos y fuentes
- **Datos de la demo**: colegio ficticio (36 estudiantes, 16 semanas) generado con `scripts/generar_datos.py`. No contiene datos de personas reales.
- **Dataset de validación**: Realinho, V., Vieira Martins, M., Machado, J. y Baptista, L. (2021). *Predict Students' Dropout and Academic Success*. UCI Machine Learning Repository. https://archive.ics.uci.edu/dataset/697 · Licencia **CC BY 4.0**.
- Contexto: Minedu, *Alerta Escuela*; GRADE, *Interrupción escolar y vulnerabilidad educativa en el Perú*.

## Cómo correrlo
```bash
python -m venv .venv
.venv\Scripts\activate          # Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env          # Mac/Linux: cp .env.example .env  → pega tu GEMINI_API_KEY
streamlit run app.py
```
Sin API key funciona en modo demo. Modelo usado: `gemini-3.8-flash` (se cambia en `.env` con `GEMINI_MODEL` y `GEMINI_MODELS`).
Si Gemini está saturado (error 503), la app reintenta y, si no responde, muestra un análisis de respaldo para que la demo no se caiga.

## Ética
Las causas son hipótesis que el tutor confirma conversando; el mensaje a la familia no revela sospechas; ante indicios de violencia se activa el protocolo del colegio (SíseVe, DEMUNA). En un uso real, los datos se quedan en el colegio.

## Estructura
```
app.py                      interfaz Streamlit (Tablero, Estudiante, Asistente)
quedate/riesgo.py           puntaje de riesgo transparente
quedate/analisis.py         el porqué: RAG + JSON
quedate/conocimiento.py     RAG con embeddings
quedate/asistente.py        function calling
quedate/estilo.py           estilos
data/                       datos ficticios + guía de factores
docs/                       agente de Gemini Enterprise y validación
scripts/generar_datos.py    genera el colegio ficticio
```
