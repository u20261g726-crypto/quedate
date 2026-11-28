"""Genera un colegio de ejemplo (datos ficticios) para Quédate.

python scripts/generar_datos.py
Crea en data/: alumnos.csv, semanal.csv, notas.csv, observaciones.csv
"""
import csv, random
from pathlib import Path

random.seed(7)
OUT = Path(__file__).resolve().parent.parent / "data"
SEMANAS = 16
CURSOS = ["Matemática", "Comunicación", "Ciencia y Tecnología", "Inglés"]

NOMBRES = ["Lucía", "Mateo", "Valeria", "Diego", "Camila", "Joaquín", "Ximena", "Thiago", "Fernanda", "Santiago",
           "Daniela", "Sebastián", "Mariana", "Adrián", "Antonella", "Gael", "Luana", "Rodrigo", "Abigail", "Piero",
           "Nayeli", "Jhon", "Kiara", "Brayan", "Milagros", "Renzo", "Yuliana", "Franco", "Dayana", "Jesús",
           "Andrea", "Kevin", "Flor", "Alonso", "Rosa", "Josué"]
APELLIDOS = ["Quispe", "Mamani", "Flores", "Huamán", "Rojas", "Vargas", "Chávez", "Ramos", "Torres", "Gutiérrez",
             "Castillo", "Mendoza", "Sánchez", "Cruz", "Condori", "Paredes", "Ccahuana", "Salazar"]

# Historias: cómo cambia cada indicador a partir de cierta semana
PERFILES = {
    "trabajo": dict(n=2, inicio=7, asist=-0.35, tard=+2, tareas=-0.4, part=-1.5, inc=0, notas=-3, lunes=True,
        obs=["Llegó con uniforme sucio y se quedó dormido en la segunda hora.",
             "Comentó que ayuda a su tío en el mercado mayorista desde las 4 a. m.",
             "Faltó lunes y viernes otra vez; un compañero dice que lo vio cargando en La Parada.",
             "No trajo las tareas; dice que no le alcanza el tiempo."]),
    "familia": dict(n=2, inicio=6, asist=-0.2, tard=+1, tareas=-0.3, part=-2, inc=+1.2, notas=-3, lunes=False,
        obs=["Respondió de mala manera a la profesora, algo que antes no hacía.",
             "Se le ve triste y aislado; dijo que en casa 'hay muchos problemas'.",
             "Pelea con un compañero en el recreo. Se citó al apoderado y no asistió.",
             "Cuenta que se está mudando seguido entre la casa de su mamá y de su abuela."]),
    "rendimiento": dict(n=2, inicio=4, asist=-0.1, tard=0, tareas=-0.5, part=-1, inc=0, notas=-6, lunes=False,
        obs=["No entiende ecuaciones de primer grado; copia la pizarra sin participar.",
             "Desaprobó la segunda práctica de matemática y dijo 'yo no sirvo para esto'.",
             "Pregunta si puede pasarse a un CEBA porque 'igual va a repetir'.",
             "Entregó el examen en blanco."]),
    "convivencia": dict(n=1, inicio=5, asist=-0.25, tard=0, tareas=-0.1, part=-2.5, inc=0, notas=-2, lunes=False,
        obs=["Come solo en el recreo; varios compañeros se ríen cuando habla.",
             "Encontramos un apodo ofensivo sobre él escrito en la carpeta.",
             "Pidió cambiarse de sección. No quiso decir por qué.",
             "Faltó el día de la exposición grupal."]),
    "cuidado": dict(n=1, inicio=8, asist=-0.3, tard=+2.5, tareas=-0.3, part=-0.5, inc=0, notas=-2, lunes=False,
        obs=["Llega tarde porque deja a sus dos hermanos menores en el inicial.",
             "Su mamá empezó a trabajar en otro distrito; ella se encarga de la casa.",
             "Se retiró antes porque su hermano estaba enfermo y no había quien lo cuide.",
             "Muy responsable en clase cuando está, pero falta cada vez más."]),
    "distancia": dict(n=1, inicio=9, asist=-0.2, tard=+3, tareas=0, part=0, inc=0, notas=-1, lunes=False,
        obs=["Vive en la parte alta del cerro; el bus no subió por el huaico.",
             "Llega tarde casi todos los días; camina 50 minutos.",
             "Dice que el pasaje subió y a veces no tiene para el carro.",
             "Faltó tres días por lluvias."]),
}
NEUTRAS = ["Participa bien en clase.", "Trabajó en grupo sin problema.", "Olvidó el cuaderno.",
           "Buena exposición en Comunicación.", "Conversa mucho en clase.", "Ayudó a un compañero con la tarea."]


