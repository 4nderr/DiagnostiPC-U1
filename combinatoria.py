# combinatoria.py
# Unidad 2 - Teoria combinatoria aplicada a DiagnostiPC:
# principios de conteo, combinaciones, permutaciones y variaciones.
#
# Donde la usa el sistema:
#  - conjuntos_de_fallas(): combinaciones C(6, k) para armar el espacio muestral
#    y encontrar fallas multiples (probabilidad.py).
#  - mejor_orden(): recorre las 7! permutaciones de las preguntas y elige
#    el orden que acierta mas y pregunta menos.

from itertools import combinations, permutations, product

from reglas import ALFABETO, COMPONENTES, PREGUNTAS, REGLAS


def factorial(n):
    resultado = 1
    for i in range(2, n + 1):
        resultado *= i
    return resultado


def permutaciones(n):
    """P(n) = n!"""
    return factorial(n)


def permutaciones_con_repeticion(cadena):
    """n! / (n1! * n2! * ...) segun cuantas veces se repite cada simbolo."""
    resultado = factorial(len(cadena))
    for simbolo in set(cadena):
        resultado //= factorial(cadena.count(simbolo))
    return resultado


def variaciones(n, k):
    """V(n, k) = n! / (n - k)!   (importa el orden, sin repetir)"""
    return factorial(n) // factorial(n - k)


def variaciones_con_repeticion(n, k):
    """VR(n, k) = n^k   (importa el orden, se puede repetir)"""
    return n ** k


def combinaciones(n, k):
    """C(n, k) = n! / (k! (n - k)!)   (no importa el orden)"""
    return factorial(n) // (factorial(k) * factorial(n - k))


def conjuntos_de_fallas(k):
    """Todas las formas de que fallen exactamente k de los 6 componentes: C(6, k)."""
    return list(combinations(COMPONENTES, k))


def mejor_orden(preguntas, evaluar, avisar=None):
    """Prueba las n! permutaciones de las preguntas.
    evaluar(orden) devuelve (probabilidad de acierto, preguntas esperadas).
    Gana el orden que mas acierta y, si empatan, el que pregunta menos."""
    mejor, mejor_valor = None, None
    total = permutaciones(len(preguntas))
    for i, orden in enumerate(permutations(preguntas), start=1):
        acierto, esperado = evaluar(orden)
        valor = (round(acierto, 9), -round(esperado, 9))
        if mejor_valor is None or valor > mejor_valor:
            mejor, mejor_valor = orden, valor
        if avisar and i % 120 == 0:
            avisar(i, total)
    return list(mejor), mejor_valor[0], -mejor_valor[1], total


def proposiciones():
    """Todas las proposiciones distintas que aparecen en las reglas."""
    nombres = set()
    for nombre, antecedentes, consecuente in REGLAS:
        for literal in antecedentes + [consecuente]:
            nombres.add(literal.replace("~", ""))
    return sorted(nombres)


def conteos_del_sistema():
    """Cada fila: (tema, para que sirve en el sistema, formula, valor por formula, valor contado)."""
    s = len(ALFABETO)          # 3 simbolos
    p = len(PREGUNTAS)         # 7 preguntas
    c = len(COMPONENTES)       # 6 componentes
    v = len(proposiciones())   # 20 proposiciones
    return [
        ("Principio producto", "Estados de la PC (espacio muestral)",
         f"2^{c}", 2 ** c, len(list(product([True, False], repeat=c)))),
        ("Combinaciones", "Estados con 1 sola falla",
         f"C({c}, 1)", combinaciones(c, 1), len(conjuntos_de_fallas(1))),
        ("Combinaciones", "Estados con 2 fallas a la vez",
         f"C({c}, 2)", combinaciones(c, 2), len(conjuntos_de_fallas(2))),
        ("Principio suma", "Omega armado por numero de fallas",
         f"C({c},0) + ... + C({c},{c})", sum(combinaciones(c, k) for k in range(c + 1)),
         sum(len(conjuntos_de_fallas(k)) for k in range(c + 1))),
        ("Permutaciones", "Ordenes que prueba el optimizador",
         f"P({p}) = {p}!", permutaciones(p), len(list(permutations(range(p))))),
        ("Principio producto", "Diagnosticos al optimizar",
         f"{p}! x 2^{c}", permutaciones(p) * 2 ** c, permutaciones(p) * 2 ** c),
        ("Var. con repeticion", "Respuestas posibles a 7 preguntas",
         f"VR({s}, {p}) = {s}^{p}", variaciones_con_repeticion(s, p),
         len(list(product(ALFABETO, repeat=p)))),
        ("Principio suma", "Cadenas del lenguaje L",
         f"3^1 + ... + 3^{p}", sum(s ** k for k in range(1, p + 1)),
         sum(len(list(product(ALFABETO, repeat=k))) for k in range(1, p + 1))),
        ("Variaciones", "Primeras 3 preguntas posibles",
         f"V({p}, 3)", variaciones(p, 3), len(list(permutations(range(p), 3)))),
        ("Perm. con repeticion", "Ordenar las respuestas de ssnn",
         "4! / (2! 2!)", permutaciones_con_repeticion("ssnn"), len(set(permutations("ssnn")))),
        ("Principio producto", f"Tabla de verdad de {v} variables",
         f"2^{v}", 2 ** v, 2 ** v),
    ]


def mostrar_conteos():
    for tema, uso, formula, valor, contado in conteos_del_sistema():
        estado = "OK" if valor == contado else "ERROR"
        print(f"{tema:22} {uso:38} {formula:24} = {valor:>9}  [{estado}]")


if __name__ == "__main__":
    mostrar_conteos()
