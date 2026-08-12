FROM python:3.11-slim

WORKDIR /app

# Instala dependencias de runtime
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copia el código
COPY app ./app
COPY scripts ./scripts

# Directorio de datos persistente (SQLite)
RUN mkdir -p /data
ENV DATABASE=/data/bcv_rates.db

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