def clamp(x, a, b):
    return max(a, min(b, x))


def main():
    alumnos, semanal, notas, obs, validacion = [], [], [], [], []
    perfiles = []
    for p, cfg in PERFILES.items():
        perfiles += [p] * cfg["n"]
    perfiles += ["estable"] * (len(NOMBRES) - len(perfiles))
    random.shuffle(perfiles)

    for i, nombre in enumerate(NOMBRES):
        aid = f"A{i + 1:03d}"
        perfil = perfiles[i]
        seccion = "3A" if i % 2 == 0 else "3B"
        cfg = PERFILES.get(perfil)
        alumnos.append(dict(id=aid, nombre=f"{nombre} {random.choice(APELLIDOS)}", grado="3.º secundaria",
                            seccion=seccion, edad=random.choice([14, 14, 15, 15, 16]) + (1 if perfil == "rendimiento" else 0),
                            repitio_grado="sí" if perfil == "rendimiento" or random.random() < 0.08 else "no",
                            lengua_materna="quechua" if random.random() < 0.2 else "castellano",
                            tiempo_al_colegio_min=random.choice([10, 15, 20, 30]) if perfil != "distancia" else 50,
                            apoderado_telefono=f"9{random.randint(10000000, 99999999)}",
                            ))
        validacion.append(dict(alumno_id=aid, perfil_real=perfil))  # solo para probar el modelo
        base_asist = random.uniform(0.9, 0.99)
        base_nota = random.uniform(12, 17)
        for s in range(1, SEMANAS + 1):
            k = 0.0
            if cfg and s >= cfg["inicio"]:
                k = min(1.0, (s - cfg["inicio"] + 1) / 6)  # el deterioro es gradual
            asist = clamp(base_asist + (cfg["asist"] * k if cfg else 0) + random.uniform(-0.05, 0.03), 0.2, 1)
            dias = round(asist * 5)
            falto_lunes = int(dias < 5 and ((cfg and cfg["lunes"] and k > 0.3) or random.random() < 0.3))
            semanal.append(dict(alumno_id=aid, semana=s, dias_asistidos=dias, dias_lectivos=5, falto_lunes=falto_lunes,
                                tardanzas=clamp(round(random.uniform(0, 0.8) + (cfg["tard"] * k if cfg else 0)), 0, 5),
                                tareas_entregadas_pct=round(clamp(random.uniform(0.75, 1) + (cfg["tareas"] * k if cfg else 0), 0, 1) * 100),
                                participacion_1a5=round(clamp(random.uniform(3, 4.6) + (cfg["part"] * k if cfg else 0), 1, 5), 1),
                                incidencias_conducta=max(0, round(random.uniform(-0.6, 0.4) + (cfg["inc"] * k if cfg else 0)))))
        for b in (1, 2, 3):  # bimestres: semanas 1-5, 6-10, 11-16
            k = 0 if not cfg else {1: 0.0, 2: 0.45, 3: 1.0}[b] if cfg["inicio"] <= 6 else {1: 0, 2: 0.15, 3: 0.8}[b]
            for c in CURSOS:
                extra = (cfg["notas"] * k * (1.4 if (perfil == "rendimiento" and c == "Matemática") else 1)) if cfg else 0
                notas.append(dict(alumno_id=aid, bimestre=b, curso=c,
                                  nota=round(clamp(base_nota + random.uniform(-2, 2) + extra, 0, 20))))
        # observaciones de tutores y docentes
        for s in random.sample(range(1, 7), 1):
            obs.append(dict(alumno_id=aid, semana=s, autor="Tutor(a)", texto=random.choice(NEUTRAS)))
        if cfg:
            semanas = sorted(random.sample(range(cfg["inicio"], SEMANAS + 1), 3))
            for s, t in zip(semanas, random.sample(cfg["obs"], 3)):
                obs.append(dict(alumno_id=aid, semana=s, autor=random.choice(["Tutor(a)", "Docente de Matemática", "Auxiliar"]), texto=t))
        elif random.random() < 0.4:
            obs.append(dict(alumno_id=aid, semana=random.randint(8, 16), autor="Tutor(a)", texto=random.choice(NEUTRAS)))

    for nombre, filas in [("alumnos", alumnos), ("semanal", semanal), ("notas", notas), ("observaciones", obs), ("_validacion", validacion)]:
        with open(OUT / f"{nombre}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(filas[0]))
            w.writeheader(); w.writerows(filas)
    print({p: perfiles.count(p) for p in set(perfiles)})


if __name__ == "__main__":
    main()
