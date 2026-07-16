"""
normaliser.py
Normalization utilities used by loader.py to clean and standardize raw
source-file values before they are written into nifty100.db.
"""
import re
import pandas as pd

TICKER_ALIASES = {
    "M&M": "M&M", "MCDOWELL-N": "MCDOWELL-N",  # kept for clarity/extension
}

VALID_FY_RANGE = (2000, 2035)


def normalize_ticker(raw_ticker: str) -> str:
    """
    Standardizes a raw ticker/symbol string:
    - strips whitespace
    - uppercases
    - removes exchange suffixes like '.NS', '.BO'
    - collapses internal whitespace
    - preserves valid special characters used in real NSE tickers (&, -)

    Raises ValueError on empty/non-string input.
    """
    if raw_ticker is None or (isinstance(raw_ticker, float) and pd.isna(raw_ticker)):
        raise ValueError("Ticker cannot be null/NaN")
    if not isinstance(raw_ticker, str):
        raw_ticker = str(raw_ticker)
    t = raw_ticker.strip().upper()
    t = re.sub(r"\.(NS|BO|NSE|BSE)$", "", t)
    t = re.sub(r"\s+", "", t)
    if t == "":
        raise ValueError("Ticker cannot be empty after normalization")
    if not re.match(r"^[A-Z0-9&\-]+$", t):
        raise ValueError(f"Ticker '{raw_ticker}' contains invalid characters after normalization")
    return t


def normalize_year(raw_year) -> int:
    """
    Standardizes a raw fiscal-year value into a 4-digit integer.
    Accepts:
      - int/float like 2023, 2023.0
      - strings like '2023', 'FY2023', 'FY23', '2022-23', '2022/23'
    For 'FY23' / '2022-23' style inputs, returns the ENDING fiscal year (e.g. 2023).
    Raises ValueError if the result falls outside VALID_FY_RANGE.
    """
    if raw_year is None or (isinstance(raw_year, float) and pd.isna(raw_year)):
        raise ValueError("Fiscal year cannot be null/NaN")

    if isinstance(raw_year, (int, float)) and not isinstance(raw_year, bool):
        year = int(raw_year)
    else:
        s = str(raw_year).strip().upper()
        s = re.sub(r"^FY[\s\-]?", "", s)

        m_range = re.match(r"^(\d{4})[\-/](\d{2,4})$", s)
        if m_range:
            end_part = m_range.group(2)
            start_year = int(m_range.group(1))
            if len(end_part) == 2:
                year = (start_year // 100) * 100 + int(end_part)
                if year < start_year:
                    year += 100
            else:
                year = int(end_part)
        elif re.match(r"^\d{2}$", s):
            year = 2000 + int(s)
        elif re.match(r"^\d{4}$", s):
            year = int(s)
        else:
            raise ValueError(f"Unrecognized fiscal year format: '{raw_year}'")

    if not (VALID_FY_RANGE[0] <= year <= VALID_FY_RANGE[1]):
        raise ValueError(f"Normalized year {year} outside valid range {VALID_FY_RANGE}")
    return year


def normalize_currency_cr(value) -> float:
    """Coerces a raw numeric-like value (possibly string with commas/₹) to float crores."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    s = str(value).strip().replace(",", "").replace("₹", "").replace("Cr", "").strip()
    if s in ("", "-", "NA", "N/A"):
        return None
    return float(s)


def normalize_company_name(name: str) -> str:
    """Trims whitespace, collapses internal spaces, standardizes casing for company names."""
    if name is None or (isinstance(name, float) and pd.isna(name)):
        raise ValueError("Company name cannot be null/NaN")
    n = re.sub(r"\s+", " ", str(name).strip())
    return n
