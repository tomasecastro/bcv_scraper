# -*- coding: utf-8 -*-
"""Persistencia del histórico de tasas del BCV."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Dict, List, Optional

from . import config
from .db import CURRENCY_COLUMNS, _connect, init_db, is_in_memory


def _to_iso(dt: datetime) -> str:
    """Serializa un datetime a ISO 8601 en UTC."""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).isoformat()


def insert_rate(rates: Dict[str, float], taken_at: Optional[datetime] = None,
                db_path: Optional[str] = None) -> int:
    """Inserta una NUEVA fila de captura (histórico acumulativo, nunca sobrescribe).

    :return: el id de la fila insertada.
    """
    stamp = taken_at or datetime.now(timezone.utc)
    init_db(db_path)
    conn = _connect(db_path)
    try:
        values = {c: rates.get(c.upper()) for c in CURRENCY_COLUMNS}
        cursor = conn.execute(
            "INSERT INTO bcv_rates (taken_at, {cols}) VALUES (?, {placeholders})".format(
                cols=", ".join(CURRENCY_COLUMNS),
                placeholders=", ".join("?" for _ in CURRENCY_COLUMNS),
            ),
            [_to_iso(stamp)] + [values[c] for c in CURRENCY_COLUMNS],
        )
        conn.commit()
        return cursor.lastrowid
    finally:
        # No cerramos la conexión compartida (:memory:) para no perder la tabla.
        if not is_in_memory(db_path):
            conn.close()


def _row_to_dict(row) -> Dict[str, object]:
    data = dict(row)
    taken_at = data.pop("taken_at", None)
    return {
        "taken_at": taken_at,
        "rates": {k.upper(): data.get(k) for k in CURRENCY_COLUMNS
                  if data.get(k) is not None},
    }


def get_latest(db_path: Optional[str] = None) -> Optional[Dict[str, object]]:
    """Devuelve la captura más reciente (o None si no hay datos)."""
    init_db(db_path)
    conn = _connect(db_path)
    try:
        row = conn.execute(
            "SELECT * FROM bcv_rates ORDER BY taken_at DESC, id DESC LIMIT 1"
        ).fetchone()
        return _row_to_dict(row) if row else None
    finally:
        if not is_in_memory(db_path):
            conn.close()


def get_history(desde: Optional[datetime] = None, hasta: Optional[datetime] = None,
                db_path: Optional[str] = None) -> List[Dict[str, object]]:
    """Devuelve el histórico, opcionalmente filtrado por rango de taken_at."""
    init_db(db_path)
    conn = _connect(db_path)
    try:
        sql = "SELECT * FROM bcv_rates"
        where: List[str] = []
        params: List[str] = []
        if desde is not None:
            where.append("taken_at >= ?")
            params.append(_to_iso(desde))
        if hasta is not None:
            where.append("taken_at <= ?")
            params.append(_to_iso(hasta))
        if where:
            sql += " WHERE " + " AND ".join(where)
        sql += " ORDER BY taken_at DESC, id DESC"
        rows = conn.execute(sql, params).fetchall()
        return [_row_to_dict(r) for r in rows]
    finally:
        if not is_in_memory(db_path):
            conn.close()
