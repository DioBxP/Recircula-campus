"""Modelo de dominio de ReCircula Campus.

Contiene entidades, estados y reglas de negocio puras (sin base de datos ni HTTP),
para que puedan probarse de forma aislada (TDD).
"""
from __future__ import annotations

from dataclasses import dataclass, field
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


class ConflictoDeFechas(ErrorDominio):
    codigo = "conflicto_fechas"


class PermisoDenegado(ErrorDominio):
    codigo = "permiso_denegado"


class NoEncontrado(ErrorDominio):
    codigo = "no_encontrado"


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


R = EstadoRecurso

#: acción -> (estados de origen, destino). Cambio de requisito CR-01: mantenimiento.
TRANSICIONES_RECURSO: dict[str, tuple[frozenset[EstadoRecurso], EstadoRecurso]] = {
    "marcar_averiado": (frozenset({R.DISPONIBLE, R.EN_MANTENIMIENTO}), R.AVERIADO),
    "marcar_reparado": (frozenset({R.AVERIADO}), R.DISPONIBLE),
    "retirar": (frozenset({R.DISPONIBLE, R.AVERIADO, R.EN_MANTENIMIENTO}), R.RETIRADO),
    "iniciar_mantenimiento": (frozenset({R.DISPONIBLE}), R.EN_MANTENIMIENTO),
    "finalizar_mantenimiento": (frozenset({R.EN_MANTENIMIENTO}), R.DISPONIBLE),
}


@dataclass
class Recurso:
    id: int
    nombre: str
    categoria: str
    propietario_id: int
    estado: EstadoRecurso = EstadoRecurso.DISPONIBLE
    descripcion: str = ""
    motivo_estado: str = ""

    def validar_prestable(self) -> None:
        """RN-02: solo un recurso DISPONIBLE puede aprobarse o entregarse."""
        if self.estado is not EstadoRecurso.DISPONIBLE:
            motivo = _MOTIVO_NO_PRESTABLE[self.estado]
            raise RecursoNoPrestable(f"'{self.nombre}' no se puede prestar: {motivo}")

    def _transicionar(self, accion: str, motivo: str = "") -> None:
        origenes, destino = TRANSICIONES_RECURSO[accion]
        if self.estado not in origenes:
            raise TransicionInvalida(
                f"No se puede {accion.replace('_', ' ')} un recurso en estado {self.estado.value}"
            )
        self.estado = destino
        self.motivo_estado = motivo

    def marcar_averiado(self, motivo: str = "") -> None:
        self._transicionar("marcar_averiado", motivo)

    def marcar_reparado(self) -> None:
        self._transicionar("marcar_reparado")

    def retirar(self, motivo: str = "") -> None:
        self._transicionar("retirar", motivo)

    def iniciar_mantenimiento(self, motivo: str) -> None:
        if not motivo.strip():
            raise ErrorValidacion("Indique el motivo del mantenimiento")
        self._transicionar("iniciar_mantenimiento", motivo)

    def finalizar_mantenimiento(self) -> None:
        self._transicionar("finalizar_mantenimiento")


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
    "rechazar": (frozenset({E.PENDIENTE, E.EN_ESPERA}), E.RECHAZADA),
    "poner_en_espera": (frozenset({E.PENDIENTE}), E.EN_ESPERA),
    "promover": (frozenset({E.EN_ESPERA}), E.PENDIENTE),
}

#: Estados finales: la solicitud ya no cambia.
ESTADOS_FINALES = frozenset({E.DEVUELTA, E.RECHAZADA, E.CANCELADA})


