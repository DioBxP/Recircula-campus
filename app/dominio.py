"""Modelo de dominio de ReCircula Campus.

Contiene entidades, estados y reglas de negocio puras (sin base de datos ni HTTP),
para que puedan probarse de forma aislada (TDD).
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date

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


from enum import Enum  # noqa: E402


class RecursoNoPrestable(ErrorDominio):
    codigo = "recurso_no_prestable"


class EstadoRecurso(str, Enum):
    DISPONIBLE = "DISPONIBLE"
    AVERIADO = "AVERIADO"
    EN_MANTENIMIENTO = "EN_MANTENIMIENTO"
    RETIRADO = "RETIRADO"


@dataclass
class Recurso:
    id: int
    nombre: str
    categoria: str
    propietario_id: int
    estado: EstadoRecurso = EstadoRecurso.DISPONIBLE

    def validar_prestable(self) -> None:
        if self.estado is not EstadoRecurso.DISPONIBLE:
            raise RecursoNoPrestable(f"El recurso está {self.estado.value}")

    def marcar_averiado(self) -> None:
        self.estado = EstadoRecurso.AVERIADO
