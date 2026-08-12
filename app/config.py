# -*- coding: utf-8 -*-
"""Configuración del proyecto desde variables de entorno / .env."""

import os

from dotenv import load_dotenv

# Carga las variables del archivo .env si existe (no falla si no está).
load_dotenv()


def _get_env_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None or raw == "":
        return default
    try:
        return int(raw)
    except ValueError:
        return default


BCV_URL = os.getenv("BCV_URL", "https://www.bcv.org.ve/tasas-informativas-sistema-bancario")
API_KEY = os.getenv("API_KEY", "cambiar-esta-clave-por-una-fuerte")
DATABASE = os.getenv("DATABASE", "bcv_rates.db")
CRON_TIME = os.getenv("CRON_TIME", "1 0 * * *")  # 00:00:01 diario
HOST = os.getenv("HOST", "0.0.0.0")
PORT = _get_env_int("PORT", 8000)

HTTP_TIMEOUT = _get_env_int("HTTP_TIMEOUT", 30)
HTTP_RETRIES = _get_env_int("HTTP_RETRIES", 3)

# Verificación SSL al descargar del BCV. Por defecto TRUE (seguro).
# Si el certificado del BCV falla por la CA local, se puede poner SSL_VERIFY=false
# (SOLO como workaround; el contenido es público). Preferir instalar el bundle CA.
def _get_env_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None or raw == "":
        return default
    return raw.strip().lower() in ("1", "true", "yes", "on")


SSL_VERIFY = _get_env_bool("SSL_VERIFY", True)

# Cabecera HTTP realista para evitar bloqueos del BCV por anti-bot.
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)
