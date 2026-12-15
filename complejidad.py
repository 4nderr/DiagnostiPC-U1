# complejidad.py
# Unidad 2 - Complejidad algoritmica de DiagnostiPC:
# complejidad temporal y espacial, operaciones elementales y notacion O.
#
# Donde la usa el sistema:
#  - inferir_contando(): la app la usa en cada respuesta para mostrar cuantas
#    reglas evaluo y cuanto tardo (operaciones elementales reales).
#  - pertenece_rapido(): reemplaza a la validacion recursiva O(m^2) por una O(m).
#  - tiempo_espacio_muestral() y estimar_optimizador(): dicen hasta cuantos
#    componentes y preguntas puede crecer el producto sin volverse lento.

import time
from itertools import product

from combinatoria import factorial
from reglas import ALFABETO, PREGUNTAS
from sistema_experto import es_entrada, modus_ponens, modus_tollens

# Funcion, complejidad temporal, complejidad espacial
# n = reglas, a = antecedentes por regla, m = largo de la cadena,
# c = componentes, p = preguntas
COMPLEJIDADES = [
    ("modus_ponens()", "O(a)", "O(1)"),
    ("modus_tollens()", "O(a)", "O(a)"),
    ("inferir()", "O(n² a)", "O(n)"),
    ("es_entrada() recursiva", "O(m²)", "O(m²)"),
    ("pertenece_rapido()", "O(m)", "O(1)"),
    ("espacio_muestral()", "O(2^c)", "O(2^c)"),
    ("probabilidad_condicional()", "O(2^c p)", "O(2^c)"),
    ("mejor_orden()", "O(p! 2^c n² a)", "O(p)"),
]


def operaciones_modus_ponens(a):
    """Operaciones elementales de modus_ponens cuando la regla se aplica:
    3 asignaciones al desempaquetar + 1 comparacion del consecuente
    + 2 por cada antecedente (consulta y comparacion) + agregar + append + return.
    T(a) = 2a + 7"""
    return 2 * a + 7


def inferir_contando(hechos, reglas, pasos=None):
    """Igual que inferir(), pero cuenta las pasadas y las reglas evaluadas."""
    if pasos is None:
        pasos = []
    pasadas = 0
    evaluaciones = 0
    hubo_cambio = True
    while hubo_cambio:
        hubo_cambio = False
        pasadas += 1
        for regla in reglas:
            evaluaciones += 1
            if modus_ponens(regla, hechos, pasos) or modus_tollens(regla, hechos, pasos):
                hubo_cambio = True
    return pasadas, evaluaciones


def es_entrada_iterativa(cadena):
    """Misma gramatica que es_entrada(), pero con un ciclo: O(m) y sin copiar la cadena."""
    if len(cadena) == 0:
        return False
    for simbolo in cadena:
        if simbolo not in ALFABETO:
            return False
    return True


def pertenece_rapido(cadena):
    return es_entrada_iterativa(cadena) and len(cadena) <= len(PREGUNTAS)


def medir(funcion, *argumentos, repeticiones=5):
    """Tiempo promedio en milisegundos."""
    inicio = time.perf_counter()
    for _ in range(repeticiones):
        funcion(*argumentos)
    return (time.perf_counter() - inicio) * 1000 / repeticiones


def reglas_en_cadena(n, invertidas=False):
    """Base de n reglas p0 -> p1, p1 -> p2, ..., para ver como crece inferir()."""
    reglas = [(f"C{i}", [f"p{i - 1}"], f"p{i}") for i in range(1, n + 1)]
    if invertidas:
        reglas.reverse()
    return reglas


def tabla_inferir(tamanos=(25, 50, 100, 200, 400)):
    """Mejor caso (reglas en orden) contra peor caso (reglas al reves)."""
    filas = []
    for n in tamanos:
        fila = [n]
        for invertidas in (False, True):
            reglas = reglas_en_cadena(n, invertidas)
            pasadas, evaluaciones = inferir_contando({"p0": True}, reglas)
            tiempo = medir(lambda: inferir_contando({"p0": True}, reglas), repeticiones=3)
            fila += [pasadas, evaluaciones, tiempo]
        filas.append(fila)
    return filas


def tabla_validacion(tamanos=(100, 200, 400, 800)):
    """es_entrada() recursiva contra es_entrada_iterativa()."""
    return [(m, medir(es_entrada, "s" * m, repeticiones=30),
             medir(es_entrada_iterativa, "s" * m, repeticiones=30)) for m in tamanos]


def tiempo_espacio_muestral(c):
    """Arma un espacio muestral de c componentes y calcula la probabilidad de cada estado."""
    def armar():
        total = 0.0
        for estado in product([True, False], repeat=c):
            p = 1.0
            for funciona in estado:
                p *= 0.9 if funciona else 0.1
            total += p
        return total
    return medir(armar, repeticiones=1)


def tabla_espacio_muestral(componentes=(8, 10, 12, 14, 16)):
    return [(c, 2 ** c, tiempo_espacio_muestral(c)) for c in componentes]


def estimar_optimizador(ms_por_diagnostico, componentes=6, preguntas=(5, 6, 7, 8, 9)):
    """Tiempo estimado del optimizador: p! ordenes x 2^c estados x tiempo de un diagnostico."""
    filas = []
    for p in preguntas:
        diagnosticos = factorial(p) * 2 ** componentes
        filas.append((p, diagnosticos, diagnosticos * ms_por_diagnostico / 1000))
    return filas


def mostrar_complejidad():
    for funcion, tiempo, espacio in COMPLEJIDADES:
        print(f"  {funcion:28} T: {tiempo:16} E: {espacio}")
    print("\nEspacio muestral: c | estados | ms")
    for c, estados, ms in tabla_espacio_muestral():
        print(f"  {c:3} | {estados:7} | {ms:8.2f}")
    print("\nOptimizador (0.03 ms por diagnostico): p | diagnosticos | segundos")
    for p, diagnosticos, segundos in estimar_optimizador(0.03):
        print(f"  {p:3} | {diagnosticos:12,} | {segundos:10.1f}")


if __name__ == "__main__":
    mostrar_complejidad()
