"""Lógica difusa para el cálculo de propinas en la cafetería.

El sistema modela tres variables lingüísticas:

* **Calidad del producto** (0-10): Mala, Regular, Excelente.
* **Calidad del servicio** (0-10): Malo, Regular, Excelente.
* **Propina** (0-25 %): Baja, Media, Alta.

Se incluyen los motores Mamdani (Max-Min y Max-Product) y Sugeno (TSK), así
como las utilidades didácticas de la versión actualizada de FuzzyRisk:
operaciones entre conjuntos difusos, matrices de relación difusa y comparación
entre modelos.

El módulo es independiente de la interfaz web para poder probarlo por separado
y reutilizarlo en la generación de reportes.
"""

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
import skfuzzy as fuzz
from skfuzzy import control as ctrl

# Funciones de membresía: (tipo, parámetros)
PRODUCTO_MFS = {
    "Mala": ("trapmf", [0, 0, 3, 5]),
    "Regular": ("trimf", [3, 5, 7]),
    "Excelente": ("trapmf", [5, 7, 10, 10]),
}

SERVICIO_MFS = {
    "Malo": ("trapmf", [0, 0, 3, 5]),
    "Regular": ("trimf", [3, 5, 7]),
    "Excelente": ("trapmf", [5, 7, 10, 10]),
}

PROPINA_MFS = {
    "Baja": ("trapmf", [0, 0, 5, 10]),
    "Media": ("trimf", [5, 12.5, 20]),
    "Alta": ("trapmf", [15, 20, 25, 25]),
}

# Las 9 reglas IF-THEN en el orden R1...R9. El antecedente se ordena por
# calidad del producto (Mala, Regular, Excelente) y calidad del servicio
# (Malo, Regular, Excelente).
RULES = (
    ("Mala", "Malo", "Baja"),  # R1
    ("Mala", "Regular", "Baja"),  # R2
    ("Mala", "Excelente", "Media"),  # R3
    ("Regular", "Malo", "Baja"),  # R4
    ("Regular", "Regular", "Media"),  # R5
    ("Regular", "Excelente", "Alta"),  # R6
    ("Excelente", "Malo", "Media"),  # R7
    ("Excelente", "Regular", "Alta"),  # R8
    ("Excelente", "Excelente", "Alta"),  # R9
)

# Consecuentes constantes del sistema Sugeno (TSK): z = valor.
SUGENO_CONSTANTES = {
    "Baja": 5.0,
    "Media": 12.5,
    "Alta": 20.0,
}

# Consecuentes lineales del sistema Sugeno (TSK): z = a*producto + b*servicio + c.
# Cada función queda centrada en la etiqueta de salida correspondiente y se
# mantiene dentro del universo 0-25 % para entradas de 0 a 10.
SUGENO_LINEALES = {
    "Baja": (0.25, 0.25, 2.5),
    "Media": (0.25, 0.25, 10.0),
    "Alta": (0.50, 0.50, 15.0),
}

# Tolerancia usada para considerar que una membresía es aproximadamente 0.5.
CROSSOVER_TOLERANCE = 0.01

# Paleta de la cafetería compartida por las gráficas didácticas.
CAFE_BACKGROUND = "#FDFBF7"
CAFE_AXES = "#FFFDF9"
CAFE_ESPRESSO = "#3E2723"
CAFE_ESPRESSO_SOFT = "#5D4037"
CAFE_LATTE = "#D4A373"
CAFE_LATTE_SOFT = "#EAD8C2"
CAFE_MATCHA = "#4CAF50"
CAFE_MATCHA_DARK = "#2E7D32"
CAFE_BROWN = "#8D6E63"
CAFE_GRID = "#D7C8B8"
CAFE_CMAP = LinearSegmentedColormap.from_list(
    "sd_cafe_logic",
    [CAFE_BACKGROUND, CAFE_LATTE_SOFT, CAFE_LATTE, CAFE_BROWN, CAFE_ESPRESSO],
)


