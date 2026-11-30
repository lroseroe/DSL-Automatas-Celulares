import sys
import time
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt

from interprete import Interprete
from motor_lut import InterpreteLUT, MotorLUT
from parser import cargar

EJEMPLOS = Path(__file__).parent.parent / "modelos"
MOTORES = [("Intérprete del AST", Interprete),
           ("LUT en Python", InterpreteLUT),
           ("LUT + NumPy", MotorLUT)]

def cargar_ejemplo(nombre):
    return cargar((EJEMPLOS / nombre).read_text(encoding="utf-8"))

# Grilla n x n con 30% de celdas en estados distintos del primero
def grilla_inicial(k, n, semilla=0):
    rng = np.random.default_rng(semilla)
    ocupadas = rng.random((n, n)) < 0.3
    return np.where(ocupadas, rng.integers(1, k, size=(n, n)), 0)

# Crea un motor y le carga la grilla dada
def con_grilla(Motor, automata, datos):
    motor = Motor(automata, *datos.shape)
    motor.grid = datos.astype(np.uint8) if isinstance(motor, MotorLUT) else datos.tolist()
    return motor


def verificar(pasos=30):
    # Los tres motores deben producir la misma grilla para todos los modelos predeterminados
    ok = True
    for ruta in sorted(EJEMPLOS.glob("*.ca")):
        if ruta.name == "con_errores.ca":
            continue
        automata = cargar(ruta.read_text(encoding="utf-8"))
        datos = grilla_inicial(len(automata.estados), 30)
        motores = [con_grilla(M, automata, datos) for _, M in MOTORES]
        for _ in range(pasos):
            for m in motores:
                m.paso()
        #Tras 30 pasos se revisa si todos los motores coinciden en cada celda       
        ref = np.array(motores[0].grid)
        iguales = all(np.array_equal(ref, np.array(m.grid)) for m in motores[1:])
        print(f"  {ruta.name:<16} {"IGUALES" if iguales else "DIFERENTES"}")
        ok = ok and ok
    return ok

# Da pasos durante al menos "minimo" segundos y devuelve generaciones por segundo
def gen_por_segundo(motor, minimo=0.5):
    inicio = time.perf_counter()
    pasos = 0
    while time.perf_counter() - inicio < minimo:
        motor.paso()
        pasos += 1
    return pasos / (time.perf_counter() - inicio)


def graficar(tamanos, resultados, titulo):
    x = np.arange(len(tamanos))
    ancho = 0.8 / len(resultados)
    fig, ax = plt.subplots(figsize=(8, 4.5))
    for i, (nombre, valores) in enumerate(resultados.items()):
        ax.bar(x + (i - (len(resultados) - 1) / 2) * ancho, valores, ancho, label=nombre)
    ax.set_xticks(x)
    ax.set_xticklabels([f"{n}x{n}" for n in tamanos])
    ax.set_yscale("log")
    ax.set_xlabel("Tamaño de la grilla")
    ax.set_ylabel("Generaciones por segundo (escala log)")
    ax.set_title(titulo)
    ax.legend()
    fig.tight_layout()
    fig.savefig("benchmark.png", dpi=150)
    plt.show()


def main(nombre="life.ca", sizes=(20, 40, 80, 120)):
    print("Comprobando que los motores coinciden...")
    if not verificar():
        raise SystemExit("Los motores no coinciden: no tiene sentido medir")

    automata = cargar_ejemplo(nombre)
    resultados = {nombre_motor: [] for nombre_motor, _ in MOTORES}
    print(f"\nBenchmark con {nombre} (generaciones por segundo)")
    print(f"{'grilla':>10}" + "".join(f"{n:>22}" for n, _ in MOTORES))
    for n in sizes:
        datos = grilla_inicial(len(automata.estados), n)
        fila = []
        for nombre_motor, Motor in MOTORES:
            gps = gen_por_segundo(con_grilla(Motor, automata, datos))
            resultados[nombre_motor].append(gps)
            fila.append(gps)
        print(f"{f'{n}x{n}':>10}" + "".join(f"{g:>22.1f}" for g in fila))

    graficar(sizes, resultados, f"{automata.nombre}: generaciones por segundo")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "life.ca")