@dataclass
class Solicitud:
    id: int
    recurso_id: int
    solicitante_id: int
    periodo: Periodo
    estado: EstadoSolicitud = EstadoSolicitud.PENDIENTE
    fecha_devolucion: date | None = None
    creada_en: str = ""
    nota: str = ""

    @property
    def ocupa_calendario(self) -> bool:
        return self.estado in ESTADOS_QUE_OCUPAN

    def exigir_transicion(self, accion: str) -> EstadoSolicitud:
        """Valida que `accion` sea posible desde el estado actual y devuelve el destino."""
        origenes, destino = TRANSICIONES[accion]
        if self.estado not in origenes:
            raise TransicionInvalida(
                f"No se puede {accion.replace('_', ' ')} una solicitud en estado "
                f"{self.estado.value}"
            )
        return destino

    def _transicionar(self, accion: str) -> None:
        self.estado = self.exigir_transicion(accion)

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

    def rechazar(self) -> None:
        self._transicionar("rechazar")

    def poner_en_espera(self) -> None:
        self._transicionar("poner_en_espera")

    def promover(self) -> None:
        """Sale de la lista de espera y vuelve a PENDIENTE (nunca se aprueba sola)."""
        self._transicionar("promover")


def hay_conflicto(
    periodo: Periodo, solicitudes: list[Solicitud], excluir_id: int | None = None
) -> bool:
    """RN-01: ¿alguna solicitud que ocupa el calendario se cruza con `periodo`?"""
    return any(
        s.ocupa_calendario and s.periodo.se_superpone(periodo)
        for s in solicitudes
        if s.id != excluir_id
    )


#: Duración máxima de un préstamo (política del coordinador).
DIAS_MAXIMOS_PRESTAMO = 30


def validar_periodo_solicitado(periodo: Periodo, hoy: date) -> None:
    if periodo.inicio < hoy:
        raise ErrorValidacion("La fecha de inicio no puede estar en el pasado")
    dias = (periodo.fin - periodo.inicio).days + 1
    if dias > DIAS_MAXIMOS_PRESTAMO:
        raise ErrorValidacion(f"Un préstamo no puede superar {DIAS_MAXIMOS_PRESTAMO} días")


# ---------------------------------------------------------------------------
# Usuarios y permisos (identidades ficticias; control de acceso simulado)
# ---------------------------------------------------------------------------


class Rol(StrEnum):
    SOLICITANTE = "SOLICITANTE"
    PROPIETARIO = "PROPIETARIO"
    COORDINADOR = "COORDINADOR"


@dataclass(frozen=True)
class Usuario:
    id: int
    nombre: str
    rol: Rol

    @property
    def es_coordinador(self) -> bool:
        return self.rol is Rol.COORDINADOR

    def puede_gestionar(self, recurso: Recurso) -> bool:
        """El propietario del recurso o un coordinador deciden sobre sus préstamos."""
        return self.es_coordinador or recurso.propietario_id == self.id


# ---------------------------------------------------------------------------
# Orden de reparación (estados trazables)
# ---------------------------------------------------------------------------


class EstadoOrden(StrEnum):
    ABIERTA = "ABIERTA"
    EN_REPARACION = "EN_REPARACION"
    REPARADA = "REPARADA"
    DESCARTADA = "DESCARTADA"  # no tiene arreglo: el recurso se retira


O = EstadoOrden  # noqa: E741

TRANSICIONES_ORDEN: dict[str, tuple[frozenset[EstadoOrden], EstadoOrden]] = {
    "iniciar": (frozenset({O.ABIERTA}), O.EN_REPARACION),
    "completar": (frozenset({O.EN_REPARACION}), O.REPARADA),
    "descartar": (frozenset({O.ABIERTA, O.EN_REPARACION}), O.DESCARTADA),
}


@dataclass(frozen=True)
class EventoOrden:
    estado: EstadoOrden
    usuario_id: int
    nota: str
    registrado_en: str


@dataclass
class OrdenReparacion:
    id: int
    recurso_id: int
    descripcion: str
    reportada_por: int
    estado: EstadoOrden = EstadoOrden.ABIERTA
    historial: list[EventoOrden] = field(default_factory=list)

    def transicionar(self, accion: str, usuario_id: int, nota: str, momento: str) -> None:
        if accion not in TRANSICIONES_ORDEN:
            raise ErrorValidacion(f"Acción desconocida: {accion}")
        origenes, destino = TRANSICIONES_ORDEN[accion]
        if self.estado not in origenes:
            raise TransicionInvalida(
                f"No se puede {accion} una orden en estado {self.estado.value}"
            )
        self.estado = destino
        self.historial.append(EventoOrden(destino, usuario_id, nota, momento))
