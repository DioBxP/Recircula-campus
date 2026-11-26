"""Órdenes de reparación (HU-06), cambio de requisito CR-01 (mantenimiento) y panel (HU-07)."""
import pytest

from app.dominio import (
    EstadoOrden,
    EstadoRecurso,
    EstadoSolicitud,
    NoEncontrado,
    PermisoDenegado,
    RecursoNoPrestable,
    TransicionInvalida,
)
from tests.conftest import d

S = EstadoSolicitud


# --- HU-06 avería -> orden de reparación con estados trazables ------------------

def test_flujo_completo_de_reparacion(m):
    orden = m.srv.reportar_averia(m.est1.id, m.calc.id, "No enciende")
    assert m.srv.recurso(m.calc.id).estado is EstadoRecurso.AVERIADO
    m.srv.avanzar_orden(m.coord.id, orden.id, "iniciar", "Cambio de pila")
    final = m.srv.avanzar_orden(m.coord.id, orden.id, "completar", "Probada OK")
    assert final.estado is EstadoOrden.REPARADA
    assert [e.estado for e in final.historial] == [
        EstadoOrden.ABIERTA, EstadoOrden.EN_REPARACION, EstadoOrden.REPARADA]
    # el historial persiste en la base de datos
    assert len(m.repo.obtener_orden(orden.id).historial) == 3
    assert m.srv.recurso(m.calc.id).estado is EstadoRecurso.DISPONIBLE


def test_orden_descartada_retira_el_recurso(m):
    orden = m.srv.reportar_averia(m.est1.id, m.calc.id, "Placa quemada")
    m.srv.avanzar_orden(m.coord.id, orden.id, "descartar", "Sin repuesto")
    assert m.srv.recurso(m.calc.id).estado is EstadoRecurso.RETIRADO
    with pytest.raises(TransicionInvalida):
        m.srv.solicitar(m.est1.id, m.calc.id, d(22), d(23))


def test_solo_coordinador_gestiona_ordenes(m):
    orden = m.srv.reportar_averia(m.est1.id, m.calc.id, "No enciende")
    with pytest.raises(PermisoDenegado):
        m.srv.avanzar_orden(m.duena.id, orden.id, "iniciar")


def test_orden_inexistente(m):
    with pytest.raises(NoEncontrado):
        m.srv.avanzar_orden(m.coord.id, 404, "iniciar")


def test_no_hay_dos_averias_abiertas_para_el_mismo_recurso(m):
    m.srv.reportar_averia(m.est1.id, m.calc.id, "No enciende")
    with pytest.raises(TransicionInvalida):
        m.srv.reportar_averia(m.est2.id, m.calc.id, "Tampoco suma")
    assert len(m.repo.listar_ordenes()) == 1


# --- CR-01: retirar temporalmente por mantenimiento SIN perder solicitudes -------

def test_mantenimiento_conserva_solicitudes_y_bloquea_prestamos(m):
    pendiente = m.srv.solicitar(m.est1.id, m.calc.id, d(22), d(23))
    aprobada = m.srv.solicitar(m.est2.id, m.calc.id, d(26), d(27))
    m.srv.aprobar(m.duena.id, aprobada.id)

    m.srv.iniciar_mantenimiento(m.duena.id, m.calc.id, "Limpieza de contactos")

    assert m.srv.solicitud(pendiente.id).estado is S.PENDIENTE      # se conservan
    assert m.srv.solicitud(aprobada.id).estado is S.APROBADA
    with pytest.raises(RecursoNoPrestable):
        m.srv.aprobar(m.duena.id, pendiente.id)
    with pytest.raises(RecursoNoPrestable):
        m.srv.entregar(m.duena.id, aprobada.id)
    nueva = m.srv.solicitar(m.est3.id, m.calc.id, d(29), d(30))     # se aceptan nuevas
    assert "EN_MANTENIMIENTO" in nueva.nota

    m.srv.finalizar_mantenimiento(m.duena.id, m.calc.id)

    assert m.srv.aprobar(m.duena.id, pendiente.id).estado is S.APROBADA
    assert m.srv.entregar(m.duena.id, aprobada.id).estado is S.ENTREGADA


def test_no_se_inicia_mantenimiento_con_el_recurso_prestado(m):
    s = m.srv.solicitar(m.est1.id, m.calc.id, d(20), d(23))
    m.srv.aprobar(m.duena.id, s.id)
    m.srv.entregar(m.duena.id, s.id)
    with pytest.raises(TransicionInvalida):
        m.srv.iniciar_mantenimiento(m.duena.id, m.calc.id, "Revisión")


def test_solo_gestor_pone_en_mantenimiento(m):
    with pytest.raises(PermisoDenegado):
        m.srv.iniciar_mantenimiento(m.est1.id, m.calc.id, "Revisión")


# --- HU-07 panel ---------------------------------------------------------------

def test_panel_cuenta_prestamos_reparaciones_y_reutilizacion(m):
    s = m.srv.solicitar(m.est1.id, m.calc.id, d(20), d(21))
    m.srv.aprobar(m.duena.id, s.id)
    m.srv.entregar(m.duena.id, s.id)
    m.srv.devolver(m.duena.id, s.id)
    orden = m.srv.reportar_averia(m.est1.id, m.calc.id, "Tecla floja")
    m.srv.avanzar_orden(m.coord.id, orden.id, "iniciar")
    m.srv.avanzar_orden(m.coord.id, orden.id, "completar")

    p = m.srv.panel()
    assert p["prestamos_completados"] == 1
    assert p["reparaciones_completadas"] == 1
    assert p["recursos_reutilizados"] == 1
    assert p["ordenes_abiertas"] == 0
    assert p["recursos_por_estado"]["DISPONIBLE"] == 1
