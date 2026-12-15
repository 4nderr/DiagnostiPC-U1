# app.py
# DiagnostiPC - Aplicacion de escritorio (Tkinter) del Proyecto Unidad 2.
# Usa la logica de la Unidad 1 (sistema_experto.py y reglas.py) y la amplia con
# combinatoria, probabilidad y complejidad, que el diagnostico usa de verdad.
#
# Ejecutar:  python app.py   (Windows)   o   python3 app.py   (macOS / Linux)

import re
import sys
import threading
import time
import tkinter as tk
from itertools import product
from tkinter import ttk

from combinatoria import conteos_del_sistema, mejor_orden
from complejidad import (COMPLEJIDADES, estimar_optimizador, inferir_contando, medir,
                         operaciones_modus_ponens, pertenece_rapido, tabla_espacio_muestral,
                         tabla_inferir, tabla_validacion)
from probabilidad import (OMEGA, RESULTADOS, SINTOMAS, diagnosticar_estado, evaluar_orden,
                          explicaciones, probabilidad_condicional, probabilidad_diagnosticos,
                          probabilidad_por_numero_de_fallas, simular)
from reglas import COMPONENTES, DIAGNOSTICOS, FALLA_DE, PREGUNTAS, PROB_FALLA, REGLAS
from sistema_experto import FORMAS, diagnosticos_encontrados

# ---------------------------------------------------------------
# Colores, fuentes y nombres
# ---------------------------------------------------------------

if sys.platform.startswith("win"):
    LETRA, MONO = "Segoe UI", "Consolas"
elif sys.platform == "darwin":
    LETRA, MONO = "Helvetica Neue", "Menlo"
else:
    LETRA, MONO = "DejaVu Sans", "DejaVu Sans Mono"

VERDE = "#0B6B3A"
VERDE_OSCURO = "#0D3B28"
VERDE_MEDIO = "#17583D"
VERDE_CLARO = "#E3F1E8"
DORADO = "#C99A2E"
DORADO_CLARO = "#FBF3DF"
ROJO = "#C0392B"
ROJO_CLARO = "#FBE9E7"
AZUL = "#5B6B82"
FONDO = "#F2F5F3"
BLANCO = "#FFFFFF"
BORDE = "#E1E7E3"
TEXTO = "#1D2A24"
GRIS = "#6B7A73"
APAGADO = "#CBD3CF"
MENU_TEXTO = "#A9C7B7"

NOMBRES = {
    "falla_fuente": "Fuente", "falla_ram": "RAM", "falla_video": "Video",
    "falla_disco": "Disco", "falla_cable": "Cable red", "falla_proveedor": "Proveedor",
    "equipo_ok": "Sin falla", "sin_datos": "Sin datos",
}
PIEZA = {c: NOMBRES[FALLA_DE[c]] for c in COMPONENTES}
CORTO = {"led_encendido": "LED encendido", "ventiladores_giran": "Ventiladores", "pitidos": "Pitidos",
         "hay_imagen": "Imagen", "carga_sistema": "Carga el sistema", "luz_red": "Luz de red",
         "hay_internet": "Internet"}
TEXTO_PREGUNTA = dict(PREGUNTAS)

estado = {"orden": list(SINTOMAS)}   # diagnostico en curso y orden de preguntas en uso
optimizador = {}                     # avance del optimizador (corre en otro hilo)
w = {}                               # widgets que se actualizan
paginas = {}                         # nombre -> (pagina, boton del menu)


# ---------------------------------------------------------------
# Piezas visuales reutilizables
# ---------------------------------------------------------------

def oscurecer(color, factor=0.86):
    r, g, b = int(color[1:3], 16), int(color[3:5], 16), int(color[5:7], 16)
    return "#%02x%02x%02x" % (int(r * factor), int(g * factor), int(b * factor))


def redondeado(canvas, x1, y1, x2, y2, r, **opciones):
    puntos = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
              x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
    return canvas.create_polygon(puntos, smooth=True, **opciones)


def boton(padre, texto, comando, color=VERDE, ancho=150, alto=42, fondo=BLANCO,
          color_texto=BLANCO, letra=13, borde=None):
    """Boton redondeado dibujado en un Canvas (se ve igual en Windows y macOS)."""
    c = tk.Canvas(padre, width=ancho, height=alto, bg=fondo, highlightthickness=0, cursor="hand2")
    c.forma = redondeado(c, 1, 1, ancho - 1, alto - 1, 13, fill=color, outline=borde or "",
                         width=2 if borde else 1)
    c.texto = c.create_text(ancho / 2, alto / 2, text=texto, fill=color_texto, font=(LETRA, letra, "bold"))
    c.color, c.color_texto, c.activo = color, color_texto, True
    c.bind("<Enter>", lambda e: c.activo and c.itemconfig(c.forma, fill=oscurecer(c.color, 0.93 if borde else 0.86)))
    c.bind("<Leave>", lambda e: c.itemconfig(c.forma, fill=c.color if c.activo else APAGADO))
    c.bind("<Button-1>", lambda e: c.activo and comando())
    return c


def activar(b, activo):
    b.activo = activo
    b.itemconfig(b.forma, fill=b.color if activo else APAGADO)
    b.itemconfig(b.texto, fill=b.color_texto if activo else BLANCO)
    b.config(cursor="hand2" if activo else "arrow")


def tarjeta(padre, titulo=None, subtitulo=None, padx=18, pady=14):
    marco = tk.Frame(padre, bg=BLANCO, highlightbackground=BORDE, highlightthickness=1, padx=padx, pady=pady)
    if titulo:
        tk.Label(marco, text=titulo, font=(LETRA, 14, "bold"), fg=TEXTO, bg=BLANCO).pack(anchor="w")
    if subtitulo:
        tk.Label(marco, text=subtitulo, font=(LETRA, 11), fg=GRIS, bg=BLANCO,
                 justify="left").pack(anchor="w", pady=(0, 8))
    elif titulo:
        tk.Frame(marco, bg=BLANCO, height=6).pack()
    return marco


def fila_de_indicadores(padre, datos):
    """Fila de tarjetas con un numero grande. Devuelve la fila y las etiquetas de los numeros."""
    fila = tk.Frame(padre, bg=FONDO)
    numeros = []
    for i, (valor, etiqueta, color) in enumerate(datos):
        marco = tk.Frame(fila, bg=BLANCO, highlightbackground=BORDE, highlightthickness=1, padx=16, pady=8)
        marco.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 12, 0))
        fila.columnconfigure(i, weight=1, uniform="ind")
        tk.Frame(marco, bg=color, height=4, width=34).pack(anchor="w", pady=(0, 6))
        numero = tk.Label(marco, text=valor, font=(LETRA, 21, "bold"), fg=color, bg=BLANCO)
        numero.pack(anchor="w")
        tk.Label(marco, text=etiqueta, font=(LETRA, 11), fg=GRIS, bg=BLANCO, justify="left").pack(anchor="w")
        numeros.append(numero)
    return fila, numeros


def encabezado(padre, titulo, subtitulo):
    tk.Label(padre, text=titulo, font=(LETRA, 20, "bold"), fg=TEXTO, bg=FONDO).pack(anchor="w")
    tk.Label(padre, text=subtitulo, font=(LETRA, 12), fg=GRIS, bg=FONDO).pack(anchor="w", pady=(0, 10))


