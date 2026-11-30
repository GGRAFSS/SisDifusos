# 🛠️ Documentación Técnica — SisDifusos

### Sistema Experto Difuso para el Cálculo de Propinas en una Cafetería

| Campo | Detalle |
|---|---|
| **Proyecto** | SisDifusos |
| **Materia** | Sistemas Difusos Inteligentes |
| **Posgrado** | Maestría en Inteligencia Artificial |
| **Institución** | TecNM — Instituto Tecnológico de Tijuana |
| **Docente** | Dr. Oscar Castillo López |
| **Autor** | Lic. Raygoza Flores Gabriel |
| **Contacto** | lm26210061@tectijuana.edu.mx |
| **Documento** | Referencia técnica de arquitectura, módulos y flujos |

> Esta documentación describe la implementación real del repositorio. Las
> fórmulas, parámetros y nombres de funciones corresponden al código fuente
> ubicado en `app.py` y `engine/`.

---

## 1. Resumen Ejecutivo

SisDifusos es una aplicación de Streamlit organizada en capas separadas:
interfaz, persistencia, motores difusos y generación documental. La interfaz no
implementa cálculos difusos propios; consume funciones públicas de los módulos
de `engine/`, lo que facilita las pruebas, el mantenimiento y la reutilización
de la lógica en el reporte PDF y en la presentación.

### Stack tecnológico

| Componente | Tecnología | Uso |
|---|---|---|
| Interfaz web | Streamlit | Navegación, formularios, tablas y descargas. |
| Procesamiento | pandas / NumPy | Dataset, métricas y operaciones vectoriales. |
| Lógica difusa | scikit-fuzzy | Membresías, Mamdani y Fuzzy C-Means. |
| Visualización | Matplotlib | Membresías, relaciones, clústeres y FPC. |
| Persistencia remota | Supabase (PostgreSQL) | Tabla `tickets_cafeteria`. |
| Persistencia local | CSV | Respaldo y modo de desarrollo sin credenciales. |
| Reporte PDF | ReportLab | Documento académico A4. |
| Presentación | python-pptx + ReportLab | PPTX de 18 diapositivas y su espejo PDF. |
| Excel | openpyxl | Carga de archivos `.xlsx`. |

### Punto de entrada

```bash
streamlit run app.py
```

`app.py` configura la página, inyecta el CSS, inicializa el estado de sesión,
carga los tickets y dibuja la sección activa.

---

## 2. Arquitectura General

```mermaid
flowchart TD
    UI["app.py\nStreamlit UI"] --> DM["engine/data_manager.py\nSupabase + CSV"]
    UI --> FL["engine/fuzzy_logic.py\nU2 · U3 · U4"]
    UI --> FC["engine/fuzzy_clustering.py\nU5"]
    UI --> RG["engine/report_generator.py\nReporte PDF"]
    UI --> PG["engine/pptx_generator.py\nPPTX + PDF"]
    RG --> FL
    RG --> FC
    PG --> FL
    PG --> FC
    DM --> SB[("Supabase\ntickets_cafeteria")]
    DM --> CSV[("data/tickets_cafeteria.csv")]
```

### Principios de diseño

1. **Separación de responsabilidades:** cada módulo expone funciones puras o
   servicios con una responsabilidad concreta.
2. **Persistencia tolerante a fallos:** Supabase es la fuente principal, pero
   la aplicación sigue operando con el CSV local.
3. **Reproducibilidad:** los motores usan parámetros explícitos y una semilla
   fija (`FCM_SEED = 42`).
4. **Carga diferida:** ReportLab y python-pptx se importan solo al generar
   documentos, para no penalizar el arranque de la aplicación.
5. **Salida en memoria:** los documentos se generan como `bytes` y se ofrecen
   con `st.download_button`; no se escriben archivos temporales.

### Responsabilidades por archivo

| Archivo | Responsabilidad |
|---|---|
| `app.py` | Interfaz, navegación, estado de sesión, formularios, tablas, gráficas y descargas. |
| `engine/data_manager.py` | Alta, validación, normalización, carga y persistencia de tickets. |
| `engine/fuzzy_logic.py` | Universos, membresías, propiedades, reglas, Mamdani y Sugeno. |
| `engine/fuzzy_clustering.py` | Fuzzy C-Means, FPC y resumen de clústeres. |
| `engine/report_generator.py` | Reporte académico PDF de 25 páginas. |
| `engine/pptx_generator.py` | Presentación PPTX de 18 diapositivas y su versión PDF. |

---

## 3. Flujo de Ejecución de la Aplicación