def _style_cafe_figure(fig, axes=None, grid=True):
    """Aplica la paleta crema/espresso a una figura de Matplotlib."""
    fig.patch.set_facecolor(CAFE_BACKGROUND)
    axes = axes if axes is not None else fig.axes
    if not isinstance(axes, (list, tuple, np.ndarray)):
        axes = [axes]
    for ax in np.asarray(axes, dtype=object).ravel():
        if ax is None or not hasattr(ax, "set_facecolor"):
            continue
        ax.set_facecolor(CAFE_AXES)
        ax.tick_params(colors=CAFE_ESPRESSO)
        ax.xaxis.label.set_color(CAFE_ESPRESSO_SOFT)
        ax.yaxis.label.set_color(CAFE_ESPRESSO_SOFT)
        ax.title.set_color(CAFE_ESPRESSO)
        for spine in ax.spines.values():
            spine.set_color(CAFE_GRID)
        if grid and hasattr(ax, "grid"):
            ax.grid(True, color=CAFE_GRID, alpha=0.32, linewidth=0.7)


def get_universes():
    """Devuelve los universos de discurso del sistema difuso.

    Returns:
        dict: Universos ``producto`` y ``servicio`` de 0 a 10 (paso 0.1) y
        ``propina`` de 0 a 25 (paso 0.25).
    """
    return {
        "producto": np.arange(0, 10.1, 0.1),
        "servicio": np.arange(0, 10.1, 0.1),
        "propina": np.linspace(0.0, 25.0, 101),
    }


def _membership_values(universe, mf_type, params):
    """Calcula los valores de una función de membresía sobre un universo."""
    if mf_type == "trimf":
        return fuzz.trimf(universe, params)
    if mf_type == "trapmf":
        return fuzz.trapmf(universe, params)
    raise ValueError(f"Tipo de función de membresía no soportado: {mf_type}")


def plot_memberships():
    """Construye una figura con las funciones de membresía del sistema.

    Returns:
        matplotlib.figure.Figure: Figura con tres subplots: calidad del
        producto, calidad del servicio y propina sugerida.
    """
    universes = get_universes()

    paneles = [
        ("producto", "Calidad del producto", PRODUCTO_MFS,
         (CAFE_BROWN, CAFE_LATTE, CAFE_MATCHA)),
        ("servicio", "Calidad del servicio", SERVICIO_MFS,
         (CAFE_BROWN, CAFE_LATTE, CAFE_MATCHA)),
        ("propina", "Propina sugerida (%)", PROPINA_MFS,
         (CAFE_MATCHA, CAFE_LATTE, CAFE_BROWN)),
    ]

    fig, axes = plt.subplots(3, 1, figsize=(9, 10))

    for ax, (clave, titulo, mfs, colores) in zip(axes, paneles):
        universo = universes[clave]
        for (etiqueta, (tipo, params)), color in zip(mfs.items(), colores):
            membresia = _membership_values(universo, tipo, params)
            ax.plot(universo, membresia, label=etiqueta, color=color,
                    linewidth=2)

        ax.set_title(titulo, fontweight="bold")
        ax.set_xlabel("Valor")
        ax.set_ylabel("Grado de membresía")
        ax.set_ylim(-0.02, 1.05)
        ax.legend(loc="upper right")

    _style_cafe_figure(fig, axes)
    fig.tight_layout()
    return fig


def calculate_properties(universe, mf_values):
    """Calcula las propiedades básicas de un conjunto difuso.

    Args:
        universe: Array con los valores del universo de discurso.
        mf_values: Array con el grado de membresía para cada valor.

    Returns:
        dict: Diccionario con ``soporte``, ``nucleo``, ``corte_alpha`` y
        ``punto_cruce``. Los tres primeros son tuplas ``(min, max)``; si el
        conjunto correspondiente está vacío se devuelve ``None``. Si hay
        varios puntos de cruce, ``punto_cruce`` contiene el primero.
    """
    universe = np.asarray(universe, dtype=float).ravel()
    mf_values = np.asarray(mf_values, dtype=float).ravel()

    if universe.size != mf_values.size:
        raise ValueError(
            "El universo y los valores de membresía deben tener el mismo tamaño."
        )

    def _limpio(valor):
        # Elimina el ruido binario de np.arange sin perder precisión útil.
        return round(float(valor), 10)

    def _rango(mascara):
        if not np.any(mascara):
            return None
        valores = universe[mascara]
        return (_limpio(np.min(valores)), _limpio(np.max(valores)))

    soporte = _rango(mf_values > 0)
    nucleo = _rango(np.isclose(mf_values, 1.0, atol=1e-9))
    corte_alpha = _rango(mf_values >= 0.5)

    punto_cruce = None
    if mf_values.size:
        distancias = np.abs(mf_values - 0.5)
        indice = int(np.argmin(distancias))
        if distancias[indice] <= CROSSOVER_TOLERANCE:
            punto_cruce = _limpio(universe[indice])

    return {
        "soporte": soporte,
        "nucleo": nucleo,
        "corte_alpha": corte_alpha,
        "punto_cruce": punto_cruce,
    }


