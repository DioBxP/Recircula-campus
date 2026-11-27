"""Prueba de integración del flujo principal a través de HTTP (guion de la demo).

Competencia por un recurso -> aprobación -> lista de espera -> entrega -> devolución
-> promoción -> avería -> reparación -> panel.
"""
from datetime import datetime

import pytest
from fastapi.testclient import TestClient

from app.api import create_app

pytestmark = pytest.mark.integracion

reloj = {"ahora": datetime(2026, 11, 20, 9, 0)}


@pytest.fixture
def cliente():
    reloj["ahora"] = datetime(2026, 11, 20, 9, 0)
    app = create_app(":memory:", reloj=lambda: reloj["ahora"], sembrar=True)
    with TestClient(app) as c:
        yield c
    app.state.servicio.repo.cerrar()


def como(usuario_id: int) -> dict:
    return {"X-Usuario-Id": str(usuario_id)}


def ids_por_nombre(cliente) -> dict:
    return {u["nombre"].split(" (")[0]: u["id"] for u in cliente.get("/api/usuarios").json()}


def recurso_por_nombre(cliente, nombre) -> dict:
    return next(r for r in cliente.get("/api/recursos").json() if r["nombre"] == nombre)


def test_flujo_principal_competencia_devolucion_y_reparacion(cliente):
    u = ids_por_nombre(cliente)
    ana, coord = u["Ana Torres"], u["Coordinación ReCircula"]
    carla, diego, elena = u["Carla Mena"], u["Diego Vera"], u["Elena Ruiz"]
    mouse = recurso_por_nombre(cliente, "Mouse inalámbrico")

    # 1) Dos estudiantes compiten por el mismo mouse en fechas que se cruzan
    s1 = cliente.post("/api/solicitudes", headers=como(carla), json={
        "recurso_id": mouse["id"], "fecha_inicio": "2026-11-20", "fecha_fin": "2026-11-24"})
    s2 = cliente.post("/api/solicitudes", headers=como(diego), json={
        "recurso_id": mouse["id"], "fecha_inicio": "2026-11-23", "fecha_fin": "2026-11-25"})
    assert s1.status_code == s2.status_code == 201
    assert s1.json()["estado"] == s2.json()["estado"] == "PENDIENTE"

    # 2) La propietaria aprueba la primera: la segunda pasa a lista de espera
    r = cliente.post(f"/api/solicitudes/{s1.json()['id']}/aprobar", headers=como(ana))
    assert r.status_code == 200 and r.json()["estado"] == "APROBADA"
    s2_estado = cliente.get("/api/solicitudes", params={"recurso_id": mouse["id"]}).json()
    assert {s["id"]: s["estado"] for s in s2_estado}[s2.json()["id"]] == "EN_ESPERA"

    # 3) Un tercer pedido sobre fechas confirmadas entra directo a la lista de espera
    s3 = cliente.post("/api/solicitudes", headers=como(elena), json={
        "recurso_id": mouse["id"], "fecha_inicio": "2026-11-21", "fecha_fin": "2026-11-22"})
    assert s3.json()["estado"] == "EN_ESPERA"
    assert recurso_por_nombre(cliente, "Mouse inalámbrico")["en_lista_de_espera"] == 2

    # 4) Entrega y devolución: se liberan fechas y avanza la lista (FIFO, sin auto-aprobar)
    assert cliente.post(f"/api/solicitudes/{s1.json()['id']}/entregar",
                        headers=como(ana)).json()["estado"] == "ENTREGADA"
    reloj["ahora"] = datetime(2026, 11, 21, 8, 0)
    dev = cliente.post(f"/api/solicitudes/{s1.json()['id']}/devolver", headers=como(ana)).json()
    assert dev["solicitud"]["estado"] == "DEVUELTA"
    # s2 (23-25) y s3 (21-22) no se cruzan entre sí: ambas avanzan, en orden de llegada
    assert [p["id"] for p in dev["promovidas"]] == [s2.json()["id"], s3.json()["id"]]
    assert all(p["estado"] == "PENDIENTE" for p in dev["promovidas"])

    # 5) Avería -> el mouse no se presta -> reparación -> vuelve a circular
    orden = cliente.post(f"/api/recursos/{mouse['id']}/averias", headers=como(diego),
                         json={"texto": "El clic derecho no responde"})
    assert orden.status_code == 201
    bloqueo = cliente.post(f"/api/solicitudes/{s2.json()['id']}/aprobar", headers=como(ana))
    assert bloqueo.status_code == 409 and bloqueo.json()["error"] == "recurso_no_prestable"

    oid = orden.json()["id"]
    for accion_ in ("iniciar", "completar"):
        assert cliente.post(f"/api/ordenes/{oid}/acciones", headers=como(coord),
                            json={"accion": accion_, "nota": "ok"}).status_code == 200
    assert recurso_por_nombre(cliente, "Mouse inalámbrico")["estado"] == "DISPONIBLE"
    aprobada = cliente.post(f"/api/solicitudes/{s2.json()['id']}/aprobar", headers=como(ana))
    assert aprobada.json()["estado"] == "APROBADA"

    # 6) El panel refleja préstamos completados, reparaciones y reutilización
    panel = cliente.get("/api/panel").json()
    assert panel["prestamos_completados"] == 4          # 3 de la semilla + este
    assert panel["reparaciones_completadas"] == 2       # 1 de la semilla + esta
    assert panel["recursos_reutilizados"] == 4