### 3.1 Arranque

1. `st.set_page_config()` define título, icono, layout ancho y sidebar
   colapsada.
2. Se cargan las constantes institucionales y los siete elementos de
   navegación.
3. `_inject_styles()` inserta el CSS de la paleta Cafetería.
4. `_init_state()` crea las claves de `st.session_state`:

| Clave | Tipo | Propósito |
|---|---|---|
| `active_tab` | `str` | Sección visible; por omisión `inicio`. |
| `df` | `DataFrame` | Tickets cargados en la sesión. |
| `load_error` | `str \| None` | Error de carga para mostrar en la interfaz. |
| `evaluacion` | `dict \| None` | Resultado y figura de la evaluación U4. |
| `fcm_result` | `dict \| None` | Resultado y figura de Fuzzy C-Means. |
| `fpc_fig` | `Figure \| None` | Curva FPC vs. número de clústeres. |
| `reporte_pdf_bytes` | `bytes \| None` | Reporte académico generado. |
| `presentacion_pptx_bytes` | `bytes \| None` | Presentación PPTX generada. |
| `presentacion_pdf_bytes` | `bytes \| None` | Presentación PDF generada. |

### 3.2 Carga de datos y caché

- `_load_tickets()` está decorada con `@st.cache_data(ttl=300)`: conserva la
  carga durante cinco minutos.
- `_ensure_data()` carga los tickets una sola vez por sesión y guarda el
  resultado en `st.session_state["df"]`.
- `_invalidar_datos()` limpia la caché, cierra las figuras almacenadas y
  elimina los documentos generados cuando cambian los datos.
- El botón de recarga de la barra lateral ejecuta `_reload_data()` y muestra
  un `st.toast` de confirmación.

### 3.3 Navegación

`NAV_ITEMS` define las siete secciones:

| ID | Etiqueta | Renderizador |
|---|---|---|
| `inicio` | ☕ Inicio | `_render_inicio(df)` |
| `datos` | 📊 Datos | `_render_datos(df)` |
| `conjuntos` | 🧠 Conjuntos (U2) | `_render_conjuntos()` |
| `reglas` | 🔗 Reglas (U3) | `_render_reglas(df)` |
| `inferencia` | ⚙️ Inferencia (U4) | `_render_inferencia(df)` |
| `clusters` | 🔮 Clústeres (U5) | `_render_clusters(df)` |
| `reportes` | 📄 Reportes | `_render_reportes(df)` |

La navegación se dibuja con siete botones dentro de
`st.container(key="nav_bar")`. El botón activo usa `type="primary"` y actualiza
`active_tab` mediante un callback, sin recargar el navegador.

### 3.4 Manejo de errores en la interfaz

`main()` valida que `df` sea un `DataFrame`. Si la carga falla, muestra un
mensaje de error con el detalle y detiene la ejecución. Si el dataset está
vacío, muestra una advertencia y permite recargar desde la barra lateral.

### 3.5 Generación diferida de documentos

`_generar_documento(tipo, df)` importa `report_generator` y `pptx_generator`
dentro de la función. La configuración interna asocia cada tipo con:

| Tipo | Función | Clave de sesión |
|---|---|---|
| `reporte_pdf` | `report_generator.generate_thesis_pdf` | `reporte_pdf_bytes` |
| `presentacion_pptx` | `pptx_generator.generate_presentation` | `presentacion_pptx_bytes` |
| `presentacion_pdf` | `pptx_generator.generate_presentation_pdf` | `presentacion_pdf_bytes` |

Los errores de generación se capturan y se muestran con `st.error`; los
documentos exitosos quedan disponibles hasta que cambie el dataset o se
recargue la página.

### 3.6 Secciones de la interfaz

| Sección | Contenido funcional |
|---|---|
| Inicio | Tarjeta hero, métricas del dataset y accesos a las unidades. |
| Datos | Formulario manual, carga CSV/Excel, datos sintéticos y normalización. |
| Conjuntos (U2) | Membresías, propiedades, operaciones y comparación visual. |
| Reglas (U3) | Matriz 3×3, relación difusa y composición Max-Min/Max-Product. |
| Inferencia (U4) | Evaluación interactiva, firing strengths y Mamdani vs. Sugeno. |
| Clústeres (U5) | FCM, centroides, resumen por clúster y curva FPC. |
| Reportes | Generación y descarga de PDF, PPTX y PDF de diapositivas. |


---

## 4. Persistencia: `engine/data_manager.py`

### 4.1 Esquema canónico

La aplicación usa estos nombres internos:

