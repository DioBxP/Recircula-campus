"""Reglas de negocio puras del dominio (sin base de datos ni HTTP)."""
from datetime import date

import pytest

from app.dominio import Periodo


def d(dia: int) -> date:
    return date(2026, 11, dia)


# --- RN-01: dos préstamos no pueden ocupar el mismo recurso en fechas superpuestas ---

@pytest.mark.parametrize(
    "a, b",
    [
        ((10, 15), (12, 18)),  # se cruzan parcialmente
        ((10, 15), (15, 20)),  # comparten el último/primer día (fechas inclusivas)
        ((10, 20), (12, 14)),  # uno contiene al otro
        ((10, 10), (10, 10)),  # préstamo de un solo día, mismo día
    ],
)
def test_periodos_que_comparten_algun_dia_se_superponen(a, b):
    p1, p2 = Periodo(d(a[0]), d(a[1])), Periodo(d(b[0]), d(b[1]))
    assert p1.se_superpone(p2)
    assert p2.se_superpone(p1)


@pytest.mark.parametrize("a, b", [((10, 14), (15, 20)), ((1, 3), (25, 28))])
def test_periodos_consecutivos_o_separados_no_se_superponen(a, b):
    p1, p2 = Periodo(d(a[0]), d(a[1])), Periodo(d(b[0]), d(b[1]))
    assert not p1.se_superpone(p2)
    assert not p2.se_superpone(p1)


def test_periodo_con_fin_anterior_al_inicio_es_invalido():
    from app.dominio import ErrorValidacion

    with pytest.raises(ErrorValidacion):
        Periodo(d(15), d(10))


# --- RN-02: un recurso averiado (o fuera de circulación) no se presta ---

from app.dominio import EstadoRecurso, Recurso, RecursoNoPrestable  # noqa: E402


def recurso(estado):
    return Recurso(id=1, nombre="Calculadora Casio fx-991", categoria="calculadora",
                   propietario_id=2, estado=estado)


def test_recurso_disponible_puede_prestarse():
    recurso(EstadoRecurso.DISPONIBLE).validar_prestable()  # no lanza


@pytest.mark.parametrize(
    "estado", [EstadoRecurso.AVERIADO, EstadoRecurso.EN_MANTENIMIENTO, EstadoRecurso.RETIRADO]
)
def test_recurso_no_disponible_no_puede_prestarse(estado):
    with pytest.raises(RecursoNoPrestable):
        recurso(estado).validar_prestable()


def test_reportar_averia_cambia_estado_a_averiado():
    r = recurso(EstadoRecurso.DISPONIBLE)
    r.marcar_averiado()
    assert r.estado is EstadoRecurso.AVERIADO
    with pytest.raises(RecursoNoPrestable):
        r.validar_prestable()