_AND_FUNCTIONS = {
    "min": np.fmin,
    "maxmin": np.fmin,
    "max-min": np.fmin,
    "product": np.multiply,
    "prod": np.multiply,
    "maxproduct": np.multiply,
    "max-product": np.multiply,
}


def _resolve_and_func(and_func):
    """Normaliza el operador AND a una función de NumPy.

    Acepta directamente ``np.fmin`` o ``np.multiply``, o los alias de texto
    ``"min"`` (Max-Min) y ``"product"`` (Max-Product).
    """
    if isinstance(and_func, str):
        clave = and_func.strip().lower().replace("_", "-")
        if clave not in _AND_FUNCTIONS:
            raise ValueError(
                "and_func debe ser np.fmin, np.multiply, 'min' o 'product'."
            )
        return _AND_FUNCTIONS[clave]
    if not callable(and_func):
        raise ValueError(
            "and_func debe ser np.fmin, np.multiply, 'min' o 'product'."
        )
    return and_func


def _validate_quality(valor, nombre):
    """Valida una calidad de entrada y la devuelve como ``float``."""
    try:
        numero = float(valor)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{nombre} debe ser numérico.") from exc
    if not np.isfinite(numero):
        raise ValueError(f"{nombre} debe ser un número finito.")
    if not 0.0 <= numero <= 10.0:
        raise ValueError(f"{nombre} debe estar entre 0 y 10.")
    return numero


def build_mamdani(and_func=np.fmin):
    """Construye el sistema Mamdani de 9 reglas para calcular la propina.

    Args:
        and_func: Operador de conjunción usado en las reglas. ``np.fmin``
            aplica la composición Max-Min (Mamdani clásico) y
            ``np.multiply`` la composición Max-Product. También se aceptan
            los alias ``"min"`` y ``"product"``.

    Returns:
        skfuzzy.control.ControlSystemSimulation: Simulación lista para
        recibir ``producto`` y ``servicio`` y calcular ``propina``.
    """
    operador = _resolve_and_func(and_func)
    universes = get_universes()

    producto = ctrl.Antecedent(universes["producto"], "producto")
    servicio = ctrl.Antecedent(universes["servicio"], "servicio")
    propina = ctrl.Consequent(
        universes["propina"], "propina", defuzzify_method="centroid"
    )

    for etiqueta, (tipo, params) in PRODUCTO_MFS.items():
        producto[etiqueta] = _membership_values(
            producto.universe, tipo, params
        )

    for etiqueta, (tipo, params) in SERVICIO_MFS.items():
        servicio[etiqueta] = _membership_values(
            servicio.universe, tipo, params
        )

    for etiqueta, (tipo, params) in PROPINA_MFS.items():
        propina[etiqueta] = _membership_values(
            propina.universe, tipo, params
        )

    reglas = [
        ctrl.Rule(
            producto[etiqueta_producto] & servicio[etiqueta_servicio],
            propina[etiqueta_propina],
            label=f"R{indice}",
            and_func=operador,
        )
        for indice, (
            etiqueta_producto,
            etiqueta_servicio,
            etiqueta_propina,
        ) in enumerate(RULES, start=1)
    ]

    sistema = ctrl.ControlSystem(reglas)
    return ctrl.ControlSystemSimulation(sistema)


