"""Gestión y persistencia de tickets de la cafetería.

Supabase es el almacenamiento principal, en la tabla ``tickets_cafeteria``.
Cuando no hay credenciales o la conexión falla, el módulo usa
``data/tickets_cafeteria.csv`` como respaldo para permitir el desarrollo local
sin interrumpir la aplicación.

El esquema remoto esperado es::

    CREATE TABLE IF NOT EXISTS public.tickets_cafeteria (
        id_ticket             TEXT PRIMARY KEY,
        calidad_producto      DOUBLE PRECISION NOT NULL DEFAULT 0,
        calidad_servicio      DOUBLE PRECISION NOT NULL DEFAULT 0,
        propina_mamdani       DOUBLE PRECISION NOT NULL DEFAULT 0,
        propina_maxproduct    DOUBLE PRECISION NOT NULL DEFAULT 0,
        propina_real_simulada DOUBLE PRECISION NOT NULL DEFAULT 0
    );

La constante ``TABLE_DDL`` contiene ese mismo script por si se necesita
crear la tabla desde el editor SQL de Supabase.
"""

import logging
import math
import os
import random

import numpy as np
import pandas as pd
import streamlit as st
from supabase import create_client, Client

TABLE_NAME = "tickets_cafeteria"

COLUMNS = [
    "ID_Ticket",
    "Calidad_Producto",
    "Calidad_Servicio",
    "Propina_Mamdani",
    "Propina_MaxProduct",
    "Propina_Real_Simulada",
]

TO_DB = {
    "ID_Ticket": "id_ticket",
    "Calidad_Producto": "calidad_producto",
    "Calidad_Servicio": "calidad_servicio",
    "Propina_Mamdani": "propina_mamdani",
    "Propina_MaxProduct": "propina_maxproduct",
    "Propina_Real_Simulada": "propina_real_simulada",
}
FROM_DB = {v: k for k, v in TO_DB.items()}

NUMERIC_COLUMNS = [
    "Calidad_Producto",
    "Calidad_Servicio",
    "Propina_Mamdani",
    "Propina_MaxProduct",
    "Propina_Real_Simulada",
]
TEXT_COLUMNS = ["ID_Ticket"]

TABLE_DDL = """
CREATE TABLE IF NOT EXISTS public.tickets_cafeteria (
    id_ticket             TEXT PRIMARY KEY,
    calidad_producto      DOUBLE PRECISION NOT NULL DEFAULT 0,
    calidad_servicio      DOUBLE PRECISION NOT NULL DEFAULT 0,
    propina_mamdani       DOUBLE PRECISION NOT NULL DEFAULT 0,
    propina_maxproduct    DOUBLE PRECISION NOT NULL DEFAULT 0,
    propina_real_simulada DOUBLE PRECISION NOT NULL DEFAULT 0
);
"""

# Tamaños conservadores para evitar payloads demasiado grandes en Supabase.
SUPABASE_BATCH_SIZE = 500
SUPABASE_PAGE_SIZE = 1000

# Límites de gestión de la base de datos.
MAX_REGISTROS = 5000
NORMALIZAR_MIN = 1
NORMALIZAR_MAX = 5000

# Escala de la propina simulada: 2.5 puntos porcentuales por cada punto de
# calidad promedio (calidades de 0 a 10 -> propinas de 0 % a 25 %).
FACTOR_PROPINA = 2.5

logger = logging.getLogger(__name__)

# Rutas absolutas calculadas desde la ubicación del módulo, para que funcionen
# sin importar el directorio desde el que se ejecute Streamlit.
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
DATA_FILE = os.path.join(DATA_DIR, "tickets_cafeteria.csv")


