"""API HTTP (FastAPI) e interfaz web de ReCircula Campus.

Identificación simulada: el cliente envía la cabecera `X-Usuario-Id` con un usuario
ficticio. No hay contraseñas ni datos reales (prototipo académico).
"""
from __future__ import annotations

import hmac
import logging
import time
from collections.abc import Callable
from datetime import date, datetime
from pathlib import Path

from fastapi import FastAPI, Header, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app import __version__
from app.dominio import (
    ConflictoDeFechas,
    ErrorDominio,
    ErrorValidacion,
    NoEncontrado,
    OrdenReparacion,
    Periodo,
    PermisoDenegado,
    Recurso,
    RecursoNoPrestable,
    Solicitud,
    TransicionInvalida,
)
from app.repositorio import Repositorio
from app.servicios import ServicioReCircula

log = logging.getLogger("recircula")
log_acceso = logging.getLogger("recircula.acceso")
ESTATICOS = Path(__file__).parent / "static"

#: Traducción estable de errores de dominio a códigos HTTP (RNF-03).
ESTADO_HTTP: dict[type[ErrorDominio], int] = {
    ErrorValidacion: 400,
    PermisoDenegado: 403,
    NoEncontrado: 404,
    ConflictoDeFechas: 409,
    TransicionInvalida: 409,
    RecursoNoPrestable: 409,
}


# --- Esquemas de entrada --------------------------------------------------------

class RecursoIn(BaseModel):
    nombre: str
    categoria: str
    descripcion: str = ""


class SolicitudIn(BaseModel):
    recurso_id: int
    fecha_inicio: date
    fecha_fin: date


class TextoIn(BaseModel):
    texto: str = ""


class AccionOrdenIn(BaseModel):
    accion: str = Field(description="iniciar | completar | descartar")
    nota: str = ""


# --- Serialización -----------------------------------------------------------------

def _rango(p: Periodo) -> dict:
    return {"inicio": p.inicio.isoformat(), "fin": p.fin.isoformat()}