def evaluate_ticket(simulador, val_producto, val_servicio):
    """Evalúa un ticket en un motor Mamdani.

    Args:
        simulador: Instancia de ``ControlSystemSimulation`` obtenida con
            ``build_mamdani``.
        val_producto: Calidad del producto (0-10).
        val_servicio: Calidad del servicio (0-10).

    Returns:
        float: Propina calculada en porcentaje (0-25), redondeada a dos
        decimales.

    Raises:
        ValueError: Si alguna entrada no es numérica o está fuera de 0-10.
    """
    producto = _validate_quality(val_producto, "La calidad del producto")
    servicio = _validate_quality(val_servicio, "La calidad del servicio")

    simulador.input["producto"] = producto
    simulador.input["servicio"] = servicio
    simulador.compute()
    return round(float(simulador.output["propina"]), 2)


def _get_rule_definitions():
    """Devuelve las nueve reglas como pares lingüísticos (producto, servicio).

    El índice de cada elemento corresponde al número de regla empleado por
    ``get_fuzzy_relation_matrix``, ``plot_fuzzy_relation_heatmap`` y
    ``evaluate_tip_sugeno``.

    Returns:
        list: Tuplas ``(etiqueta_producto, etiqueta_servicio)`` ordenadas como
        Mala/Regular/Excelente por Malo/Regular/Excelente.
    """
    return [(producto, servicio) for producto, servicio, _ in RULES]


def _get_rule_consequents():
    """Devuelve las nueve reglas completas ``(producto, servicio, propina)``."""
    return list(RULES)


def _validate_rule_index(rule_index):
    """Valida que ``rule_index`` sea un entero entre 0 y 8."""
    if isinstance(rule_index, bool) or not isinstance(
        rule_index, (int, np.integer)
    ):
        raise ValueError("rule_index debe ser un entero entre 0 y 8.")
    indice = int(rule_index)
    if not 0 <= indice <= 8:
        raise ValueError("rule_index debe ser un entero entre 0 y 8.")
    return indice


def _resolve_dataset_columns(df):
    """Localiza las columnas de calidad aceptando nombres de app o de BD."""
    if "Calidad_Producto" in df.columns:
        columna_producto = "Calidad_Producto"
    elif "calidad_producto" in df.columns:
        columna_producto = "calidad_producto"
    else:
        raise ValueError(
            "El DataFrame debe incluir la columna 'Calidad_Producto'."
        )

    if "Calidad_Servicio" in df.columns:
        columna_servicio = "Calidad_Servicio"
    elif "calidad_servicio" in df.columns:
        columna_servicio = "calidad_servicio"
    else:
        raise ValueError(
            "El DataFrame debe incluir la columna 'Calidad_Servicio'."
        )

    return columna_producto, columna_servicio


def apply_system_to_dataset(df, include_sugeno=True):
    """Aplica los motores difusos a todas las filas de un DataFrame.

    Args:
        df: DataFrame con las columnas de calidad del producto y del
            servicio (nombres de la app o de Supabase).
        include_sugeno: Si es ``True``, agrega también ``Propina_Sugeno``
            calculada con consecuentes lineales.

    Returns:
        pandas.DataFrame: Copia del DataFrame con ``Propina_Mamdani``
        (Max-Min), ``Propina_MaxProduct`` (Max-Product) y, opcionalmente,
        ``Propina_Sugeno`` (TSK). Las filas con calidades no numéricas
        producen ``NaN`` en esas columnas. Los valores fuera de 0-10 se
        recortan al universo del sistema.
    """
    columna_producto, columna_servicio = _resolve_dataset_columns(df)
    resultado = df.copy()

    simulador_mamdani = build_mamdani(np.fmin)
    simulador_producto = build_mamdani(np.multiply)
    motor_sugeno = build_sugeno("lineal") if include_sugeno else None

    propinas_mamdani = []
    propinas_producto = []
    propinas_sugeno = []

    for _, fila in resultado.iterrows():
        try:
            producto = float(fila[columna_producto])
            servicio = float(fila[columna_servicio])
        except (TypeError, ValueError):
            producto = np.nan
            servicio = np.nan

        if not (np.isfinite(producto) and np.isfinite(servicio)):
            propinas_mamdani.append(np.nan)
            propinas_producto.append(np.nan)
            propinas_sugeno.append(np.nan)
            continue

        producto = float(np.clip(producto, 0.0, 10.0))
        servicio = float(np.clip(servicio, 0.0, 10.0))

        propinas_mamdani.append(
            evaluate_ticket(simulador_mamdani, producto, servicio)
        )
        propinas_producto.append(
            evaluate_ticket(simulador_producto, producto, servicio)
        )
        if motor_sugeno is not None:
            propinas_sugeno.append(
                motor_sugeno.evaluate(producto, servicio)[0]
            )

    resultado["Propina_Mamdani"] = propinas_mamdani
    resultado["Propina_MaxProduct"] = propinas_producto
    if motor_sugeno is not None:
        resultado["Propina_Sugeno"] = propinas_sugeno
    return resultado