def generar_datos_sinteticos(n: int = 1000) -> pd.DataFrame:
    """Genera ``n`` tickets de cafetería con calidades aleatorias.

    Las calidades del producto y del servicio se sortean de forma
    independiente en la escala 0-10. La propina real simulada se obtiene con
    el promedio de ambas calidades multiplicado por ``FACTOR_PROPINA``::

        Propina_Real_Simulada = ((Calidad_Producto + Calidad_Servicio) / 2) * 2.5

    Args:
        n: Cantidad de tickets a generar (1000 por omisión).

    Returns:
        pandas.DataFrame: DataFrame con las columnas de ``COLUMNS`` en el
        orden exacto. Las columnas ``Propina_Mamdani`` y
        ``Propina_MaxProduct`` quedan inicializadas en ``0.0`` porque se
        calculan después con los motores difusos. ``Propina_Real_Simulada``
        queda expresada como porcentaje entre 0 y 25.
    """
    n = int(n)
    if n <= 0:
        return pd.DataFrame(columns=COLUMNS)

    registros = []
    for i in range(1, n + 1):
        registros.append(
            {
                "ID_Ticket": f"TICKET-{i:05d}",
                "Calidad_Producto": round(random.uniform(0.0, 10.0), 2),
                "Calidad_Servicio": round(random.uniform(0.0, 10.0), 2),
            }
        )

    df = pd.DataFrame(registros)
    df["Propina_Real_Simulada"] = (
        (df["Calidad_Producto"] + df["Calidad_Servicio"])
        / 2.0
        * FACTOR_PROPINA
    ).round(2)
    df["Propina_Mamdani"] = np.zeros(n, dtype=float)
    df["Propina_MaxProduct"] = np.zeros(n, dtype=float)
    return df[COLUMNS]


def _get_secret(name: str) -> str | None:
    """Lee un secreto desde Streamlit o desde una variable de entorno."""
    value = None
    try:
        value = st.secrets[name]
    except Exception:
        value = None

    if not value:
        value = os.getenv(name)
    return str(value).strip() if value else None


def _get_supabase_client() -> Client | None:
    """Crea el cliente de Supabase, o devuelve ``None`` sin credenciales."""
    url = _get_secret("SUPABASE_URL")
    key = _get_secret("SUPABASE_KEY") or _get_secret("SUPABASE_ANON_KEY")
    if not url or not key:
        return None
    return create_client(url, key)


