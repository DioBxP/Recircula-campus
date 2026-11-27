"""Casos de uso de préstamo: competencia, lista de espera, devolución y permisos."""
import threading

import pytest

from app.dominio import (
    ConflictoDeFechas,
    ErrorValidacion,
    EstadoSolicitud,
    NoEncontrado,
    Periodo,
    PermisoDenegado,
    RecursoNoPrestable,
    TransicionInvalida,
)
from tests.conftest import d

S = EstadoSolicitud


# --- RN-01 competencia por un recurso -----------------------------------------

def test_solicitud_sobre_recurso_libre_queda_pendiente(m):
    s = m.srv.solicitar(m.est1.id, m.calc.id, d(22), d(25))
    assert s.estado is S.PENDIENTE


def test_al_aprobar_una_las_pendientes_que_chocan_pasan_a_espera(m):
    s1 = m.srv.solicitar(m.est1.id, m.calc.id, d(22), d(25))
    s2 = m.srv.solicitar(m.est2.id, m.calc.id, d(24), d(27))   # se cruza con s1
    s3 = m.srv.solicitar(m.est3.id, m.calc.id, d(26), d(28))   # no se cruza con s1
    m.srv.aprobar(m.duena.id, s1.id)
    assert m.srv.solicitud(s2.id).estado is S.EN_ESPERA
    assert m.srv.solicitud(s3.id).estado is S.PENDIENTE
    with pytest.raises(TransicionInvalida):
        m.srv.aprobar(m.duena.id, s2.id)


def test_solicitud_sobre_fechas_ya_confirmadas_entra_a_lista_de_espera(m):
    s1 = m.srv.solicitar(m.est1.id, m.calc.id, d(22), d(25))
    m.srv.aprobar(m.duena.id, s1.id)
    s2 = m.srv.solicitar(m.est2.id, m.calc.id, d(25), d(26))
    assert s2.estado is S.EN_ESPERA
    assert "lista de espera" in s2.nota


def test_defensa_en_profundidad_no_se_aprueban_dos_superpuestas(m):
    s1 = m.srv.solicitar(m.est1.id, m.calc.id, d(22), d(25))
    m.srv.aprobar(m.duena.id, s1.id)
    # Se fuerza una pendiente superpuesta directamente en la BD (p. ej. datos importados).
    forzada = m.repo.crear_solicitud(m.calc.id, m.est2.id, Periodo(d(23), d(24)), S.PENDIENTE,
                                     "2026-11-20T10:00:00")
    with pytest.raises(ConflictoDeFechas):
        m.srv.aprobar(m.duena.id, forzada.id)


def test_aprobaciones_concurrentes_solo_confirman_una(m):
    """Dos gestores aprueban a la vez solicitudes superpuestas: solo una queda APROBADA."""
    s1 = m.srv.solicitar(m.est1.id, m.calc.id, d(22), d(25))
    s2 = m.srv.solicitar(m.est2.id, m.calc.id, d(23), d(24))
    barrera = threading.Barrier(2)
    errores: list[Exception] = []

    def aprobar(usuario_id, solicitud_id):
        barrera.wait()
        try:
            m.srv.aprobar(usuario_id, solicitud_id)
        except (ConflictoDeFechas, TransicionInvalida) as e:
            errores.append(e)

    hilos = [threading.Thread(target=aprobar, args=(m.duena.id, s1.id)),
             threading.Thread(target=aprobar, args=(m.coord.id, s2.id))]
    for h in hilos:
        h.start()
    for h in hilos:
        h.join()
    aprobadas = m.repo.listar_solicitudes(recurso_id=m.calc.id, estado="APROBADA")
    assert len(aprobadas) == 1
    assert len(errores) == 1


# --- RN-02 un recurso averiado no se presta ------------------------------------

def test_recurso_averiado_no_se_aprueba(m):
    s = m.srv.solicitar(m.est1.id, m.calc.id, d(22), d(25))
    m.srv.reportar_averia(m.est2.id, m.calc.id, "La pantalla no enciende")
    with pytest.raises(RecursoNoPrestable):
        m.srv.aprobar(m.duena.id, s.id)


def test_recurso_que_se_averia_tras_aprobar_no_se_entrega(m):
    s = m.srv.solicitar(m.est1.id, m.calc.id, d(22), d(25))
    m.srv.aprobar(m.duena.id, s.id)
    m.srv.reportar_averia(m.duena.id, m.calc.id, "Tecla 5 trabada")
    with pytest.raises(RecursoNoPrestable):
        m.srv.entregar(m.duena.id, s.id)
    assert m.srv.solicitud(s.id).estado is S.APROBADA  # no se pierde


