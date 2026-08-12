# -*- coding: utf-8 -*-
"""Scraper del tipo de cambio del BCV.

Descarga el HTML de la página de tasas de referencia del BCV y extrae el valor de
cada moneda (USD, EUR, CNY, TRY, RUB). El HTML viene renderizado en el servidor,
por lo que basta con `requests` + `BeautifulSoup` (sin navegador / Playwright).
"""

from __future__ import annotations

import logging
import re
import time
from datetime import datetime, timezone
from typing import Dict, Optional

import requests
from bs4 import BeautifulSoup

from . import config

_logger = logging.getLogger(__name__)

# Mapeo entre el <div id=...> que usa la página del BCV y el código de moneda.
ID_TO_CURRENCY: Dict[str, str] = {
    "dolar": "USD",
    "euro": "EUR",
    "yuan": "CNY",
    "lira": "TRY",
    "rublo": "RUB",
}


def _normalize_number(value: str) -> float:
    """Convierte el texto del BCV (ej. '757,54060000') a float.

    - Quita espacios.
    - Sustituye la coma decimal por punto.
    - Descarta separadores de miles (punto) que no sean la coma decimal.
    """
    value = value.strip().replace(" ", "")
    # El BCV usa coma como separador decimal y (a veces) punto como miles.
    # Estrategia: si hay coma, es el separador decimal -> quitar puntos existentes.
    if "," in value:
        value = value.replace(".", "").replace(",", ".")
    else:
        # Sin coma: si hay punto, asumimos miles -> quitar (o último punto decimal).
        parts = value.split(".")
        value = ".".join([parts[0]] + parts[1:]) if parts else value
    return float(value)


def _extract_rates(soup: BeautifulSoup) -> Dict[str, float]:
    """Extrae {moneda: valor} desde el HTML ya parseado.

    Busca cada <div id=...> mapeado y dentro el <strong class="strong-tb"> con el valor.
    """
    rates: Dict[str, float] = {}
    for div_id, code in ID_TO_CURRENCY.items():
        container = soup.find(id=div_id)
        if container is None:
            _logger.warning("No se encontró el bloque '%s' en el HTML del BCV", div_id)
            continue
        strong = container.find("strong", class_="strong-tb")
        if strong is None:
            _logger.warning("No se encontró el valor (strong-tb) en el bloque '%s'", div_id)
            continue
        try:
            rates[code] = _normalize_number(strong.get_text())
        except (TypeError, ValueError) as exc:  # pragma: no cover - defensivo
            _logger.warning("No se pudo parsear el valor de '%s': %s", code, exc)
    return rates


def _extract_date(soup: BeautifulSoup) -> Optional[datetime]:
    """Intenta leer la fecha de valor del HTML (elemento con property=dc:date).

    Devuelve un datetime UTC o None si no se encuentra / no se puede parsear.
    """
    node = soup.find(property="dc:date")
    if node is None:
        return None
    content = node.get("content")
    if not content:
        return None
    m = re.search(r"(\d{4}-\d{2}-\d{2})", content)
    if not m:
        return None
    try:
        return datetime.strptime(m.group(1), "%Y-%m-%d").replace(tzinfo=timezone.utc)
    except ValueError:  # pragma: no cover - defensivo
        return None


def fetch_bcv_html(url: Optional[str] = None, timeout: Optional[int] = None,
                   verify: Optional[bool] = None) -> str:
    """Descarga el HTML de la página del BCV con reintentos y User-Agent."""
    target = url or config.BCV_URL
    timeout_s = timeout or config.HTTP_TIMEOUT
    verify_ssl = config.SSL_VERIFY if verify is None else verify
    headers = {"User-Agent": config.USER_AGENT, "Accept-Language": "es-VE,es;q=0.9"}

    last_error: Optional[Exception] = None
    for attempt in range(1, config.HTTP_RETRIES + 1):
        try:
            resp = requests.get(target, headers=headers, timeout=timeout_s,
                                verify=verify_ssl)
            resp.raise_for_status()
            return resp.text
        except Exception as exc:  # pragma: no cover - red/HTTP
            last_error = exc
            _logger.warning("Intento %s/%s fallido: %s", attempt, config.HTTP_RETRIES, exc)
            if attempt < config.HTTP_RETRIES:
                time.sleep(attempt)
    raise RuntimeError(f"No se pudo descargar la página del BCV: {last_error}")  # pragma: no cover


def scrape(url: Optional[str] = None) -> Dict[str, object]:
    """Descarga y parsea la tasa del BCV.

    Return: {"taken_at": datetime UTC, "rates": {USD: ..., EUR: ...}}
    """
    html = fetch_bcv_html(url=url)
    return parse_bcv(html)


def parse_bcv(html: str, taken_at: Optional[datetime] = None) -> Dict[str, object]:
    """Parsea el HTML del BCV (sin descargar). Útil para tests."""
    soup = BeautifulSoup(html, "html.parser")
    rates = _extract_rates(soup)
    stamp = taken_at or datetime.now(timezone.utc)
    return {"taken_at": stamp, "rates": rates}