_SUGENO_ALIASES = {
    "constante": "constante",
    "constantes": "constante",
    "constant": "constante",
    "const": "constante",
    "lineal": "lineal",
    "lineales": "lineal",
    "linear": "lineal",
    "tsk": "lineal",
}


class SugenoEngine:
    """Motor de inferencia Sugeno (TSK) de 9 reglas para la propina.

    Cada regla comparte la partición lingüística del antecedente con el
    sistema Mamdani. El consecuente puede ser:

    * **Constante**: ``z = c`` (valores de ``SUGENO_CONSTANTES``).
    * **Lineal**: ``z = a * producto + b * servicio + c`` (coeficientes de
      ``SUGENO_LINEALES``).

    El firing strength se obtiene con ``min(mu_producto, mu_servicio)`` y la
    salida final es el promedio ponderado ``sum(w_i * z_i) / sum(w_i)``.
    """

    def __init__(self, consequent_type="lineal"):
        if not isinstance(consequent_type, str):
            raise ValueError(
                "consequent_type debe ser 'constante' o 'lineal'."
            )
        clave = consequent_type.strip().lower()
        if clave not in _SUGENO_ALIASES:
            raise ValueError(
                "consequent_type debe ser 'constante' o 'lineal'."
            )

        self.consequent_type = _SUGENO_ALIASES[clave]
        self.consequents = (
            SUGENO_CONSTANTES
            if self.consequent_type == "constante"
            else SUGENO_LINEALES
        )
        self.last_weights = {}

        universes = get_universes()
        self._universo_producto = universes["producto"]
        self._universo_servicio = universes["servicio"]
        self._mfs_producto = {
            etiqueta: _membership_values(
                self._universo_producto, tipo, params
            )
            for etiqueta, (tipo, params) in PRODUCTO_MFS.items()
        }
        self._mfs_servicio = {
            etiqueta: _membership_values(
                self._universo_servicio, tipo, params
            )
            for etiqueta, (tipo, params) in SERVICIO_MFS.items()
        }

    def _consequent_value(self, etiqueta, producto, servicio):
        """Evalúa el consecuente de una regla para las entradas dadas."""
        consecuente = self.consequents[etiqueta]
        if self.consequent_type == "constante":
            return float(consecuente)

        a, b, c = consecuente
        return a * producto + b * servicio + c

    def evaluate(self, val_producto, val_servicio):
        """Evalúa un ticket con inferencia Sugeno (TSK).

        Args:
            val_producto: Calidad del producto (0-10).
            val_servicio: Calidad del servicio (0-10).

        Returns:
            tuple: ``(output, dict_w)`` donde ``output`` es la propina
            redondeada a dos decimales y ``dict_w`` asocia ``"R1"``...``"R9"``
            con el firing strength de cada regla.

        Raises:
            ValueError: Si alguna entrada no es numérica o está fuera de 0-10.
        """
        producto = _validate_quality(
            val_producto, "La calidad del producto"
        )
        servicio = _validate_quality(
            val_servicio, "La calidad del servicio"
        )

        dict_w = {}
        numerador = 0.0
        denominador = 0.0

        for indice, (
            etiqueta_producto,
            etiqueta_servicio,
            etiqueta_propina,
        ) in enumerate(RULES, start=1):
            mu_producto = float(
                fuzz.interp_membership(
                    self._universo_producto,
                    self._mfs_producto[etiqueta_producto],
                    producto,
                )
            )
            mu_servicio = float(
                fuzz.interp_membership(
                    self._universo_servicio,
                    self._mfs_servicio[etiqueta_servicio],
                    servicio,
                )
            )
            firing = float(np.fmin(mu_producto, mu_servicio))
            z = self._consequent_value(
                etiqueta_propina, producto, servicio
            )

            dict_w[f"R{indice}"] = firing
            numerador += firing * z
            denominador += firing

        salida = 0.0 if denominador == 0 else numerador / denominador
        salida = float(np.clip(salida, 0.0, 25.0))
        self.last_weights = dict_w
        return round(salida, 2), dict_w

    def compute(self, val_producto, val_servicio):
        """Alias de :meth:`evaluate` para usar el motor como un simulador."""
        return self.evaluate(val_producto, val_servicio)


