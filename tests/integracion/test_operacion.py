"""HU-13 · Operación del servicio desplegado.

Criterios de aceptación:
- CA-13.1 `/api/salud` informa la versión y el commit desplegados (para saber qué está corriendo).
- CA-13.2 `/api/operacion` exige el token de operación, que llega por variable de entorno:
  sin token configurado responde 503; sin cabecera o con un valor incorrecto, 401.
- CA-13.3 Ni las respuestas ni los registros muestran el valor del token.
- CA-13.4 Cada petición deja una línea de registro con método, ruta, estado y duración.
"""
import logging
from datetime import datetime

import pytest
from fastapi.testclient import TestClient

from app import __version__
from app.api import create_app

pytestmark = pytest.mark.integracion

TOKEN = "valor-de-prueba-no-real"


def reloj():
    return datetime(2026, 11, 28, 9, 0)


@pytest.fixture
def cliente():
    app = create_app(":memory:", reloj=reloj, sembrar=True, token_operacion=TOKEN,
                     version="9.9.9", commit="abc1234")
    with TestClient(app) as c:
        yield c
    app.state.servicio.repo.cerrar()


def test_salud_informa_version_y_commit(cliente):
    datos = cliente.get("/api/salud").json()
    assert datos["version"] == "9.9.9"
    assert datos["commit"] == "abc1234"


def test_version_por_defecto_es_la_del_paquete():
    app = create_app(":memory:", reloj=reloj)
    with TestClient(app) as c:
        assert c.get("/api/salud").json()["version"] == __version__
    app.state.servicio.repo.cerrar()


def test_operacion_sin_token_configurado_responde_503():
    app = create_app(":memory:", reloj=reloj)
    with TestClient(app) as c:
        r = c.get("/api/operacion", headers={"X-Token-Operacion": "cualquiera"})
    app.state.servicio.repo.cerrar()
    assert r.status_code == 503
    assert r.json()["error"] == "no_configurado"


@pytest.mark.parametrize("cabeceras", [{}, {"X-Token-Operacion": "incorrecto"}])
def test_operacion_rechaza_token_ausente_o_incorrecto(cliente, cabeceras):
    r = cliente.get("/api/operacion", headers=cabeceras)
    assert r.status_code == 401
    assert TOKEN not in r.text


def test_operacion_con_token_correcto_resume_el_estado(cliente):
    cliente.get("/api/recursos")
    r = cliente.get("/api/operacion", headers={"X-Token-Operacion": TOKEN})
    assert r.status_code == 200
    datos = r.json()
    assert datos["version"] == "9.9.9"
    assert datos["base_de_datos"] == "ok"
    assert datos["conteos"]["recursos"] >= 8
    assert datos["peticiones"] >= 1
    assert TOKEN not in r.text


def test_cada_peticion_queda_registrada_sin_el_token(cliente, caplog):
    with caplog.at_level(logging.INFO, logger="recircula.acceso"):
        cliente.get("/api/operacion", headers={"X-Token-Operacion": TOKEN})
        cliente.get("/api/no-existe")
    lineas = [r.getMessage() for r in caplog.records if r.name == "recircula.acceso"]
    assert any("GET /api/operacion 200" in linea for linea in lineas)
    assert any("GET /api/no-existe 404" in linea for linea in lineas)
    assert all(TOKEN not in linea for linea in lineas)