def tabla(padre, columnas, anchos, alto=8):
    arbol = ttk.Treeview(padre, columns=columnas, show="headings", height=alto, selectmode="none")
    for columna, ancho in zip(columnas, anchos):
        arbol.heading(columna, text=columna)
        arbol.column(columna, width=ancho, minwidth=ancho, anchor="center" if ancho < 120 else "w")
    arbol.tag_configure("par", background="#F7FAF8")
    return arbol


def llenar(arbol, filas):
    for fila in arbol.get_children():
        arbol.delete(fila)
    for i, valores in enumerate(filas):
        arbol.insert("", "end", values=valores, tags=("par",) if i % 2 else ())


def entrada(padre, inicial, ancho=7):
    caja = tk.Entry(padre, width=ancho, font=(LETRA, 13), relief="flat", bg=FONDO, fg=TEXTO,
                    insertbackground=TEXTO, highlightthickness=1, highlightbackground=BORDE,
                    highlightcolor=VERDE, justify="center")
    caja.insert(0, inicial)
    return caja


def miles(valor):
    return f"{valor:,}".replace(",", " ")


def porcentaje(valor, decimales=1):
    return f"{valor * 100:.{decimales}f} %".replace(".", ",")


def numero(valor, decimales=2):
    return f"{valor:.{decimales}f}".replace(".", ",")


def simbolos(formula):
    """Escribe las formulas del programa con los simbolos de la logica."""
    for viejo, nuevo in (("<->", "↔"), ("->", "→"), (" y ", " ∧ "),
                         (" o ", " ∨ "), ("~", "¬")):
        formula = formula.replace(viejo, nuevo)
    return formula


def dibujar_logo(canvas, x, y, tam, color):
    """Logo de DiagnostiPC: un monitor de trazo fino con una linea de pulso.
    Se disena en una cuadricula de 40 x 40 y se escala a 'tam'."""
    k = tam / 40
    grosor = max(2, tam / 15)
    def punto(px, py):
        return x + px * k, y + py * k
    redondeado(canvas, *punto(3, 5), *punto(37, 28), 6 * k, fill="", outline=color, width=grosor)
    canvas.create_line(*punto(20, 28), *punto(20, 34), fill=color, width=grosor, capstyle="round")
    canvas.create_line(*punto(12, 35), *punto(28, 35), fill=color, width=grosor, capstyle="round")
    pulso = [punto(8, 17.5), punto(14, 17.5), punto(17, 11), punto(21.5, 23), punto(24.5, 15),
             punto(26.5, 17.5), punto(32, 17.5)]
    canvas.create_line(*[c for p in pulso for c in p], fill=color, width=grosor,
                       capstyle="round", joinstyle="round")


def icono_ventana(tam=64):
    """Dibuja el logo pixel por pixel para el icono de la ventana y de la barra de tareas.
    Usa distancias a cada trazo (sin librerias externas)."""
    def mezclar(fondo, frente, a):
        return tuple(int(f * (1 - a) + t * a) for f, t in zip(fondo, frente))

    def a_rgb(color):
        return tuple(int(color[i:i + 2], 16) for i in (1, 3, 5))

    def caja(px, py, cx, cy, mx, my, r):
        qx, qy = abs(px - cx) - (mx - r), abs(py - cy) - (my - r)
        return (max(qx, 0) ** 2 + max(qy, 0) ** 2) ** 0.5 + min(max(qx, qy), 0) - r

    def segmento(px, py, x1, y1, x2, y2):
        dx, dy = x2 - x1, y2 - y1
        t = max(0, min(1, ((px - x1) * dx + (py - y1) * dy) / (dx * dx + dy * dy)))
        return ((px - x1 - t * dx) ** 2 + (py - y1 - t * dy) ** 2) ** 0.5

    pulso = [(8, 17.5), (14, 17.5), (17, 11), (21.5, 23), (24.5, 15), (26.5, 17.5), (32, 17.5)]
    trazos = [(20, 28, 20, 34), (12, 35, 28, 35)] + [(*pulso[i], *pulso[i + 1]) for i in range(len(pulso) - 1)]
    verde, dorado = a_rgb(VERDE_OSCURO), a_rgb(DORADO)
    imagen = tk.PhotoImage(width=tam, height=tam)
    escala = 40 / tam
    for y in range(tam):
        fila = []
        for x in range(tam):
            gx, gy = (x + 0.5) * escala, (y + 0.5) * escala
            borde = caja(gx, gy, 20, 20, 20, 20, 9)
            lx, ly = (gx - 4) / 0.8, (gy - 4) / 0.8
            d = min([abs(caja(lx, ly, 20, 16.5, 17, 11.5, 5))] + [segmento(lx, ly, *t) for t in trazos])
            alfa = max(0.0, min(1.0, (1.1 - d) / (escala / 0.8) + 0.5))
            fila.append("#%02x%02x%02x" % mezclar(verde, dorado, alfa))
            if borde > 0:
                fila[-1] = "#ffffff"
        imagen.put("{" + " ".join(fila) + "}", to=(0, y))
        for x in range(tam):
            gx, gy = (x + 0.5) * escala, (y + 0.5) * escala
            if caja(gx, gy, 20, 20, 20, 20, 9) > 0:
                imagen.tk.call(imagen.name, "transparency", "set", x, y, 1)
    return imagen


def dibujar_icono(canvas, nombre, color):
    """Iconos de linea para el menu, dibujados en una cuadricula de 24 x 24."""
    canvas.delete("all")
    g = {"fill": color, "width": 2, "capstyle": "round", "joinstyle": "round"}
    def linea(*puntos):
        canvas.create_line(*puntos, **g)
    if nombre == "Inicio":
        linea(3, 11, 12, 3, 21, 11)
        linea(6, 9, 6, 20, 18, 20, 18, 9)
        linea(10, 20, 10, 14, 14, 14, 14, 20)
    elif nombre == "Diagnostico":
        canvas.create_oval(3, 3, 16, 16, outline=color, width=2)
        linea(14.5, 14.5, 21, 21)
        linea(6, 9.5, 8, 9.5, 9.5, 6.5, 11, 12, 12.5, 9.5, 13.5, 9.5)
    elif nombre == "Tablas de verdad":
        redondeado(canvas, 3, 4, 21, 20, 4, fill="", outline=color, width=2)
        linea(3, 9.5, 21, 9.5)
        linea(3, 15, 21, 15)
        linea(10, 4, 10, 20)
    elif nombre == "Combinatoria":
        linea(18, 4, 6, 4, 12, 12, 6, 20, 18, 20)
    elif nombre == "Probabilidad":
        redondeado(canvas, 3, 3, 21, 21, 5, fill="", outline=color, width=2)
        for x, y in ((8, 8), (16, 8), (12, 12), (8, 16), (16, 16)):
            canvas.create_oval(x - 1.6, y - 1.6, x + 1.6, y + 1.6, fill=color, outline="")
    elif nombre == "Complejidad":
        linea(4, 3, 4, 20, 21, 20)
        linea(7, 17, 11, 14, 14, 15, 20, 6)
        linea(16, 6, 20, 6, 20, 10)


# ---------------------------------------------------------------
# Graficos en Canvas
# ---------------------------------------------------------------

def barras_horizontales(canvas, datos):
    """datos: lista de (etiqueta, valor entre 0 y 1, color)."""
    canvas.delete("all")
    largo = int(canvas["width"]) - 165
    for i, (etiqueta, valor, color) in enumerate(datos):
        y = 3 + i * 25
        canvas.create_text(80, y + 9, text=etiqueta, anchor="e", font=(LETRA, 11), fill=GRIS)
        redondeado(canvas, 90, y + 2, 90 + largo, y + 16, 7, fill="#EDF1EF", outline="")
        if valor > 0.004:
            redondeado(canvas, 90, y + 2, 90 + max(14, largo * valor), y + 16, 7, fill=color, outline="")
        canvas.create_text(98 + largo, y + 9, text=porcentaje(valor), anchor="w",
                           font=(LETRA, 11, "bold"), fill=TEXTO)


