"""SIMULACIÓN IDENTIFICADA (no son datos reales) del flujo Kanban de ReCircula Campus.

Verifica que nunca se superen los límites WIP y calcula las métricas que usa el
informe de la tarea "Tablero Kanban". Si el equipo registra fechas reales, se
reemplaza el diccionario TARJETAS y se vuelve a ejecutar:

    python docs/kanban/simulacion_metricas.py
"""
from datetime import date, timedelta
from statistics import mean

AÑO = 2026
LIMITES = {"En desarrollo": 2, "En revisión": 2, "Pruebas": 2}
CIERRE = date(AÑO, 11, 27)


def f(texto: str | None) -> date | None:
    """'11-05' -> date(2026, 11, 5)."""
    if not texto:
        return None
    mes, dia = texto.split("-")
    return date(AÑO, int(mes), int(dia))


# ID: (creada, por_hacer=solicitud, en_desarrollo=inicio, en_revision, pruebas, hecho=fin)
TARJETAS = {
    "HU-01": ("10-30", "10-31", "11-03", "11-05", "11-08", "11-09"),
    "HU-02": ("10-30", "10-31", "11-04", "11-07", "11-11", "11-12"),
    "HU-03": ("10-30", "10-31", "11-06", "11-10", "11-13", "11-14"),
    "HU-05": ("10-30", "11-07", "11-08", "11-11", "11-15", "11-16"),
    "HU-04": ("10-30", "11-07", "11-12", "11-15", "11-16", "11-17"),
    "HU-06": ("10-30", "11-14", "11-16", "11-18", "11-19", "11-20"),
    "HU-09": ("11-17", "11-17", "11-18", "11-19", "11-20", "11-20"),
    "HU-07": ("10-30", "11-14", "11-19", "11-21", "11-22", "11-23"),
    "HU-10": ("10-30", "11-20", "11-21", "11-22", "11-23", "11-24"),
    "HU-08": ("10-30", "11-20", "11-24", "11-26", None, None),  # sigue en revisión
}
T = {k: tuple(f(x) for x in v) for k, v in TARJETAS.items()}
COLUMNA = {"En desarrollo": (2, 3), "En revisión": (3, 4), "Pruebas": (4, 5)}

ANTES = ["HU-01", "HU-02", "HU-03", "HU-05"]  # entraron a revisión antes del 15-nov
DESPUES = ["HU-04", "HU-06", "HU-07", "HU-09", "HU-10"]


def en_columna(columna: str, dia: date) -> list[str]:
    entra, sale = COLUMNA[columna]
    return [k for k, v in T.items()
            if v[entra] and v[entra] <= dia and (v[sale] is None or dia < v[sale])]


def verificar_wip() -> None:
    dia = date(AÑO, 10, 28)
    while dia <= CIERRE:
        for columna, limite in LIMITES.items():
            ocupadas = en_columna(columna, dia)
            assert len(ocupadas) <= limite, f"{dia}: {columna} supera WIP {ocupadas}"
        dia += timedelta(days=1)
    print("Límites WIP respetados todos los días del período.")


def dias(k: str, desde: int, hasta: int) -> int:
    return (T[k][hasta] - T[k][desde]).days


def resumen(nombre: str, grupo: list[str]) -> None:
    entrega = [dias(k, 1, 5) for k in grupo]
    ciclo = [dias(k, 2, 5) for k in grupo]
    revision = [dias(k, 3, 4) for k in grupo]
    print(f"{nombre}: entrega {mean(entrega):.1f} · ciclo {mean(ciclo):.1f} "
          f"(máx {max(ciclo)}) · espera en revisión {mean(revision):.1f}")


if __name__ == "__main__":
    verificar_wip()
    terminadas = [k for k, v in T.items() if v[5]]
    print("ID     entrega  ciclo  espera_revisión")
    for k in terminadas:
        print(f"{k:6} {dias(k, 1, 5):7} {dias(k, 2, 5):6} {dias(k, 3, 4):8}")
    resumen("Todas", terminadas)
    resumen("Antes de la mejora", ANTES)
    resumen("Después de la mejora", DESPUES)