def _normalize_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Garantiza el esquema, los tipos y el orden de columnas de la app."""
    if not isinstance(df, pd.DataFrame):
        raise TypeError("Se esperaba un pandas.DataFrame.")

    normalized = df.reindex(columns=COLUMNS).copy()
    for column in NUMERIC_COLUMNS:
        normalized[column] = pd.to_numeric(normalized[column], errors="coerce")
    for column in TEXT_COLUMNS:
        normalized[column] = (
            normalized[column].fillna("").astype(str).str.strip()
        )
    return normalized.reset_index(drop=True)


def _df_to_db_records(df: pd.DataFrame) -> list[dict]:
    """Convierte un DataFrame de la app a filas con columnas de Supabase."""
    normalized = _normalize_dataframe(df)
    normalized = normalized[normalized["ID_Ticket"].ne("")]
    normalized = normalized.drop_duplicates(subset=["ID_Ticket"], keep="last")

    records = []
    for row in normalized.to_dict(orient="records"):
        record = {}
        for column in COLUMNS:
            if column in TEXT_COLUMNS:
                record[TO_DB[column]] = str(row[column])
                continue

            value = row[column]
            if pd.isna(value):
                value = 0.0
            else:
                value = float(value)
                if not math.isfinite(value):
                    value = 0.0
            record[TO_DB[column]] = value
        records.append(record)
    return records


def _db_rows_to_df(rows: list[dict]) -> pd.DataFrame:
    """Convierte filas de Supabase al esquema esperado por la aplicación."""
    if not rows:
        return pd.DataFrame(columns=COLUMNS)

    df = pd.DataFrame(rows)
    df = df.rename(columns=FROM_DB)
    return _normalize_dataframe(df)


def _fetch_supabase_rows(client: Client) -> list[dict]:
    """Obtiene todos los tickets de Supabase, paginando de 1000 en 1000."""
    rows = []
    start = 0
    while True:
        response = (
            client.table(TABLE_NAME)
            .select("*")
            .order("id_ticket")
            .range(start, start + SUPABASE_PAGE_SIZE - 1)
            .execute()
        )
        page = list(response.data or [])
        rows.extend(page)
        if len(page) < SUPABASE_PAGE_SIZE:
            break
        start += SUPABASE_PAGE_SIZE
    return rows


def _upsert_supabase(client: Client, df: pd.DataFrame) -> None:
    """Inserta o actualiza los tickets en Supabase por lotes."""
    records = _df_to_db_records(df)
    if not records:
        return

    batch_count = math.ceil(len(records) / SUPABASE_BATCH_SIZE)
    for index in range(batch_count):
        batch = records[
            index * SUPABASE_BATCH_SIZE : (index + 1) * SUPABASE_BATCH_SIZE
        ]
        (
            client.table(TABLE_NAME)
            .upsert(batch, on_conflict="id_ticket")
            .execute()
        )


def _read_csv() -> pd.DataFrame:
    """Lee el respaldo local sin modificar el esquema."""
    return pd.read_csv(DATA_FILE, encoding="utf-8")


def _write_csv(df: pd.DataFrame) -> None:
    """Escribe el respaldo local, creando ``data`` si es necesario."""
    os.makedirs(DATA_DIR, exist_ok=True)
    df.to_csv(DATA_FILE, index=False, encoding="utf-8")


def load_data() -> tuple[pd.DataFrame, str | None]:
    """Carga los tickets desde Supabase y usa el CSV como respaldo.

    Si Supabase está configurado pero la tabla está vacía, se intenta sembrar
    con el CSV local. Si tampoco existe (o está vacío), se generan y guardan
    1000 tickets sintéticos. Si Supabase no está disponible, se lee
    ``data/tickets_cafeteria.csv``.

    Returns:
        Tupla ``(df, error)``. Si todo va bien, ``error`` es ``None``. Si
        fallan tanto Supabase como el respaldo local, ``df`` es un DataFrame
        vacío con las columnas de ``COLUMNS`` y ``error`` describe la causa.
    """
    client = None
    remote_error = None

    try:
        client = _get_supabase_client()
        if client is not None:
            rows = _fetch_supabase_rows(client)
            if rows:
                df = _db_rows_to_df(rows)
                try:
                    _write_csv(df)
                except Exception as exc:
                    logger.warning(
                        "No se pudo actualizar el respaldo CSV: %s", exc
                    )
                return df, None
    except Exception as exc:
        remote_error = exc
        client = None
        logger.warning("No se pudo leer Supabase; se usará el CSV: %s", exc)

    try:
        df = None
        if os.path.exists(DATA_FILE) and os.path.getsize(DATA_FILE) > 0:
            try:
                df = _normalize_dataframe(_read_csv())
            except Exception as exc:
                logger.warning(
                    "No se pudo leer el respaldo CSV; se regenerará: %s", exc
                )

        if df is None or df.empty:
            df = generar_datos_sinteticos()
            _write_csv(df)

        # Si la consulta remota fue válida pero la tabla estaba vacía, se
        # intenta sembrarla con los datos locales.
        if client is not None:
            try:
                _upsert_supabase(client, df)
                try:
                    _write_csv(df)
                except Exception as exc:
                    logger.warning(
                        "No se pudo actualizar el respaldo CSV: %s", exc
                    )
            except Exception as exc:
                logger.warning(
                    "No se pudo sembrar Supabase; se conserva el CSV: %s", exc
                )

        return df, None
    except Exception as exc:
        detail = str(exc)
        if remote_error is not None:
            detail = f"{detail} | Supabase: {remote_error}"
        return pd.DataFrame(columns=COLUMNS), detail


def save_data(df: pd.DataFrame) -> None:
    """Guarda los tickets en Supabase y mantiene un espejo en CSV.

    Si no hay credenciales o Supabase falla, la escritura se realiza en
    ``data/tickets_cafeteria.csv``. Si el respaldo local tampoco puede
    escribirse, se propaga la excepción para que la interfaz pueda informarla.
    """
    normalized = _normalize_dataframe(df)
    client = None
    remote_error = None

    try:
        client = _get_supabase_client()
    except Exception as exc:
        remote_error = exc
        logger.warning("No se pudo crear el cliente de Supabase: %s", exc)

    if client is not None:
        try:
            _upsert_supabase(client, normalized)
        except Exception as exc:
            remote_error = exc
            logger.warning(
                "No se pudo guardar en Supabase; se usará el CSV: %s", exc
            )

    if client is None or remote_error is not None:
        try:
            _write_csv(normalized)
        except Exception as exc:
            if remote_error is not None:
                raise RuntimeError(
                    f"Supabase: {remote_error} | CSV: {exc}"
                ) from exc
            raise
        return

    # El guardado remoto fue exitoso; el espejo local es best-effort para no
    # convertir un fallo de disco en un fallo de persistencia en la nube.
    try:
        _write_csv(normalized)
    except Exception as exc:
        logger.warning("No se pudo actualizar el respaldo CSV: %s", exc)


def _ticket_number(ticket_id) -> int | None:
    """Extrae la parte numérica final de un identificador de ticket."""
    if ticket_id is None:
        return None
    text = str(ticket_id).strip()
    if not text:
        return None
    suffix = text.rsplit("-", 1)[-1]
    return int(suffix) if suffix.isdigit() else None


def _load_backup() -> pd.DataFrame | None:
    """Lee el CSV local normalizado; ``None`` si no existe o está vacío."""
    if not os.path.exists(DATA_FILE) or os.path.getsize(DATA_FILE) == 0:
        return None
    return _normalize_dataframe(_read_csv())


def _merge_into_backup(
    df_nuevo: pd.DataFrame,
    client: Client | None = None,
) -> None:
    """Inserta o actualiza filas en el respaldo CSV sin perder las existentes."""
    nuevo = _normalize_dataframe(df_nuevo)
    nuevo = nuevo[nuevo["ID_Ticket"].ne("")]

    base = _load_backup()
    if base is None and client is not None:
        # Si el espejo local no existe, se reconstruye desde Supabase.
        try:
            base = _db_rows_to_df(_fetch_supabase_rows(client))
        except Exception as exc:
            logger.warning(
                "No se pudo reconstruir el respaldo desde Supabase: %s", exc
            )
    if base is None:
        base = pd.DataFrame(columns=COLUMNS)

    combinado = pd.concat([base, nuevo], ignore_index=True)
    combinado = _normalize_dataframe(combinado)
    combinado = combinado[combinado["ID_Ticket"].ne("")]
    combinado = combinado.drop_duplicates(
        subset=["ID_Ticket"], keep="last"
    )
    combinado = combinado.sort_values(
        "ID_Ticket", kind="stable"
    ).reset_index(drop=True)
    _write_csv(combinado)


def _delete_supabase_ids(client: Client, ids: list[str]) -> None:
    """Elimina identificadores en lotes usando el filtro ``in_``."""
    for start in range(0, len(ids), SUPABASE_BATCH_SIZE):
        chunk = ids[start : start + SUPABASE_BATCH_SIZE]
        if chunk:
            (
                client.table(TABLE_NAME)
                .delete()
                .in_("id_ticket", chunk)
                .execute()
            )


def count_records() -> int:
    """Cuenta las filas de Supabase; devuelve ``-1`` si no puede hacerlo."""
    try:
        client = _get_supabase_client()
        if client is None:
            return -1
        response = (
            client.table(TABLE_NAME)
            .select("id_ticket", count="exact")
            .limit(1)
            .execute()
        )
        count = getattr(response, "count", None)
        if count is not None:
            return int(count)
        return len(_fetch_supabase_rows(client))
    except Exception as exc:
        logger.warning("No se pudo contar los registros de Supabase: %s", exc)
        return -1


def next_id(df) -> str:
    """Genera el siguiente identificador consecutivo ``TICKET-XXXXX``."""
    if (
        not isinstance(df, pd.DataFrame)
        or df.empty
        or "ID_Ticket" not in df.columns
    ):
        return "TICKET-00001"

    numeros = [
        numero
        for numero in (
            _ticket_number(value) for value in df["ID_Ticket"].tolist()
        )
        if numero is not None
    ]
    return f"TICKET-{max(numeros, default=0) + 1:05d}"


def validate_record(record) -> list[str]:
    """Valida que las dos calidades del registro estén entre 0 y 10."""
    if not isinstance(record, dict):
        return ["El registro debe ser un diccionario."]

    errors = []
    for column in ("Calidad_Producto", "Calidad_Servicio"):
        value = record.get(column, record.get(TO_DB[column]))
        if value is None or (isinstance(value, str) and not value.strip()):
            errors.append(f"{column} es obligatorio.")
            continue
        try:
            number = float(value)
        except (TypeError, ValueError):
            errors.append(f"{column} debe ser numérico.")
            continue
        if not math.isfinite(number):
            errors.append(f"{column} debe ser un número finito.")
        elif number < 0 or number > 10:
            errors.append(f"{column} debe estar entre 0 y 10.")
    return errors


def _is_blank(value) -> bool:
    """Indica si un valor escalar está vacío o es nulo."""
    if value is None:
        return True
    try:
        if pd.isna(value):
            return True
    except (TypeError, ValueError):
        pass
    return not str(value).strip()


def _record_to_dataframe(record: dict, referencia=None) -> pd.DataFrame:
    """Convierte un registro de la interfaz al esquema completo de la app."""
    row = {
        column: record.get(column, record.get(TO_DB[column]))
        for column in COLUMNS
    }
    if _is_blank(row["ID_Ticket"]):
        row["ID_Ticket"] = next_id(referencia)

    frame = _normalize_dataframe(pd.DataFrame([row]))
    for column in ("Propina_Mamdani", "Propina_MaxProduct"):
        if pd.isna(frame.at[0, column]):
            frame.at[0, column] = 0.0

    if pd.isna(frame.at[0, "Propina_Real_Simulada"]):
        producto = frame.at[0, "Calidad_Producto"]
        servicio = frame.at[0, "Calidad_Servicio"]
        if pd.notna(producto) and pd.notna(servicio):
            frame.at[0, "Propina_Real_Simulada"] = round(
                (float(producto) + float(servicio)) / 2.0 * FACTOR_PROPINA,
                2,
            )
        else:
            frame.at[0, "Propina_Real_Simulada"] = 0.0
    return frame


def save_record(record) -> tuple[bool, str | None]:
    """Inserta un ticket en Supabase y actualiza el respaldo CSV.

    Si Supabase no está configurado o falla, se conserva el ticket en el
    respaldo local. La operación devuelve ``(ok, error)``.
    """
    errors = validate_record(record)
    if errors:
        return False, " ".join(errors)

    client = None
    remote_error = None
    try:
        client = _get_supabase_client()
    except Exception as exc:
        remote_error = exc
        logger.warning("No se pudo crear el cliente de Supabase: %s", exc)

    referencia = None
    if _is_blank(
        record.get("ID_Ticket", record.get(TO_DB["ID_Ticket"]))
    ):
        if client is not None:
            try:
                referencia = _db_rows_to_df(_fetch_supabase_rows(client))
            except Exception as exc:
                logger.warning(
                    "No se pudo consultar Supabase para generar el ID: %s",
                    exc,
                )
        if referencia is None:
            try:
                referencia = _load_backup()
            except Exception as exc:
                logger.warning("No se pudo leer el respaldo CSV: %s", exc)

    try:
        frame = _record_to_dataframe(record, referencia)
    except Exception as exc:
        return False, f"No se pudo preparar el ticket: {exc}"

    if frame.empty or frame.at[0, "ID_Ticket"] == "":
        return False, "El ticket no tiene un ID válido."

    if client is not None:
        try:
            _upsert_supabase(client, frame)
        except Exception as exc:
            remote_error = exc
            logger.warning(
                "No se pudo guardar el ticket en Supabase: %s", exc
            )
        else:
            try:
                _merge_into_backup(frame, client=client)
            except Exception as exc:
                # El ticket ya está en Supabase; el CSV es best-effort.
                logger.warning(
                    "No se pudo actualizar el respaldo CSV: %s", exc
                )
            return True, None

    try:
        _merge_into_backup(frame)
    except Exception as exc:
        if remote_error is not None:
            return False, f"Supabase: {remote_error} | CSV: {exc}"
        return False, f"No se pudo actualizar el respaldo CSV: {exc}"
    return True, None


def _prepare_bulk_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Normaliza y valida un lote antes de insertarlo."""
    if not isinstance(df, pd.DataFrame):
        raise TypeError("Se esperaba un pandas.DataFrame.")

    required = ["ID_Ticket", "Calidad_Producto", "Calidad_Servicio"]
    missing = [column for column in required if column not in df.columns]
    if missing:
        raise ValueError(
            "Faltan columnas obligatorias: " + ", ".join(missing) + "."
        )

    normalized = _normalize_dataframe(df)
    propina_real = (
        (
            normalized["Calidad_Producto"]
            + normalized["Calidad_Servicio"]
        )
        / 2.0
        * FACTOR_PROPINA
    ).round(2)
    normalized["Propina_Real_Simulada"] = normalized[
        "Propina_Real_Simulada"
    ].fillna(propina_real)
    for column in ("Propina_Mamdani", "Propina_MaxProduct"):
        normalized[column] = normalized[column].fillna(0.0)

    normalized = normalized[normalized["ID_Ticket"].ne("")]
    normalized = normalized.drop_duplicates(
        subset=["ID_Ticket"], keep="last"
    ).reset_index(drop=True)

    invalid = []
    for position, row in normalized.iterrows():
        row_errors = validate_record(row.to_dict())
        if row_errors:
            invalid.append(f"fila {position + 2}: {' '.join(row_errors)}")
    if invalid:
        detail = "; ".join(invalid[:5])
        if len(invalid) > 5:
            detail += f"; y {len(invalid) - 5} fila(s) más"
        raise ValueError("Hay registros inválidos: " + detail)

    if len(normalized) > MAX_REGISTROS:
        raise ValueError(
            f"Un lote no puede superar {MAX_REGISTROS:,} registros."
        )
    return normalized