def barras_dobles(canvas, etiquetas, serie1, serie2, nombre1, nombre2):
    canvas.delete("all")
    ancho, alto = int(canvas["width"]), int(canvas["height"])
    base, techo = alto - 28, 34
    maximo = max(serie1 + serie2 + [0.01])
    grupo = (ancho - 20) / len(etiquetas)
    for linea in range(5):
        y = base - (base - techo) * linea / 4
        canvas.create_line(10, y, ancho - 10, y, fill="#EEF2F0")
    for i, etiqueta in enumerate(etiquetas):
        x = 10 + i * grupo
        for j, (valor, color) in enumerate(((serie1[i], VERDE), (serie2[i], DORADO))):
            alto_barra = (base - techo) * valor / maximo
            x0 = x + 7 + j * (grupo - 14) / 2
            if alto_barra > 1:
                redondeado(canvas, x0, base - alto_barra, x0 + (grupo - 18) / 2, base + 4, 4,
                           fill=color, outline="")
        canvas.create_text(x + grupo / 2, base + 13, text=etiqueta, font=(LETRA, 10), fill=GRIS)
    canvas.create_rectangle(10, base, ancho - 10, base + 5, fill=BLANCO, outline="")
    canvas.create_line(10, base, ancho - 10, base, fill="#C9D2CD")
    for k, (nombre, color) in enumerate(((nombre1, VERDE), (nombre2, DORADO))):
        x = 12 + k * 190
        redondeado(canvas, x, 8, x + 14, 22, 4, fill=color, outline="")
        canvas.create_text(x + 22, 15, text=nombre, anchor="w", font=(LETRA, 11), fill=TEXTO)


def lineas(canvas, xs, series, eje_x):
    canvas.delete("all")
    ancho, alto = int(canvas["width"]), int(canvas["height"])
    izq, der, arriba, abajo = 62, ancho - 14, 38, alto - 32
    maximo = max(max(valores) for nombre, valores, color in series)
    for linea in range(5):
        y = abajo - (abajo - arriba) * linea / 4
        canvas.create_line(izq, y, der, y, fill="#EEF2F0")
        canvas.create_text(izq - 8, y, text=f"{miles(int(maximo * linea / 4))}", anchor="e",
                           font=(LETRA, 9), fill=GRIS)
    for x in xs:
        canvas.create_text(izq + (der - izq) * x / xs[-1], abajo + 13, text=str(x),
                           font=(LETRA, 10), fill=GRIS)
    canvas.create_text(der, alto - 3, text=eje_x, anchor="e", font=(LETRA, 9), fill=GRIS)
    for k, (nombre, valores, color) in enumerate(series):
        puntos = []
        for x, y in zip(xs, valores):
            puntos += [izq + (der - izq) * x / xs[-1], abajo - (abajo - arriba) * y / maximo]
        canvas.create_line(*puntos, fill=color, width=3)
        for p in range(0, len(puntos), 2):
            canvas.create_oval(puntos[p] - 5, puntos[p + 1] - 5, puntos[p] + 5, puntos[p + 1] + 5,
                               fill=BLANCO, outline=color, width=3)
        x = izq + k * 180
        redondeado(canvas, x, 8, x + 14, 22, 4, fill=color, outline="")
        canvas.create_text(x + 22, 15, text=nombre, anchor="w", font=(LETRA, 11), fill=TEXTO)


# ---------------------------------------------------------------
# Pagina: Inicio (presentacion del producto)
# ---------------------------------------------------------------

def metricas_del_producto():
    """Numeros reales para vender el producto: se calculan al abrir la app."""
    frecuencias, precision = simular(2000, estado["orden"], semilla=7)
    acierto, esperado = evaluar_orden(estado["orden"])
    observados = [o for e, f, p, o in OMEGA]
    ms = medir(lambda: [diagnosticar_estado(o, estado["orden"]) for o in observados], repeticiones=2)
    return precision, esperado, ms / len(observados)


def pagina_inicio(contenedor):
    pagina = tk.Frame(contenedor, bg=FONDO)
    heroe = tk.Frame(pagina, bg=VERDE_OSCURO, padx=30, pady=20)
    heroe.pack(fill="x")
    marca = tk.Canvas(heroe, width=150, height=150, bg=VERDE_OSCURO, highlightthickness=0)
    dibujar_logo(marca, 5, 5, 140, DORADO)
    marca.pack(side="right", padx=(10, 16))
    texto_heroe = tk.Frame(heroe, bg=VERDE_OSCURO)
    texto_heroe.pack(side="left", fill="x")
    tk.Label(texto_heroe, text="SISTEMA EXPERTO DE DIAGNOSTICO DE COMPUTADORAS", font=(LETRA, 11, "bold"),
             fg=DORADO, bg=VERDE_OSCURO).pack(anchor="w")
    tk.Label(texto_heroe, text="Sepa por que falla su computadora\nantes de pagar una reparacion.",
             font=(LETRA, 25, "bold"), fg=BLANCO, bg=VERDE_OSCURO, justify="left").pack(anchor="w", pady=(4, 6))
    tk.Label(texto_heroe, text="DiagnostiPC razona como un tecnico: confirma lo que funciona, descarta lo que falla "
                         "y le explica\ncada paso. Si usted no sabe una respuesta, calcula la causa mas probable.",
             font=(LETRA, 13), fg="#CFE5D8", bg=VERDE_OSCURO, justify="left").pack(anchor="w")
    acciones = tk.Frame(texto_heroe, bg=VERDE_OSCURO)
    acciones.pack(anchor="w", pady=(14, 0))
    boton(acciones, "Comenzar diagnostico", lambda: mostrar("Diagnostico"), color=DORADO, ancho=214,
          alto=46, fondo=VERDE_OSCURO, color_texto=VERDE_OSCURO).pack(side="left")
    boton(acciones, "Ver como razona", lambda: mostrar("Tablas de verdad"), color=VERDE_MEDIO, ancho=180,
          alto=46, fondo=VERDE_OSCURO).pack(side="left", padx=12)

    precision, esperado, ms = metricas_del_producto()
    fila, numeros = fila_de_indicadores(pagina, [
        (porcentaje(precision, 0), "de acierto en 2 000\ncomputadoras simuladas", VERDE),
        (numero(esperado, 1), "preguntas en promedio\nhasta el diagnostico", DORADO),
        (f"{numero(ms, 2)} ms", "para razonar cada\ndiagnostico completo", VERDE),
        ("6 + dobles", "fallas comunes y\nfallas al mismo tiempo", VERDE),
    ])
    fila.pack(fill="x", pady=12)
    w["kpi_preguntas"] = numeros[1]

    abajo = tk.Frame(pagina, bg=FONDO)
    abajo.pack(fill="both", expand=True)
    publico = tarjeta(abajo, "Para quien es")
    publico.pack(side="left", fill="y", padx=(0, 12))
    for titulo, texto in (("Hogares y estudiantes", "No cambian piezas que funcionan."),
                          ("Laboratorios", "El primer diagnostico lo hace el usuario."),
                          ("Centros de soporte", "Reciben el equipo ya diagnosticado.")):
        item = tk.Frame(publico, bg=BLANCO)
        item.pack(anchor="w", pady=4)
        tk.Label(item, text="●", font=(LETRA, 12), fg=DORADO, bg=BLANCO).pack(side="left", anchor="n")
        bloque = tk.Frame(item, bg=BLANCO)
        bloque.pack(side="left", padx=8)
        tk.Label(bloque, text=titulo, font=(LETRA, 12, "bold"), fg=TEXTO, bg=BLANCO).pack(anchor="w")
        tk.Label(bloque, text=texto, font=(LETRA, 11), fg=GRIS, bg=BLANCO).pack(anchor="w")

    planes = tk.Frame(abajo, bg=FONDO)
    planes.pack(side="left", fill="both", expand=True)
    for i, (nombre, precio, detalle, destacado) in enumerate((
            ("Basico", "Gratis", "Las fallas comunes\ny su recomendacion", False),
            ("Tecnico", "USD 5/mes", "Historial de clientes\ny reglas propias", True),
            ("Institucional", "USD 15/mes", "Reportes por laboratorio\ny soporte", False))):
        color = VERDE if destacado else BLANCO
        plan = tk.Frame(planes, bg=color, highlightbackground=VERDE if destacado else BORDE,
                        highlightthickness=1, padx=16, pady=14)
        plan.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 12, 0))
        planes.columnconfigure(i, weight=1, uniform="plan")
        planes.rowconfigure(0, weight=1)
        tk.Label(plan, text="MAS ELEGIDO" if destacado else "PLAN", font=(LETRA, 10, "bold"),
                 fg=DORADO, bg=color).pack(anchor="w")
        tk.Label(plan, text=nombre, font=(LETRA, 15, "bold"), fg=BLANCO if destacado else TEXTO,
                 bg=color).pack(anchor="w")
        tk.Label(plan, text=precio, font=(LETRA, 20, "bold"), fg=DORADO if destacado else VERDE,
                 bg=color).pack(anchor="w", pady=(4, 4))
        tk.Label(plan, text=detalle, font=(LETRA, 11), fg="#D7EBDF" if destacado else GRIS,
                 bg=color, justify="left").pack(anchor="w")
    return pagina