def build_sugeno(consequent_type="lineal"):
    """Construye el motor Sugeno (TSK) con consecuentes constantes o lineales.

    Args:
        consequent_type: ``"lineal"`` (por omisión) usa
            ``z = a*producto + b*servicio + c``; ``"constante"`` usa un valor
            fijo por etiqueta de salida.

    Returns:
        SugenoEngine: Motor con el método ``evaluate(producto, servicio)``
        que devuelve ``(propina, firing_strengths)``.
    """
    return SugenoEngine(consequent_type)


def evaluate_tip_sugeno(
    val_producto, val_servicio, consequent_type="lineal"
):
    """Evalúa un ticket con Sugeno y devuelve la propina y sus pesos.

    Args:
        val_producto: Calidad del producto (0-10).
        val_servicio: Calidad del servicio (0-10).
        consequent_type: ``"lineal"`` o ``"constante"``.

    Returns:
        tuple: ``(output, dict_w)``; ver :meth:`SugenoEngine.evaluate`.
    """
    motor = build_sugeno(consequent_type)
    return motor.evaluate(val_producto, val_servicio)


def plot_set_operations(universe_key="producto", set_a=None, set_b=None):
    """Grafica las operaciones básicas entre dos conjuntos difusos.

    Args:
        universe_key: Universo de discurso: ``"producto"``, ``"servicio"`` o
            ``"propina"``. También se aceptan ``"calidad_producto"`` y
            ``"calidad_servicio"``.
        set_a: Etiqueta lingüística del conjunto A. Si es ``None`` se usa la
            primera etiqueta del universo.
        set_b: Etiqueta lingüística del conjunto B. Si es ``None`` se usa la
            última etiqueta del universo.

    Returns:
        matplotlib.figure.Figure: Figura de 2 x 2 con las membresías de A
        y B, la unión (máximo), la intersección (mínimo) y el complemento
        de A (``1 - mu_A``).
    """
    universos = get_universes()
    definiciones = {
        "producto": ("Calidad del producto", PRODUCTO_MFS),
        "servicio": ("Calidad del servicio", SERVICIO_MFS),
        "propina": ("Propina sugerida (%)", PROPINA_MFS),
    }
    alias = {
        "calidad_producto": "producto",
        "calidad_servicio": "servicio",
        "propina_sugerida": "propina",
    }
    clave = alias.get(universe_key, universe_key)
    if clave not in definiciones:
        raise ValueError(
            "universe_key debe ser 'producto', 'servicio' o 'propina'."
        )

    nombre_universo, mfs = definiciones[clave]
    etiquetas = list(mfs)
    set_a = etiquetas[0] if set_a is None else set_a
    set_b = etiquetas[-1] if set_b is None else set_b

    for etiqueta in (set_a, set_b):
        if etiqueta not in mfs:
            disponibles = ", ".join(mfs)
            raise ValueError(
                f"El conjunto '{etiqueta}' no existe en el universo "
                f"'{clave}'. Disponibles: {disponibles}."
            )

    universo = universos[clave]
    tipo_a, params_a = mfs[set_a]
    tipo_b, params_b = mfs[set_b]
    mu_a = _membership_values(universo, tipo_a, params_a)
    mu_b = _membership_values(universo, tipo_b, params_b)

    union = np.fmax(mu_a, mu_b)
    interseccion = np.fmin(mu_a, mu_b)
    complemento = 1.0 - mu_a

    color_a = CAFE_ESPRESSO
    color_b = CAFE_LATTE
    color_union = CAFE_MATCHA
    color_intersection = CAFE_BROWN

    fig, axes = plt.subplots(2, 2, figsize=(11, 7.5))
    ax_base, ax_union, ax_interseccion, ax_complemento = axes.ravel()

    ax_base.plot(universo, mu_a, color=color_a, linewidth=2,
                 label=f"A: {set_a}")
    ax_base.fill_between(universo, mu_a, color=color_a, alpha=0.15)
    ax_base.plot(universo, mu_b, color=color_b, linewidth=2,
                 label=f"B: {set_b}")
    ax_base.fill_between(universo, mu_b, color=color_b, alpha=0.15)
    ax_base.set_title(
        f"Conjuntos base · {nombre_universo}", fontweight="bold"
    )

    ax_union.plot(universo, union, color=color_union, linewidth=2,
                  label="A ∪ B = max(μA, μB)")
    ax_union.fill_between(universo, union, color=color_union, alpha=0.20)
    ax_union.set_title("Unión (máximo)", fontweight="bold")

    ax_interseccion.plot(universo, interseccion, color=color_intersection,
                         linewidth=2, label="A ∩ B = min(μA, μB)")
    ax_interseccion.fill_between(universo, interseccion,
                                 color=color_intersection, alpha=0.20)
    ax_interseccion.set_title("Intersección (mínimo)", fontweight="bold")

    ax_complemento.plot(universo, complemento, color=color_a, linewidth=2,
                        linestyle="--", label="¬A = 1 − μA")
    ax_complemento.fill_between(universo, complemento, color=color_a,
                                alpha=0.15)
    ax_complemento.set_title("Complemento de A", fontweight="bold")

    for ax in axes.ravel():
        ax.set_xlabel("Valor")
        ax.set_ylabel("Grado de membresía")
        ax.set_ylim(-0.05, 1.05)
        ax.legend(loc="upper right")

    _style_cafe_figure(fig, axes)
    fig.suptitle(
        f"Operaciones difusas sobre {nombre_universo}",
        fontweight="bold",
        color=CAFE_ESPRESSO,
    )
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    return fig


