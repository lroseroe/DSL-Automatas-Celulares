import random
from ast_nodes import OPERADORES
from vecindad import desplazamientos


class Interprete:
    # Motor lento: recorre el AST de las reglas para cada celda en cada paso.

    def __init__(self, automata, filas, columnas):
        self.automata = automata
        self.filas = filas
        self.columnas = columnas
        self.estados = automata.estados
        self.indice = {nombre: i for i, nombre in enumerate(self.estados)} #Enumerar estados
        self.vecinos = desplazamientos(automata.vecindad, automata.radio)
        self.grid = [[0] * columnas for _ in range(filas)]  # 0 = primer estado declarado
        self.generacion = 0

    def poner(self, f, c, estado):
        self.grid[f][c] = self.indice[estado]

    def aleatorizar(self, densidad=0.3):
        # Cada celda toma un estado distinto del primero con esa prob
        otros = range(1, len(self.estados))
        self.grid = [[random.choice(otros) if random.random() < densidad else 0
                      for _ in range(self.columnas)] for _ in range(self.filas)]
        self.generacion = 0

    def clear(self):
        self.grid = [[0] * self.columnas for _ in range(self.filas)]
        self.generacion = 0

    def contar(self, f, c):
        # Cuántos vecinos de la celda (f, c) hay en cada estado
        conteo = [0] * len(self.estados)
        for dy, dx in self.vecinos:
            conteo[self.grid[(f + dy) % self.filas][(c + dx) % self.columnas]] += 1
        return conteo

    # Busca la primera regla que aplica
    def siguiente(self, estado, conteo):
        # Aplica 1ra regla que corresponda; si ninguna, conserva estado
        for r in self.automata.reglas:
            if self.indice[r.actual] != estado: #Que esté en el estado de la regla, sino lo ignora
                continue
            cond = r.condicion
            #Si no hay condicion ó hay y se cumple
            if cond is None or OPERADORES[cond.op](conteo[self.indice[cond.estado]], cond.valor):
                return self.indice[r.nuevo]
        return estado

    def paso(self):
        # Una generación: todas las celdas cambian a la vez 
        nuevo = [[self.siguiente(self.grid[f][c], self.contar(f, c))
                  for c in range(self.columnas)] for f in range(self.filas)]
        self.grid = nuevo
        self.generacion += 1