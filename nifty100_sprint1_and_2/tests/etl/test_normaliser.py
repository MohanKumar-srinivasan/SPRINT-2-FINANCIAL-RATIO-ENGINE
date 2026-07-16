"""
tests/etl/test_normaliser.py
Unit tests for normalize_year(), normalize_ticker(), normalize_currency_cr(),
and normalize_company_name().
"""
import sys
from pathlib import Path
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src" / "etl"))
from normaliser import normalize_year, normalize_ticker, normalize_currency_cr, normalize_company_name


# ---------------------------------------------------------------------
# normalize_ticker
# ---------------------------------------------------------------------
def test_ticker_strips_whitespace():
    assert normalize_ticker("  TCS  ") == "TCS"

def test_ticker_uppercases():
    assert normalize_ticker("infy") == "INFY"

def test_ticker_strips_ns_suffix():
    assert normalize_ticker("RELIANCE.NS") == "RELIANCE"

def test_ticker_strips_bo_suffix():
    assert normalize_ticker("TCS.BO") == "TCS"

def test_ticker_preserves_ampersand():
    assert normalize_ticker("m&m") == "M&M"

def test_ticker_preserves_hyphen():
    assert normalize_ticker("bajaj-auto") == "BAJAJ-AUTO"

def test_ticker_collapses_internal_whitespace():
    assert normalize_ticker("HDFC BANK") == "HDFCBANK"

def test_ticker_rejects_none():
    with pytest.raises(ValueError):
        normalize_ticker(None)

def test_ticker_rejects_nan():
    with pytest.raises(ValueError):
        normalize_ticker(float("nan"))

def test_ticker_rejects_empty_string():
    with pytest.raises(ValueError):
        normalize_ticker("   ")

def test_ticker_rejects_invalid_characters():
    with pytest.raises(ValueError):
        normalize_ticker("TCS@#$")

def test_ticker_coerces_numeric_input():
    assert normalize_ticker(500325) == "500325"


# ---------------------------------------------------------------------
# normalize_year
# ---------------------------------------------------------------------
def test_year_from_int():
    assert normalize_year(2023) == 2023

def test_year_from_float():
    assert normalize_year(2023.0) == 2023

def test_year_from_plain_string():
    assert normalize_year("2023") == 2023

def test_year_from_fy_prefix_4digit():
    assert normalize_year("FY2023") == 2023

def test_year_from_fy_prefix_2digit():
    assert normalize_year("FY23") == 2023

def test_year_from_fy_prefix_with_space():
    assert normalize_year("FY 23") == 2023

def test_year_from_range_2digit_end():
    assert normalize_year("2022-23") == 2023

def test_year_from_range_4digit_end():
    assert normalize_year("2022-2023") == 2023

def test_year_from_range_with_slash():
    assert normalize_year("2022/23") == 2023

def test_year_from_2digit_only():
    assert normalize_year("23") == 2023

def test_year_rejects_none():
    with pytest.raises(ValueError):
        normalize_year(None)

def test_year_rejects_nan():
    with pytest.raises(ValueError):
        normalize_year(float("nan"))

def test_year_rejects_out_of_range_low():
    with pytest.raises(ValueError):
        normalize_year(1899)

def test_year_rejects_out_of_range_high():
    with pytest.raises(ValueError):
        normalize_year(2999)

def test_year_rejects_garbage_string():
    with pytest.raises(ValueError):
        normalize_year("not-a-year")

def test_year_century_rollover():
    # e.g. '99-00' style century rollover
    assert normalize_year("1999-00") == 2000


# ---------------------------------------------------------------------
# normalize_currency_cr
# ---------------------------------------------------------------------
def test_currency_from_float():
    assert normalize_currency_cr(1234.5) == 1234.5

def test_currency_from_int():
    assert normalize_currency_cr(1000) == 1000.0

def test_currency_from_string_with_commas():
    assert normalize_currency_cr("1,234.50") == 1234.50

def test_currency_from_string_with_rupee_symbol():
    assert normalize_currency_cr("₹500") == 500.0

def test_currency_from_string_with_cr_suffix():
    assert normalize_currency_cr("500Cr") == 500.0

def test_currency_none_returns_none():
    assert normalize_currency_cr(None) is None

def test_currency_nan_returns_none():
    import pandas as pd
    assert normalize_currency_cr(float("nan")) is None

def test_currency_na_string_returns_none():
    assert normalize_currency_cr("NA") == None

def test_currency_dash_returns_none():
    assert normalize_currency_cr("-") is None


# ---------------------------------------------------------------------
# normalize_company_name
# ---------------------------------------------------------------------
def test_company_name_strips_whitespace():
    assert normalize_company_name("  Reliance Industries  ") == "Reliance Industries"

def test_company_name_collapses_internal_whitespace():
    assert normalize_company_name("Tata   Consultancy   Services") == "Tata Consultancy Services"

def test_company_name_rejects_none():
    with pytest.raises(ValueError):
        normalize_company_name(None)

def test_company_name_rejects_nan():
    with pytest.raises(ValueError):
        normalize_company_name(float("nan"))

def test_company_name_preserves_ampersand():
    assert normalize_company_name("Mahindra & Mahindra") == "Mahindra & Mahindra"