def get_fuzzy_relation_matrix(rule_index=0, resolution=21):
    """Calcula la matriz de relación difusa R: X x Y -> [0, 1].

    La relación se construye con la implicación de Mamdani
    ``R[x, y] = min(mu_A(x), mu_B(y))``, donde ``A`` es el conjunto
    antecedente de la calidad del producto y ``B`` el de la calidad del
    servicio para la regla solicitada.

    Args:
        rule_index: Índice de la regla (0-8) en el orden de ``RULES``.
        resolution: Número de puntos por eje de la malla (mínimo 2).

    Returns:
        tuple: ``(X_mesh, Y_mesh, R_matrix, rule_name_str)`` con las mallas
        de calidad del producto (X) y del servicio (Y), la matriz de relación
        y el nombre legible de la regla, por ejemplo
        ``"IF Producto es Mala AND Servicio es Malo"``.
    """
    indice = _validate_rule_index(rule_index)
    if isinstance(resolution, bool) or not isinstance(
        resolution, (int, np.integer)
    ):
        raise ValueError("resolution debe ser un entero mayor o igual a 2.")
    resolucion = int(resolution)
    if resolucion < 2:
        raise ValueError("resolution debe ser un entero mayor o igual a 2.")

    etiqueta_producto, etiqueta_servicio = _get_rule_definitions()[indice]
    puntos = np.linspace(0.0, 10.0, resolucion)
    X_mesh, Y_mesh = np.meshgrid(puntos, puntos, indexing="xy")

    tipo_producto, params_producto = PRODUCTO_MFS[etiqueta_producto]
    tipo_servicio, params_servicio = SERVICIO_MFS[etiqueta_servicio]
    mu_producto = _membership_values(
        X_mesh.ravel(), tipo_producto, params_producto
    ).reshape(X_mesh.shape)
    mu_servicio = _membership_values(
        Y_mesh.ravel(), tipo_servicio, params_servicio
    ).reshape(Y_mesh.shape)
    matriz_r = np.fmin(mu_producto, mu_servicio)

    nombre_regla = (
        f"IF Producto es {etiqueta_producto} "
        f"AND Servicio es {etiqueta_servicio}"
    )
    return X_mesh, Y_mesh, matriz_r, nombre_regla


