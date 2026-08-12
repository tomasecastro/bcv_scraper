# -*- coding: utf-8 -*-
"""Tests unitarios del scraper (parsing del HTML del BCV)."""

import pytest

from app import scraper
from app.scraper import _normalize_number, parse_bcv


def test_normalize_comma_decimal():
    assert _normalize_number("757,54060000") == 757.5406
    assert _normalize_number("875,21695680") == 875.2169568
    assert _normalize_number("9,25070948") == 9.25070948


def test_normalize_dot_decimal_and_spaces():
    assert _normalize_number(" 15.88 ") == 15.88
    assert _normalize_number("112,27980257") == 112.27980257


def test_parse_bcv_extracts_all_currencies(bcv_html):
    data = parse_bcv(bcv_html)
    rates = data["rates"]

    assert "USD" in rates
    assert "EUR" in rates
    assert "CNY" in rates
    assert "TRY" in rates
    assert "RUB" in rates

    assert rates["USD"] == pytest.approx(757.5406)
    assert rates["EUR"] == pytest.approx(875.2169568)
    assert rates["CNY"] == pytest.approx(112.27980257)
    assert rates["TRY"] == pytest.approx(15.88055860)
    assert rates["RUB"] == pytest.approx(9.25070948)


def test_parse_bcv_returns_utc_taken_at(bcv_html):
    data = parse_bcv(bcv_html)
    # taken_at por defecto es ahora (UTC) si no se pasa; debe tener tz UTC.
    assert data["taken_at"].tzinfo is not None
    assert data["taken_at"].utcoffset().total_seconds() == 0


def test_parse_bcv_missing_block_does_not_crash():
    html = "<html><body><div id='dolar'><strong class='strong-tb'>1,00</strong></div></body></html>"
    data = parse_bcv(html)
    assert data["rates"].get("USD") == pytest.approx(1.0)
    # Bloques ausentes simplemente no se agregan.
    assert "EUR" not in data["rates"]


def test_extract_date_from_html(bcv_html):
    from app.scraper import _extract_date
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(bcv_html, "html.parser")
    dt = _extract_date(soup)
    assert dt is not None
    assert dt.year == 2026 and dt.month == 8 and dt.day == 10