# ---------------------------------------------------------------
# Pagina: Diagnostico
# ---------------------------------------------------------------

def siguiente_sintoma():
    for sintoma in estado["orden"]:
        if sintoma not in estado["hechos"] and sintoma not in estado["respondidas"]:
            return sintoma
    return None


def reiniciar():
    estado.update(hechos={}, pasos=[], cadena="", respondidas=set(), respuestas={},
                  numero=0, evaluaciones=0, ms=0.0)
    actualizar_diagnostico()


def responder(respuesta):
    sintoma = siguiente_sintoma()
    if sintoma is None or diagnosticos_encontrados(estado["hechos"]):
        return
    estado["cadena"] += respuesta
    estado["respondidas"].add(sintoma)
    estado["numero"] += 1
    if respuesta != "?":
        estado["hechos"][sintoma] = (respuesta == "s")
        estado["respuestas"][sintoma] = (respuesta == "s")
        inicio = time.perf_counter()
        pasadas, evaluaciones = inferir_contando(estado["hechos"], REGLAS, estado["pasos"])
        estado["ms"] += (time.perf_counter() - inicio) * 1000
        estado["evaluaciones"] += evaluaciones
    actualizar_diagnostico()


def dibujar_progreso(terminado):
    c = w["progreso"]
    c.delete("all")
    total = len(PREGUNTAS)
    paso = (int(c["width"]) - 36) / (total - 1)
    colores = {"s": VERDE, "n": ROJO, "?": AZUL}
    c.create_line(18, 17, 18 + paso * (total - 1), 17, fill=BORDE, width=3)
    for i in range(total):
        x = 18 + paso * i
        if i < len(estado["cadena"]):
            simbolo = estado["cadena"][i]
            c.create_oval(x - 14, 3, x + 14, 31, fill=colores[simbolo], outline="")
            c.create_text(x, 17, text=simbolo, fill=BLANCO, font=(MONO, 12, "bold"))
        elif i == len(estado["cadena"]) and not terminado:
            c.create_oval(x - 14, 3, x + 14, 31, fill=BLANCO, outline=VERDE, width=3)
            c.create_text(x, 17, text=str(i + 1), fill=VERDE, font=(LETRA, 11, "bold"))
        else:
            c.create_oval(x - 14, 3, x + 14, 31, fill="#F1F4F2", outline=BORDE)
            c.create_text(x, 17, text=str(i + 1), fill=APAGADO, font=(LETRA, 11))


def dibujar_razonamiento():
    lista = w["razonamiento"]
    for hijo in lista.winfo_children():
        hijo.destroy()
    if not estado["pasos"]:
        tk.Label(lista, text="Aqui aparecera cada inferencia que haga el sistema.",
                 font=(LETRA, 12), fg=GRIS, bg=BLANCO).pack(anchor="w", pady=4)
        return
    for regla, tipo, premisas, conclusion in estado["pasos"][-4:]:
        fila = tk.Frame(lista, bg=BLANCO)
        fila.pack(fill="x", pady=2)
        es_mp = tipo == "Modus ponens"
        tk.Label(fila, text="MP" if es_mp else "MT", font=(LETRA, 10, "bold"), width=4,
                 fg=VERDE if es_mp else "#8A6512", bg=VERDE_CLARO if es_mp else DORADO_CLARO).pack(side="left")
        tk.Label(fila, text=regla, font=(LETRA, 12, "bold"), fg=TEXTO, bg=BLANCO, width=4).pack(side="left", padx=4)
        texto = ", ".join(simbolos(p) for p in premisas) + "  ⇒  " + simbolos(conclusion)
        tk.Label(fila, text=texto, font=(MONO, 11), fg=TEXTO, bg=BLANCO, anchor="w").pack(side="left")