def plot_fuzzy_relation_heatmap(rule_index=0):
    """Grafica la matriz de relación difusa de una regla como mapa de calor.

    Args:
        rule_index: Índice de la regla (0-8).

    Returns:
        matplotlib.figure.Figure: Figura con la matriz R y su barra de
        colores titulada "Grado de pertenencia R(x,y)".
    """
    X_mesh, Y_mesh, matriz_r, nombre_regla = get_fuzzy_relation_matrix(
        rule_index=rule_index
    )

    fig, ax = plt.subplots(figsize=(7.5, 5.8))
    imagen = ax.imshow(
        matriz_r,
        cmap=CAFE_CMAP,
        origin="lower",
        aspect="auto",
        vmin=0.0,
        vmax=1.0,
        extent=[
            float(X_mesh.min()),
            float(X_mesh.max()),
            float(Y_mesh.min()),
            float(Y_mesh.max()),
        ],
    )
    barra = fig.colorbar(imagen, ax=ax)
    barra.set_label(
        "Grado de pertenencia R(x,y)", color=CAFE_ESPRESSO_SOFT
    )
    barra.ax.tick_params(colors=CAFE_ESPRESSO)
    barra.outline.set_edgecolor(CAFE_GRID)

    ax.set_xlabel("Calidad del producto (X)")
    ax.set_ylabel("Calidad del servicio (Y)")
    ax.set_title(
        f"Relación Difusa: {nombre_regla}",
        fontweight="bold",
        fontsize=11,
    )
    _style_cafe_figure(fig, [ax], grid=False)
    fig.tight_layout()
    return fig


def plot_mamdani_vs_sugeno(mamdani_result, sugeno_result):
    """Compara en barras la salida Mamdani con la de Sugeno (TSK).

    Args:
        mamdani_result: Valor o colección de propinas Mamdani. Si es una
            colección se compara su promedio.
        sugeno_result: Valor o colección de propinas Sugeno.

    Returns:
        matplotlib.figure.Figure: Figura de barras con la comparación.
    """
    valores_mamdani = np.asarray(mamdani_result, dtype=float).ravel()
    valores_sugeno = np.asarray(sugeno_result, dtype=float).ravel()

    if valores_mamdani.size == 0 or valores_sugeno.size == 0:
        raise ValueError("Ambos resultados deben contener al menos un valor.")
    if not np.all(np.isfinite(valores_mamdani)):
        raise ValueError("El resultado Mamdani contiene valores inválidos.")
    if not np.all(np.isfinite(valores_sugeno)):
        raise ValueError("El resultado Sugeno contiene valores inválidos.")

    mamdani = float(np.mean(valores_mamdani))
    sugeno = float(np.mean(valores_sugeno))

    fig, ax = plt.subplots(figsize=(7.5, 4.8))
    etiquetas = ["Mamdani (Max-Min)", "Sugeno (TSK)"]
    barras = ax.bar(
        etiquetas,
        [mamdani, sugeno],
        color=[CAFE_MATCHA, CAFE_LATTE],
        width=0.55,
        edgecolor="white",
    )

    for barra, valor in zip(barras, (mamdani, sugeno)):
        ax.text(
            barra.get_x() + barra.get_width() / 2,
            barra.get_height(),
            f"{valor:.2f} %",
            ha="center",
            va="bottom",
            fontweight="bold",
            color=CAFE_ESPRESSO,
        )

    ax.set_ylabel("Propina sugerida (%)")
    ax.set_title(
        "Comparación: Mamdani vs Sugeno (TSK)",
        fontweight="bold",
    )
    limite = max(25.0, mamdani, sugeno)
    ax.set_ylim(0, limite * 1.12)
    ax.grid(True, axis="y", color=CAFE_GRID, alpha=0.32)
    if valores_mamdani.size > 1 or valores_sugeno.size > 1:
        ax.set_xlabel("Promedio de los valores recibidos")
    _style_cafe_figure(fig, [ax])
    fig.tight_layout()
    return fig