def create_app(ruta_db: str = ":memory:", reloj: Callable[[], datetime] = datetime.now,
               sembrar: bool = False, mejora_espera: bool = True,
               token_operacion: str | None = None, version: str | None = None,
               commit: str | None = None) -> FastAPI:
    """`mejora_espera=False` reproduce el prototipo "antes" del experimento Lean Startup:
    la solicitud en espera solo muestra una nota fija, sin posición ni fecha.

    `token_operacion` protege `/api/operacion`; llega desde una variable de entorno o un
    secreto del pipeline y nunca se escribe en respuestas ni en registros (HU-13)."""
    version = version or __version__
    commit = commit or "local"
    repo = Repositorio(ruta_db)
    srv = ServicioReCircula(repo, reloj)
    if sembrar and not repo.listar_usuarios():
        from app.semilla import sembrar_datos

        sembrar_datos(srv)

    app = FastAPI(title="ReCircula Campus", version=version,
                  description="Préstamo y reparación de tecnología estudiantil (MVP académico)")
    app.state.servicio = srv
    app.state.commit = commit
    metricas = {"peticiones": 0, "errores_5xx": 0, "inicio": time.monotonic(),
                "iniciado_en": datetime.now().isoformat(timespec="seconds")}

    # --- registro de acceso (CA-13.4): una línea por petición, sin cabeceras ---------
    @app.middleware("http")
    async def _registrar(request: Request, siguiente):
        t0 = time.perf_counter()
        estado_http = 500
        try:
            respuesta = await siguiente(request)
            estado_http = respuesta.status_code
            return respuesta
        finally:
            ms = (time.perf_counter() - t0) * 1000
            metricas["peticiones"] += 1
            if estado_http >= 500:
                metricas["errores_5xx"] += 1
            usuario = request.headers.get("x-usuario-id", "-")
            log_acceso.info("%s %s %s %.1fms usuario=%s", request.method, request.url.path,
                            estado_http, ms, usuario if usuario.isdigit() else "-")

    # --- manejo de errores (RNF-03) ---------------------------------------------
    @app.exception_handler(ErrorDominio)
    async def _error_dominio(_: Request, e: ErrorDominio):
        return JSONResponse(status_code=ESTADO_HTTP.get(type(e), 400),
                            content={"error": e.codigo, "detalle": e.detalle})

    @app.exception_handler(RequestValidationError)
    async def _error_validacion(_: Request, e: RequestValidationError):
        campos = sorted({".".join(str(x) for x in err["loc"][1:]) for err in e.errors()})
        return JSONResponse(status_code=400, content={
            "error": "validacion",
            "detalle": f"Datos inválidos o incompletos en: {', '.join(campos) or 'la petición'}",
        })

    @app.exception_handler(Exception)
    async def _error_inesperado(_: Request, e: Exception):
        log.exception("Error no controlado")  # el detalle queda en el log, no en la respuesta
        return JSONResponse(status_code=500, content={
            "error": "interno", "detalle": "Ocurrió un error inesperado. Intente nuevamente."})

    # --- helpers ------------------------------------------------------------------
    nombres: dict[int, str] = {}

    def nombre(usuario_id: int) -> str:
        if usuario_id not in nombres:
            u = repo.obtener_usuario(usuario_id)
            nombres[usuario_id] = u.nombre if u else f"#{usuario_id}"
        return nombres[usuario_id]

    def recurso_json(r: Recurso, periodo: Periodo | None = None) -> dict:
        todas = repo.solicitudes_de_recurso(r.id)
        datos = {
            "id": r.id, "nombre": r.nombre, "categoria": r.categoria,
            "descripcion": r.descripcion, "estado": r.estado.value,
            "motivo_estado": r.motivo_estado,
            "propietario": {"id": r.propietario_id, "nombre": nombre(r.propietario_id)},
            "ocupado_en": [_rango(s.periodo) for s in todas if s.ocupa_calendario],
            "en_lista_de_espera": sum(1 for s in todas if s.estado.value == "EN_ESPERA"),
        }
        if periodo:
            datos["disponible_en_periodo"] = srv.disponible_en(r, periodo)
        return datos

    def solicitud_json(s: Solicitud) -> dict:
        r = repo.obtener_recurso(s.recurso_id)
        espera = srv.info_espera(s) if mejora_espera else None
        return {
            "espera": espera,
            "id": s.id, "estado": s.estado.value, "nota": s.nota,
            "recurso": {"id": s.recurso_id, "nombre": r.nombre if r else "?",
                        "propietario_id": r.propietario_id if r else None},
            "solicitante": {"id": s.solicitante_id, "nombre": nombre(s.solicitante_id)},
            "periodo": _rango(s.periodo),
            "fecha_devolucion": s.fecha_devolucion.isoformat() if s.fecha_devolucion else None,
            "creada_en": s.creada_en,
        }

    def orden_json(o: OrdenReparacion) -> dict:
        r = repo.obtener_recurso(o.recurso_id)
        return {
            "id": o.id, "estado": o.estado.value, "descripcion": o.descripcion,
            "recurso": {"id": o.recurso_id, "nombre": r.nombre if r else "?"},
            "reportada_por": {"id": o.reportada_por, "nombre": nombre(o.reportada_por)},
            "historial": [{"estado": e.estado.value, "usuario": nombre(e.usuario_id),
                           "nota": e.nota, "registrado_en": e.registrado_en}
                          for e in o.historial],
        }

    Usuario = Header(default=None, alias="X-Usuario-Id")

    # --- rutas --------------------------------------------------------------------
    @app.get("/api/salud")
    def salud():
        return {"estado": "ok", "version": version, "commit": commit,
                "hoy": srv.hoy().isoformat(),
                "prototipo": "despues" if mejora_espera else "antes"}

    @app.get("/api/operacion")
    def operacion(x_token_operacion: str | None = Header(default=None)):
        """Resumen operativo para verificar un despliegue (CA-13.2, CA-13.3)."""
        if not token_operacion:
            return JSONResponse(status_code=503, content={
                "error": "no_configurado",
                "detalle": "Defina RECIRCULA_TOKEN_OPERACION para habilitar este recurso."})
        if not x_token_operacion or not hmac.compare_digest(
                x_token_operacion.encode(), token_operacion.encode()):
            return JSONResponse(status_code=401, content={
                "error": "no_autorizado", "detalle": "Token de operación ausente o incorrecto."})
        try:
            conteos = repo.conteos()
            base = "ok"
        except Exception:  # pragma: no cover - solo si la base no responde
            log.exception("La base de datos no responde")
            conteos, base = {}, "error"
        return {"version": version, "commit": commit, "iniciado_en": metricas["iniciado_en"],
                "segundos_activo": round(time.monotonic() - metricas["inicio"]),
                "peticiones": metricas["peticiones"], "errores_5xx": metricas["errores_5xx"],
                "base_de_datos": base, "conteos": conteos}

    @app.get("/api/usuarios")
    def usuarios():
        return [{"id": u.id, "nombre": u.nombre, "rol": u.rol.value}
                for u in repo.listar_usuarios()]

    @app.get("/api/recursos")
    def listar_recursos(categoria: str | None = None, desde: date | None = None,
                        hasta: date | None = None):
        periodo = Periodo(desde, hasta) if desde and hasta else None
        return [recurso_json(r, periodo) for r in repo.listar_recursos(categoria)]

    @app.post("/api/recursos", status_code=201)
    def publicar(datos: RecursoIn, usuario_id: int | None = Usuario):
        r = srv.publicar_recurso(usuario_id, datos.nombre, datos.categoria, datos.descripcion)
        return recurso_json(r)

    @app.get("/api/recursos/{recurso_id}")
    def detalle_recurso(recurso_id: int):
        return recurso_json(srv.recurso(recurso_id))

    @app.post("/api/recursos/{recurso_id}/averias", status_code=201)
    def reportar_averia(recurso_id: int, datos: TextoIn, usuario_id: int | None = Usuario):
        return orden_json(srv.reportar_averia(usuario_id, recurso_id, datos.texto))

    @app.post("/api/recursos/{recurso_id}/mantenimiento")
    def iniciar_mantenimiento(recurso_id: int, datos: TextoIn,
                              usuario_id: int | None = Usuario):
        return recurso_json(srv.iniciar_mantenimiento(usuario_id, recurso_id, datos.texto))

    @app.post("/api/recursos/{recurso_id}/reactivar")
    def finalizar_mantenimiento(recurso_id: int, usuario_id: int | None = Usuario):
        return recurso_json(srv.finalizar_mantenimiento(usuario_id, recurso_id))

    @app.get("/api/solicitudes")
    def listar_solicitudes(recurso_id: int | None = None, estado: str | None = None,
                           solicitante_id: int | None = None):
        return [solicitud_json(s) for s in
                repo.listar_solicitudes(recurso_id, estado, solicitante_id)]

    @app.post("/api/solicitudes", status_code=201)
    def solicitar(datos: SolicitudIn, usuario_id: int | None = Usuario):
        s = srv.solicitar(usuario_id, datos.recurso_id, datos.fecha_inicio, datos.fecha_fin)
        return solicitud_json(s)

    @app.post("/api/solicitudes/{solicitud_id}/aprobar")
    def aprobar(solicitud_id: int, usuario_id: int | None = Usuario):
        return solicitud_json(srv.aprobar(usuario_id, solicitud_id))

    @app.post("/api/solicitudes/{solicitud_id}/rechazar")
    def rechazar(solicitud_id: int, datos: TextoIn | None = None,
                 usuario_id: int | None = Usuario):
        motivo = datos.texto if datos else ""
        return solicitud_json(srv.rechazar(usuario_id, solicitud_id, motivo))

    @app.post("/api/solicitudes/{solicitud_id}/entregar")
    def entregar(solicitud_id: int, usuario_id: int | None = Usuario):
        return solicitud_json(srv.entregar(usuario_id, solicitud_id))

    @app.post("/api/solicitudes/{solicitud_id}/devolver")
    def devolver(solicitud_id: int, usuario_id: int | None = Usuario):
        r = srv.devolver(usuario_id, solicitud_id)
        return {"solicitud": solicitud_json(r.solicitud),
                "promovidas": [solicitud_json(s) for s in r.promovidas]}

    @app.post("/api/solicitudes/{solicitud_id}/cancelar")
    def cancelar(solicitud_id: int, usuario_id: int | None = Usuario):
        r = srv.cancelar(usuario_id, solicitud_id)
        return {"solicitud": solicitud_json(r.solicitud),
                "promovidas": [solicitud_json(s) for s in r.promovidas]}

    @app.get("/api/ordenes")
    def listar_ordenes(estado: str | None = None):
        return [orden_json(o) for o in repo.listar_ordenes(estado)]

    @app.post("/api/ordenes/{orden_id}/acciones")
    def avanzar_orden(orden_id: int, datos: AccionOrdenIn, usuario_id: int | None = Usuario):
        return orden_json(srv.avanzar_orden(usuario_id, orden_id, datos.accion, datos.nota))

    @app.get("/api/panel")
    def panel():
        return srv.panel()

    # --- interfaz web ---------------------------------------------------------------
    app.mount("/static", StaticFiles(directory=ESTATICOS), name="static")

    @app.get("/", include_in_schema=False)
    def inicio():
        return FileResponse(ESTATICOS / "index.html")

    return app
