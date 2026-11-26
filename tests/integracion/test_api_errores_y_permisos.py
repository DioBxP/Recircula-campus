"""RNF-02 control de acceso y RNF-03 manejo de errores, verificados por HTTP."""
from datetime import datetime

import pytest
from fastapi.testclient import TestClient

from app.api import create_app

pytestmark = pytest.mark.integracion


@pytest.fixture
def cliente():
    app = create_app(":memory:", reloj=lambda: datetime(2026, 11, 20, 9, 0), sembrar=True)
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c
    app.state.servicio.repo.cerrar()


def usuario(cliente, rol):
    return next(u["id"] for u in cliente.get("/api/usuarios").json() if u["rol"] == rol)


def assert_error(r, http, codigo):
    assert r.status_code == http, r.text
    cuerpo = r.json()
    assert set(cuerpo) == {"error", "detalle"}
    assert cuerpo["error"] == codigo
    assert cuerpo["detalle"]  # mensaje legible para la persona usuaria


def test_sin_identificacion_no_se_puede_operar(cliente):
    r = cliente.post("/api/solicitudes", json={
        "recurso_id": 1, "fecha_inicio": "2026-11-22", "fecha_fin": "2026-11-23"})
    assert_error(r, 403, "permiso_denegado")


def test_identificacion_inexistente(cliente):
    r = cliente.post("/api/solicitudes", headers={"X-Usuario-Id": "999"}, json={
        "recurso_id": 1, "fecha_inicio": "2026-11-22", "fecha_fin": "2026-11-23"})
    assert_error(r, 403, "permiso_denegado")


def test_solicitante_no_aprueba(cliente):
    estudiante = usuario(cliente, "SOLICITANTE")
    pendiente = cliente.get("/api/solicitudes", params={"estado": "PENDIENTE"}).json()[0]
    r = cliente.post(f"/api/solicitudes/{pendiente['id']}/aprobar",
                     headers={"X-Usuario-Id": str(estudiante)})
    assert_error(r, 403, "permiso_denegado")


def test_solicitante_no_gestiona_ordenes(cliente):
    estudiante = usuario(cliente, "SOLICITANTE")
    orden = cliente.get("/api/ordenes", params={"estado": "ABIERTA"}).json()[0]
    r = cliente.post(f"/api/ordenes/{orden['id']}/acciones",
                     headers={"X-Usuario-Id": str(estudiante)}, json={"accion": "iniciar"})
    assert_error(r, 403, "permiso_denegado")


def test_recurso_inexistente_404(cliente):
    assert_error(cliente.get("/api/recursos/9999"), 404, "no_encontrado")


def test_fechas_invertidas_400(cliente):
    estudiante = {"X-Usuario-Id": str(usuario(cliente, "SOLICITANTE"))}
    r = cliente.post("/api/solicitudes", headers=estudiante, json={
        "recurso_id": 1, "fecha_inicio": "2026-11-25", "fecha_fin": "2026-11-22"})
    assert_error(r, 400, "validacion")


def test_cuerpo_mal_formado_400_en_espanol(cliente):
    r = cliente.post("/api/solicitudes", headers={"X-Usuario-Id": "1"},
                     json={"recurso_id": "abc", "fecha_inicio": "no-es-fecha"})
    assert_error(r, 400, "validacion")
    assert "fecha_inicio" in r.json()["detalle"]


def test_transicion_invalida_409(cliente):
    coord = usuario(cliente, "COORDINADOR")
    devuelta = cliente.get("/api/solicitudes", params={"estado": "DEVUELTA"}).json()[0]
    r = cliente.post(f"/api/solicitudes/{devuelta['id']}/aprobar",
                     headers={"X-Usuario-Id": str(coord)})
    assert_error(r, 409, "transicion_invalida")


def test_error_inesperado_no_filtra_detalles_internos(cliente, monkeypatch):
    srv = cliente.app.state.servicio

    def falla():
        raise RuntimeError("sqlite: ruta secreta /var/db")

    monkeypatch.setattr(srv, "panel", falla)
    r = cliente.get("/api/panel")
    assert_error(r, 500, "interno")
    assert "sqlite" not in r.text and "/var/db" not in r.text