```python
COLUMNS = [
    "ID_Ticket",
    "Calidad_Producto",
    "Calidad_Servicio",
    "Propina_Mamdani",
    "Propina_MaxProduct",
    "Propina_Real_Simulada",
]
```

En Supabase se mapean a snake_case:

| App | Supabase | Tipo |
|---|---|---|
| `ID_Ticket` | `id_ticket` | `TEXT PRIMARY KEY` |
| `Calidad_Producto` | `calidad_producto` | `DOUBLE PRECISION` |
| `Calidad_Servicio` | `calidad_servicio` | `DOUBLE PRECISION` |
| `Propina_Mamdani` | `propina_mamdani` | `DOUBLE PRECISION` |
| `Propina_MaxProduct` | `propina_maxproduct` | `DOUBLE PRECISION` |
| `Propina_Real_Simulada` | `propina_real_simulada` | `DOUBLE PRECISION` |

### 4.2 Credenciales

`_get_secret(name)` busca primero en `st.secrets` y después en variables de
entorno. Se aceptan `SUPABASE_URL` y `SUPABASE_KEY` o `SUPABASE_ANON_KEY`.
Sin credenciales válidas, `_get_supabase_client()` devuelve `None` y el módulo
trabaja en modo local.

### 4.3 Estrategia de carga

`load_data()` devuelve la tupla `(df, error)` y sigue este orden:

1. Consulta Supabase paginando de 1 000 en 1 000.
2. Si hay filas remotas, devuelve el `DataFrame` y actualiza el CSV.
3. Si no hay filas o falla Supabase, lee `data/tickets_cafeteria.csv`.
4. Si el CSV no existe o está vacío, genera 1 000 tickets sintéticos y los
   guarda.
5. Si la tabla remota existe pero está vacía, intenta sembrarla con los datos
   locales.
6. Si todo falla, devuelve un `DataFrame` vacío con las columnas canónicas y
   un mensaje de error.

### 4.4 Escritura y tolerancia a fallos

| Función | Comportamiento |
|---|---|
| `save_data(df)` | Escribe en Supabase y espeja en CSV; si falla la nube, usa el CSV. |
| `save_record(record)` | Valida un ticket, genera ID si falta y lo inserta. Devuelve `(ok, error)`. |
| `bulk_insert(df)` | Valida el lote y lo inserta por lotes de 500. Devuelve `(ok, error, insertados)`. |
| `normalizar_a(n)` | Conserva los primeros registros o agrega sintéticos hasta alcanzar `n`. |

Límites relevantes:

```python
SUPABASE_BATCH_SIZE = 500
SUPABASE_PAGE_SIZE = 1000
MAX_REGISTROS = 5000
NORMALIZAR_MIN = 1
NORMALIZAR_MAX = 5000
FACTOR_PROPINA = 2.5
```

### 4.5 Validación e identificadores

- `validate_record()` exige `Calidad_Producto` y `Calidad_Servicio` numéricas,
  finitas y dentro de `[0, 10]`.
- `next_id()` genera el siguiente consecutivo con formato `TICKET-00001`.
- `_normalize_dataframe()` unifica nombres, tipos y columnas faltantes.
- `_prepare_bulk_dataframe()` elimina IDs vacíos y duplicados, calcula la
  propina real simulada y rechaza lotes inválidos.
- `generar_datos_sinteticos(n)` usa la fórmula:

```text
Propina_Real_Simulada = ((Calidad_Producto + Calidad_Servicio) / 2) × 2.5
```

### 4.6 DDL de referencia

```sql
CREATE TABLE IF NOT EXISTS public.tickets_cafeteria (
    id_ticket             TEXT PRIMARY KEY,
    calidad_producto      DOUBLE PRECISION NOT NULL DEFAULT 0,
    calidad_servicio      DOUBLE PRECISION NOT NULL DEFAULT 0,
    propina_mamdani       DOUBLE PRECISION NOT NULL DEFAULT 0,
    propina_maxproduct    DOUBLE PRECISION NOT NULL DEFAULT 0,
    propina_real_simulada DOUBLE PRECISION NOT NULL DEFAULT 0
);
```

### 4.7 Consideraciones de seguridad

- `.streamlit/secrets.toml` está excluido por `.gitignore`.
- La clave usada por el cliente es la clave pública (`anon`); se recomienda
  mantener RLS habilitado y políticas explícitas en Supabase.
- La aplicación no implementa autenticación propia; la protección de datos
  depende de la configuración del proyecto de Supabase.


---

## 5. Motor Difuso: `engine/fuzzy_logic.py`

### 5.1 Variables y universos

