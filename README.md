# ☕ SisDifusos

### Sistema Experto Difuso para el Cálculo de Propinas en una Cafetería

[![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.30+-red.svg)](https://streamlit.io/)
[![Supabase](https://img.shields.io/badge/Supabase-PostgreSQL-green.svg)](https://supabase.com/)
[![License: Academic](https://img.shields.io/badge/Uso-Académico-brown.svg)](#-nota-de-uso-académico)

> Aplicación académica que integra las cinco unidades de **Sistemas Difusos
> Inteligentes** en un caso real: estimar la propina adecuada a partir de la
> calidad del producto y del servicio en una cafetería.

---

## 📚 Información Académica

| Campo | Detalle |
|---|---|
| **Materia** | Sistemas Difusos Inteligentes |
| **Posgrado** | Maestría en Inteligencia Artificial |
| **Institución** | TecNM — Instituto Tecnológico de Tijuana |
| **Docente** | Dr. Oscar Castillo López |
| **Autor** | Lic. Raygoza Flores Gabriel |
| **Contacto** | lm26210061@tectijuana.edu.mx |

---

## 🎯 Descripción del Proyecto

**SisDifusos** es una aplicación web desarrollada en Streamlit que implementa un
**Sistema Experto Difuso (Mamdani y Sugeno)** para calcular el porcentaje de
propina adecuado en una cafetería. El sistema resuelve el problema de la rigidez
de la lógica booleana, donde un cliente que califica con 8.1 el café y 7.9 el
servicio no debería ser castigado con un salto brusco entre categorías.

La aplicación no contiene lógica difusa dentro de la interfaz: delega los
cálculos en módulos independientes del paquete `engine/`, lo que permite probar
los motores sin abrir Streamlit y reutilizarlos en la generación de reportes.

### Entradas del Sistema

| Variable | Universo | Etiquetas lingüísticas |
|---|---|---|
| **Calidad del Producto** | 0 – 10 | Mala, Regular, Excelente |
| **Calidad del Servicio** | 0 – 10 | Malo, Regular, Excelente |

### Salida del Sistema

| Variable | Universo | Etiquetas lingüísticas |
|---|---|---|
| **Propina** | 0 % – 25 % | Baja, Media, Alta |

La propina real simulada del conjunto de datos se calcula como referencia:

```text
Propina_Real_Simulada = ((Calidad_Producto + Calidad_Servicio) / 2) × 2.5
```

---

## 🧠 Unidades Cubiertas del Temario

| Unidad | Tema | Implementación en la App |
|---|---|---|
| **U1** | Introducción a Sistemas Difusos | Principio de Incompatibilidad de Zadeh y problema de la propina binaria. |
| **U2** | Conjuntos Difusos | Funciones de membresía, soporte, núcleo, corte α, punto de cruce y operaciones (Unión, Intersección, Complemento). |
| **U3** | Lógica y Relaciones Difusas | Matriz 3×3 de reglas IF-THEN, matriz de relación difusa R(x,y) y comparación Max-Min vs. Max-Product. |
| **U4** | Modelación Difusa | Motor de inferencia **Mamdani** + **Sugeno (TSK)**, fuzzificación y defuzzificación. |
| **U5** | Agrupamiento Difuso | Fuzzy C-Means (FCM) y cálculo del Coeficiente de Partición Difusa (FPC). |
| **Docs** | Reportes | Generación automática de Reporte PDF, Presentación PPTX y PDF. |

---

## ✨ Funcionalidades Principales

- **Navegación integrada** por las cinco unidades y el módulo de reportes.
- **Gestión de tickets** con formulario manual, carga de CSV/Excel, generación
  de datos sintéticos y normalización de registros.
- **Persistencia híbrida**: Supabase como almacenamiento principal y un CSV
  local como respaldo automático.
- **Visualización de conjuntos difusos** y cálculo de sus propiedades.
- **Motor Mamdani** con composición Max-Min y Max-Product.
- **Motor Sugeno (TSK)** con consecuentes constantes y lineales.
- **Comparación de modelos** y exploración interactiva de reglas.
- **Fuzzy C-Means** con gráfica de clústeres y análisis del FPC.
- **Reporte académico PDF** con portada institucional, índice, desarrollo,
  conclusiones, referencias y anexos.
- **Presentación PPTX** y su versión PDF con el lenguaje visual de la cafetería.
- **Diseño responsive** con paleta espresso, crema, matcha y latte.

---

## 📚 Documentación del Repositorio

- [Documentación técnica](DOCUMENTACION_TECNICA.md): arquitectura, módulos,
  flujos, fórmulas, persistencia y generación de documentos.
- [Paleta Cafetería](PALETA.md): colores base y guía para reutilizarlos en
  Streamlit, Matplotlib, PDF y PPTX.

---

## 🚀 Demo en Vivo

👉 **[Acceder a la aplicación desplegada](https://sis-difusos-propinas.streamlit.app)**
*(reemplaza este enlace cuando lo tengas)*

---

## 💻 Ejecución Local

### Requisitos previos

- Python **3.11 o superior**
- Git
- Una cuenta de Supabase *(opcional; sin credenciales se usa el CSV local)*

### 1. Clonar el repositorio

```bash
git clone https://github.com/GGRAFSS/SisDifusos.git
cd SisDifusos
```

### 2. Crear y activar el entorno virtual

**Windows (PowerShell):**

```powershell
python -m venv venv
venv\Scripts\Activate.ps1
```

**macOS / Linux:**

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Instalar dependencias

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configurar Supabase (opcional)

Crea `.streamlit/secrets.toml` con tus credenciales:

```toml
SUPABASE_URL = "https://TU_PROYECTO.supabase.co"
SUPABASE_KEY = "TU_ANON_KEY"
```

> También se acepta `SUPABASE_ANON_KEY` como nombre de la clave.
> El archivo `secrets.toml` está incluido en `.gitignore`; **nunca** subas
> credenciales al repositorio.

Si la tabla aún no existe, ejecuta el DDL incluido en
`engine/data_manager.py` desde el editor SQL de Supabase:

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

### 5. Ejecutar la aplicación

```bash
streamlit run app.py
```

Abre la URL indicada por Streamlit, normalmente
`http://localhost:8501`.

### 6. Verificar la instalación

```bash
python -c "from engine import fuzzy_logic, fuzzy_clustering, data_manager, report_generator, pptx_generator; print('SisDifusos: módulos OK')"
```

---

## 🏗️ Arquitectura

La aplicación separa la interfaz, la persistencia, los motores difusos y la
generación documental:

```text
┌──────────────────────────────────────────────────────────────┐
│                       app.py (Streamlit)                     │
│   Inicio · Datos · U2 · U3 · U4 · U5 · Reportes              │
└───────────────┬───────────────────────────┬──────────────────┘
                │                           │
                ▼                           ▼
┌───────────────────────────┐   ┌──────────────────────────────┐
│ engine/data_manager.py    │   │ engine/fuzzy_logic.py        │
│ Supabase + CSV + tickets  │   │ Mamdani · Sugeno · U2/U3     │
└───────────────────────────┘   └──────────────────────────────┘
                │                           │
                ▼                           ▼
┌───────────────────────────┐   ┌──────────────────────────────┐
│ engine/fuzzy_clustering   │   │ engine/report_generator.py   │
│ FCM · FPC · gráficas      │   │ Reporte académico PDF        │
└───────────────────────────┘   └──────────────────────────────┘
                                            │
                                            ▼
                                ┌──────────────────────────────┐
                                │ engine/pptx_generator.py     │
                                │ PPTX + presentación PDF      │
                                └──────────────────────────────┘
```

### Estructura del repositorio

```text
SisDifusos/
├── app.py                       # Interfaz y navegación Streamlit
├── engine/
│   ├── __init__.py
│   ├── data_manager.py          # Persistencia Supabase/CSV y datos sintéticos
│   ├── fuzzy_logic.py           # Conjuntos, reglas, Mamdani y Sugeno (U2–U4)
│   ├── fuzzy_clustering.py      # Fuzzy C-Means y FPC (U5)
│   ├── report_generator.py      # Reporte académico PDF
│   └── pptx_generator.py        # Presentación PPTX y PDF espejo
├── assets/                      # Logos institucionales e imagen de portada
├── data/
│   └── tickets_cafeteria.csv    # Respaldo local de tickets
├── .streamlit/
│   └── secrets.toml             # Credenciales locales (no versionado)
├── requirements.txt
└── README.md
```

---

## 🗄️ Modelo de Datos

Cada ticket contiene las calidades capturadas, las propinas calculadas por los
motores y una propina real simulada usada como referencia:

| Columna en la app | Columna en Supabase | Tipo | Descripción |
|---|---|---|---|
| `ID_Ticket` | `id_ticket` | `TEXT` | Identificador único, p. ej. `TICKET-00001`. |
| `Calidad_Producto` | `calidad_producto` | `DOUBLE PRECISION` | Calificación del producto, 0–10. |
| `Calidad_Servicio` | `calidad_servicio` | `DOUBLE PRECISION` | Calificación del servicio, 0–10. |
| `Propina_Mamdani` | `propina_mamdani` | `DOUBLE PRECISION` | Propina Mamdani Max-Min, 0–25 %. |
| `Propina_MaxProduct` | `propina_maxproduct` | `DOUBLE PRECISION` | Propina Mamdani Max-Product, 0–25 %. |
| `Propina_Real_Simulada` | `propina_real_simulada` | `DOUBLE PRECISION` | Referencia calculada, 0–25 %. |

**Estrategia de persistencia:** si Supabase está configurado, la aplicación lee
y escribe por lotes de 500 registros y pagina las consultas de 1 000 en 1 000.
Si no hay credenciales o falla la conexión, se utiliza
`data/tickets_cafeteria.csv`. Cuando ninguno de los dos contiene datos, se
generan y guardan 1 000 tickets sintéticos.

---

## 🔬 Metodología Difusa

### Funciones de membresía

| Variable | Etiqueta | Tipo | Parámetros |
|---|---|---|---|
| Producto / Servicio | Mala / Malo | Trapezoidal | `[0, 0, 3, 5]` |
| Producto / Servicio | Regular | Triangular | `[3, 5, 7]` |
| Producto / Servicio | Excelente | Trapezoidal | `[5, 7, 10, 10]` |
| Propina | Baja | Trapezoidal | `[0, 0, 5, 10]` |
| Propina | Media | Triangular | `[5, 12.5, 20]` |
| Propina | Alta | Trapezoidal | `[15, 20, 25, 25]` |

### Base de reglas (3 × 3)

| Producto \ Servicio | Malo | Regular | Excelente |
|---|---|---|---|
| **Mala** | Baja | Baja | Media |
| **Regular** | Baja | Media | Alta |
| **Excelente** | Media | Alta | Alta |

### Motores de inferencia

- **Mamdani Max-Min:** implica cada regla con el mínimo y agrega con el máximo.
- **Mamdani Max-Product:** implica con el producto y agrega con el máximo.
- **Sugeno (TSK):** combina los consecuentes mediante un promedio ponderado por
  los niveles de activación. Se incluyen consecuentes constantes
  (`Baja = 5`, `Media = 12.5`, `Alta = 20`) y lineales de la forma
  `z = a·producto + b·servicio + c`.

### Agrupamiento difuso

El módulo U5 aplica **Fuzzy C-Means** sobre `Calidad_Producto` y
`Calidad_Servicio` con `m = 2.0` y semilla `42`. El resultado se evalúa con el
**Coeficiente de Partición Difusa**:

```text
FPC = (1/N) · Σᵢ Σⱼ uᵢⱼ²
```

Un FPC cercano a 1 indica una partición más nítida; la aplicación también
gráfica el FPC para distintos números de clústeres.


---

## 📄 Reportes Generados

| Documento | Formato | Contenido |
|---|---|---|
| `SisDifusos_Reporte_Academico.pdf` | PDF | Portada, índice, resumen, desarrollo de U1–U5, resultados, conclusiones, recomendaciones, referencias y anexos. |
| `SisDifusos_Presentacion.pptx` | PPTX | Presentación con portada, navegación por unidades y cierre. |
| `SisDifusos_Presentacion.pdf` | PDF | Versión PDF de la presentación, útil para compartir sin PowerPoint. |

Los documentos se generan bajo demanda desde la sección **📄 Reportes** y no
modifican la base de datos.

---

## ☁️ Despliegue en Streamlit Community Cloud

1. Sube el repositorio a GitHub.
2. En [share.streamlit.io](https://share.streamlit.io/), crea una nueva app.
3. Selecciona el repositorio `GGRAFSS/SisDifusos`, la rama `main` y
   `app.py` como archivo principal.
4. En **Settings → Secrets**, agrega `SUPABASE_URL` y `SUPABASE_KEY`.
5. Despliega y actualiza el enlace de la sección **Demo en Vivo**.

Sin secretos, la aplicación funciona en modo local con el CSV de respaldo.

---

## 🧭 Guía de Uso

1. **Inicio:** consulta el resumen del proyecto y los accesos a cada unidad.
2. **Datos:** captura tickets manualmente, carga un archivo o genera datos
   sintéticos. Usa la pestaña de normalización para dejar las calidades en el
   rango 0–10.
3. **Conjuntos (U2):** explora las funciones de membresía, el soporte, el
   núcleo, los cortes α y las operaciones entre conjuntos.
4. **Reglas (U3):** revisa la matriz de reglas, la relación difusa y compara
   Max-Min con Max-Product.
5. **Inferencia (U4):** ajusta las calidades de producto y servicio, y compara
   las salidas de Mamdani y Sugeno.
6. **Clústeres (U5):** cambia el número de clústeres y el exponente de
   difusificación para analizar el FPC.
7. **Reportes:** genera y descarga el reporte PDF, la presentación PPTX o su
   versión PDF.

---

## 🛠️ Solución de Problemas

| Síntoma | Causa probable | Solución |
|---|---|---|
| La app usa datos locales | Faltan credenciales o Supabase no responde | Revisa `.streamlit/secrets.toml` y la conectividad. |
| Error al leer la tabla | La tabla no existe o el esquema es distinto | Ejecuta el DDL de `engine/data_manager.py`. |
| No aparecen logos | Faltan archivos en `assets/` | Conserva `logo_tecnm_virtual.png` y `logo_maestria_ia.png`. |
| Faltan dependencias | Entorno virtual incompleto | Reactiva `venv` y ejecuta `pip install -r requirements.txt`. |
| El CSV no se actualiza | Permisos de escritura en `data/` | Verifica los permisos de la carpeta del proyecto. |

---

## 📖 Referencias Técnicas

- Zadeh, L. A. (1965). *Fuzzy sets*. Information and Control.
- Mamdani, E. H., & Assilian, S. (1975). *An experiment in linguistic synthesis
  with a fuzzy logic controller*.
- Takagi, T., & Sugeno, M. (1985). *Fuzzy identification of systems and its
  applications to modeling and control*.
- Bezdek, J. C. (1981). *Pattern Recognition with Fuzzy Objective Function
  Algorithms*.
- Documentación de [Streamlit](https://docs.streamlit.io/),
  [scikit-fuzzy](https://scikit-fuzzy.readthedocs.io/),
  [ReportLab](https://www.reportlab.com/docs/reportlab-userguide.pdf) y
  [python-pptx](https://python-pptx.readthedocs.io/).

---

## 📝 Nota de Uso Académico

Este proyecto fue desarrollado como evidencia académica para la Maestría en
Inteligencia Artificial del TecNM. Su propósito es educativo y de investigación;
las propinas calculadas son simulaciones y no constituyen una recomendación
comercial.

---

<p align="center">
  <strong>☕ SisDifusos</strong><br/>
  Sistemas Difusos Inteligentes · TecNM Virtual<br/>
  Lic. Raygoza Flores Gabriel · 2026
</p>

