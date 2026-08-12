# -*- coding: utf-8 -*-
"""Tests de la capa de persistencia (histórico acumulativo, sin sobrescribir)."""

from datetime import datetime, timezone

from app import models


def _ts(year, month, day, hour=0):
    return datetime(year, month, day, hour, 0, 0, tzinfo=timezone.utc)


def test_insert_and_get_latest(tmp_path):
    db = str(tmp_path / "test.db")
    models.insert_rate({"USD": 757.54, "EUR": 875.21}, taken_at=_ts(2026, 8, 10), db_path=db)

    latest = models.get_latest(db_path=db)
    assert latest is not None
    assert latest["rates"]["USD"] == 757.54
    assert latest["rates"]["EUR"] == 875.21


def test_keeps_historical_without_overwriting(tmp_path):
    """Verifica el requisito: guarda TODAS las capturas sin sobrescribir."""
    db = str(tmp_path / "test.db")
    models.insert_rate({"USD": 757.54}, taken_at=_ts(2026, 8, 10, 0), db_path=db)
    models.insert_rate({"USD": 756.99}, taken_at=_ts(2026, 8, 10, 15), db_path=db)
    models.insert_rate({"USD": 756.40}, taken_at=_ts(2026, 8, 11, 0), db_path=db)

    history = models.get_history(db_path=db)
    assert len(history) == 3  # no se sobrescribió ninguna

    # ordenado por fecha descendente
    assert history[0]["rates"]["USD"] == 756.40
    assert history[2]["rates"]["USD"] == 757.54


def test_get_latest_empty_returns_none(tmp_path):
    db = str(tmp_path / "empty.db")
    assert models.get_latest(db_path=db) is None


def test_history_range_filter(tmp_path):
    db = str(tmp_path / "range.db")
    models.insert_rate({"USD": 1.0}, taken_at=_ts(2026, 8, 10), db_path=db)
    models.insert_rate({"USD": 2.0}, taken_at=_ts(2026, 8, 11), db_path=db)
    models.insert_rate({"USD": 3.0}, taken_at=_ts(2026, 8, 12), db_path=db)

    items = models.get_history(desde=_ts(2026, 8, 11), hasta=_ts(2026, 8, 12), db_path=db)
    values = [it["rates"]["USD"] for it in items]
    assert 2.0 in values and 3.0 in values
    assert 1.0 not in values


def test_all_currencies_stored(tmp_path):
    db = str(tmp_path / "currencies.db")
    rates = {"USD": 757.54, "EUR": 875.21, "CNY": 112.28, "TRY": 15.88, "RUB": 9.25}
    models.insert_rate(rates, taken_at=_ts(2026, 8, 10), db_path=db)

    latest = models.get_latest(db_path=db)
    r = latest["rates"]
    assert r["USD"] == 757.54
    assert r["EUR"] == 875.21
    assert r["CNY"] == 112.28
    assert r["TRY"] == 15.88
    assert r["RUB"] == 9.25
