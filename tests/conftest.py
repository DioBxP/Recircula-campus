from datetime import date, datetime

import pytest

from app.dominio import Rol
from app.repositorio import Repositorio
from app.servicios import ServicioReCircula

AHORA = datetime(2026, 11, 20, 10, 0, 0)  # reloj fijo: pruebas deterministas


def d(dia: int, mes: int = 11) -> date:
    return date(2026, mes, dia)


class Mundo:
    """Datos sintéticos mínimos para las pruebas de servicio."""

    def __init__(self):
        self.repo = Repositorio(":memory:")
        self.reloj = {"ahora": AHORA}
        self.srv = ServicioReCircula(self.repo, reloj=lambda: self.reloj["ahora"])
        r = self.repo
        self.coord = r.crear_usuario("Coordinación ReCircula", Rol.COORDINADOR)
        self.duena = r.crear_usuario("Ana Propietaria", Rol.PROPIETARIO)
        self.otro_dueno = r.crear_usuario("Bruno Propietario", Rol.PROPIETARIO)
        self.est1 = r.crear_usuario("Carla Estudiante", Rol.SOLICITANTE)
        self.est2 = r.crear_usuario("Diego Estudiante", Rol.SOLICITANTE)
        self.est3 = r.crear_usuario("Elena Estudiante", Rol.SOLICITANTE)
        self.calc = r.crear_recurso("Calculadora Casio fx-991", "calculadora", "", self.duena.id)

    def avanzar_a(self, dia: int):
        self.reloj["ahora"] = datetime(2026, 11, dia, 10, 0, 0)


@pytest.fixture
def m():
    mundo = Mundo()
    yield mundo
    mundo.repo.cerrar()