| Variable | Universo | Resolución | Etiquetas |
|---|---|---|---|
| Producto | `0.0 – 10.0` | `np.arange(0, 10.1, 0.1)` | Mala, Regular, Excelente |
| Servicio | `0.0 – 10.0` | `np.arange(0, 10.1, 0.1)` | Malo, Regular, Excelente |
| Propina | `0.0 – 25.0` | `np.linspace(0, 25, 101)` | Baja, Media, Alta |

### 5.2 Funciones de membresía

```python
PRODUCTO_MFS = {
    "Mala": ("trapmf", [0, 0, 3, 5]),
    "Regular": ("trimf", [3, 5, 7]),
    "Excelente": ("trapmf", [5, 7, 10, 10]),
}
```

`SERVICIO_MFS` usa exactamente la misma partición. Para la salida:

```python
PROPINA_MFS = {
    "Baja": ("trapmf", [0, 0, 5, 10]),
    "Media": ("trimf", [5, 12.5, 20]),
    "Alta": ("trapmf", [15, 20, 25, 25]),
}
```

### 5.3 Base de reglas

Las nueve reglas se declaran en `RULES`, en el orden `R1` a `R9`:

| Regla | Producto | Servicio | Propina |
|---|---|---|---|
| R1 | Mala | Malo | Baja |
| R2 | Mala | Regular | Baja |
| R3 | Mala | Excelente | Media |
| R4 | Regular | Malo | Baja |
| R5 | Regular | Regular | Media |
| R6 | Regular | Excelente | Alta |
| R7 | Excelente | Malo | Media |
| R8 | Excelente | Regular | Alta |
| R9 | Excelente | Excelente | Alta |

### 5.4 Mamdani

`build_mamdani(and_func=np.fmin)` construye un
`skfuzzy.control.ControlSystemSimulation` con:

- Antecedentes `producto` y `servicio`.
- Consecuente `propina` con defuzzificación por **centroide**.
- Operador de conjunción configurable:
  - `np.fmin` o alias `"min"` / `"max-min"` → **Max-Min**.
  - `np.multiply` o alias `"product"` / `"max-product"` → **Max-Product**.

`evaluate_ticket(simulador, producto, servicio)` valida las entradas, ejecuta
`simulador.compute()` y devuelve la propina redondeada a dos decimales.

```python
simulador = fl.build_mamdani(np.fmin)
propina = fl.evaluate_ticket(simulador, 8.1, 7.9)
```

El resultado siempre se expresa en porcentaje dentro del universo `0–25`.

### 5.5 Aplicación al dataset

`apply_system_to_dataset(df, include_sugeno=True)`:

1. Acepta los nombres de columna de la app o de Supabase.
2. Recorta las calidades fuera de `[0, 10]` con `np.clip`.
3. Asigna `NaN` a las filas con valores no numéricos o infinitos.
4. Agrega `Propina_Mamdani` y `Propina_MaxProduct`.
5. Si `include_sugeno=True`, agrega `Propina_Sugeno` con consecuentes
   lineales.

La función no modifica el `DataFrame` original: trabaja sobre una copia.


### 5.6 Sugeno (TSK)

`SugenoEngine` comparte los antecedentes de Mamdani y calcula el firing
strength de cada regla con:

```text
wᵢ = min(μ_producto(x), μ_servicio(y))
```

La salida es el promedio ponderado:

```text
z = Σ(wᵢ · zᵢ) / Σ(wᵢ)
```

Tipos de consecuente soportados:

| Tipo | Fórmula | Parámetros |
|---|---|---|
| Constante | `zᵢ = c` | `Baja = 5.0`, `Media = 12.5`, `Alta = 20.0` |
| Lineal | `zᵢ = a·producto + b·servicio + c` | Coeficientes de `SUGENO_LINEALES` |

Coeficientes lineales:

```python
SUGENO_LINEALES = {
    "Baja": (0.25, 0.25, 2.5),
    "Media": (0.25, 0.25, 10.0),
    "Alta": (0.50, 0.50, 15.0),
}
```

`SugenoEngine.evaluate()` devuelve `(propina, dict_w)`, donde `dict_w`
contiene los pesos `R1`…`R9`. Si todas las reglas tienen fuerza cero, la salida
es `0.0`; en cualquier caso se recorta al intervalo `[0, 25]`.

### 5.7 Utilidades de U2

`calculate_properties(universe, mf_values)` devuelve:

| Propiedad | Criterio | Resultado |
|---|---|---|
| Soporte | `μ(x) > 0` | Tupla `(mín, máx)` o `None`. |
| Núcleo | `μ(x) ≈ 1` | Tupla `(mín, máx)` o `None`. |
| Corte α | `μ(x) ≥ 0.5` | Tupla `(mín, máx)` o `None`. |
| Punto de cruce | `μ(x) ≈ 0.5` | Primer valor dentro de `CROSSOVER_TOLERANCE = 0.01`. |

`plot_set_operations()` genera una figura 2×2 con los conjuntos base, la unión
(`max`), la intersección (`min`) y el complemento (`1 − μA`).

### 5.8 Utilidades de U3

`get_fuzzy_relation_matrix(rule_index=0, resolution=21)` construye la relación
de Mamdani:

```text
R[x, y] = min(μ_A(x), μ_B(y))
```

Devuelve `(X_mesh, Y_mesh, R_matrix, rule_name)`. El índice de regla va de 0 a
8 y `resolution` debe ser un entero mayor o igual a 2.
`plot_fuzzy_relation_heatmap(rule_index)` representa esa matriz como mapa de
calor con la paleta de la cafetería.

### 5.9 Utilidades de comparación

`plot_mamdani_vs_sugeno(mamdani_result, sugeno_result)` acepta escalares o
colecciones. Si recibe colecciones, compara sus promedios y genera una gráfica
de barras con las etiquetas `Mamdani (Max-Min)` y `Sugeno (TSK)`.

### 5.10 API pública de `fuzzy_logic`

| Función | Salida |
|---|---|
| `get_universes()` | Diccionario con los tres universos. |
| `plot_memberships()` | Figura con las nueve funciones de membresía. |
| `calculate_properties()` | Propiedades de un conjunto difuso. |
| `build_mamdani()` | Simulador Mamdani de nueve reglas. |
| `evaluate_ticket()` | Propina Mamdani para un ticket. |
| `apply_system_to_dataset()` | Dataset con columnas de inferencia. |
| `build_sugeno()` | Motor Sugeno constante o lineal. |
| `evaluate_tip_sugeno()` | Propina TSK y pesos por regla. |
| `plot_set_operations()` | Figura de unión, intersección y complemento. |
| `get_fuzzy_relation_matrix()` | Matriz `R(x, y)` de una regla. |
| `plot_fuzzy_relation_heatmap()` | Mapa de calor de `R(x, y)`. |
| `plot_mamdani_vs_sugeno()` | Comparación de barras entre motores. |

### 5.11 Nota sobre Tsukamoto

El sistema no usa Tsukamoto porque el consecuente de la propina se modela con
conjuntos difusos y un consecuente Sugeno evaluable, no con funciones
monótonas estrictas. El reporte incluye una sección explícita que justifica
esta decisión.


---

## 6. Agrupamiento Difuso: `engine/fuzzy_clustering.py`

### 6.1 Variables y parámetros

| Parámetro | Valor |
|---|---|
| Variables | `Calidad_Producto`, `Calidad_Servicio` |
| Algoritmo | Fuzzy C-Means (`skfuzzy.cluster.cmeans`) |
| Clústeres por omisión | `3` |
| Exponente de difusificación | `2.0` |
| Tolerancia | `0.005` |
| Iteraciones máximas | `1000` |
| Semilla | `42` |
| Paleta | Verde matcha, latte, espresso y tonos tierra |

### 6.2 `apply_fcm(df, n_clusters=3, m=2.0)`

Validaciones:

- `df` debe ser un `DataFrame`.
- Debe contener `Calidad_Producto` y `Calidad_Servicio`.
- Las dos columnas deben ser numéricas y finitas.
- `n_clusters` debe ser un entero `>= 2`.
- `m` debe ser un número finito `> 1`.
- Debe haber al menos `n_clusters` filas.

Salida:

```python
(figura, df_con_clusters, fpc)
```

- `df_con_clusters` agrega `Cluster_Asignado` con el índice de mayor
  pertenencia (`argmax` sobre la matriz `u`).
- La figura muestra los puntos coloreados por clúster y los centroides `C0`,
  `C1`, etc.
- Si no hay filas suficientes, devuelve
  `(None, None, "Datos insuficientes para FCM")`.

### 6.3 Coeficiente de Partición Difusa

El FPC se calcula con la matriz de pertenencias `u`:

```text
FPC = (1/N) · Σᵢ Σⱼ uᵢⱼ²
```

Interpretación usada en la app:

- Cercano a `1`: partición más nítida.
- Cercano a `1/c`: mayor ambigüedad entre clústeres.
- Un FPC alto no garantiza por sí solo que los grupos sean útiles; también se
  revisan los centroides y el contexto del negocio.