def test_solicitar_un_recurso_averiado_se_registra_con_advertencia(m):
    m.srv.reportar_averia(m.est2.id, m.calc.id, "No enciende")
    s = m.srv.solicitar(m.est1.id, m.calc.id, d(22), d(25))
    assert s.estado is S.PENDIENTE
    assert "AVERIADO" in s.nota


# --- RN-03 la devolución libera disponibilidad ---------------------------------

def test_devolucion_libera_y_promueve_la_lista_de_espera(m):
    s1 = m.srv.solicitar(m.est1.id, m.calc.id, d(20), d(25))
    m.srv.aprobar(m.duena.id, s1.id)
    m.srv.entregar(m.duena.id, s1.id)
    s2 = m.srv.solicitar(m.est2.id, m.calc.id, d(22), d(23))
    assert s2.estado is S.EN_ESPERA

    m.avanzar_a(21)
    resultado = m.srv.devolver(m.duena.id, s1.id)

    assert resultado.solicitud.estado is S.DEVUELTA
    assert [p.id for p in resultado.promovidas] == [s2.id]
    promovida = m.srv.solicitud(s2.id)
    assert promovida.estado is S.PENDIENTE  # nunca se aprueba sola
    m.srv.aprobar(m.duena.id, s2.id)        # ahora sí cabe
    assert m.srv.solicitud(s2.id).estado is S.APROBADA


def test_lista_de_espera_respeta_orden_de_llegada(m):
    s1 = m.srv.solicitar(m.est1.id, m.calc.id, d(22), d(25))
    m.srv.aprobar(m.duena.id, s1.id)
    primera = m.srv.solicitar(m.est2.id, m.calc.id, d(23), d(24))
    segunda = m.srv.solicitar(m.est3.id, m.calc.id, d(23), d(24))
    resultado = m.srv.cancelar(m.est1.id, s1.id)
    assert [p.id for p in resultado.promovidas] == [primera.id]
    assert m.srv.solicitud(segunda.id).estado is S.EN_ESPERA


def test_devolucion_con_retraso_queda_marcada(m):
    s = m.srv.solicitar(m.est1.id, m.calc.id, d(20), d(22))
    m.srv.aprobar(m.duena.id, s.id)
    m.srv.entregar(m.duena.id, s.id)
    m.avanzar_a(24)
    assert m.srv.devolver(m.duena.id, s.id).solicitud.nota == "Devuelta con retraso"


def test_cancelar_una_pendiente_no_promueve_a_nadie(m):
    s = m.srv.solicitar(m.est1.id, m.calc.id, d(22), d(25))
    assert m.srv.cancelar(m.est1.id, s.id).promovidas == []


# --- Validaciones y permisos (casos negativos) ---------------------------------

def test_no_se_puede_solicitar_un_recurso_propio(m):
    with pytest.raises(ErrorValidacion):
        m.srv.solicitar(m.duena.id, m.calc.id, d(22), d(25))


def test_no_se_solicita_con_fechas_invertidas(m):
    with pytest.raises(ErrorValidacion):
        m.srv.solicitar(m.est1.id, m.calc.id, d(25), d(22))


def test_recurso_inexistente(m):
    with pytest.raises(NoEncontrado):
        m.srv.solicitar(m.est1.id, 999, d(22), d(25))


def test_usuario_no_identificado(m):
    with pytest.raises(PermisoDenegado):
        m.srv.solicitar(None, m.calc.id, d(22), d(25))


@pytest.mark.parametrize("quien", ["est2", "otro_dueno"])
def test_solo_propietario_o_coordinador_aprueban(m, quien):
    s = m.srv.solicitar(m.est1.id, m.calc.id, d(22), d(25))
    with pytest.raises(PermisoDenegado):
        m.srv.aprobar(getattr(m, quien).id, s.id)


def test_coordinador_puede_aprobar_recurso_ajeno(m):
    s = m.srv.solicitar(m.est1.id, m.calc.id, d(22), d(25))
    assert m.srv.aprobar(m.coord.id, s.id).estado is S.APROBADA


