# DSL para Autómatas Celulares

Lenguaje de dominio específico (DSL) para describir autómatas celulares, con un compilador (Lark) y un simulador con GUI (Tkinter). Permite escribir las reglas de un autómata (Game of Life, Wireworld, HighLife, Brian's Brain o uno propio), validarlas y ver su evolución en una grilla 40 x 40.

## Partes principales

- **Análisis Léxico y Sintáctico.** Utilizando Lark (LALR(1)) y construcción de un AST con Transformer.
- **Análisis Semántico:** Detecta estados repetidos o no declarados, palabras reservadas usadas como estados, radio de la vecindad inválido y condiciones que nunca o siempre se cumplen.
- **Intérprete.** Recorre el AST por cada celda para ver qué regla aplica.
- **Extensión Adicional: Optimización con LUT + NumPy.** Compila las reglas a una *look-up table* (LUT) y la usa en un motor vectorizado con NumPy, siendo más rápido que el intérprete.
- **Benchmark.** Verifica que los motores dan los mismos resultados y compara su rendimiento.
- **Interfaz gráfica** (Tkinter): Editor, AST, mensajes del compilador y grilla animada.

Los detalles de diseño, extensión, pruebas y limitaciones están en el reporte técnico.

## Requisitos

- Python 3.9 o superior.
- Las biblioteca `lark`, `numpy` y `matplotlib`.
- Tkinter, para la interfaz gráfica.

## Instalación

El proyecto está hecho en Python, así que **no hay nada que compilar**. Solo hay que instalar las dependencias:
```
pip install lark
pip install numpy
pip install matplotlib
```

## Ejecución

**Interfaz gráfica:** Para ejecutar el programa principal.
```
python src/gui.py
```

**Benchmark.** Primero verifica que los tres motores coinciden (Interprete, InterpreteLUT y MotorLUT) y luego mide generaciones por segundo; muestra una gráfica y guarda `benchmark.png`:

```
python src/benchmark.py life.ca
```

El argumento es el nombre de un archivo de la carpeta `modelos/`. Sin argumento se usa `life.ca`.

## Uso de la interfaz

1. **Eligir un autómata** en el desplegable de la parte superior izquierda. Se carga en el editor y se compila solo. También puedes escribir uno propio, o usar **Abrir…** y **Guardar…**.
2. Ver las pestañas inferiores: **Mensajes** muestra errores y advertencias del compilador (o los errores de sintaxis con línea y columna) y **AST** muestra el árbol construido.
3. Pulsar **Aleatorio** para llenar la grilla, o dibuja a mano (ver abajo).
4. Pulsar **Ejecutar** para animar (y **Pausar** para detener), o **Paso** para avanzar una sola generación. **Limpiar** vacía la grilla.
5. Ajustar la **Velocidad** con la barra.
6. Marcar **Motor rápido (LUT + NumPy)** para cambiar de motor sin perder la grilla. La etiqueta de al lado muestra el tiempo de cada paso y las generaciones por segundo posibles.
7. El botón **Benchmark** lanza la comparación de motores en otro proceso. Usa el autómata elegido en el desplegable.

**Notas:**

- Si editas el texto, la simulación sigue usando el autómata anterior hasta que se pulse **Compilar** (o se elija un modelo predeterminado).
- **Dibujar:** un clic cambia la celda al siguiente estado y fija ese estado como pincel; si arrastras, pintas con él.
- Si el autómata tiene errores, no se ejecuta.
- Para probar Wireworld (`wireworld.ca`): arrastra sobre celdas vacías para dibujar un cable (conductor); haz clic sobre una celda del cable para volverla cabeza (la señal) y otro clic para cola; pulsa **Ejecutar**.

## El lenguaje (.ca)

Los archivos `.ca` (*cellular automata*) describen un autómata, por ejemplo:

```
automata Life {
  estados: muerta, viva
  vecindad: moore(1)
  regla: viva y cant(viva) < 2 -> muerta
  regla: viva y cant(viva) > 3 -> muerta
  regla: muerta y cant(viva) == 3 -> viva
}
```

Estructura general:

```
automata NOMBRE {
  estados: e0, e1, ...           // el primer estado es el de fondo
  vecindad: moore(R)             // o neumann(R); R es el radio
  regla: estado -> nuevo
  regla: estado y cant(otro) OP N -> nuevo
}
```

- `cant(estado)` es el número de vecinos que están en ese estado. `OP` puede ser `<`, `<=`, `>`, `>=`, `==` o `!=`, y `N` es un entero.
- **Prioridad de las reglas:** gana la primera que aplica (la que coincide con el estado actual y cuya condición se cumple). Si ninguna aplica, la celda conserva su estado.
- **Estado de fondo:** la grilla empieza llena del primer estado declarado.
- **Vecindad:** `moore(R)` es el cuadrado alrededor de la celda, con (2R+1)² − 1 vecinos. `neumann(R)` es el rombo de celdas ortogonales, con 2R(R+1) vecinos.
- **Bordes:** toroidales (lo que sale por un lado reaparece por el opuesto).
- **Actualización:** síncrona. Cada generación se calcula completa a partir de la anterior.
- **Comentarios:** empiezan con `//`.

## Autómatas de ejemplo

Están en la carpeta `modelos/` y aparecen en el desplegable de la interfaz.

| Archivo | Descripción |
|---|---|
| `life.ca` | Game of Life de Conway |
| `highlife.ca` | HighLife: como Life, pero nace también con 6 vecinos |
| `brain.ca` | Brian's Brain, con tres estados |
| `wireworld.ca` | Wireworld, con cuatro estados |
| `bad.ca` | Autómata con errores a propósito, para probar el análisis semántico |