def test_cambio_de_requisito_mantenimiento_por_http(cliente):
    u = ids_por_nombre(cliente)
    calc = recurso_por_nombre(cliente, "Calculadora Casio fx-991")
    antes = cliente.get("/api/solicitudes", params={"recurso_id": calc["id"]}).json()

    r = cliente.post(f"/api/recursos/{calc['id']}/mantenimiento", headers=como(u["Ana Torres"]),
                     json={"texto": "Cambio de pilas y limpieza"})
    assert r.status_code == 200 and r.json()["estado"] == "EN_MANTENIMIENTO"
    despues = cliente.get("/api/solicitudes", params={"recurso_id": calc["id"]}).json()
    assert despues == antes  # ninguna solicitud se pierde ni cambia

    pendiente = next(s for s in despues if s["estado"] == "PENDIENTE")
    assert cliente.post(f"/api/solicitudes/{pendiente['id']}/aprobar",
                        headers=como(u["Ana Torres"])).status_code == 409
    assert cliente.post(f"/api/recursos/{calc['id']}/reactivar",
                        headers=como(u["Ana Torres"])).json()["estado"] == "DISPONIBLE"
    assert cliente.post(f"/api/solicitudes/{pendiente['id']}/aprobar",
                        headers=como(u["Ana Torres"])).json()["estado"] == "APROBADA"


def test_filtro_de_disponibilidad_por_fechas(cliente):
    datos = cliente.get("/api/recursos", params={"desde": "2026-11-21", "hasta": "2026-11-22"})
    por_nombre = {r["nombre"]: r for r in datos.json()}
    assert por_nombre["Kit Raspberry Pi 4"]["disponible_en_periodo"] is False  # prestado
    assert por_nombre["Teclado USB"]["disponible_en_periodo"] is False         # averiado
    assert por_nombre["Multímetro digital"]["disponible_en_periodo"] is True


def test_interfaz_web_se_sirve(cliente):
    r = cliente.get("/")
    assert r.status_code == 200 and "ReCircula Campus" in r.text
    assert cliente.get("/static/app.js").status_code == 200


def test_prototipo_antes_y_despues_de_la_mejora_de_espera():
    """Experimento Lean Startup: misma situación, con y sin la explicación de la espera."""
    hora = lambda: datetime(2026, 11, 20, 9, 0)  # noqa: E731
    resultados = {}
    for mejora in (False, True):
        app = create_app(":memory:", reloj=hora, sembrar=True, mejora_espera=mejora)
        with TestClient(app) as c:
            u = ids_por_nombre(c)
            calc = recurso_por_nombre(c, "Calculadora Casio fx-991")
            pendientes = c.get("/api/solicitudes", params={"recurso_id": calc["id"],
                                                           "estado": "PENDIENTE"}).json()
            c.post(f"/api/solicitudes/{pendientes[0]['id']}/aprobar", headers=como(u["Ana Torres"]))
            espera = c.get("/api/solicitudes", params={"estado": "EN_ESPERA"}).json()[0]
            resultados[mejora] = (c.get("/api/salud").json()["prototipo"], espera["espera"])
        app.state.servicio.repo.cerrar()
    assert resultados[False] == ("antes", None)
    version, info = resultados[True]
    assert version == "despues" and info["posicion"] == 1 and info["ocupado_hasta"]
