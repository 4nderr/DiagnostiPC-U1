<p align="center"><img src="logo.svg" width="120" alt="Logo de DiagnostiPC"></p>

<h1 align="center">DiagnostiPC</h1>
<p align="center"><b>Sistema experto de diagnóstico de fallas de computadoras</b></p>

Aplicación de escritorio que descubre por qué falla una computadora con preguntas de sí o no. Razona como un técnico: **confirma** lo que funciona con *modus ponens*, **descarta** lo que falla con *modus tollens* y, cuando el usuario no sabe una respuesta, calcula **la causa más probable**.

Proyecto ABP de **Modelos Discretos para la Ingeniería**, ESPE Santo Domingo, NRC 32798.

**Autores:** Ander Humberto López Balcázar y Joseph Andrade Basurto
**Docente:** Mgtr. Javier José Cevallos Farías

| Versión | Unidad | Contenido |
|---|---|---|
| [v1.0](CHANGELOG.md#100--2026-10-29) | Unidad 1: Lógica | Sistema experto en consola: reglas, modus ponens y tollens, tablas de verdad, De Morgan y gramática de las entradas |
| [v2.0](CHANGELOG.md#200--2026-12-15) | Unidad 2: Combinatoria, probabilidad y complejidad | Aplicación de escritorio, probabilidad de falla, fallas múltiples, optimizador de preguntas y análisis de complejidad |

## Qué agrega la Unidad 2

Cada tema nuevo cumple una función dentro del diagnóstico; ninguno está solo de muestra.

| Tema | Qué hace en el sistema | Dónde está |
|---|---|---|
| **Principios de conteo** | El espacio muestral son los 2⁶ = 64 estados posibles de los 6 componentes. | `combinatoria.py`, `probabilidad.py` |
| **Combinaciones** | Ω se arma con C(6,0) + … + C(6,6). Así el sistema detecta **fallas múltiples** (por ejemplo, video + disco). | `conjuntos_de_fallas()` |
| **Permutaciones** | El optimizador prueba las **7! = 5040** formas de ordenar las preguntas y elige la que acierta más y pregunta menos. | `mejor_orden()` |
| **Variaciones** | Las respuestas posibles son VR(3, 7) = 3⁷ y el lenguaje de entradas tiene 3¹ + … + 3⁷ cadenas. | `conteos_del_sistema()` |
| **Eventos y espacio muestral** | "Falla el video", "hay dos fallas", "no hay imagen"… son subconjuntos de Ω. | `probabilidad.py` |
| **Probabilidad** | P(falla \| respuestas): el sistema sigue respondiendo aunque el usuario conteste "No sé" y detecta respuestas contradictorias. La simulación mide cuánto acierta el sistema. | `probabilidad_condicional()`, `simular()` |
| **Complejidad temporal y espacial** | Cada diagnóstico muestra su costo real, y la validación de cadenas pasó de O(m²) a O(m). | `complejidad.py` |
| **Operaciones elementales y notación O** | T(a) = 2a + 7 para `modus_ponens`. El análisis muestra hasta dónde puede crecer el producto: O(2^c) en componentes y O(p!) en preguntas. | `complejidad.py` |

### Resultados principales

- El sistema experto **acierta en el 100 %** de los 64 estados posibles y en las computadoras simuladas. Esto valida con probabilidad las reglas de la Unidad 1.
- El optimizador encontró un orden que baja de **5,77 a 3,38 preguntas en promedio (41 % menos)** con el mismo acierto. Empieza por *¿Carga el sistema operativo?*
- Un diagnóstico completo se razona en unos **0,05 ms**.
- Límites del producto: optimizar con 7 preguntas toma unos segundos, con 8 alrededor de un minuto y con 9 más de 10 minutos, porque crece como p!.

## Requisitos

- **Python 3.8 o superior** con Tkinter. El instalador de python.org ya lo incluye.
- No usa librerías externas: no hace falta `pip install`.

> **macOS:** el `python3` que trae el sistema (3.9 con Tk 8.5) abre la ventana en blanco. Hay que instalar Python 3.12 o superior desde [python.org](https://www.python.org/downloads/) o con `uv python install 3.12`.

## Cómo ejecutar

**Windows:** doble clic en `Iniciar DiagnostiPC.bat`, o en una terminal:

```
py app.py
```

**macOS / Linux:**

```
python3 app.py
```

En Linux puede hacer falta instalar Tkinter: `sudo apt install python3-tk`.

**Versión de consola de la Unidad 1** (sigue funcionando igual):

```
python3 sistema_experto.py
```

### Desde IntelliJ IDEA

1. Instalar el plugin **Python** (*Settings → Plugins → Marketplace*) y reiniciar.
2. *File → Open…* y elegir esta carpeta.
3. *File → Project Structure → SDK → Add SDK → Python SDK* y elegir un Python 3.8 o superior.
4. Clic derecho en `app.py` → **Run 'app'**.

## Pantallas de la aplicación

| Pantalla | Contenido |
|---|---|
| **Inicio** | El producto: propuesta de valor, métricas reales calculadas al abrir, público objetivo y planes. |
| **Diagnóstico** | Preguntas con Sí / No / No sé, razonamiento paso a paso (MP / MT), probabilidad de falla de cada componente y explicaciones con una o varias fallas. |
| **Tablas de verdad** | Modus ponens y tollens (tautologías), las dos falacias y las leyes de De Morgan. |
| **Combinatoria** | Conteos del sistema comprobados por enumeración y el optimizador del orden de preguntas. |
| **Probabilidad** | Eventos por número de fallas, probabilidad de cada diagnóstico (Laplace, teórica y simulada) y acierto del sistema. |
| **Complejidad** | Complejidad de cada función, mejor y peor caso de `inferir()`, validación recursiva frente a iterativa y límites del producto. |

## Modelo probabilístico

Cada componente falla de forma independiente con una probabilidad estimada por el grupo. Se puede ajustar en `PROB_FALLA` (`reglas.py`) con datos reales de un centro de soporte.

| Componente | Fuente | RAM | Video | Disco | Cable de red | Proveedor |
|---|---|---|---|---|---|---|
| P(falla) | 8 % | 10 % | 6 % | 12 % | 7 % | 10 % |

P(estado) = ∏ p o (1 − p) según el componente falle o funcione. Los síntomas de cada estado salen de `sintomas_de()`; por ejemplo, hay imagen solo si funcionan la fuente, la RAM y el video.

## Archivos

| Archivo | Contenido |
|---|---|
| `app.py` | Aplicación de escritorio (Tkinter) |
| `reglas.py` | Las 16 reglas, el alfabeto, las preguntas, los diagnósticos, los componentes y sus probabilidades de falla |
| `sistema_experto.py` | Unidad 1: modus ponens, modus tollens, tablas de verdad, gramática de entradas y menú de consola |
| `combinatoria.py` | Unidad 2: conteo, combinaciones, permutaciones, variaciones y optimizador del orden de preguntas |
| `probabilidad.py` | Unidad 2: espacio muestral, eventos, probabilidad condicional y simulación |
| `complejidad.py` | Unidad 2: operaciones elementales, notación O y mediciones de tiempo |
| `logo.svg`, `logo.png` | Logo del programa (la app lo dibuja con Tkinter y lo usa como icono de la ventana) |
| `Iniciar DiagnostiPC.bat` | Lanzador de doble clic para Windows |
| `CHANGELOG.md` | Cambios de cada versión |

Cada módulo de la Unidad 2 se puede ejecutar solo para ver sus resultados en la terminal:

```
python3 combinatoria.py
python3 probabilidad.py
python3 complejidad.py
```

## Modelo a futuro

En la Unidad 3 el funcionamiento del sistema se modelará como un autómata finito y un árbol de decisión. La función `reglas_como_grafo()` ya representa las reglas como un grafo dirigido.
