def desplazamientos(tipo, radio):
    # Lista de (dy, dx): Dónde están los vecinos respecto a una celda.
    # dy es positivo hacia abajo, dx es positivo hacia der

    r = range(-radio, radio + 1) # [-radio, radio]

    # Todos los pares en una grilla r x r (Quitando el centro)
    # Si es Moore se toma toda la grilla, si es Neumann solo los de arriba, abajo y a los lados
    return [(dy, dx) for dy in r for dx in r
            if (dy, dx) != (0, 0)
            and (tipo == "moore" or abs(dy) + abs(dx) <= radio)]