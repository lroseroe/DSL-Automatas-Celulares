from ast_nodes import OPERADORES

#Palabras reservadas de la gramatica
RESERVADAS = {"automata", "estados", "vecindad", "regla", "cant",
              "y", "o", "no", "en", "moore", "neumann"}


# num vecinos según el tipo
def max_vecinos(vecindad, radio):
    if vecindad == "moore":
        return (2 * radio + 1) ** 2 - 1
    return 2 * radio * (radio + 1)  # neumann

# Analisis semantico para detectar posibles errores en la gramatica 
def analizar(automata):
    problemas = [] # Lista de (nivel, mensaje) donde nivel : error o advertencia

    def error(msg):
        problemas.append(("Error", msg))

    def aviso(msg):
        problemas.append(("Advertencia", msg))

    # Estados: Duplicados y Palabras reservadas
    declarados = set()
    for e in automata.estados:
        if e in declarados:
            error(f"El estado '{e}' está declarado más de una vez")
        declarados.add(e)
        if e in RESERVADAS:
            error(f"'{e}' es una palabra reservada y no puede ser un estado")

    # Radio de la vecindad
    if automata.radio < 1:
        error("El radio de la vecindad debe ser al menos 1")
        return problemas

    n = max_vecinos(automata.vecindad, automata.radio)

    # Reglas: Estados declarados y Condiciones sin sentido
    for i, r in enumerate(automata.reglas, start=1):
        for e in (r.actual, r.nuevo):
            if e not in declarados:
                error(f"Regla {i}: El estado '{e}' no está declarado")

        c = r.condicion
        if c is None: continue  
        if c.estado not in declarados:   # Si no es None, es una Comparacion
            error(f"Regla {i}: cant({c.estado}) usa un estado no declarado")

        #Evaluamos si la condicion es posible
        # Ej: k > 9 donde solo hay 8 vecinos nuncase cumplirá 
        resultados = [OPERADORES[c.op](k, c.valor) for k in range(n + 1)] 
        if not any(resultados):
            aviso(f"Regla {i}: La condición nunca se cumple (hay como máximo {n} vecinos)")
        elif all(resultados):
            aviso(f"Regla {i}: La condición se cumple siempre")

    return problemas