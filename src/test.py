from parser import cargar
from semant import analizar
from interprete import Interprete

automata = cargar(open("modelos/life.ca", encoding="utf-8").read())

problemas = analizar(automata)
for nivel, mensaje in problemas:
    print(f"[{nivel}] {mensaje}")
if any(nivel == "error" for nivel, _ in problemas):
    raise SystemExit("Hay errores: no se ejecuta")

SIMBOLOS = ".#" # . muerta, # viva

def mostrar(sim):
    print(f"Generación {sim.generacion}")
    for fila in sim.grid:
        print(" ".join(SIMBOLOS[v] for v in fila))
    print()


sim = Interprete(automata, 6, 6)
for f, c in [(2, 1), (2, 2), (2, 3)]:  # tres celdas vivas en fila
    sim.poner(f, c, "viva")

for _ in range(2):
    mostrar(sim)
    sim.paso()
mostrar(sim)