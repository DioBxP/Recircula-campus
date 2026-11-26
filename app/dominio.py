from dataclasses import dataclass
from datetime import date


class ErrorValidacion(Exception):
    pass


@dataclass(frozen=True)
class Periodo:
    inicio: date
    fin: date

    def __post_init__(self):
        if self.fin < self.inicio:
            raise ErrorValidacion("La fecha de fin no puede ser anterior a la de inicio")

    def se_superpone(self, otro: "Periodo") -> bool:
        return self.inicio <= otro.fin and otro.inicio <= self.fin