def test_solo_quien_solicita_puede_cancelar(m):
    s = m.srv.solicitar(m.est1.id, m.calc.id, d(22), d(25))
    with pytest.raises(PermisoDenegado):
        m.srv.cancelar(m.est2.id, s.id)


def test_rechazo_guarda_el_motivo(m):
    s = m.srv.solicitar(m.est1.id, m.calc.id, d(22), d(25))
    r = m.srv.rechazar(m.duena.id, s.id, "La necesito esa semana")
    assert r.estado is S.RECHAZADA and r.nota == "La necesito esa semana"


def test_solicitante_no_publica_recursos(m):
    with pytest.raises(PermisoDenegado):
        m.srv.publicar_recurso(m.est1.id, "Mouse", "periferico")


def test_publicar_recurso_valida_campos(m):
    with pytest.raises(ErrorValidacion):
        m.srv.publicar_recurso(m.duena.id, "  ", "periferico")
    with pytest.raises(ErrorValidacion):
        m.srv.publicar_recurso(m.duena.id, "x" * 81, "periferico")
    r = m.srv.publicar_recurso(m.duena.id, "Mouse inalámbrico", "Periferico")
    assert r.categoria == "periferico"


# --- Hallazgo de la prueba piloto (Lean Startup): la lista de espera no debe atascarse ---

def test_rechazar_una_pendiente_promueve_a_quien_esperaba_detras(m):
    s1 = m.srv.solicitar(m.est1.id, m.calc.id, d(22), d(25))
    m.srv.aprobar(m.duena.id, s1.id)
    primera = m.srv.solicitar(m.est2.id, m.calc.id, d(24), d(26))
    segunda = m.srv.solicitar(m.est3.id, m.calc.id, d(25), d(26))
    m.srv.cancelar(m.est1.id, s1.id)            # primera pasa a PENDIENTE; segunda sigue detrás
    assert m.srv.solicitud(segunda.id).estado is S.EN_ESPERA
    m.srv.rechazar(m.duena.id, primera.id, "No puedo esas fechas")
    assert m.srv.solicitud(segunda.id).estado is S.PENDIENTE


def test_cancelar_una_pendiente_tambien_mueve_la_lista(m):
    s1 = m.srv.solicitar(m.est1.id, m.calc.id, d(22), d(25))
    m.srv.aprobar(m.duena.id, s1.id)
    primera = m.srv.solicitar(m.est2.id, m.calc.id, d(24), d(26))
    segunda = m.srv.solicitar(m.est3.id, m.calc.id, d(25), d(26))
    m.srv.cancelar(m.est1.id, s1.id)
    m.srv.cancelar(m.est2.id, primera.id)
    assert m.srv.solicitud(segunda.id).estado is S.PENDIENTE


# --- Mejora del experimento Lean Startup: la espera explica posición, motivo y siguiente paso ---

def test_info_de_espera_por_prestamo_confirmado(m):
    s1 = m.srv.solicitar(m.est1.id, m.calc.id, d(22), d(25))
    m.srv.aprobar(m.duena.id, s1.id)
    a = m.srv.solicitar(m.est2.id, m.calc.id, d(24), d(26))
    b = m.srv.solicitar(m.est3.id, m.calc.id, d(25), d(27))
    info = m.srv.info_espera(m.srv.solicitud(b.id))
    assert info["posicion"] == 2 and info["total"] == 2
    assert info["ocupado_hasta"] == "2026-11-25"
    assert info["libre_desde"] == "2026-11-26"
    assert m.srv.info_espera(m.srv.solicitud(a.id))["posicion"] == 1


def test_info_de_espera_detras_de_una_pendiente(m):
    s1 = m.srv.solicitar(m.est1.id, m.calc.id, d(22), d(25))
    m.srv.aprobar(m.duena.id, s1.id)
    primera = m.srv.solicitar(m.est2.id, m.calc.id, d(24), d(26))
    segunda = m.srv.solicitar(m.est3.id, m.calc.id, d(25), d(26))
    m.srv.cancelar(m.est1.id, s1.id)                       # primera pasa a PENDIENTE
    info = m.srv.info_espera(m.srv.solicitud(segunda.id))
    assert info["ocupado_hasta"] is None
    assert info["detras_de"] == primera.id


def test_info_de_espera_solo_aplica_a_solicitudes_en_espera(m):
    s = m.srv.solicitar(m.est1.id, m.calc.id, d(22), d(25))
    assert m.srv.info_espera(s) is None
