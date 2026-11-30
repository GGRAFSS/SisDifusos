"""Agrupamiento difuso (Fuzzy C-Means) para tickets de la cafetería.

Este módulo cubre la Unidad 5 del temario de Sistemas Difusos. Utiliza las
variables ``Calidad_Producto`` y ``Calidad_Servicio`` para agrupar los tickets
y generar gráficas que apoyan la interpretación de los clústeres.

Es independiente de la interfaz web para poder probarlo por separado y
reutilizarlo en la generación de reportes.
"""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import skfuzzy as fuzz

# Paleta alineada con la interfaz de la cafetería.
CLUSTER_COLORS = (
    "#4CAF50",
    "#D4A373",
    "#8D6E63",
    "#2E7D32",
    "#C68B59",
    "#3E2723",
)

FEATURES = ["Calidad_Producto", "Calidad_Servicio"]

FCM_SEED = 42
BACKGROUND_COLOR = "#FDFBF7"
AXES_BACKGROUND = "#FFFDF9"
TEXT_COLOR = "#3E2723"
GRID_COLOR = "#D7C8B8"
LATTE_COLOR = "#D4A373"


def _extract_features(df):
    """Devuelve las variables de agrupamiento como un arreglo 2 x n.

    Raises:
        TypeError: Si ``df`` no es un DataFrame.
        ValueError: Si faltan columnas o hay valores no numéricos/infinitos.
    """
    if not isinstance(df, pd.DataFrame):
        raise TypeError("Se esperaba un pandas.DataFrame.")

    faltantes = [columna for columna in FEATURES if columna not in df.columns]
    if faltantes:
        raise ValueError(
            "El DataFrame debe incluir las columnas: "
            + ", ".join(faltantes)
            + "."
        )

    data = df[FEATURES].to_numpy(dtype=float).T
    if not np.isfinite(data).all():
        raise ValueError(
            "Las columnas de calidad deben contener solo valores numéricos "
            "finitos."
        )
    return data


def _cluster_color(index):
    """Devuelve un color de la paleta, ciclando si hay más de seis clústeres."""
    return CLUSTER_COLORS[index % len(CLUSTER_COLORS)]


def _style_axes(fig, ax):
    """Aplica la paleta de la cafetería a una figura de Matplotlib."""
    fig.patch.set_facecolor(BACKGROUND_COLOR)
    ax.set_facecolor(AXES_BACKGROUND)
    ax.tick_params(colors=TEXT_COLOR)
    ax.xaxis.label.set_color(TEXT_COLOR)
    ax.yaxis.label.set_color(TEXT_COLOR)
    ax.title.set_color(TEXT_COLOR)
    for spine in ax.spines.values():
        spine.set_color(GRID_COLOR)


def _validate_parameters(n_clusters, m):
    """Valida y normaliza los parámetros de Fuzzy C-Means."""
    if isinstance(n_clusters, bool) or not isinstance(
        n_clusters, (int, np.integer)
    ):
        raise ValueError("n_clusters debe ser un entero mayor o igual a 2.")
    n_clusters = int(n_clusters)
    if n_clusters < 2:
        raise ValueError("n_clusters debe ser un entero mayor o igual a 2.")

    try:
        m = float(m)
    except (TypeError, ValueError) as exc:
        raise ValueError("m debe ser un número mayor que 1.") from exc
    if not np.isfinite(m) or m <= 1.0:
        raise ValueError("m debe ser un número finito mayor que 1.")

    return n_clusters, m