def actualizar_diagnostico():
    encontrados = diagnosticos_encontrados(estado["hechos"])
    actual = siguiente_sintoma()
    terminado = bool(encontrados) or actual is None

    dibujar_progreso(terminado)
    if terminado:
        w["numero"].config(text="DIAGNOSTICO TERMINADO")
        w["pregunta"].config(text="Revise el resultado y el razonamiento.")
    else:
        w["numero"].config(text=f"PREGUNTA {estado['numero'] + 1}")
        w["pregunta"].config(text=TEXTO_PREGUNTA[actual])
    for b in w["botones"]:
        activar(b, not terminado)

    cadena = estado["cadena"]
    if cadena:
        signo = "∈" if pertenece_rapido(cadena) else "∉"
        w["cadena"].config(text=f"Cadena de entrada  w = {cadena}  {signo}  L")
    else:
        w["cadena"].config(text="Cadena de entrada  w = λ  (sin respuestas)")
    dibujar_razonamiento()

    condicional = probabilidad_condicional(estado["respuestas"])
    verificados = [PIEZA[c] for c in COMPONENTES if estado["hechos"].get(c) is True]
    if condicional is None:
        color = DORADO
        w["resultado"].config(text="Respuestas contradictorias", fg=DORADO)
        w["recomendacion"].config(text="Ningun estado de la computadora produce esas respuestas. Revise y repita.")
    elif encontrados:
        clave = encontrados[0]
        nombre, recomendacion = DIAGNOSTICOS[clave]
        color = VERDE if clave == "equipo_ok" else ROJO
        w["resultado"].config(text=nombre, fg=color)
        w["recomendacion"].config(text=recomendacion)
    elif terminado:
        fallas = {d: p for d, p in condicional.items() if d != "equipo_ok"}
        causa = max(fallas, key=fallas.get)
        color = DORADO
        w["resultado"].config(text=f"Lo mas probable: {NOMBRES[causa]} ({porcentaje(fallas[causa], 0)})", fg=DORADO)
        w["recomendacion"].config(text=f"Las reglas no alcanzan con esas respuestas; se usa P(falla | respuestas). "
                                       f"Probabilidad de que no haya falla: {porcentaje(condicional['equipo_ok'], 0)}.")
    else:
        color = APAGADO
        w["resultado"].config(text="Esperando respuestas...", fg=GRIS)
        w["recomendacion"].config(text="Responda observando la computadora.")
    w["franja"].config(bg=color)
    w["verificados"].config(text=("Funcionan bien: " + ", ".join(verificados) + "  →  no hace falta cambiarlos")
                            if verificados else "")
    w["costo"].config(text=f"Razonamiento: {estado['evaluaciones']} reglas evaluadas en "
                           f"{numero(estado['ms'], 3)} ms" if estado["evaluaciones"] else "")
    if "ultimo" in w and estado["evaluaciones"]:
        w["ultimo"].config(text=f"Ultimo diagnostico en la app: {estado['evaluaciones']} reglas evaluadas "
                                f"en {numero(estado['ms'], 3)} ms")

    if condicional is None:
        c = w["barras"]
        c.delete("all")
        redondeado(c, 0, 10, int(c["width"]), 150, 14, fill=DORADO_CLARO, outline="")
        c.create_text(20, 40, anchor="w", text="Estas respuestas se contradicen", fill="#8A6512",
                      font=(LETRA, 14, "bold"))
        c.create_text(20, 90, anchor="w", width=int(c["width"]) - 40, fill=TEXTO, font=(LETRA, 12),
                      text="Ningun estado de la computadora produce esa combinacion "
                           "(por ejemplo: no carga el sistema pero si hay Internet). "
                           "Pulse \"Nuevo diagnostico\" y revise las respuestas.")
        w["explicaciones"].config(text="P(respuestas) = 0, no se puede calcular P(falla | respuestas).")
        return
    datos = [(PIEZA[c], condicional[FALLA_DE[c]], ROJO) for c in COMPONENTES]
    datos.append(("Sin falla", condicional["equipo_ok"], VERDE))
    barras_horizontales(w["barras"], datos)
    lineas_texto = []
    for fallan, p in explicaciones(estado["respuestas"]):
        nombre = " + ".join(PIEZA[c] for c in fallan) if fallan else "Ninguna falla"
        lineas_texto.append(f"{porcentaje(p):>8}   {nombre}")
    w["explicaciones"].config(text="\n".join(lineas_texto))


def pagina_diagnostico(contenedor):
    pagina = tk.Frame(contenedor, bg=FONDO)
    encabezado(pagina, "Diagnostico", "Responda observando la computadora. El sistema confirma con modus ponens, "
                                      "descarta con modus tollens y calcula probabilidades.")
    cuerpo = tk.Frame(pagina, bg=FONDO)
    cuerpo.pack(fill="both", expand=True)
    izquierda = tk.Frame(cuerpo, bg=FONDO, width=452)
    izquierda.pack(side="left", fill="y")
    izquierda.pack_propagate(False)
    derecha = tk.Frame(cuerpo, bg=FONDO)
    derecha.pack(side="left", fill="both", expand=True, padx=(14, 0))

    pregunta = tarjeta(izquierda, padx=22, pady=18)
    pregunta.pack(fill="x")
    w["progreso"] = tk.Canvas(pregunta, width=405, height=34, bg=BLANCO, highlightthickness=0)
    w["progreso"].pack(anchor="w")
    w["cadena"] = tk.Label(pregunta, font=(MONO, 11), fg=GRIS, bg=BLANCO)
    w["cadena"].pack(anchor="w", pady=(4, 8))
    w["numero"] = tk.Label(pregunta, font=(LETRA, 11, "bold"), fg=DORADO, bg=BLANCO)
    w["numero"].pack(anchor="w")
    w["pregunta"] = tk.Label(pregunta, font=(LETRA, 19, "bold"), fg=TEXTO, bg=BLANCO,
                             wraplength=400, justify="left", height=2, anchor="nw")
    w["pregunta"].pack(anchor="w", fill="x", pady=(2, 10))
    fila = tk.Frame(pregunta, bg=BLANCO)
    fila.pack(anchor="w")
    w["botones"] = [boton(fila, "Si", lambda: responder("s"), color=VERDE, ancho=122),
                    boton(fila, "No", lambda: responder("n"), color=ROJO, ancho=122),
                    boton(fila, "No se", lambda: responder("?"), color=AZUL, ancho=122)]
    for i, b in enumerate(w["botones"]):
        b.pack(side="left", padx=(0 if i == 0 else 11, 0))

    resultado = tk.Frame(izquierda, bg=BLANCO, highlightbackground=BORDE, highlightthickness=1)
    resultado.pack(fill="x", pady=12)
    w["franja"] = tk.Frame(resultado, bg=APAGADO, width=7)
    w["franja"].pack(side="left", fill="y")
    interior = tk.Frame(resultado, bg=BLANCO, padx=16, pady=12)
    interior.pack(side="left", fill="both", expand=True)
    tk.Label(interior, text="RESULTADO", font=(LETRA, 10, "bold"), fg=GRIS, bg=BLANCO).pack(anchor="w")
    w["resultado"] = tk.Label(interior, font=(LETRA, 17, "bold"), bg=BLANCO, wraplength=400, justify="left")
    w["resultado"].pack(anchor="w")
    w["recomendacion"] = tk.Label(interior, font=(LETRA, 12), fg=TEXTO, bg=BLANCO, wraplength=400,
                                  justify="left", anchor="w")
    w["recomendacion"].pack(anchor="w", fill="x")
    w["verificados"] = tk.Label(interior, font=(LETRA, 11, "bold"), fg=VERDE, bg=BLANCO, wraplength=400,
                                justify="left", anchor="w")
    w["verificados"].pack(anchor="w", fill="x", pady=(3, 0))
    w["costo"] = tk.Label(interior, font=(LETRA, 10), fg=GRIS, bg=BLANCO, anchor="w")
    w["costo"].pack(anchor="w", fill="x")
    boton(izquierda, "Nuevo diagnostico", reiniciar, color=BLANCO, ancho=190, alto=38, fondo=FONDO,
          color_texto=VERDE, borde=VERDE).pack(anchor="w")

    razonamiento = tarjeta(derecha, "Razonamiento", "Inferencias validas que hizo el sistema")
    razonamiento.pack(fill="x")
    w["razonamiento"] = tk.Frame(razonamiento, bg=BLANCO, height=108)
    w["razonamiento"].pack(fill="x")
    w["razonamiento"].pack_propagate(False)

    probabilidad = tarjeta(derecha, "Probabilidad de falla de cada componente",
                           "P(falla | respuestas), se actualiza con cada respuesta, incluso con \"No se\"")
    probabilidad.pack(fill="both", expand=True, pady=(12, 0))
    w["barras"] = tk.Canvas(probabilidad, width=430, height=178, bg=BLANCO, highlightthickness=0)
    w["barras"].pack(anchor="w")
    tk.Label(probabilidad, text="Explicaciones mas probables (una o varias fallas a la vez)",
             font=(LETRA, 11, "bold"), fg=GRIS, bg=BLANCO).pack(anchor="w", pady=(6, 2))
    w["explicaciones"] = tk.Label(probabilidad, font=(MONO, 11), fg=TEXTO, bg=BLANCO, justify="left")
    w["explicaciones"].pack(anchor="w")
    return pagina