### 6.4 `plot_fpc_vs_clusters(df, max_clusters=6)`

Prueba `c = 2 … min(max_clusters, n_filas)`, calcula el FPC para cada valor y
marca con un punto latte el mayor coeficiente. Si hay menos de dos filas,
devuelve una figura con el mensaje
`"Datos insuficientes para calcular FPC"`.

### 6.5 `get_cluster_summary(df_con_clusters)`

Agrupa por `Cluster_Asignado` y devuelve:

| Columna | Cálculo |
|---|---|
| `Cantidad_Tickets` | Conteo de filas. |
| `Promedio_Calidad_Producto` | Media de la calidad del producto. |
| `Promedio_Calidad_Servicio` | Media de la calidad del servicio. |
| `Promedio_Propina_Mamdani` | Media de la propina Mamdani, si existe. |

### 6.6 Estado de sesión y limpieza

Los resultados de U5 se guardan en `fcm_result` y `fpc_fig`. Al cambiar el
dataset, `_clear_fcm_result()` y `_clear_fpc_figure()` cierran las figuras de
Matplotlib y eliminan las referencias para evitar fugas de memoria.


---

## 7. Generación de Documentos

### 7.1 Reporte académico PDF

`engine/report_generator.py` compone un documento A4 con ReportLab:

| Elemento | Implementación |
|---|---|
| Motor | `BaseDocTemplate` + `multiBuild` |
| Formato | A4 |
| Márgenes | `2.0 cm` izquierdo/derecho/superior; `1.85 cm` inferior |
| Portada | Tabla de tres columnas con logos institucionales y bloque central. |
| Logos | `logo_tecnm_virtual.png` y `logo_maestria_ia.png`, 1.8 × 2.3 cm. |
| Índice | `TableOfContents` con numeración automática. |
| Encabezado | `SISDIFUSOS · EL ARTE DE LA PROPINA`. |
| Pie | `TecNM \| SisDifusos \| Página {page} \| Lic. Raygoza Flores Gabriel`. |
| Autor | `Lic. Raygoza Flores Gabriel` |
| Contacto | `lm26210061@tectijuana.edu.mx` |
| Salida | `bytes` en memoria. |

La portada muestra título, subtítulo, autor y datos académicos centrados. No
incluye la leyenda de generación automática ni la fecha de generación.

### 7.2 Estructura del reporte

El documento desarrolla las cinco unidades y añade material de cierre:

| Bloque | Contenido |
|---|---|
| Portada | Identidad visual, logos y datos académicos. |
| Índice | Tabla de contenido con páginas automáticas. |
| Resumen ejecutivo | Métricas, hallazgos y guía de lectura. |
| Unidad 1 | Problema de la propina binaria y principio de Zadeh. |
| Unidad 2 | Semántica, funciones de membresía, propiedades y operaciones. |
| Unidad 3 | Base de reglas, relación difusa y Max-Min vs. Max-Product. |
| Unidad 4 | Mamdani, Sugeno, superficie de decisión y ajuste. |
| Unidad 5 | Fuzzy C-Means, clústeres y FPC. |
| Nota sobre Tsukamoto | Justificación de su exclusión. |
| Conclusiones | Modelado, resultados y agrupamiento. |
| Recomendaciones | Validación, reglas, membresías y operaciones. |
| Anexos | Reproducibilidad, glosario y muestra de tickets. |
| Referencias | Bibliografía y documentación técnica. |

La función pública es:

```python
from engine.report_generator import generate_thesis_pdf

pdf_bytes = generate_thesis_pdf(df)
```

`generate_thesis_pdf()` valida que `df` sea un `DataFrame`, prepara los datos,
construye la historia del documento y devuelve el PDF. Si ReportLab produce un
archivo vacío, lanza `ValueError`.

### 7.3 Presentación PPTX

`engine/pptx_generator.py` genera una presentación 16:9 de **18 diapositivas**:

| Propiedad | Valor |
|---|---|
| Ancho | `13.333 in` |
| Alto | `7.5 in` |
| Diseño | Menú de cafetería |
| Fondos | Crema y blanco alternados |
| Tipografía | Segoe UI |
| Portada | Título centrado y logos en tarjeta crema inferior derecha. |
| Logos de portada | `1.2 cm` de ancho cada uno. |
| Cierre | Diapositiva `¡Gracias!` |

La estructura narrativa es:

1. Portada.
2. Agenda de la degustación.
3. Problema de la propina binaria.
4. Principio de Zadeh.
5. Funciones de membresía.
6. Operaciones entre conjuntos.
7. Matriz de relación difusa.
8. Reglas IF-THEN.
9. Mamdani vs. Max-Product.
10. Mamdani vs. Sugeno.
11. Superficie de decisión 3D.
12. Fuzzy C-Means.
13. Análisis de clústeres.
14. Coeficiente FPC.
15. Por qué no se usa Tsukamoto.
16. Conclusiones.
17. Recomendaciones.
18. Cierre.

La función pública es:

```python
from engine.pptx_generator import generate_presentation

pptx_bytes = generate_presentation(df)
```

### 7.4 Presentación PDF espejo

`generate_presentation_pdf(df)` reconstruye las mismas 18 diapositivas con
ReportLab, sin depender de LibreOffice. El lienzo usa:

```python
STAGE_W = 13.333 * inch
STAGE_H = 7.5 * inch
```

La portada replica la tarjeta crema y los logos de `1.2 cm` en la esquina
inferior derecha. Las gráficas se cierran en un bloque `finally` mediante
`_close_slide_figures()` para liberar recursos incluso si falla la composición.

### 7.5 Nombres de descarga

| Documento | Nombre |
|---|---|
| Reporte académico | `SisDifusos_Reporte_Academico.pdf` |
| Presentación PowerPoint | `SisDifusos_Presentacion.pptx` |
| Presentación PDF | `SisDifusos_Presentacion.pdf` |


---

## 8. Configuración y Despliegue

### 8.1 Dependencias

El archivo `requirements.txt` incluye:

```text
streamlit
pandas
numpy
openpyxl
matplotlib
scikit-fuzzy
networkx
scikit-learn
scipy
reportlab
supabase
python-dotenv
pillow
python-pptx
```

### 8.2 Variables y secretos

| Nombre | Obligatorio | Uso |
|---|---|---|
| `SUPABASE_URL` | No | URL del proyecto Supabase. |
| `SUPABASE_KEY` | No | Clave pública del proyecto. |
| `SUPABASE_ANON_KEY` | No | Alternativa a `SUPABASE_KEY`. |

Se pueden definir en `.streamlit/secrets.toml` o como variables de entorno.
Sin ellos, la aplicación funciona con el CSV local.

### 8.3 Ejecución local