def apply_fcm(df, n_clusters=3, m=2.0):
    """Aplica Fuzzy C-Means a los tickets y genera la gráfica de dispersión.

    Args:
        df: DataFrame con ``Calidad_Producto`` y ``Calidad_Servicio``.
        n_clusters: Número de clústeres difusos (por defecto 3).
        m: Exponente de difusificación (por defecto 2.0).

    Returns:
        tuple: ``(figura, df_con_clusters, fpc)``. Si no hay suficientes
        filas, devuelve ``(None, None, "Datos insuficientes para FCM")``.

    Raises:
        TypeError: Si ``df`` no es un DataFrame.
        ValueError: Si los parámetros o las columnas no son válidos.
    """
    n_clusters, m = _validate_parameters(n_clusters, m)

    if df is None:
        return None, None, "Datos insuficientes para FCM"
    if not isinstance(df, pd.DataFrame):
        raise TypeError("Se esperaba un pandas.DataFrame.")
    if len(df) < n_clusters:
        return None, None, "Datos insuficientes para FCM"

    data = _extract_features(df)

    cntr, u, _u0, _d, _jm, _p, fpc = fuzz.cluster.cmeans(
        data,
        c=n_clusters,
        m=m,
        error=0.005,
        maxiter=1000,
        init=None,
        seed=FCM_SEED,
    )

    etiquetas = np.argmax(u, axis=0)

    df_con_clusters = df.copy()
    df_con_clusters["Cluster_Asignado"] = etiquetas.astype(int)

    fig, ax = plt.subplots(figsize=(8.4, 6.2))
    _style_axes(fig, ax)

    for i in range(n_clusters):
        mascara = etiquetas == i
        ax.scatter(
            data[0, mascara],
            data[1, mascara],
            color=_cluster_color(i),
            label=f"Clúster {i}",
            alpha=0.72,
            edgecolors="white",
            linewidths=0.45,
            s=48,
        )

    ax.scatter(
        cntr[:, 0],
        cntr[:, 1],
        marker="X",
        s=260,
        facecolors=TEXT_COLOR,
        edgecolors="white",
        linewidths=1.8,
        zorder=5,
        label="Centroides",
    )

    for i, (x, y) in enumerate(cntr):
        ax.annotate(
            f"C{i}",
            (x, y),
            textcoords="offset points",
            xytext=(0, 14),
            ha="center",
            fontsize=9,
            fontweight="bold",
            color=TEXT_COLOR,
            bbox=dict(
                boxstyle="round,pad=0.22",
                facecolor="white",
                edgecolor=_cluster_color(i),
                alpha=0.9,
            ),
        )

    ax.set_title(
        f"Fuzzy C-Means · {n_clusters} clústeres · FPC = {fpc:.3f}",
        fontweight="bold",
        pad=12,
    )
    ax.set_xlabel("Calidad del producto (0-10)")
    ax.set_ylabel("Calidad del servicio (0-10)")
    ax.set_xlim(-0.4, 10.4)
    ax.set_ylim(-0.4, 10.4)
    ax.grid(True, alpha=0.28, color=GRID_COLOR, linestyle="--", linewidth=0.7)
    ax.legend(
        loc="best",
        frameon=True,
        facecolor="white",
        edgecolor=GRID_COLOR,
        fontsize=9,
    )
    fig.tight_layout()

    return fig, df_con_clusters, float(fpc)


