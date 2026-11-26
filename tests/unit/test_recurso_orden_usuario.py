"""Transiciones de recurso (incluye CR-01 mantenimiento), órdenes de reparación y permisos."""
from datetime import date

import pytest

from app.dominio import (
    DIAS_MAXIMOS_PRESTAMO,
    ErrorValidacion,
    EstadoOrden,
    EstadoRecurso,
    OrdenReparacion,
    Periodo,
    Recurso,
    Rol,
    TransicionInvalida,
    Usuario,
    validar_periodo_solicitado,
)

HOY = date(2026, 11, 20)


def recurso(estado=EstadoRecurso.DISPONIBLE, propietario_id=2):
    return Recurso(1, "Kit Arduino", "kit", propietario_id, estado)


# --- Recurso ---

def test_reparacion_devuelve_el_recurso_a_disponible():
    r = recurso()
    r.marcar_averiado("pantalla rota")
    r.marcar_reparado()
    assert r.estado is EstadoRecurso.DISPONIBLE
    r.validar_prestable()


def test_no_se_puede_reportar_dos_averias_abiertas_del_mismo_recurso():
    r = recurso(EstadoRecurso.AVERIADO)
    with pytest.raises(TransicionInvalida):
        r.marcar_averiado("otra")


def test_mantenimiento_requiere_motivo():
    with pytest.raises(ErrorValidacion):
        recurso().iniciar_mantenimiento("   ")


def test_mantenimiento_temporal_y_reactivacion():
    r = recurso()
    r.iniciar_mantenimiento("limpieza de teclado")
    assert r.estado is EstadoRecurso.EN_MANTENIMIENTO
    assert r.motivo_estado == "limpieza de teclado"
    r.finalizar_mantenimiento()
    assert r.estado is EstadoRecurso.DISPONIBLE


def test_recurso_averiado_no_entra_a_mantenimiento_sin_reparar():
    with pytest.raises(TransicionInvalida):
        recurso(EstadoRecurso.AVERIADO).iniciar_mantenimiento("revisión")


def test_recurso_retirado_no_vuelve_a_circular():
    r = recurso(EstadoRecurso.RETIRADO)
    for accion in ("marcar_reparado", "finalizar_mantenimiento"):
        with pytest.raises(TransicionInvalida):
            getattr(r, accion)()


# --- Periodo solicitado ---

def test_no_se_solicita_en_el_pasado():
    with pytest.raises(ErrorValidacion):
        validar_periodo_solicitado(Periodo(date(2026, 11, 19), date(2026, 11, 21)), HOY)


def test_duracion_maxima_del_prestamo():
    inicio = HOY
    limite = date.fromordinal(inicio.toordinal() + DIAS_MAXIMOS_PRESTAMO - 1)
    validar_periodo_solicitado(Periodo(inicio, limite), HOY)  # justo en el límite: válido
    with pytest.raises(ErrorValidacion):
        validar_periodo_solicitado(
            Periodo(inicio, date.fromordinal(limite.toordinal() + 1)), HOY
        )


# --- Orden de reparación: estados trazables ---

def test_orden_registra_historial_de_cada_transicion():
    o = OrdenReparacion(1, recurso_id=1, descripcion="no enciende", reportada_por=3)
    o.transicionar("iniciar", usuario_id=9, nota="se cambia batería", momento="t1")
    o.transicionar("completar", usuario_id=9, nota="funciona", momento="t2")
    assert o.estado is EstadoOrden.REPARADA
    assert [e.estado for e in o.historial] == [EstadoOrden.EN_REPARACION, EstadoOrden.REPARADA]
    assert o.historial[0].nota == "se cambia batería"


def test_orden_no_se_completa_sin_iniciarse():
    o = OrdenReparacion(1, 1, "no enciende", 3)
    with pytest.raises(TransicionInvalida):
        o.transicionar("completar", 9, "", "t")


def test_orden_rechaza_acciones_desconocidas():
    with pytest.raises(ErrorValidacion):
        OrdenReparacion(1, 1, "x", 3).transicionar("borrar", 9, "", "t")


# --- Permisos ---

@pytest.mark.parametrize(
    "usuario, esperado",
    [
        (Usuario(2, "Dueña", Rol.PROPIETARIO), True),       # propietaria del recurso
        (Usuario(5, "Otro dueño", Rol.PROPIETARIO), False),  # propietario de otra cosa
        (Usuario(9, "Coord", Rol.COORDINADOR), True),
        (Usuario(3, "Estudiante", Rol.SOLICITANTE), False),
    ],
)
def test_quien_puede_gestionar_un_recurso(usuario, esperado):
    assert usuario.puede_gestionar(recurso(propietario_id=2)) is esperado
