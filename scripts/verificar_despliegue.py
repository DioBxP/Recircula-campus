"""Verificación de un despliegue de ReCircula Campus (HU-13).

Uso:
    python scripts/verificar_despliegue.py http://127.0.0.1:8000

Si la variable de entorno RECIRCULA_TOKEN_OPERACION está definida, también comprueba
/api/operacion con ese token. El valor nunca se imprime.

Comprueba, contra la aplicación en ejecución (solo biblioteca estándar):
  1. Salud y versión desplegada.
  2. Recorrido principal: solicitar → aprobar → entregar → devolver (HU-02..HU-05, RN-01..RN-03).
  3. Casos de error: fechas invertidas (400), aprobar sin permiso (403), recurso inexistente (404).
  4. Operación: sin token → 401; con token → 200 (CA-13.2).
Termina con código 1 si alguna comprobación falla.
"""
from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
from datetime import date, timedelta

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000").rstrip("/")
TOKEN = os.environ.get("RECIRCULA_TOKEN_OPERACION") or None
fallos: list[str] = []


def pedir(metodo: str, ruta: str, cuerpo: dict | None = None, usuario: int | None = None,
          cabeceras: dict | None = None) -> tuple[int, dict]:
    datos = json.dumps(cuerpo).encode() if cuerpo is not None else None
    req = urllib.request.Request(BASE + ruta, data=datos, method=metodo)
    req.add_header("Content-Type", "application/json")
    if usuario:
        req.add_header("X-Usuario-Id", str(usuario))
    for k, v in (cabeceras or {}).items():
        req.add_header(k, v)
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")


def comprobar(descripcion: str, condicion: bool, detalle: str = "") -> None:
    marca = "OK   " if condicion else "FALLA"
    print(f"  {marca} {descripcion}" + (f" · {detalle}" if detalle else ""))
    if not condicion:
        fallos.append(descripcion)


def main() -> int:
    print(f"Verificando {BASE}")

    print("1. Salud y versión")
    estado, salud = pedir("GET", "/api/salud")
    comprobar("GET /api/salud responde 200", estado == 200,
              f"versión {salud.get('version')} · commit {salud.get('commit')}")
    hoy = date.fromisoformat(salud.get("hoy", date.today().isoformat()))

    print("2. Recorrido principal")
    _, usuarios = pedir("GET", "/api/usuarios")
    estudiante = next(u for u in usuarios if u["rol"] == "SOLICITANTE")
    _, recursos = pedir("GET", "/api/recursos")
    recurso = next(r for r in recursos if r["estado"] == "DISPONIBLE" and not r["ocupado_en"]
                   and r["propietario"]["id"] != estudiante["id"])
    dueno = recurso["propietario"]["id"]
    ini, fin = hoy + timedelta(days=20), hoy + timedelta(days=22)
    estado, s = pedir("POST", "/api/solicitudes", {"recurso_id": recurso["id"],
                      "fecha_inicio": ini.isoformat(), "fecha_fin": fin.isoformat()},
                      usuario=estudiante["id"])
    comprobar(f"{estudiante['nombre']} solicita «{recurso['nombre']}»",
              estado == 201 and s.get("estado") == "PENDIENTE", f"HTTP {estado}, {s.get('estado')}")
    sid = s.get("id")
    for paso, esperado in (("aprobar", "APROBADA"), ("entregar", "ENTREGADA"),
                           ("devolver", "DEVUELTA")):
        estado, r = pedir("POST", f"/api/solicitudes/{sid}/{paso}", usuario=dueno)
        r = r.get("solicitud", r)
        comprobar(f"La propietaria hace «{paso}»", estado == 200 and r.get("estado") == esperado,
                  f"HTTP {estado}, {r.get('estado')}")

    print("3. Casos de error")
    estado, r = pedir("POST", "/api/solicitudes", {"recurso_id": recurso["id"],
                      "fecha_inicio": fin.isoformat(), "fecha_fin": ini.isoformat()},
                      usuario=estudiante["id"])
    comprobar("Fechas invertidas → 400 con mensaje claro", estado == 400 and bool(r.get("detalle")),
              r.get("detalle", ""))
    estado, nueva = pedir("POST", "/api/solicitudes", {"recurso_id": recurso["id"],
                          "fecha_inicio": (hoy + timedelta(days=25)).isoformat(),
                          "fecha_fin": (hoy + timedelta(days=26)).isoformat()},
                          usuario=estudiante["id"])
    estado, r = pedir("POST", f"/api/solicitudes/{nueva.get('id')}/aprobar",
                      usuario=estudiante["id"])
    comprobar("Un estudiante no puede aprobar → 403", estado == 403, r.get("detalle", ""))
    pedir("POST", f"/api/solicitudes/{nueva.get('id')}/cancelar", usuario=estudiante["id"])
    estado, r = pedir("GET", "/api/recursos/999999")
    comprobar("Recurso inexistente → 404", estado == 404, r.get("detalle", ""))

    print("4. Operación (secreto)")
    estado, r = pedir("GET", "/api/operacion")
    if TOKEN:
        comprobar("Sin token → 401", estado == 401)
        estado, r = pedir("GET", "/api/operacion", cabeceras={"X-Token-Operacion": TOKEN})
        comprobar("Con el token del entorno → 200",
                  estado == 200 and r.get("base_de_datos") == "ok",
                  f"peticiones {r.get('peticiones')}, errores 5xx {r.get('errores_5xx')}")
    else:
        comprobar("Sin token configurado → 503 (endpoint deshabilitado)", estado == 503)

    print("Resultado:", "TODO OK" if not fallos else f"{len(fallos)} comprobación(es) fallaron")
    return 1 if fallos else 0


if __name__ == "__main__":
    sys.exit(main())
