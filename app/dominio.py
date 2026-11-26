"""Modelo de dominio de ReCircula Campus.

Contiene entidades, estados y reglas de negocio puras (sin base de datos ni HTTP),
para que puedan probarse de forma aislada (TDD).
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from enum import Enum

# ---------------------------------------------------------------------------
# Errores de dominio: cada uno lleva un código estable que la API traduce a HTTP
# ---------------------------------------------------------------------------


class ErrorDominio(Exception):
    codigo = "error_dominio"

    def __init__(self, detalle: str):
        super().__init__(detalle)
        self.detalle = detalle


class ErrorValidacion(ErrorDominio):
    codigo = "validacion"


class RecursoNoPrestable(ErrorDominio):
    codigo = "recurso_no_prestable"


# ---------------------------------------------------------------------------
# Objetos de valor
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Periodo:
    """Rango de fechas inclusivo [inicio, fin] de un préstamo."""

    inicio: date
    fin: date

    def __post_init__(self) -> None:
        if self.fin < self.inicio:
            raise ErrorValidacion("La fecha de fin no puede ser anterior a la de inicio")

    def se_superpone(self, otro: Periodo) -> bool:
        """RN-01: dos periodos chocan si comparten al menos un día."""
        return self.inicio <= otro.fin and otro.inicio <= self.fin


# ---------------------------------------------------------------------------
# Recurso
# ---------------------------------------------------------------------------


class EstadoRecurso(str, Enum):
    DISPONIBLE = "DISPONIBLE"
    AVERIADO = "AVERIADO"
    EN_MANTENIMIENTO = "EN_MANTENIMIENTO"
    RETIRADO = "RETIRADO"


_MOTIVO_NO_PRESTABLE = {
    EstadoRecurso.AVERIADO: "tiene una avería reportada",
    EstadoRecurso.EN_MANTENIMIENTO: "está retirado temporalmente por mantenimiento",
    EstadoRecurso.RETIRADO: "fue retirado definitivamente de circulación",
}


@dataclass
class Recurso:
    id: int
    nombre: str
    categoria: str
    propietario_id: int
    estado: EstadoRecurso = EstadoRecurso.DISPONIBLE
    descripcion: str = ""

    def validar_prestable(self) -> None:
        """RN-02: solo un recurso DISPONIBLE puede aprobarse o entregarse."""
        if self.estado is not EstadoRecurso.DISPONIBLE:
            motivo = _MOTIVO_NO_PRESTABLE[self.estado]
            raise RecursoNoPrestable(f"'{self.nombre}' no se puede prestar: {motivo}")

    def marcar_averiado(self) -> None:
        self.estado = EstadoRecurso.AVERIADO


class TransicionInvalida(ErrorDominio):
    codigo = "transicion_invalida"


class EstadoSolicitud(str, Enum):
    PENDIENTE = "PENDIENTE"
    EN_ESPERA = "EN_ESPERA"
    APROBADA = "APROBADA"
    ENTREGADA = "ENTREGADA"
    DEVUELTA = "DEVUELTA"
    RECHAZADA = "RECHAZADA"
    CANCELADA = "CANCELADA"


@dataclass
class Solicitud:
    id: int
    recurso_id: int
    solicitante_id: int
    periodo: Periodo
    estado: EstadoSolicitud = EstadoSolicitud.PENDIENTE
    fecha_devolucion: date | None = None

    def aprobar(self):
        if self.estado is not EstadoSolicitud.PENDIENTE:
            raise TransicionInvalida("solo se aprueba lo pendiente")
        self.estado = EstadoSolicitud.APROBADA

    def entregar(self):
        if self.estado is not EstadoSolicitud.APROBADA:
            raise TransicionInvalida("solo se entrega lo aprobado")
        self.estado = EstadoSolicitud.ENTREGADA

    def devolver(self, fecha):
        if self.estado is not EstadoSolicitud.ENTREGADA:
            raise TransicionInvalida("solo se devuelve lo entregado")
        self.estado = EstadoSolicitud.DEVUELTA
        self.fecha_devolucion = fecha

    def cancelar(self):
        if self.estado not in (EstadoSolicitud.PENDIENTE, EstadoSolicitud.EN_ESPERA,
                               EstadoSolicitud.APROBADA):
            raise TransicionInvalida("no se puede cancelar")
        self.estado = EstadoSolicitud.CANCELADA


def hay_conflicto(periodo, solicitudes, excluir_id=None):
    for s in solicitudes:
        if s.id == excluir_id:
            continue
        if s.estado in (EstadoSolicitud.APROBADA, EstadoSolicitud.ENTREGADA) and \
                s.periodo.se_superpone(periodo):
            return True
    return False
