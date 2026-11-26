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
