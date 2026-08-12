# -*- coding: utf-8 -*-
"""Fixtures compartidos: HTML de muestra del BCV y ajustes de entorno para tests."""

import os
import sys
from pathlib import Path

# Permite importar `app` desde la raíz del proyecto.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# Aseguramos una API key y DB temporales deterministas para los tests.
os.environ.setdefault("API_KEY", "test-api-key")
os.environ.setdefault("DATABASE", ":memory:")

import pytest  # noqa: E402


@pytest.fixture
def bcv_html() -> str:
    """HTML de muestra con la estructura real de la página del BCV (tasas 2026-08-10)."""
    return """
<html><body>
  <div id="euro" class="col-sm-12">
    <div class="row recuadrotsmc">
      <span> EUR </span>
      <strong class="strong-tb"> 875,21695680</strong>
    </div>
  </div>
  <div id="yuan" class="col-sm-12">
    <strong class="strong-tb"> 112,27980257</strong>
  </div>
  <div id="lira" class="col-sm-12">
    <strong class="strong-tb">15,88055860</strong>
  </div>
  <div id="rublo" class="col-sm-12">
    <strong class="strong-tb"> 9,25070948</strong>
  </div>
  <div id="dolar" class="col-sm-12">
    <strong class="strong-tb">757,54060000</strong>
  </div>
  <div class="dinpro center">
    Fecha Valor:
    <span class="date-display-single" property="dc:date"
          datatype="xsd:dateTime" content="2026-08-10T00:00:00-04:00">Lunes, 10 Agosto 2026</span>
  </div>
</body></html>
"""
