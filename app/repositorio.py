"""Persistencia en SQLite (biblioteca estándar, sin servicios externos ni secretos).

Las transacciones usan BEGIN IMMEDIATE + un candado de proceso, de modo que dos
aprobaciones simultáneas sobre el mismo recurso se serializan (RN-01).
"""
from __future__ import annotations

import sqlite3
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import date

from app.dominio import (
    EstadoOrden,
    EstadoRecurso,
    EstadoSolicitud,
    EventoOrden,
    OrdenReparacion,
    Periodo,
    Recurso,
    Rol,
    Solicitud,
    Usuario,
)

ESQUEMA = """
CREATE TABLE IF NOT EXISTS usuarios (
    id INTEGER PRIMARY KEY,
    nombre TEXT NOT NULL,
    rol TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS recursos (
    id INTEGER PRIMARY KEY,
    nombre TEXT NOT NULL,
    categoria TEXT NOT NULL,
    descripcion TEXT NOT NULL DEFAULT '',
    propietario_id INTEGER NOT NULL REFERENCES usuarios(id),
    estado TEXT NOT NULL,
    motivo_estado TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS solicitudes (
    id INTEGER PRIMARY KEY,
    recurso_id INTEGER NOT NULL REFERENCES recursos(id),
    solicitante_id INTEGER NOT NULL REFERENCES usuarios(id),
    fecha_inicio TEXT NOT NULL,
    fecha_fin TEXT NOT NULL,
    estado TEXT NOT NULL,
    fecha_devolucion TEXT,
    creada_en TEXT NOT NULL,
    nota TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS ix_solicitudes_recurso ON solicitudes(recurso_id, estado);
CREATE TABLE IF NOT EXISTS ordenes (
    id INTEGER PRIMARY KEY,
    recurso_id INTEGER NOT NULL REFERENCES recursos(id),
    descripcion TEXT NOT NULL,
    reportada_por INTEGER NOT NULL REFERENCES usuarios(id),
    estado TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS eventos_orden (
    id INTEGER PRIMARY KEY,
    orden_id INTEGER NOT NULL REFERENCES ordenes(id),
    estado TEXT NOT NULL,
    usuario_id INTEGER NOT NULL,
    nota TEXT NOT NULL,
    registrado_en TEXT NOT NULL
);
"""