def bulk_insert(
    df: pd.DataFrame,
) -> tuple[bool, str | None, int]:
    """Inserta un DataFrame en Supabase por lotes de 500 filas."""
    try:
        normalized = _prepare_bulk_dataframe(df)
    except (TypeError, ValueError) as exc:
        return False, str(exc), 0

    if normalized.empty:
        return True, None, 0

    client = None
    remote_error = None
    try:
        client = _get_supabase_client()
    except Exception as exc:
        remote_error = exc
        logger.warning("No se pudo crear el cliente de Supabase: %s", exc)

    if client is not None:
        try:
            _upsert_supabase(client, normalized)
        except Exception as exc:
            remote_error = exc
            logger.warning(
                "No se pudo insertar el lote en Supabase: %s", exc
            )
        else:
            try:
                _merge_into_backup(normalized, client=client)
            except Exception as exc:
                logger.warning(
                    "No se pudo actualizar el respaldo CSV: %s", exc
                )
            return True, None, len(normalized)

    try:
        _merge_into_backup(normalized)
    except Exception as exc:
        if remote_error is not None:
            return False, f"Supabase: {remote_error} | CSV: {exc}", 0
        return False, f"No se pudo actualizar el respaldo CSV: {exc}", 0
    return True, None, len(normalized)


