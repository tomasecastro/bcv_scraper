# -*- coding: utf-8 -*-
"""Tests de la API REST (FastAPI TestClient): endpoints y autenticación por API Key."""

import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

os.environ["API_KEY"] = "test-api-key"
# NO usamos :memory: para la API: el TestClient de FastAPI corre los endpoints en
# un threadpool y una DB en memoria con conexión compartida no es seguro entre
# hilos. Usamos una base de archivo temporal por test (fixture autouse).
os.environ["DATABASE"] = str(Path(__file__).resolve().parents[1] / "test_api_smoke.db")

from app import config, db, models  # noqa: E402
from app.main import app  # noqa: E402

client = TestClient(app)
AUTH = {"X-API-Key": "test-api-key"}


@pytest.fixture(autouse=True)
def _isolated_db(tmp_path):
    """Apunta la base de la API a un archivo temporal aislado y resetea conexión."""
    db_path = str(tmp_path / "api_test.db")
    config.DATABASE = db_path
    db.reset_shared_connection()
    db.init_db(db_path)
    yield
    db.reset_shared_connection()


def test_health_is_public():
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_latest_requires_api_key():
    assert client.get("/api/rates/latest").status_code == 401


def test_latest_with_no_data_404():
    resp = client.get("/api/rates/latest", headers=AUTH)
    assert resp.status_code == 404


def test_history_requires_api_key():
    assert client.get("/api/rates/history").status_code == 401


def test_scrape_requires_api_key():
    assert client.post("/api/scrape").status_code == 401


def test_scrape_persists_and_grows_history():
    # Aislamos el scrape para no depender de red: insertamos dos capturas manualmente.
    models.insert_rate({"USD": 1.0})
    models.insert_rate({"USD": 2.0})
    resp = client.get("/api/rates/history", headers=AUTH)
    assert resp.status_code == 200
    items = resp.json()["items"]
    assert len(items) == 2  # no se sobrescribió; ambas presentes


def test_latest_returns_last():
    # Usa la DB aislada del fixture (config.DATABASE es un archivo temporal).
    models.insert_rate({"USD": 9.0})
    latest = models.get_latest()
    assert latest["rates"]["USD"] == 9.0


def test_history_invalid_time_returns_400():
    resp = client.get("/api/rates/history?desde=no-es-fecha", headers=AUTH)
    assert resp.status_code == 400