# ---------------------------------------------------------------
# Pagina: Tablas de verdad (Unidad 1)
# ---------------------------------------------------------------

def tarjeta_tabla_verdad(padre, nombre, formula):
    partes = re.split(r"\s{2,}", nombre.strip(), maxsplit=1)
    titulo, expresion = partes[0].replace("FALACIA: ", ""), simbolos(partes[1])
    filas = [(p, q, formula(p, q)) for p, q in product([True, False], repeat=2)]
    valida = all(r for p, q, r in filas)

    marco = tarjeta(padre, padx=16, pady=14)
    cabecera = tk.Frame(marco, bg=BLANCO)
    cabecera.pack(fill="x")
    tk.Label(cabecera, text=titulo[0].upper() + titulo[1:], font=(LETRA, 13, "bold"),
             fg=TEXTO, bg=BLANCO).pack(side="left")
    tk.Label(cabecera, text=" Tautologia " if valida else " Falacia ", font=(LETRA, 10, "bold"),
             fg=VERDE if valida else ROJO, bg=VERDE_CLARO if valida else ROJO_CLARO).pack(side="right")
    tk.Label(marco, text=expresion, font=(MONO, 11), fg=GRIS, bg=BLANCO).pack(anchor="w", pady=(4, 10))
    rejilla = tk.Frame(marco, bg=BLANCO)
    rejilla.pack(anchor="w")
    for j, texto in enumerate(("p", "q", "resultado")):
        tk.Label(rejilla, text=texto, font=(LETRA, 11, "bold"), fg=GRIS, bg=BLANCO,
                 width=4 if j < 2 else 10).grid(row=0, column=j, pady=(0, 4))
    for i, (p, q, r) in enumerate(filas, start=1):
        for j, valor in enumerate((p, q)):
            tk.Label(rejilla, text=int(valor), font=(MONO, 12), fg=TEXTO, bg=BLANCO, width=4).grid(row=i, column=j, pady=1)
        tk.Label(rejilla, text=int(r), font=(MONO, 12, "bold"), width=10, fg=VERDE if r else ROJO,
                 bg=VERDE_CLARO if r else ROJO_CLARO).grid(row=i, column=2, pady=1)
    return marco