def _load_management_dataset() -> tuple[pd.DataFrame, Client | None]:
    """Carga la base actual desde Supabase o desde el CSV local."""
    client = _get_supabase_client()
    if client is not None:
        return _db_rows_to_df(_fetch_supabase_rows(client)), client

    backup = _load_backup()
    if backup is None:
        backup = pd.DataFrame(columns=COLUMNS)
    return backup, None


def normalizar_a(
    n_objetivo,
) -> tuple[bool, str | None, int, int, int, int]:
    """Ajusta la base a exactamente ``n_objetivo`` registros.

    Si hay demasiados registros, conserva los primeros (los más antiguos) y
    elimina los más recientes mediante ``.in_("id_ticket", ids_borrar)``. Si
    faltan, genera tickets sintéticos con identificadores consecutivos.

    Returns:
        ``(ok, error, antes, despues, borrados, agregados)``.
    """
    if isinstance(n_objetivo, bool):
        return False, "El objetivo debe ser un número entero.", -1, -1, 0, 0
    try:
        objetivo = int(n_objetivo)
        if float(n_objetivo) != objetivo:
            raise ValueError
    except (TypeError, ValueError, OverflowError):
        return False, "El objetivo debe ser un número entero.", -1, -1, 0, 0

    if objetivo < NORMALIZAR_MIN or objetivo > NORMALIZAR_MAX:
        return (
            False,
            "El objetivo debe estar entre "
            f"{NORMALIZAR_MIN} y {NORMALIZAR_MAX} registros.",
            -1,
            -1,
            0,
            0,
        )

    try:
        actual, client = _load_management_dataset()
        actual = _normalize_dataframe(actual)
        actual = actual[actual["ID_Ticket"].ne("")]
        actual = actual.drop_duplicates(
            subset=["ID_Ticket"], keep="last"
        ).reset_index(drop=True)
    except Exception as exc:
        return (
            False,
            f"No se pudo leer la base actual: {exc}",
            -1,
            -1,
            0,
            0,
        )

    antes = len(actual)
    if antes == objetivo:
        return True, None, antes, antes, 0, 0

    if antes > objetivo:
        ordenado = actual.sort_values(
            "ID_Ticket", kind="stable"
        ).reset_index(drop=True)
        conservar = ordenado.iloc[:objetivo].copy().reset_index(drop=True)
        ids_borrar = ordenado.iloc[objetivo:]["ID_Ticket"].tolist()

        if client is not None:
            try:
                _delete_supabase_ids(
                    client, [str(value) for value in ids_borrar]
                )
            except Exception as exc:
                return (
                    False,
                    f"No se pudieron eliminar los registros sobrantes: {exc}",
                    antes,
                    antes,
                    0,
                    0,
                )

        try:
            _write_csv(conservar)
        except Exception as exc:
            if client is not None:
                logger.warning(
                    "Supabase se normalizó, pero el CSV no: %s", exc
                )
            else:
                return (
                    False,
                    f"No se pudo actualizar el respaldo CSV: {exc}",
                    antes,
                    antes,
                    0,
                    0,
                )

        return True, None, antes, len(conservar), len(ids_borrar), 0

    faltan = objetivo - antes
    try:
        sinteticos = generar_datos_sinteticos(faltan)
        siguiente = _ticket_number(next_id(actual)) or 1
        sinteticos["ID_Ticket"] = [
            f"TICKET-{siguiente + index:05d}"
            for index in range(faltan)
        ]
        combinado = pd.concat(
            [actual, sinteticos], ignore_index=True
        )
        combinado = _normalize_dataframe(combinado)
        combinado = combinado.drop_duplicates(
            subset=["ID_Ticket"], keep="last"
        ).reset_index(drop=True)
    except Exception as exc:
        return (
            False,
            f"No se pudieron generar los tickets faltantes: {exc}",
            antes,
            antes,
            0,
            0,
        )

    if len(combinado) != objetivo:
        return (
            False,
            "No se pudo completar la base hasta el objetivo solicitado.",
            antes,
            len(combinado),
            0,
            len(combinado) - antes,
        )

    if client is not None:
        try:
            _upsert_supabase(client, sinteticos)
        except Exception as exc:
            return (
                False,
                f"No se pudieron insertar los tickets faltantes: {exc}",
                antes,
                antes,
                0,
                0,
            )

    try:
        _write_csv(combinado)
    except Exception as exc:
        if client is not None:
            logger.warning(
                "Supabase se normalizó, pero el CSV no: %s", exc
            )
        else:
            return (
                False,
                f"No se pudo actualizar el respaldo CSV: {exc}",
                antes,
                antes,
                0,
                0,
            )

    return True, None, antes, len(combinado), 0, faltan

