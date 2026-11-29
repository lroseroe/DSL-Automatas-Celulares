import itertools

import numpy as np

from interprete import Interprete
from semant import max_vecinos

# Extensión : Look Up Table para mejorar la eficiencia
# Similar a la idea del Parsing -> No revisar que regla aplica para cada celda, sino tener una tabla
# que precalcula todos los casos posibles para obtener de inmediato el estado al que cambia

# Tomamos los indices de los estados que aparecen en algun cant() (Hay condición)
def estados_relevantes(automata):
    indice = {e: i for i, e in enumerate(automata.estados)}
    return sorted({indice[r.condicion.estado] for r in automata.reglas if r.condicion})

# Tabla (estado actual, conteos de los estados relevantes) -> estado nuevo
# Indice dado por : estado * base**m + sum(conteo_j * base**j)
# donde m = len(relevantes) y base = max_vecinos + 1
def construir_lut(automata):
    k = len(automata.estados)

    base = max_vecinos(automata.vecindad, automata.radio) + 1
    relevantes = estados_relevantes(automata)
    m = len(relevantes)
    motor = Interprete(automata, 1, 1)  # Interprete de 1x1 para reutilizar lógica de reglas
    lut = np.zeros(k * base ** m, dtype=np.uint8)

    for estado in range(k): 
        # Se ve cada configuración posible
        for conteos in itertools.product(range(base), repeat=m): #Todas las m-tuplas con val de 0 a max_vecinos
            conteo = [0] * k
            for r, n in zip(relevantes, conteos): #zip junta (relevantes, conteos)
                conteo[r] = n # Se rellena solo en las posiciónes relevantes
            idx = estado * base ** m + sum(n * base ** j for j, n in enumerate(conteos))
            lut[idx] = motor.siguiente(estado, conteo)
    return lut, relevantes, base

# LUT como texto, para mostrarla (filas: estado actual; columnas: conteo)
def tabla_texto(automata):
    lut, relevantes, base = construir_lut(automata)
    nombres = automata.estados
    if len(relevantes) != 1:
        return f"LUT de {len(lut)} entradas (estados que se cuentan: " \
               f"{[nombres[r] for r in relevantes]})"
    encabezado = f"cant({nombres[relevantes[0]]}) →"
    ancho = max(len(x) for x in nombres) + 2
    izq = max(len(encabezado), ancho) + 2
    lineas = [encabezado.ljust(izq) + "".join(f"{c:<{ancho}}" for c in range(base))]
    for e, nombre in enumerate(nombres):
        fila = lut[e * base:(e + 1) * base]
        lineas.append(nombre.ljust(izq) + "".join(f"{nombres[v]:<{ancho}}" for v in fila))
    return "\n".join(lineas) + f"\n({len(lut)} entradas)"