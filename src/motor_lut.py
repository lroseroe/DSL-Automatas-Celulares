import numpy as np

from interprete import Interprete
from lut import construir_lut
from vecindad import desplazamientos


class InterpreteLUT(Interprete): # Hereda de Interprete
    # Mismo Interprete, pero consulta la tabla en vez de recorrer las reglas

    def __init__(self, automata, filas, columnas):
        super().__init__(automata, filas, columnas)
        lut, self.relevantes, self.base = construir_lut(automata)
        self.lut = lut.tolist()
        self.pesos = [self.base ** j for j in range(len(self.relevantes))]
        self.factor = self.base ** len(self.relevantes) 

    # Solo se sobreescribe paso(), los otros métodos siguen igual
    # Actualizar cada celda consultando lut[idx]
    def paso(self):
        nuevo = []
        for f in range(self.filas):
            fila = []
            for c in range(self.columnas):
                conteo = self.contar(f, c)
                idx = self.grid[f][c] * self.factor

                for r, peso in zip(self.relevantes, self.pesos):
                    idx += conteo[r] * peso

                fila.append(self.lut[idx])
            nuevo.append(fila)
        self.grid = nuevo
        self.generacion += 1


class MotorLUT:
    # Motor rápido: Tabla de transición y NumPy para contar vecinos de toda la grilla a la vez 
    # Similar a Interprete pero con Numpy para optimizar

    def __init__(self, automata, filas, columnas):
        self.filas = filas
        self.columnas = columnas
        self.estados = automata.estados
        self.indice = {nombre: i for i, nombre in enumerate(self.estados)}
        self.vecinos = desplazamientos(automata.vecindad, automata.radio)
        self.lut, self.relevantes, self.base = construir_lut(automata)
        self.grid = np.zeros((filas, columnas), dtype=np.uint8)
        self.generacion = 0

    def poner(self, f, c, estado):
        self.grid[f, c] = self.indice[estado]

    def clear(self):
        self.grid = np.zeros((self.filas, self.columnas), dtype=np.uint8)
        self.generacion = 0

    def aleatorizar(self, densidad=0.3):
        hay = np.random.random(self.grid.shape) < densidad # Matriz de 0 y 1 con prob 30% de 1
        otros = np.random.randint(1, len(self.estados), size=self.grid.shape) # Matriz con estados de 1 a k-1
        self.grid = np.where(hay, otros, 0).astype(np.uint8) # where fija celda por celda el estado al azar si hay es True (0 si no)
        self.generacion = 0

    def paso(self):
        # idx es una matriz con cada celda siendo estado * base ** m (Se actualizarán todas las celdas)
        idx = self.grid.astype(np.int32) * self.base ** len(self.relevantes)
        for j, r in enumerate(self.relevantes):
            rel = (self.grid == r)                       # True donde hay un estado relevante (r)
            cant = np.zeros(self.grid.shape, dtype=np.int32) 

            for dy, dx in self.vecinos: # Recorrer toda la vecindad
                # roll desplaza toda la matriz "esta", en (f, c) queda lo que habia en (f+dy, c+dx)
                # Se suman copias desplazadas de la matriz
                cant += np.roll(rel, (-dy, -dx), axis=(0, 1)) # Contar num de vecinos en estados r tiene la celda
            idx += cant * self.base ** j
        self.grid = self.lut[idx] # Matriz nueva con el estado de todas las celdas calculado
        self.generacion += 1