def plot_fpc_vs_clusters(df, max_clusters=6):
    """Grafica el FPC para distintos números de clústeres.

    Prueba valores de ``c`` desde 2 hasta ``max_clusters`` (o hasta la
    cantidad de filas disponibles, si es menor) y marca con un punto dorado
    el valor de ``c`` que produce el mayor coeficiente de partición difusa.

    Args:
        df: DataFrame con ``Calidad_Producto`` y ``Calidad_Servicio``.
        max_clusters: Número máximo de clústeres a probar.

    Returns:
        matplotlib.figure.Figure: Figura con la gráfica de FPC contra ``c``.

    Raises:
        ValueError: Si ``max_clusters`` no es un entero mayor o igual a 2.
    """
    if isinstance(max_clusters, bool) or not isinstance(
        max_clusters, (int, np.integer)
    ):
        raise ValueError("max_clusters debe ser un entero mayor o igual a 2.")
    max_clusters = int(max_clusters)
    if max_clusters < 2:
        raise ValueError("max_clusters debe ser un entero mayor o igual a 2.")

    fig, ax = plt.subplots(figsize=(7.6, 4.8))
    _style_axes(fig, ax)

    n_muestras = 0 if df is None else len(df)
    limite_superior = min(max_clusters, n_muestras)

    if limite_superior < 2:
        ax.text(
            0.5,
            0.5,
            "Datos insuficientes para calcular FPC",
            ha="center",
            va="center",
            transform=ax.transAxes,
            fontsize=12,
            color=TEXT_COLOR,
        )
        ax.set_xticks([])
        ax.set_yticks([])
        ax.set_title("FPC vs. número de clústeres", fontweight="bold")
        ax.set_xlabel("Número de clústeres (c)")
        ax.set_ylabel("Coeficiente de partición difusa (FPC)")
        fig.tight_layout()
        return fig

    data = _extract_features(df)
    valores_c = list(range(2, limite_superior + 1))
    fpc_valores = []

    for c in valores_c:
        _cntr, _u, _u0, _d, _jm, _p, fpc = fuzz.cluster.cmeans(
            data,
            c=c,
            m=2.0,
            error=0.005,
            maxiter=1000,
            init=None,
            seed=FCM_SEED,
        )
        fpc_valores.append(float(fpc))

    ax.plot(
        valores_c,
        fpc_valores,
        marker="o",
        color="#4CAF50",
        linewidth=2.2,
        markersize=7,
        label="FPC",
    )

    mejor_indice = int(np.argmax(fpc_valores))
    mejor_c = valores_c[mejor_indice]
    mejor_fpc = fpc_valores[mejor_indice]

    ax.scatter(
        [mejor_c],
        [mejor_fpc],
        s=170,
        color=LATTE_COLOR,
        edgecolors=TEXT_COLOR,
        linewidths=1.4,
        zorder=5,
        label=f"Mayor FPC (c={mejor_c})",
    )
    ax.annotate(
        f"{mejor_fpc:.3f}",
        (mejor_c, mejor_fpc),
        textcoords="offset points",
        xytext=(8, 8),
        fontsize=9,
        color=TEXT_COLOR,
        fontweight="bold",
    )

    ax.set_title(
        "Coeficiente de partición difusa (FPC) vs. número de clústeres",
        fontweight="bold",
        pad=12,
    )
    ax.set_xlabel("Número de clústeres (c)")
    ax.set_ylabel("Coeficiente de partición difusa (FPC)")
    ax.set_xticks(valores_c)
    ax.set_ylim(0, 1.05)
    ax.grid(True, alpha=0.28, color=GRID_COLOR, linestyle="--", linewidth=0.7)
    ax.legend(
        loc="best",
        frameon=True,
        facecolor="white",
        edgecolor=GRID_COLOR,
        fontsize=9,
    )
    fig.tight_layout()

    return fig


def get_cluster_summary(df_con_clusters):
    """Resume los tickets agrupados por clúster.

    Args:
        df_con_clusters: DataFrame que incluye la columna
            ``Cluster_Asignado``.

    Returns:
        pandas.DataFrame: Resumen con la cantidad de tickets y los promedios
        de calidad del producto, calidad del servicio y, si existe,
        ``Propina_Mamdani``.

    Raises:
        TypeError: Si ``df_con_clusters`` no es un DataFrame.
        ValueError: Si faltan las columnas necesarias.
    """
    if not isinstance(df_con_clusters, pd.DataFrame):
        raise TypeError("Se esperaba un pandas.DataFrame.")

    requeridas = ["Cluster_Asignado", *FEATURES]
    faltantes = [
        columna
        for columna in requeridas
        if columna not in df_con_clusters.columns
    ]
    if faltantes:
        raise ValueError(
            "El DataFrame debe incluir las columnas: "
            + ", ".join(faltantes)
            + "."
        )

    columnas = [
        "Cluster_Asignado",
        "Cantidad_Tickets",
        "Promedio_Calidad_Producto",
        "Promedio_Calidad_Servicio",
    ]
    if "Propina_Mamdani" in df_con_clusters.columns:
        columnas.append("Promedio_Propina_Mamdani")

    if df_con_clusters.empty:
        return pd.DataFrame(columns=columnas)

    agregaciones = {
        "Cantidad_Tickets": ("Calidad_Producto", "size"),
        "Promedio_Calidad_Producto": ("Calidad_Producto", "mean"),
        "Promedio_Calidad_Servicio": ("Calidad_Servicio", "mean"),
    }

    if "Propina_Mamdani" in df_con_clusters.columns:
        agregaciones["Promedio_Propina_Mamdani"] = (
            "Propina_Mamdani",
            "mean",
        )

    resumen = (
        df_con_clusters.groupby("Cluster_Asignado", dropna=False)
        .agg(**agregaciones)
        .reset_index()
        .sort_values("Cluster_Asignado")
        .reset_index(drop=True)
    )
    resumen["Cantidad_Tickets"] = resumen["Cantidad_Tickets"].astype(int)

    return resumen

