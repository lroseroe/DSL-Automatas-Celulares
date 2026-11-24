from pathlib import Path
from lark import Lark, Transformer
from ast_nodes import Automata, Regla, Comparacion

RUTA_GRAMATICA = Path(__file__).parent / "gramatica.lark"
_lark = Lark(RUTA_GRAMATICA.read_text(encoding="utf-8"), parser="lalr")


class ConstruirAST(Transformer):
    # Convierte el árbol de Lark en AST (Bottom-Up)

    #Como los $1, $2, ... de bison
    def comparacion(self, hijos):
        estado, op, valor = hijos
        return Comparacion(str(estado), str(op), int(valor))

    def regla(self, hijos):
        actual, *medio, nuevo = hijos
        condicion = medio[0] if medio else None
        return Regla(str(actual), condicion, str(nuevo))

    def estados(self, hijos):
        return [str(h) for h in hijos]

    def vecindad(self, hijos):
        tipo, radio = hijos
        return (str(tipo), int(radio))

    def start(self, hijos):
        nombre, estados, (tipo, radio), *reglas = hijos
        return Automata(str(nombre), estados, tipo, radio, reglas)


def cargar(texto):
    # Texto del DSL -> Automata (AST) 
    arbol = _lark.parse(texto)
    return ConstruirAST().transform(arbol)