class Repositorio:
    def __init__(self, ruta: str = ":memory:"):
        self._con = sqlite3.connect(ruta, check_same_thread=False, isolation_level=None)
        self._con.row_factory = sqlite3.Row
        self._con.execute("PRAGMA foreign_keys = ON")
        self._con.executescript(ESQUEMA)
        self._candado = threading.RLock()
        self._profundidad = 0

    def cerrar(self) -> None:
        self._con.close()

    @contextmanager
    def transaccion(self) -> Iterator[None]:
        """Transacción atómica y serializada; admite anidamiento."""
        with self._candado:
            externa = self._profundidad == 0
            if externa:
                self._con.execute("BEGIN IMMEDIATE")
            self._profundidad += 1
            try:
                yield
            except BaseException:
                self._profundidad -= 1
                if externa:
                    self._con.execute("ROLLBACK")
                raise
            else:
                self._profundidad -= 1
                if externa:
                    self._con.execute("COMMIT")

    def _q(self, sql: str, params: tuple = ()) -> list[sqlite3.Row]:
        with self._candado:
            return self._con.execute(sql, params).fetchall()

    def _x(self, sql: str, params: tuple = ()) -> int:
        with self._candado:
            return self._con.execute(sql, params).lastrowid or 0

    def conteos(self) -> dict[str, int]:
        """Totales por tabla para la verificación operativa (HU-13)."""
        tablas = ("usuarios", "recursos", "solicitudes", "ordenes")
        return {t: self._q(f"SELECT COUNT(*) AS n FROM {t}")[0]["n"] for t in tablas}

    # --- usuarios -----------------------------------------------------------
    @staticmethod
    def _usuario(f: sqlite3.Row) -> Usuario:
        return Usuario(f["id"], f["nombre"], Rol(f["rol"]))

    def crear_usuario(self, nombre: str, rol: Rol) -> Usuario:
        nuevo_id = self._x("INSERT INTO usuarios (nombre, rol) VALUES (?, ?)", (nombre, rol.value))
        return Usuario(nuevo_id, nombre, rol)

    def obtener_usuario(self, usuario_id: int) -> Usuario | None:
        filas = self._q("SELECT * FROM usuarios WHERE id = ?", (usuario_id,))
        return self._usuario(filas[0]) if filas else None

    def listar_usuarios(self) -> list[Usuario]:
        return [self._usuario(f) for f in self._q("SELECT * FROM usuarios ORDER BY id")]

    # --- recursos -----------------------------------------------------------
    @staticmethod
    def _recurso(f: sqlite3.Row) -> Recurso:
        return Recurso(
            id=f["id"], nombre=f["nombre"], categoria=f["categoria"],
            propietario_id=f["propietario_id"], estado=EstadoRecurso(f["estado"]),
            descripcion=f["descripcion"], motivo_estado=f["motivo_estado"],
        )

    def crear_recurso(self, nombre: str, categoria: str, descripcion: str,
                      propietario_id: int) -> Recurso:
        nuevo_id = self._x(
            "INSERT INTO recursos (nombre, categoria, descripcion, propietario_id, estado) "
            "VALUES (?, ?, ?, ?, ?)",
            (nombre, categoria, descripcion, propietario_id, EstadoRecurso.DISPONIBLE.value),
        )
        return self.obtener_recurso(nuevo_id)  # type: ignore[return-value]

    def obtener_recurso(self, recurso_id: int) -> Recurso | None:
        filas = self._q("SELECT * FROM recursos WHERE id = ?", (recurso_id,))
        return self._recurso(filas[0]) if filas else None

    def listar_recursos(self, categoria: str | None = None) -> list[Recurso]:
        if categoria:
            filas = self._q("SELECT * FROM recursos WHERE categoria = ? ORDER BY id", (categoria,))
        else:
            filas = self._q("SELECT * FROM recursos ORDER BY id")
        return [self._recurso(f) for f in filas]

    def guardar_recurso(self, r: Recurso) -> None:
        self._x("UPDATE recursos SET estado = ?, motivo_estado = ? WHERE id = ?",
                (r.estado.value, r.motivo_estado, r.id))

    # --- solicitudes --------------------------------------------------------
    @staticmethod
    def _solicitud(f: sqlite3.Row) -> Solicitud:
        return Solicitud(
            id=f["id"], recurso_id=f["recurso_id"], solicitante_id=f["solicitante_id"],
            periodo=Periodo(date.fromisoformat(f["fecha_inicio"]),
                            date.fromisoformat(f["fecha_fin"])),
            estado=EstadoSolicitud(f["estado"]),
            fecha_devolucion=(date.fromisoformat(f["fecha_devolucion"])
                              if f["fecha_devolucion"] else None),
            creada_en=f["creada_en"], nota=f["nota"],
        )

    def crear_solicitud(self, recurso_id: int, solicitante_id: int, periodo: Periodo,
                        estado: EstadoSolicitud, creada_en: str, nota: str = "") -> Solicitud:
        nuevo_id = self._x(
            "INSERT INTO solicitudes (recurso_id, solicitante_id, fecha_inicio, fecha_fin, "
            "estado, creada_en, nota) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (recurso_id, solicitante_id, periodo.inicio.isoformat(), periodo.fin.isoformat(),
             estado.value, creada_en, nota),
        )
        return self.obtener_solicitud(nuevo_id)  # type: ignore[return-value]

    def obtener_solicitud(self, solicitud_id: int) -> Solicitud | None:
        filas = self._q("SELECT * FROM solicitudes WHERE id = ?", (solicitud_id,))
        return self._solicitud(filas[0]) if filas else None

    def solicitudes_de_recurso(self, recurso_id: int) -> list[Solicitud]:
        filas = self._q("SELECT * FROM solicitudes WHERE recurso_id = ? ORDER BY id",
                        (recurso_id,))
        return [self._solicitud(f) for f in filas]

    def listar_solicitudes(self, recurso_id: int | None = None, estado: str | None = None,
                           solicitante_id: int | None = None) -> list[Solicitud]:
        condiciones, params = [], []
        for columna, valor in (("recurso_id", recurso_id), ("estado", estado),
                               ("solicitante_id", solicitante_id)):
            if valor is not None:
                condiciones.append(f"{columna} = ?")
                params.append(valor)
        where = f"WHERE {' AND '.join(condiciones)}" if condiciones else ""
        filas = self._q(f"SELECT * FROM solicitudes {where} ORDER BY id", tuple(params))
        return [self._solicitud(f) for f in filas]

    def guardar_solicitud(self, s: Solicitud) -> None:
        self._x(
            "UPDATE solicitudes SET estado = ?, fecha_devolucion = ?, nota = ? WHERE id = ?",
            (s.estado.value, s.fecha_devolucion.isoformat() if s.fecha_devolucion else None,
             s.nota, s.id),
        )

    # --- órdenes de reparación ---------------------------------------------
    def _orden(self, f: sqlite3.Row) -> OrdenReparacion:
        eventos = [
            EventoOrden(EstadoOrden(e["estado"]), e["usuario_id"], e["nota"], e["registrado_en"])
            for e in self._q("SELECT * FROM eventos_orden WHERE orden_id = ? ORDER BY id",
                             (f["id"],))
        ]
        return OrdenReparacion(f["id"], f["recurso_id"], f["descripcion"], f["reportada_por"],
                               EstadoOrden(f["estado"]), eventos)

    def crear_orden(self, recurso_id: int, descripcion: str, reportada_por: int,
                    momento: str) -> OrdenReparacion:
        nuevo_id = self._x(
            "INSERT INTO ordenes (recurso_id, descripcion, reportada_por, estado) "
            "VALUES (?, ?, ?, ?)",
            (recurso_id, descripcion, reportada_por, EstadoOrden.ABIERTA.value),
        )
        self._x("INSERT INTO eventos_orden (orden_id, estado, usuario_id, nota, registrado_en) "
                "VALUES (?, ?, ?, ?, ?)",
                (nuevo_id, EstadoOrden.ABIERTA.value, reportada_por, descripcion, momento))
        return self.obtener_orden(nuevo_id)  # type: ignore[return-value]

    def obtener_orden(self, orden_id: int) -> OrdenReparacion | None:
        filas = self._q("SELECT * FROM ordenes WHERE id = ?", (orden_id,))
        return self._orden(filas[0]) if filas else None

    def listar_ordenes(self, estado: str | None = None) -> list[OrdenReparacion]:
        if estado:
            filas = self._q("SELECT * FROM ordenes WHERE estado = ? ORDER BY id", (estado,))
        else:
            filas = self._q("SELECT * FROM ordenes ORDER BY id")
        return [self._orden(f) for f in filas]

    def guardar_orden(self, o: OrdenReparacion) -> None:
        """Actualiza el estado y agrega solo los eventos nuevos (historial inmutable)."""
        self._x("UPDATE ordenes SET estado = ? WHERE id = ?", (o.estado.value, o.id))
        ya_guardados = self._q("SELECT COUNT(*) AS n FROM eventos_orden WHERE orden_id = ?",
                               (o.id,))[0]["n"]
        for e in o.historial[ya_guardados:]:
            self._x("INSERT INTO eventos_orden (orden_id, estado, usuario_id, nota, registrado_en)"
                    " VALUES (?, ?, ?, ?, ?)",
                    (o.id, e.estado.value, e.usuario_id, e.nota, e.registrado_en))

    # --- panel --------------------------------------------------------------
    def contar(self, sql: str, params: tuple = ()) -> int:
        return int(self._q(sql, params)[0][0])
