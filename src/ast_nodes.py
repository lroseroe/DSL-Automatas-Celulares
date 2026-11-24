from dataclasses import dataclass
from typing import Optional
import operator

# NOTA. @dataclass ya genera el constructor y un print para el objeto

@dataclass
class Comparacion:
    estado: str   # estado cuyos vecinos se cuentan, p. ej. "viva"
    op: str       # "<", "<=", ">", ">=", "==", "!="
    valor: int


@dataclass
class Regla:
    actual: str                       # estado en el que está la celda
    condicion: Optional[Comparacion]  # None si la regla no tiene condición
    nuevo: str                        # estado al que pasa

@dataclass
class Automata:
    nombre: str
    estados: list[str]
    vecindad: str    # "moore" o "neumann"
    radio: int
    reglas: list[Regla]

# Cómo evaluar cada operador de comparación del DSL
OPERADORES = {
    "<": operator.lt, "<=": operator.le,
    ">": operator.gt, ">=": operator.ge,
    "==": operator.eq, "!=": operator.ne,
}