def pagina_tablas(contenedor):
    pagina = tk.Frame(contenedor, bg=FONDO)
    encabezado(pagina, "Tablas de verdad", "Por que el sistema confia en modus ponens y modus tollens "
                                           "y nunca usa las falacias (Unidad 1)")
    rejilla = tk.Frame(pagina, bg=FONDO)
    rejilla.pack(fill="both", expand=True)
    for k, (nombre, formula) in enumerate(FORMAS):
        tarjeta_tabla_verdad(rejilla, nombre, formula).grid(
            row=k // 3, column=k % 3, sticky="nsew", padx=(0 if k % 3 == 0 else 12, 0), pady=(0 if k < 3 else 12, 0))
    for columna in range(3):
        rejilla.columnconfigure(columna, weight=1, uniform="tv")
    return pagina


# ---------------------------------------------------------------
# Pagina: Combinatoria (optimizador de preguntas)
# ---------------------------------------------------------------

def mostrar_orden(etiqueta, orden):
    etiqueta.config(text="\n".join(f"{i}. {CORTO[s]}" for i, s in enumerate(orden, start=1)))


def buscar_orden():
    if optimizador.get("corriendo"):
        return
    optimizador.update(corriendo=True, avance=0, resultado=None, inicio=time.perf_counter())
    activar(w["btn_buscar"], False)
    activar(w["btn_usar"], False)

    def trabajo():
        resultado = mejor_orden(SINTOMAS, evaluar_orden, lambda i, total: optimizador.update(avance=i))
        optimizador["resultado"] = resultado

    threading.Thread(target=trabajo, daemon=True).start()
    vigilar_orden()


def vigilar_orden():
    total = 5040
    avance = optimizador["avance"] if optimizador["resultado"] is None else total
    c = w["barra_opt"]
    c.delete("all")
    ancho = int(c["width"])
    redondeado(c, 0, 0, ancho, 12, 6, fill="#EDF1EF", outline="")
    if avance:
        redondeado(c, 0, 0, max(12, ancho * avance / total), 12, 6, fill=VERDE, outline="")
    w["avance_opt"].config(text=f"{miles(avance)} de {miles(total)} ordenes probados")
    if optimizador["resultado"] is None:
        c.after(120, vigilar_orden)
        return
    orden, acierto, esperado, probados = optimizador["resultado"]
    segundos = time.perf_counter() - optimizador["inicio"]
    acierto_actual, esperado_actual = evaluar_orden(SINTOMAS)
    ahorro = 1 - esperado / esperado_actual
    mostrar_orden(w["orden_mejor"], orden)
    w["resumen_opt"].config(
        text=f"Original: {numero(esperado_actual)} preguntas, acierto {porcentaje(acierto_actual, 0)}\n"
             f"Mejor:      {numero(esperado)} preguntas, acierto {porcentaje(acierto, 0)}\n"
             f"Ahorro de {porcentaje(ahorro, 0)} de preguntas  ·  {miles(probados)} ordenes en {numero(segundos, 1)} s")
    optimizador["corriendo"] = False
    activar(w["btn_buscar"], True)
    activar(w["btn_usar"], True)


def usar_orden():
    if optimizador.get("resultado"):
        estado["orden"] = list(optimizador["resultado"][0])
        acierto, esperado = evaluar_orden(estado["orden"])
        w["kpi_preguntas"].config(text=numero(esperado, 1))
        mostrar_orden(w["orden_actual"], estado["orden"])
        reiniciar()
        mostrar("Diagnostico")


def pagina_combinatoria(contenedor):
    pagina = tk.Frame(contenedor, bg=FONDO)
    encabezado(pagina, "Combinatoria", "Conteos que usa el sistema y busqueda del mejor orden de preguntas "
                                       "entre todas las permutaciones")
    fila, numeros = fila_de_indicadores(pagina, [
        ("64", "estados posibles de la PC\n2⁶ (espacio muestral)", VERDE),
        ("15", "formas de tener 2 fallas\na la vez  C(6, 2)", DORADO),
        ("5 040", "ordenes de las 7 preguntas\nque prueba el optimizador (7!)", VERDE),
        ("322 560", "diagnosticos que hace\nel optimizador (7! · 2⁶)", ROJO),
    ])
    fila.pack(fill="x")
    cuerpo = tk.Frame(pagina, bg=FONDO)
    cuerpo.pack(fill="both", expand=True, pady=(12, 0))

    conteos = tarjeta(cuerpo, "Conteos del sistema", "Cada formula se comprueba contando los casos uno por uno")
    conteos.pack(side="left", fill="both", expand=True)
    arbol = tabla(conteos, ("Concepto", "Para que se usa", "Formula", "Resultado", "Contado"),
                  (128, 205, 128, 78, 56), alto=11)
    llenar(arbol, [(tema, uso, formula, f"{miles(valor)}", "ok" if valor == contado else "no")
                   for tema, uso, formula, valor, contado in conteos_del_sistema()])
    arbol.pack(fill="both", expand=True)

    opt = tarjeta(cuerpo, "Optimizador de preguntas", "Prueba los 7! ordenes y elige el que\nacierta mas y pregunta menos")
    opt.pack(side="left", fill="y", padx=(12, 0))
    w["btn_buscar"] = boton(opt, "Buscar el mejor orden", buscar_orden, ancho=270, alto=40)
    w["btn_buscar"].pack(anchor="w")
    w["barra_opt"] = tk.Canvas(opt, width=270, height=12, bg=BLANCO, highlightthickness=0)
    w["barra_opt"].pack(anchor="w", pady=(10, 2))
    w["avance_opt"] = tk.Label(opt, text="Toma unos segundos", font=(LETRA, 10), fg=GRIS, bg=BLANCO)
    w["avance_opt"].pack(anchor="w")
    columnas = tk.Frame(opt, bg=BLANCO)
    columnas.pack(anchor="w", pady=(8, 4))
    for j, (titulo, clave) in enumerate((("En uso", "orden_actual"), ("Mejor encontrado", "orden_mejor"))):
        tk.Label(columnas, text=titulo, font=(LETRA, 11, "bold"), fg=GRIS, bg=BLANCO).grid(row=0, column=j, sticky="w")
        w[clave] = tk.Label(columnas, font=(LETRA, 11), fg=TEXTO, bg=BLANCO, justify="left", width=15, anchor="nw")
        w[clave].grid(row=1, column=j, sticky="nw")
    mostrar_orden(w["orden_actual"], estado["orden"])
    w["orden_mejor"].config(text="-")
    w["resumen_opt"] = tk.Label(opt, font=(LETRA, 10), fg=VERDE, bg=BLANCO, justify="left")
    w["resumen_opt"].pack(anchor="w", pady=(2, 8))
    w["btn_usar"] = boton(opt, "Usar este orden", usar_orden, color=DORADO, ancho=270, alto=38,
                          color_texto=VERDE_OSCURO)
    w["btn_usar"].pack(anchor="w")
    activar(w["btn_usar"], False)
    return pagina


# ---------------------------------------------------------------
# Pagina: Probabilidad
# ---------------------------------------------------------------

def ejecutar_simulacion():
    try:
        n = min(100000, max(100, int(w["simulaciones"].get())))
    except ValueError:
        n = 2000
    teoria = probabilidad_diagnosticos(estado["orden"])
    simulada, precision = simular(n, estado["orden"])
    llenar(w["probabilidades"], [
        (NOMBRES[r], f"{teoria[r][0]} / {len(OMEGA)}", porcentaje(teoria[r][0] / len(OMEGA)),
         porcentaje(teoria[r][1]), porcentaje(simulada[r])) for r in RESULTADOS])
    barras_dobles(w["grafico_prob"], [NOMBRES[r].split()[0] for r in RESULTADOS],
                  [teoria[r][1] for r in RESULTADOS], [simulada[r] for r in RESULTADOS],
                  "Probabilidad teorica", f"Simulacion de {miles(n)} PCs")
    w["precision"].config(text=f"El sistema acerto en {porcentaje(precision)} de las {miles(n)} computadoras simuladas")


def pagina_probabilidad(contenedor):
    pagina = tk.Frame(contenedor, bg=FONDO)
    estimadas = ", ".join(f"{PIEZA[c]} {porcentaje(PROB_FALLA[c], 0)}" for c in COMPONENTES)
    encabezado(pagina, "Probabilidad", f"Cada componente falla con una probabilidad estimada: {estimadas}")
    por_numero = {k: p for k, cantidad, p in probabilidad_por_numero_de_fallas()}
    acierto, esperado = evaluar_orden(estado["orden"])
    fila, numeros = fila_de_indicadores(pagina, [
        (porcentaje(por_numero[0]), "P(ninguna falla)\n1 estado de 64", VERDE),
        (porcentaje(por_numero[1]), "P(exactamente 1 falla)\nC(6,1) = 6 estados", DORADO),
        (porcentaje(1 - por_numero[0] - por_numero[1]), "P(2 o mas fallas)\n57 estados", ROJO),
        (porcentaje(acierto), "P(acierto del sistema)\nsuma sobre los 64 estados", VERDE),
    ])
    fila.pack(fill="x")
    cuerpo = tk.Frame(pagina, bg=FONDO)
    cuerpo.pack(fill="both", expand=True, pady=(12, 0))

    izquierda = tarjeta(cuerpo, "Que tan probable es cada diagnostico",
                        "Laplace cuenta estados; la teoria los pesa por su probabilidad")
    izquierda.pack(side="left", fill="y")
    w["probabilidades"] = tabla(izquierda, ("Diagnostico", "Estados", "Laplace", "Teorica", "Simulada"),
                                (95, 70, 72, 75, 78), alto=8)
    w["probabilidades"].pack()

    grafico = tarjeta(cuerpo, "Teoria contra simulacion", "Mientras mas computadoras se simulan, mas se parecen")
    grafico.pack(side="left", fill="both", expand=True, padx=(12, 0))
    controles = tk.Frame(grafico, bg=BLANCO)
    controles.pack(anchor="w", pady=(0, 4))
    tk.Label(controles, text="Computadoras", font=(LETRA, 12), fg=TEXTO, bg=BLANCO).pack(side="left")
    w["simulaciones"] = entrada(controles, "2000", ancho=8)
    w["simulaciones"].pack(side="left", padx=10, ipady=4)
    w["simulaciones"].bind("<Return>", lambda e: ejecutar_simulacion())
    boton(controles, "Simular", ejecutar_simulacion, ancho=110, alto=36).pack(side="left")
    w["grafico_prob"] = tk.Canvas(grafico, width=440, height=200, bg=BLANCO, highlightthickness=0)
    w["grafico_prob"].pack(anchor="w")
    w["precision"] = tk.Label(grafico, font=(LETRA, 12, "bold"), fg=VERDE, bg=BLANCO)
    w["precision"].pack(anchor="w", pady=(4, 0))
    ejecutar_simulacion()
    return pagina


# ---------------------------------------------------------------
# Pagina: Complejidad
# ---------------------------------------------------------------

def medir_complejidad():
    filas = tabla_inferir()
    lineas(w["grafico_comp"], [f[0] for f in filas],
           [("Mejor caso  O(n)", [f[2] for f in filas], VERDE),
            ("Peor caso  O(n²)", [f[5] for f in filas], ROJO)], "n = numero de reglas")
    llenar(w["tabla_validacion"], [(m, numero(r, 4), numero(i, 4)) for m, r, i in tabla_validacion()])
    llenar(w["tabla_espacio"], [(c, f"{miles(e)}", numero(ms, 2)) for c, e, ms in tabla_espacio_muestral()])
    observados = [o for e, f, p, o in OMEGA]
    ms = medir(lambda: [diagnosticar_estado(o) for o in observados], repeticiones=2) / len(observados)
    llenar(w["tabla_optimizador"], [(p, f"{miles(d)}", f"{numero(s, 1)} s" if s < 120 else f"{numero(s / 60, 0)} min")
                                    for p, d, s in estimar_optimizador(ms)])


def pagina_complejidad(contenedor):
    pagina = tk.Frame(contenedor, bg=FONDO)
    encabezado(pagina, "Complejidad algoritmica", "Costo de cada parte del programa y hasta donde puede crecer "
                                                  "el producto sin volverse lento")
    arriba = tk.Frame(pagina, bg=FONDO)
    arriba.pack(fill="x")
    funciones = tarjeta(arriba, "Complejidad de cada funcion",
                        f"modus_ponens: T(a) = 2a + 7  →  regla R2 (a = 2): {operaciones_modus_ponens(2)} operaciones")
    funciones.pack(side="left", fill="y")
    arbol = tabla(funciones, ("Funcion", "Tiempo", "Espacio"), (200, 150, 80), alto=8)
    llenar(arbol, COMPLEJIDADES)
    arbol.pack()
    w["ultimo"] = tk.Label(funciones, text="Haga un diagnostico para ver su costo real.", font=(LETRA, 10, "bold"),
                           fg=VERDE, bg=BLANCO)
    w["ultimo"].pack(anchor="w", pady=(6, 0))

    grafico = tarjeta(arriba, "Reglas evaluadas por inferir()", "Mismas reglas en distinto orden")
    grafico.pack(side="left", fill="both", expand=True, padx=(12, 0))
    w["grafico_comp"] = tk.Canvas(grafico, width=400, height=214, bg=BLANCO, highlightthickness=0)
    w["grafico_comp"].pack(anchor="w")

    abajo = tk.Frame(pagina, bg=FONDO)
    abajo.pack(fill="x", pady=(12, 0))
    for k, (titulo, subtitulo, clave, columnas, anchos) in enumerate((
            ("Validar cadena (ms)", "La app ya usa la iterativa", "tabla_validacion",
             ("m", "Recursiva O(m²)", "Iterativa O(m)"), (50, 120, 105)),
            ("Mas componentes: O(2^c)", "Tiempo para armar el espacio muestral", "tabla_espacio",
             ("c", "Estados", "ms"), (50, 95, 80)),
            ("Mas preguntas: O(p!)", "Tiempo estimado del optimizador", "tabla_optimizador",
             ("p", "Diagnosticos", "Tiempo"), (45, 120, 85)))):
        caja = tarjeta(abajo, titulo, subtitulo, padx=14, pady=10)
        caja.pack(side="left", fill="both", expand=True, padx=(0 if k == 0 else 12, 0))
        w[clave] = tabla(caja, columnas, anchos, alto=5)
        w[clave].pack(anchor="w")
    medir_complejidad()
    return pagina


# ---------------------------------------------------------------
# Menu lateral y ventana principal
# ---------------------------------------------------------------

def mostrar(nombre):
    for clave, (pagina, item) in paginas.items():
        activo = clave == nombre
        color = VERDE_MEDIO if activo else VERDE_OSCURO
        item.config(bg=color)
        for hijo in item.winfo_children():
            if hijo.winfo_name() == "marca":
                hijo.config(bg=DORADO if activo else color)
            elif hijo.winfo_name() == "icono":
                hijo.config(bg=color)
                dibujar_icono(hijo, clave, DORADO if activo else MENU_TEXTO)
            else:
                hijo.config(bg=color, fg=BLANCO if activo else MENU_TEXTO)
    paginas[nombre][0].tkraise()
    if nombre == "Diagnostico":
        actualizar_diagnostico()         # vuelve a dibujar los graficos al entrar


def menu_lateral(ventana):
    lateral = tk.Frame(ventana, bg=VERDE_OSCURO, width=244)
    lateral.pack(side="left", fill="y")
    lateral.pack_propagate(False)
    logo = tk.Frame(lateral, bg=VERDE_OSCURO, padx=20, pady=24)
    logo.pack(fill="x")
    icono = tk.Canvas(logo, width=44, height=44, bg=VERDE_OSCURO, highlightthickness=0)
    dibujar_logo(icono, 2, 2, 40, DORADO)
    icono.pack(side="left")
    nombre = tk.Frame(logo, bg=VERDE_OSCURO)
    nombre.pack(side="left", padx=10)
    tk.Label(nombre, text="DiagnostiPC", font=(LETRA, 18, "bold"), fg=BLANCO, bg=VERDE_OSCURO).pack(anchor="w")
    tk.Label(nombre, text="Sistema experto", font=(LETRA, 10), fg=MENU_TEXTO, bg=VERDE_OSCURO).pack(anchor="w")

    for texto in ("Inicio", "Diagnostico", "Tablas de verdad", "Combinatoria", "Probabilidad", "Complejidad"):
        item = tk.Frame(lateral, bg=VERDE_OSCURO, cursor="hand2")
        item.pack(fill="x", pady=1)
        tk.Frame(item, name="marca", bg=VERDE_OSCURO, width=4).pack(side="left", fill="y")
        icono = tk.Canvas(item, name="icono", width=24, height=24, bg=VERDE_OSCURO, highlightthickness=0)
        dibujar_icono(icono, texto, MENU_TEXTO)
        icono.pack(side="left", padx=(16, 12), pady=11)
        tk.Label(item, text=texto, font=(LETRA, 13), fg=MENU_TEXTO, bg=VERDE_OSCURO).pack(side="left")
        for parte in [item] + item.winfo_children():
            parte.bind("<Button-1>", lambda e, t=texto: mostrar(t))
        paginas[texto] = (None, item)

    pie = tk.Frame(lateral, bg=VERDE_OSCURO, padx=18, pady=16)
    pie.pack(side="bottom", fill="x")
    tk.Label(pie, text="Ander Lopez · Joseph Andrade", font=(LETRA, 10, "bold"), fg="#CFE5D8",
             bg=VERDE_OSCURO).pack(anchor="w")
    tk.Label(pie, text="Modelos Discretos · NRC 32798\nESPE Santo Domingo · Unidad 2",
             font=(LETRA, 9), fg="#8FB3A0", bg=VERDE_OSCURO, justify="left").pack(anchor="w", pady=(2, 0))


def estilos(ventana):
    estilo = ttk.Style(ventana)
    estilo.theme_use("clam")
    estilo.configure("Treeview", font=(LETRA, 11), rowheight=24, background=BLANCO, foreground=TEXTO,
                     fieldbackground=BLANCO, borderwidth=0, relief="flat")
    estilo.configure("Treeview.Heading", font=(LETRA, 11, "bold"), background=BLANCO, foreground=GRIS,
                     relief="flat", borderwidth=0, padding=(4, 4))
    estilo.map("Treeview.Heading", background=[("active", VERDE_CLARO)])
    estilo.layout("Treeview", [("Treeview.treearea", {"sticky": "nswe"})])


def main():
    ventana = tk.Tk()
    ventana.title("DiagnostiPC - Sistema experto de diagnostico de fallas")
    ventana.geometry("1300x720")
    ventana.minsize(1270, 690)
    ventana.configure(bg=FONDO)
    w["icono"] = icono_ventana()
    ventana.iconphoto(True, w["icono"])
    # Colores fijos: asi el modo oscuro del sistema no deja texto blanco sobre fondo blanco
    ventana.option_add("*foreground", TEXTO)
    estilos(ventana)

    menu_lateral(ventana)
    contenedor = tk.Frame(ventana, bg=FONDO, padx=22, pady=14)
    contenedor.pack(side="left", fill="both", expand=True)
    contenedor.rowconfigure(0, weight=1)
    contenedor.columnconfigure(0, weight=1)
    constructores = {"Inicio": pagina_inicio, "Diagnostico": pagina_diagnostico,
                     "Tablas de verdad": pagina_tablas, "Combinatoria": pagina_combinatoria,
                     "Probabilidad": pagina_probabilidad, "Complejidad": pagina_complejidad}
    for nombre, construir in constructores.items():
        pagina = construir(contenedor)
        pagina.grid(row=0, column=0, sticky="nsew")
        paginas[nombre] = (pagina, paginas[nombre][1])
    reiniciar()
    mostrar("Inicio")
    if sys.platform.startswith("win"):
        ventana.state("zoomed")          # en Windows abre maximizada (ideal para proyectar)
    ventana.mainloop()


if __name__ == "__main__":
    main()
