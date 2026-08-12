# BCV Scraper + API

Aplicación que captura **a diario** el tipo de cambio oficial del **BCV** (Banco Central de Venezuela),
guarda un **histórico acumulativo** (sin sobrescribir) y lo expone vía **API REST** protegida por
**API Key**.

## Stack

- Python 3.11+ · **FastAPI** · **requests + BeautifulSoup** · **SQLite**
- Se instalan las **últimas versiones estables** (`>=` en `requirements.txt`)

## Instalación

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env             # y editar API_KEY, BCV_URL, DATABASE
```

## API Key — cómo se genera y dónde se guarda

La API Key **no se genera automáticamente ni se registra en una BD**. Es una **clave estática** que **vos la definís** en el archivo `.env`.

### Dónde se guarda

| Lugar | Detalle |
|-------|---------|
| **Archivo `.env`** (raíz del proyecto) | Variable `API_KEY=...` — **acá se define** la clave que usará la API |
| **`.env.example`** | Plantilla de ejemplo (NO se usa en runtime; solo para copiar) |
| **`app/config.py`** | Lee `API_KEY` con `os.getenv("API_KEY", "cambiar-esta-clave-por-una-fuerte")` |
| **`app/main.py`** | Valida cada request comparando el header `X-API-Key` contra `config.API_KEY` |

> ⚠️ **El archivo `.env` está en `.gitignore`** — nunca se commitea. Si no existe, la API usa la clave por defecto `cambiar-esta-clave-por-una-fuerte` (insegura, solo para desarrollo).

### Cómo generar/definir tu API Key

**1. Generar una clave fuerte** (elegí una de estas opciones):

```bash
# Opción A: con Python (secrets — recomendado, criptográficamente seguro)
python -c "import secrets; print(secrets.token_urlsafe(32))"

# Opción B: con openssl
openssl rand -base64 32

# Opción C: cualquier string largo y aleatorio que inventes (mín. 32 caracteres)
```

**2. Copiar el resultado** (ej: `k7Xp2...abc123`).

**3. Pegarlo en `.env`:**

```env
API_KEY=k7Xp2...tu-clave-generada-aqui
```

**4. Reiniciar la API** para que cargue la nueva clave:

```bash
# Si uvicorn está corriendo, frenarlo (Ctrl+C) y levantarlo de nuevo
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### Cómo usar la API Key en los requests

```bash
# Header: X-API-Key: <tu-clave>
curl -H "X-API-Key: k7Xp2...tu-clave" http://localhost:8000/api/rates/latest
```

### Verificar que la API Key está activa

```bash
# Sin key → debe dar 401
curl -i http://localhost:8000/api/rates/latest
# → HTTP/1.1 401 Unauthorized

# Con key válida → debe devolver la última captura
curl -H "X-API-Key: TU_CLAVE" http://localhost:8000/api/rates/latest
# → {"taken_at":"...","rates":{"USD":...}}
```

> **Nota de seguridad:** la API Key viaja **sin hash** en el `.env` y se compara con `==` (no hay bcrypt/argon2). Es suficiente para un scraper interno; si vas a exponer la API a internet, considerá hashear la clave y usar un comparador de tiempo constante.

## Uso

**Captura manual (guardar fila nueva):**
```bash
python scripts/sync_bcv.py
python scripts/sync_bcv.py --force
```

**Levantar la API:**
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

**Cron diario (00:00:01):**
```cron
1 0 * * * cd /ruta/bcv_scraper && .venv/bin/python scripts/sync_bcv.py >> /var/log/bcv_scraper.log 2>&1
```

## Endpoints

| Método | Ruta | Auth | Descripción |
|--------|------|------|-------------|
| GET | `/health` | pública | Estado |
| GET | `/api/rates/latest` | `X-API-Key` | Última captura |
| GET | `/api/rates/history?desde=&hasta=` | `X-API-Key` | Histórico |
| POST | `/api/scrape` | `X-API-Key` | Forzar captura |

## Verificación / Testing (¿cómo comprobar que está bien?)

### 1) Tests automatizados (TDD)
```bash
pytest -v --cov=app --cov-report=term-missing
```
Cubre: parsing del BCV, persistencia (histórico sin sobrescribir) y API (auth + endpoints).

### Troubleshooting de descarga (SSL)
Si `sync_bcv.py` falla con `certificate verify failed`, ver `Documentacion/bcv_scraper/instalacion-y-despliegue.md` §4:
1. Preferir `pip install certifi`.
2. O workaround puntual `SSL_VERIFY=false` en `.env`.

### 2) Verificación manual (E2E)
```bash
# Levantar API
uvicorn app.main:app --port 8000

# 1. Health (sin key)
curl http://localhost:8000/health                       # → {"status":"ok"}

# 2. Sin key → 401
curl -i http://localhost:8000/api/rates/latest          # → 401

# 3. Captura manual
python scripts/sync_bcv.py                              # → OK <id> <ts> {'USD': ...}

# 4. Última (con key — ver sección "API Key" arriba para generarla)
curl -H "X-API-Key: TU_CLAVE" http://localhost:8000/api/rates/latest

# 5. Histórico (con key)
curl -H "X-API-Key: TU_CLAVE" "http://localhost:8000/api/rates/history"

# 6. Forzar scrape manual vía API
curl -X POST -H "X-API-Key: TU_CLAVE" http://localhost:8000/api/scrape

# 7. Verificar que el histórico CRECIÓ (no sobrescribe)
curl -H "X-API-Key: TU_CLAVE" "http://localhost:8000/api/rates/history"
```

### 3) Docker
```bash
docker compose up -d --build
```
Levánta la API (`bcv_api`) y el cron diario (`bcv_cron`).

## Documentación técnica
- ADR: `Documentacion/bcv_scraper/adr/ADR-001-scraper-bcv-api.md`
- Spec API: `Documentacion/bcv_scraper/specs/SPEC-001-api-scraper-bcv.md`
- Instalación/despliegue: `Documentacion/bcv_scraper/instalacion-y-despliegue.md`
