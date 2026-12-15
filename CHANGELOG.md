# Registro de cambios

Todos los cambios importantes de DiagnostiPC, por versión.

## [2.0.0] – 2026-12-15

Proyecto de la **Unidad 2**: teoría combinatoria, probabilidad discreta y complejidad algorítmica.

### Agregado

- **`app.py`**: aplicación de escritorio con Tkinter. Tiene menú lateral y seis pantallas: Inicio, Diagnóstico, Tablas de verdad, Combinatoria, Probabilidad y Complejidad.
  - **Inicio** presenta DiagnostiPC como producto, con métricas reales calculadas al abrir la app, público objetivo y planes.
  - **Diagnóstico** muestra el progreso de las 7 preguntas, la cadena de entrada, el razonamiento con modus ponens y tollens, los componentes que funcionan bien y el costo de cada diagnóstico.
- **`combinatoria.py`**:
  - `conjuntos_de_fallas(k)`: las C(6, k) formas de que fallen k componentes; se usa para armar el espacio muestral.
  - `mejor_orden()`: prueba las 7! = 5040 permutaciones de las preguntas. Encontró un orden que baja de 5,77 a 3,38 preguntas en promedio con 100 % de acierto.
  - `conteos_del_sistema()`: cada conteo se comprueba también por enumeración.
- **`probabilidad.py`**:
  - Espacio muestral de 2⁶ = 64 estados de los componentes, con P(estado) por la regla del producto.
  - `probabilidad_condicional()`: P(falla | respuestas), que permite responder "No sé" y detecta respuestas contradictorias.
  - `explicaciones()`: las combinaciones de fallas más probables, sean una o varias a la vez.
  - `evaluar_orden()`: probabilidad de acierto y número esperado de preguntas E[X].
  - `simular()`: genera computadoras al azar y mide el acierto del sistema.
- **`complejidad.py`**:
  - Tabla de complejidad temporal y espacial de cada función y T(a) = 2a + 7 para `modus_ponens`.
  - `inferir_contando()`: la app la usa para mostrar las reglas evaluadas y los milisegundos de cada diagnóstico.
  - `pertenece_rapido()`: validación iterativa O(m) que reemplaza en la app a la recursiva O(m²).
  - Mediciones del mejor y peor caso de `inferir()`, del crecimiento O(2^c) del espacio muestral y del tiempo O(p!) del optimizador.
- **`reglas.py`**: `COMPONENTES`, `PROB_FALLA` (probabilidad estimada de falla de cada componente) y `FALLA_DE`.
- **Logo** minimalista (monitor con línea de pulso) en `logo.svg` y `logo.png`; la app lo dibuja en el menú, en la portada y como icono de la ventana.
- **Windows**: lanzador de doble clic `Iniciar DiagnostiPC.bat`; la ventana se abre maximizada y usa fuentes de Windows (Segoe UI y Consolas).
- **Menú con íconos de línea** dibujados en Tkinter, sin imágenes externas.
- **IntelliJ IDEA**: módulo Python y configuración de ejecución **DiagnostiPC**.
- `.gitignore` y `.gitattributes` (el `.bat` conserva los saltos de línea de Windows).

### Cambiado

- `README.md` reescrito para la versión 2.0.

### Sin cambios

- `sistema_experto.py` y las 16 reglas de la Unidad 1 se mantienen. La versión de consola sigue funcionando y sus 7 casos de prueba siguen dando el resultado correcto.

## [1.0.0] – 2026-10-29

Proyecto de la **Unidad 1**: lógica proposicional.

### Agregado

- Sistema experto en consola (`sistema_experto.py`) con 16 reglas condicionales (`reglas.py`).
- Modus ponens y modus tollens, incluida la variante para reglas con dos condiciones justificada con De Morgan.
- Tablas de verdad de las reglas de inferencia, de las falacias y de las leyes de De Morgan.
- Alfabeto Σ = {s, n, ?}, lenguaje y gramática de las entradas, con validación de cadenas.
- 7 casos de prueba de diagnóstico y 6 cadenas de prueba.
- Vista de las reglas como grafo dirigido (lista de adyacencia).
