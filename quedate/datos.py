"""Carga de datos del colegio (CSV)."""
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

DATA = Path(__file__).resolve().parent.parent / "data"

COLUMNAS = {
    "alumnos": ["id", "nombre", "grado", "seccion", "edad", "repitio_grado", "lengua_materna",
                "tiempo_al_colegio_min", "apoderado_telefono"],
    "semanal": ["alumno_id", "semana", "dias_asistidos", "dias_lectivos", "falto_lunes", "tardanzas",
                "tareas_entregadas_pct", "participacion_1a5", "incidencias_conducta"],
    "notas": ["alumno_id", "bimestre", "curso", "nota"],
    "observaciones": ["alumno_id", "semana", "autor", "texto"],
}


@dataclass
class Colegio:
    alumnos: pd.DataFrame
    semanal: pd.DataFrame
    notas: pd.DataFrame
    observaciones: pd.DataFrame

    def alumno(self, aid: str) -> pd.Series:
        return self.alumnos.set_index("id").loc[aid]

    def buscar(self, texto: str) -> str | None:
        """Devuelve el id de un alumno a partir de su id o parte de su nombre."""
        t = texto.strip().lower()
        if t.upper() in set(self.alumnos["id"]):
            return t.upper()
        m = self.alumnos[self.alumnos["nombre"].str.lower().str.contains(t, regex=False)]
        return None if m.empty else m.iloc[0]["id"]


def cargar(archivos: dict | None = None) -> Colegio:
    """Carga los CSV de data/ o los que el usuario subió (dict nombre -> archivo)."""
    tablas = {}
    for nombre, cols in COLUMNAS.items():
        origen = (archivos or {}).get(nombre) or DATA / f"{nombre}.csv"
        df = pd.read_csv(origen)
        faltan = [c for c in cols if c not in df.columns]
        if faltan:
            raise ValueError(f"A {nombre}.csv le faltan columnas: {', '.join(faltan)}")
        tablas[nombre] = df
    return Colegio(**tablas)
