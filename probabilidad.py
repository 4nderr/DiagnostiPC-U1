# probabilidad.py
# Unidad 2 - Probabilidad discreta aplicada a DiagnostiPC.
#
# Experimento: revisar una computadora cualquiera.
# Espacio muestral: los 2^6 = 64 estados posibles de sus 6 componentes (cada uno funciona o falla).
# Cada componente falla con la probabilidad PROB_FALLA (independientes), asi que
#     P(estado) = producto de p (si falla) o 1 - p (si funciona).
# Eventos: "falla el video", "hay dos fallas", "no hay imagen", etc.
# Con la probabilidad condicional P(falla | respuestas) el sistema sigue
# dando un resultado cuando el usuario responde "no se".

import random

from combinatoria import conjuntos_de_fallas
from reglas import COMPONENTES, DIAGNOSTICOS, FALLA_DE, PREGUNTAS, PROB_FALLA
from sistema_experto import diagnosticos_encontrados, inferir

SINTOMAS = [sintoma for sintoma, pregunta in PREGUNTAS]
RESULTADOS = list(DIAGNOSTICOS) + ["sin_datos"]


def sintomas_de(estado):
    """Lo que se observa en una computadora segun que componentes funcionan."""
    fuente, ram, video, disco, cable, proveedor = (estado[c] for c in COMPONENTES)
    imagen = fuente and ram and video
    carga = imagen and disco
    luz = fuente and cable
    return {
        "led_encendido": fuente,
        "ventiladores_giran": fuente,
        "pitidos": fuente and not ram,
        "hay_imagen": imagen,
        "carga_sistema": carga,
        "luz_red": luz,
        "hay_internet": carga and luz and proveedor,
    }


def probabilidad_estado(estado):
    """Regla del producto para eventos independientes."""
    p = 1.0
    for c in COMPONENTES:
        p *= (1 - PROB_FALLA[c]) if estado[c] else PROB_FALLA[c]
    return p


def espacio_muestral():
    """Omega: se arma por combinaciones, primero 0 fallas, luego 1, 2, ..., 6.
    C(6,0) + C(6,1) + ... + C(6,6) = 2^6 = 64 estados."""
    omega = []
    for k in range(len(COMPONENTES) + 1):
        for fallan in conjuntos_de_fallas(k):
            estado = {c: c not in fallan for c in COMPONENTES}
            omega.append((estado, fallan, probabilidad_estado(estado), sintomas_de(estado)))
    return omega


OMEGA = espacio_muestral()


def diagnosticar_estado(observado, orden=SINTOMAS):
    """El sistema experto pregunta en el orden dado y se detiene al encontrar la causa.
    Devuelve el diagnostico y cuantas preguntas hizo."""
    hechos = {}
    pasos = []
    preguntas = 0
    for sintoma in orden:
        if sintoma in hechos:
            continue
        hechos[sintoma] = observado[sintoma]
        preguntas += 1
        inferir(hechos, pasos)
        encontrados = diagnosticos_encontrados(hechos)
        if encontrados:
            return encontrados[0], preguntas
    return "sin_datos", preguntas


def es_acierto(diagnostico, fallan):
    """Correcto si nombra un componente que de verdad falla (o equipo_ok si no falla nada)."""
    if not fallan:
        return diagnostico == "equipo_ok"
    return diagnostico in [FALLA_DE[c] for c in fallan]


def evaluar_orden(orden=SINTOMAS):
    """P(acierto) y E[X] = numero esperado de preguntas para un orden de preguntas."""
    acierto = 0.0
    esperado = 0.0
    for estado, fallan, p, observado in OMEGA:
        diagnostico, preguntas = diagnosticar_estado(observado, orden)
        if es_acierto(diagnostico, fallan):
            acierto += p
        esperado += p * preguntas
    return acierto, esperado


