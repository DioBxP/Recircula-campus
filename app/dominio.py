"""Modelo de dominio de ReCircula Campus.

Contiene entidades, estados y reglas de negocio puras (sin base de datos ni HTTP),
para que puedan probarse de forma aislada (TDD).
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from enum import StrEnum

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


class TransicionInvalida(ErrorDominio):
    codigo = "transicion_invalida"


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


class EstadoRecurso(StrEnum):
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



# ---------------------------------------------------------------------------
# Solicitud de préstamo (máquina de estados)
# ---------------------------------------------------------------------------


class EstadoSolicitud(StrEnum):
    PENDIENTE = "PENDIENTE"      # creada, espera decisión del propietario/coordinador
    EN_ESPERA = "EN_ESPERA"      # lista de espera: el recurso está ocupado en esas fechas
    APROBADA = "APROBADA"        # confirmada: reserva el calendario
    ENTREGADA = "ENTREGADA"      # el solicitante tiene el recurso
    DEVUELTA = "DEVUELTA"        # préstamo completado
    RECHAZADA = "RECHAZADA"
    CANCELADA = "CANCELADA"


E = EstadoSolicitud

#: Estados que ocupan el calendario del recurso (RN-01 / RN-03).
ESTADOS_QUE_OCUPAN = frozenset({E.APROBADA, E.ENTREGADA})

#: Tabla de transiciones permitidas: acción -> (estados de origen, estado destino).
TRANSICIONES: dict[str, tuple[frozenset[EstadoSolicitud], EstadoSolicitud]] = {
    "aprobar": (frozenset({E.PENDIENTE}), E.APROBADA),
    "entregar": (frozenset({E.APROBADA}), E.ENTREGADA),
    "devolver": (frozenset({E.ENTREGADA}), E.DEVUELTA),
    "cancelar": (frozenset({E.PENDIENTE, E.EN_ESPERA, E.APROBADA}), E.CANCELADA),
}


@dataclass
class Solicitud:
    id: int
    recurso_id: int
    solicitante_id: int
    periodo: Periodo
    estado: EstadoSolicitud = EstadoSolicitud.PENDIENTE
    fecha_devolucion: date | None = None

    @property
    def ocupa_calendario(self) -> bool:
        return self.estado in ESTADOS_QUE_OCUPAN

    def _transicionar(self, accion: str) -> None:
        origenes, destino = TRANSICIONES[accion]
        if self.estado not in origenes:
            raise TransicionInvalida(
                f"No se puede {accion} una solicitud en estado {self.estado.value}"
            )
        self.estado = destino

    def aprobar(self) -> None:
        self._transicionar("aprobar")

    def entregar(self) -> None:
        self._transicionar("entregar")

    def devolver(self, fecha: date) -> None:
        """RN-03: al devolver deja de ocupar el calendario."""
        self._transicionar("devolver")
        self.fecha_devolucion = fecha

    def cancelar(self) -> None:
        self._transicionar("cancelar")


def hay_conflicto(
    periodo: Periodo, solicitudes: list[Solicitud], excluir_id: int | None = None
) -> bool:
    """RN-01: ¿alguna solicitud que ocupa el calendario se cruza con `periodo`?"""
    return any(
        s.ocupa_calendario and s.periodo.se_superpone(periodo)
        for s in solicitudes
        if s.id != excluir_id
    )
