"""RN-03 y transiciones de la solicitud de préstamo (máquina de estados)."""
from datetime import date

import pytest

from app.dominio import (
    EstadoSolicitud,
    Periodo,
    Solicitud,
    TransicionInvalida,
    hay_conflicto,
)


def solicitud(id_, estado, ini=10, fin=15):
    return Solicitud(id=id_, recurso_id=1, solicitante_id=3,
                     periodo=Periodo(date(2026, 11, ini), date(2026, 11, fin)), estado=estado)


# --- RN-03: la devolución libera disponibilidad ---

def test_prestamo_aprobado_bloquea_las_fechas():
    aprobada = solicitud(1, EstadoSolicitud.APROBADA)
    assert hay_conflicto(Periodo(date(2026, 11, 12), date(2026, 11, 13)), [aprobada])


def test_prestamo_entregado_bloquea_las_fechas():
    entregada = solicitud(1, EstadoSolicitud.ENTREGADA)
    assert hay_conflicto(Periodo(date(2026, 11, 15), date(2026, 11, 16)), [entregada])


def test_devolucion_libera_las_fechas():
    s = solicitud(1, EstadoSolicitud.ENTREGADA)
    s.devolver(date(2026, 11, 12))
    assert s.estado is EstadoSolicitud.DEVUELTA
    assert s.fecha_devolucion == date(2026, 11, 12)
    assert not hay_conflicto(Periodo(date(2026, 11, 12), date(2026, 11, 13)), [s])


@pytest.mark.parametrize(
    "estado",
    [EstadoSolicitud.PENDIENTE, EstadoSolicitud.EN_ESPERA, EstadoSolicitud.RECHAZADA,
     EstadoSolicitud.CANCELADA, EstadoSolicitud.DEVUELTA],
)
def test_solicitudes_no_confirmadas_no_bloquean(estado):
    assert not hay_conflicto(Periodo(date(2026, 11, 10), date(2026, 11, 15)),
                             [solicitud(1, estado)])


def test_conflicto_ignora_la_propia_solicitud():
    s = solicitud(1, EstadoSolicitud.APROBADA)
    assert not hay_conflicto(s.periodo, [s], excluir_id=1)


# --- Transiciones válidas e inválidas ---

def test_flujo_feliz_pendiente_aprobada_entregada_devuelta():
    s = solicitud(1, EstadoSolicitud.PENDIENTE)
    s.aprobar()
    s.entregar()
    s.devolver(date(2026, 11, 15))
    assert s.estado is EstadoSolicitud.DEVUELTA


@pytest.mark.parametrize(
    "estado, accion",
    [
        (EstadoSolicitud.PENDIENTE, "entregar"),      # no se entrega sin aprobación
        (EstadoSolicitud.APROBADA, "aprobar"),        # no se aprueba dos veces
        (EstadoSolicitud.DEVUELTA, "aprobar"),
        (EstadoSolicitud.RECHAZADA, "aprobar"),
        (EstadoSolicitud.ENTREGADA, "cancelar"),      # lo entregado se devuelve, no se cancela
        (EstadoSolicitud.CANCELADA, "cancelar"),
    ],
)
def test_transiciones_invalidas_se_rechazan(estado, accion):
    s = solicitud(1, estado)
    with pytest.raises(TransicionInvalida):
        getattr(s, accion)()


def test_devolver_algo_no_entregado_es_invalido():
    with pytest.raises(TransicionInvalida):
        solicitud(1, EstadoSolicitud.APROBADA).devolver(date(2026, 11, 12))