```powershell
python -m venv venv
venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

### 8.4 Streamlit Community Cloud

1. Publicar el repositorio en GitHub.
2. Crear la app en `share.streamlit.io`.
3. Seleccionar `app.py` como archivo principal.
4. Configurar los secretos en **Settings → Secrets**.
5. Desplegar.

La app no requiere un servicio adicional para generar PDF o PPTX: ambos se
componen en memoria dentro del proceso de Streamlit.

---

## 9. Validación, Errores y Rendimiento

### 9.1 Validaciones principales

| Capa | Validación |
|---|---|
| Datos | Calidades numéricas, finitas y en `[0, 10]`. |
| Identificadores | Formato consecutivo `TICKET-XXXXX`; IDs vacíos se generan. |
| Lotes | Sin IDs duplicados, máximo 5 000 registros. |
| Mamdani | Entradas numéricas y dentro del universo. |
| Sugeno | Entradas numéricas y dentro del universo; `consequent_type` válido. |
| FCM | `n_clusters >= 2`, `m > 1`, suficientes filas y columnas numéricas. |
| Reglas | `rule_index` entero entre 0 y 8; `resolution >= 2`. |
| Reportes | `df` debe ser `DataFrame`; el PDF/PPTX no puede quedar vacío. |

### 9.2 Comportamiento ante fallos

- **Supabase caído:** se usa el CSV; el error remoto se registra en el log.
- **CSV corrupto:** se regenera con datos sintéticos.
- **Dataset vacío:** la UI muestra una advertencia y deshabilita la generación
  de documentos.
- **Error de ReportLab/pptx:** se captura en `_generar_documento()` y se
  muestra con `st.error`; la sesión continúa activa.

### 9.3 Rendimiento

- La carga de tickets se cachea durante **5 minutos**.
- Supabase se consulta por páginas de **1 000** filas y se escribe por lotes
  de **500**.
- La inferencia se aplica fila por fila; para lotes grandes el costo crece de
  forma lineal.
- La primera generación de documentos puede tardar porque recalcula Mamdani,
  Sugeno y FCM si las columnas de inferencia están vacías.
- Las figuras de Matplotlib se cierran al invalidar resultados para evitar
  fugas de memoria.

---

## 10. Guía de Extensión

### 10.1 Agregar o cambiar una regla

1. Modifica la tupla `RULES` en `engine/fuzzy_logic.py`.
2. Ajusta `SUGENO_CONSTANTES` o `SUGENO_LINEALES` si cambia el consecuente.
3. Verifica la nueva matriz en la sección **Reglas (U3)**.
4. Regenera el reporte y la presentación para actualizar las tablas.

### 10.2 Cambiar una función de membresía

1. Edita `PRODUCTO_MFS`, `SERVICIO_MFS` o `PROPINA_MFS`.
2. Mantén los parámetros dentro del universo correspondiente.
3. Revisa las gráficas de U2 y la superficie de decisión de U4.
4. Valida que las reglas sigan produciendo salidas en `[0, 25]`.

### 10.3 Agregar una fuente de datos

1. Implementa la misma interfaz de `load_data()` y `save_data()`.
2. Devuelve un `DataFrame` con las columnas canónicas.
3. Conserva el respaldo local para no romper el modo de desarrollo.
4. Actualiza el DDL o la documentación de persistencia.

### 10.4 Agregar una sección al reporte

1. Crea una función que devuelva una lista de elementos de ReportLab.
2. Añádela a `_build_thesis_story()` en el orden narrativo.
3. Usa los estilos de `STYLES` y la paleta de `PALETTE`.
4. Comprueba el índice y la numeración automática.


---

## 11. Verificación del Proyecto

Comandos recomendados después de un cambio:

```powershell
python -m py_compile app.py engine\data_manager.py engine\fuzzy_logic.py engine\fuzzy_clustering.py engine\report_generator.py engine\pptx_generator.py
python -c "from engine import fuzzy_logic, fuzzy_clustering, data_manager, report_generator, pptx_generator; print('módulos OK')"
```

Validación funcional sugerida:

1. Abrir la app y confirmar las siete secciones.
2. Capturar un ticket con calidades válidas y verificar las tres propinas.
3. Ejecutar FCM con 2, 3 y 4 clústeres.
4. Generar el reporte PDF y revisar portada, índice, footer y referencias.
5. Generar el PPTX y el PDF espejo; confirmar 18 diapositivas y logos.
6. Probar el modo sin credenciales para confirmar el respaldo CSV.

> El repositorio no incluye una carpeta de pruebas automatizadas; las
> verificaciones anteriores son el procedimiento mínimo de aceptación.

---

## 12. Limitaciones Conocidas

- `Propina_Real_Simulada` es una referencia sintética, no una propina real
  observada en un establecimiento.
- El sistema es académico y no sustituye una política comercial de propinas.
- La inferencia se ejecuta fila por fila; no está optimizada para millones de
  registros.
- La generación de documentos usa una copia del dataset y puede tardar varios
  segundos en la primera ejecución.
- La presentación PDF es un espejo propio hecho con ReportLab; no es una
  conversión directa del PPTX.
- La seguridad de Supabase depende de las políticas RLS configuradas fuera de
  este repositorio.

---

## 13. Nota sobre la Paleta

La paleta base solicitada está documentada en [`PALETA.md`](PALETA.md). La
implementación de `app.py` conserva esos colores y añade tokens de apoyo:

| Token CSS | HEX | Uso |
|---|---|---|
| `--sd-cream-deep` | `#F5EFE6` | Fondos secundarios. |
| `--sd-espresso-soft` | `#5D4037` | Texto secundario oscuro. |
| `--sd-matcha-dark` | `#2E7D32` | Énfasis positivo. |
| `--sd-latte-soft` | `#EAD8C2` | Bordes y superficies suaves. |
| `--sd-ink` | `#2B1B17` | Texto principal en la interfaz. |
| `--sd-muted` | `#7A6258` | Texto atenuado. |
| `--sd-card` | `#FFFDF9` | Fondo de tarjetas. |

Los reportes y las diapositivas reutilizan la misma familia cromática para
mantener continuidad visual entre la app, el PDF y el PPTX.

---

## 14. Información Académica

| Campo | Detalle |
|---|---|
| **Materia** | Sistemas Difusos Inteligentes |
| **Posgrado** | Maestría en Inteligencia Artificial |
| **Institución** | TecNM — Instituto Tecnológico de Tijuana |
| **Docente** | Dr. Oscar Castillo López |
| **Autor** | Lic. Raygoza Flores Gabriel |
| **Contacto** | lm26210061@tectijuana.edu.mx |

---

<p align="center">
  <strong>☕ SisDifusos · Documentación Técnica</strong><br/>
  Sistemas Difusos Inteligentes · TecNM Virtual<br/>
  Lic. Raygoza Flores Gabriel
</p>