def probabilidad_por_numero_de_fallas():
    """Evento 'exactamente k fallas': cuantos estados tiene (C(6,k)) y su probabilidad."""
    filas = []
    for k in range(len(COMPONENTES) + 1):
        estados = [p for e, fallan, p, o in OMEGA if len(fallan) == k]
        filas.append((k, len(estados), sum(estados)))
    return filas


def probabilidad_diagnosticos(orden=SINTOMAS):
    """P(el sistema da el diagnostico d): suma de P(estado) de los estados que llevan a d.
    Tambien cuenta los estados favorables (lo que daria la regla de Laplace)."""
    tabla = {r: [0, 0.0] for r in RESULTADOS}
    for estado, fallan, p, observado in OMEGA:
        diagnostico, preguntas = diagnosticar_estado(observado, orden)
        tabla[diagnostico][0] += 1
        tabla[diagnostico][1] += p
    return tabla


def compatibles(respuestas):
    """Evento B: estados que coinciden con lo que respondio el usuario."""
    return [(e, fallan, p) for e, fallan, p, observado in OMEGA
            if all(observado[s] == v for s, v in respuestas.items())]


def probabilidad_condicional(respuestas):
    """P(falla cada componente | B) = P(falla y B) / P(B).  Devuelve None si P(B) = 0."""
    casos = compatibles(respuestas)
    total = sum(p for e, fallan, p in casos)
    if total == 0:
        return None
    tabla = {}
    for c in COMPONENTES:
        tabla[FALLA_DE[c]] = sum(p for e, fallan, p in casos if c in fallan) / total
    tabla["equipo_ok"] = sum(p for e, fallan, p in casos if not fallan) / total
    return tabla


def explicaciones(respuestas, cuantas=3):
    """Las combinaciones de fallas mas probables que explican las respuestas."""
    casos = compatibles(respuestas)
    total = sum(p for e, fallan, p in casos)
    if total == 0:
        return []
    ordenados = sorted(casos, key=lambda caso: caso[2], reverse=True)
    return [(fallan, p / total) for e, fallan, p in ordenados[:cuantas]]


def simular(n, orden=SINTOMAS, semilla=None):
    """Genera n computadoras al azar (cada componente falla con su probabilidad),
    las diagnostica y compara con la teoria."""
    generador = random.Random(semilla)
    conteo = {r: 0 for r in RESULTADOS}
    aciertos = 0
    for _ in range(n):
        estado = {c: generador.random() >= PROB_FALLA[c] for c in COMPONENTES}
        fallan = tuple(c for c in COMPONENTES if not estado[c])
        diagnostico, preguntas = diagnosticar_estado(sintomas_de(estado), orden)
        conteo[diagnostico] += 1
        aciertos += es_acierto(diagnostico, fallan)
    return {r: conteo[r] / n for r in RESULTADOS}, aciertos / n


def mostrar_probabilidades():
    print(f"Espacio muestral: {len(OMEGA)} estados, suma de probabilidades = {sum(o[2] for o in OMEGA):.6f}")
    for k, cantidad, p in probabilidad_por_numero_de_fallas():
        print(f"  P(exactamente {k} fallas) = {p:.4f}   ({cantidad} estados)")
    acierto, esperado = evaluar_orden()
    print(f"  P(acierto del sistema) = {acierto:.4f}   E[preguntas] = {esperado:.3f}")
    for r, (casos, p) in probabilidad_diagnosticos().items():
        print(f"  P(diagnostico = {r:16}) = {p:.4f}   ({casos} estados)")
    frecuencias, precision = simular(20000, semilla=1)
    print(f"  Simulacion de 20000 equipos: acierto = {precision:.4f}")
    print("  'No se' en todo:", {k: round(v, 3) for k, v in probabilidad_condicional({}).items()})
    print("  LED si, imagen no:", explicaciones({"led_encendido": True, "hay_imagen": False}))


if __name__ == "__main__":
    mostrar_probabilidades()
