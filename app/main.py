# -*- coding: utf-8 -*-
"""API REST del scraper del BCV.

Protegida por API Key (header `X-API-Key`). Endpoints:
- GET /api/rates/latest
- GET /api/rates/history?desde=&hasta=
- POST /api/scrape
- GET /health
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Optional

from fastapi import Depends, FastAPI, Header, HTTPException, status

from . import config, models, scraper

_logger = logging.getLogger(__name__)

app = FastAPI(
    title="Scraper BCV API",
    description="Histórico y última captura del tipo de cambio del BCV.",
    version="0.1.0",
)


def check_api_key(x_api_key: Optional[str] = Header(None)) -> None:
    """Dependency que valida la API Key."""
    if x_api_key != config.API_KEY:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API key inválida o ausente (header X-API-Key)",
        )


@app.get("/health")
def health() -> dict:
    """Estado del servicio (público)."""
    return {"status": "ok"}


@app.get("/api/rates/latest", dependencies=[Depends(check_api_key)])
def latest() -> dict:
    """Última captura del tipo de cambio."""
    row = models.get_latest()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                            detail="No hay datos aún. Ejecuta el scraping (POST /api/scrape o sync_bcv).")
    return row


@app.get("/api/rates/history", dependencies=[Depends(check_api_key)])
def history(desde: Optional[str] = None, hasta: Optional[str] = None) -> dict:
    """Histórico de capturas, opcionalmente filtrado por rango (ISO 8601)."""
    desde_dt = _parse_ts(desde)
    hasta_dt = _parse_ts(hasta)
    if desde_dt and hasta_dt and desde_dt > hasta_dt:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,
                            detail="'desde' no puede ser posterior a 'hasta'.")
    items = models.get_history(desde=desde_dt, hasta=hasta_dt)
    return {"items": items}


@app.post("/api/scrape", dependencies=[Depends(check_api_key)])
def scrape_now() -> dict:
    """Fuerza una captura manual y la guarda (sin sobrescribir)."""
    try:
        data = scraper.scrape()
    except Exception as exc:  # pragma: no cover - red/parseo
        _logger.exception("Fallo al scrappear en /api/scrape")
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY,
                            detail=f"El scraping del BCV falló: {exc}")
    row_id = models.insert_rate(data["rates"], taken_at=data["taken_at"])
    return {"ok": True, "id": row_id, "taken_at": data["taken_at"].isoformat(),
            "rates": data["rates"]}


def _parse_ts(value: Optional[str]) -> Optional[datetime]:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,
                            detail=f"Timestamp inválido: {value} (use ISO 8601).")
