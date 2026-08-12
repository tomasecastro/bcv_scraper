# -*- coding: utf-8 -*-
"""Conexión a la base de datos SQLite y definición del esquema."""

from __future__ import annotations

import os
import sqlite3
from typing import Optional

from . import config

# Columnas de monedas que se guardan (en el orden del histórico).
CURRENCY_COLUMNS = ["usd", "eur", "cny", "try", "rub"]

_SCHEMA = (
    "CREATE TABLE IF NOT EXISTS bcv_rates ("
    "  id INTEGER PRIMARY KEY AUTOINCREMENT,"
    "  taken_at TEXT NOT NULL,"
    f"  {', '.join(f'{c} REAL' for c in CURRENCY_COLUMNS)}"
    ")"
)

# Conexión única compartida. En SQLite, `:memory:` crea una base DISTINTA por
# conexión, por lo que hay que reutilizar UNA sola conexión cuando se usa memoria
# (típico en tests). Con archivo real se puede abrir/cerrar por operación.
_shared_connection: Optional[sqlite3.Connection] = None


def is_in_memory(db_path: Optional[str] = None) -> bool:
    """True si la base objetivo es `:memory:` (usa conexión compartida)."""
    return (db_path or config.DATABASE) == ":memory:"


def reset_shared_connection() -> None:
    """Cierra y descarta la conexión compartida (útil para tests/aislamiento)."""
    global _shared_connection
    if _shared_connection is not None:
        try:
            _shared_connection.close()
        except Exception:
            pass
        _shared_connection = None


def _connect(db_path: Optional[str] = None) -> sqlite3.Connection:
    """Devuelve una conexión SQLite en la ruta indicada (o la de config).

    - `:memory:`: reutiliza una única conexión compartida (persistente).
    - Archivo: asegura el directorio y abre una conexión por llamada.
    `check_same_thread=False` permite usar la conexión desde varios hilos
    (FastAPI/Uvicorn ejecuta los endpoints en un threadpool).
    """
    global _shared_connection
    path = db_path or config.DATABASE

    if path == ":memory:":
        if _shared_connection is None:
            conn = sqlite3.connect(":memory:", check_same_thread=False)
            conn.row_factory = sqlite3.Row
            conn.execute(_SCHEMA)
            conn.commit()
            _shared_connection = conn
        return _shared_connection

    parent = os.path.dirname(os.path.abspath(path))
    os.makedirs(parent, exist_ok=True)
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: Optional[str] = None) -> None:
    """Crea la tabla `bcv_rates` si no existe.

    Guarda TODAS las capturas sin sobrescribir: sin UNIQUE(taken_at).
    """
    path = db_path or config.DATABASE
    if path == ":memory:":
        # _connect ya crea el esquema en la conexión compartida.
        _connect(path)
        return
    conn = _connect(path)
    try:
        conn.execute(_SCHEMA)
        conn.commit()
    finally:
        conn.close()
