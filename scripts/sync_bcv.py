#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Script CLI: ejecuta el scraping del BCV y guarda en el histórico.

Uso:
    python scripts/sync_bcv.py            # captura inmediata (guarda fila nueva)
    python scripts/sync_bcv.py --force    # fuerza (igual inserta fila nueva)
    python scripts/sync_bcv.py --url https://... # URL alternativa

Requiere estar en la carpeta raíz del proyecto (para resolver el paquete `app`).
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

# Permite importar `app` desde la raíz del proyecto.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import config, models, scraper  # noqa: E402
from app.config import DATABASE  # noqa: E402

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
_logger = logging.getLogger("sync_bcv")


def main() -> int:
    parser = argparse.ArgumentParser(description="Scraper del tipo de cambio del BCV.")
    parser.add_argument("--force", action="store_true",
                        help="Forzar ejecución (igual inserta fila nueva).")
    parser.add_argument("--url", default=None, help="URL alternativa de la página del BCV.")
    parser.add_argument("--db", default=None, help="Ruta de la base (por defecto usa .env).")
    args = parser.parse_args()

    _logger.info("Iniciando scraping del BCV (url=%s)", args.url or config.BCV_URL)
    try:
        data = scraper.scrape(url=args.url)
    except Exception as exc:  # pragma: no cover
        _logger.error("El scraping falló: %s", exc)
        return 1

    if not data["rates"]:
        _logger.error("No se pudo extraer ninguna tasa del HTML del BCV.")
        return 2

    row_id = models.insert_rate(data["rates"], taken_at=data["taken_at"], db_path=args.db or DATABASE)
    _logger.info("Captura guardada (id=%s, taken_at=%s): %s", row_id,
                 data["taken_at"].isoformat(), data["rates"])
    print(f"OK {row_id} {data['taken_at'].isoformat()} {data['rates']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
