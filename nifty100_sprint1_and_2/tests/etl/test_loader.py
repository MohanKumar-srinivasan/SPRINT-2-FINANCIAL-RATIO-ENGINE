"""
tests/etl/test_loader.py
Integration-style unit tests against the loaded nifty100.db, covering the
exit-criteria checks from the Day 07 sprint wrap-up plus loader-level
row-count and referential-integrity assertions.
"""
import sqlite3
import sys
from pathlib import Path
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[2]
DB_PATH = ROOT / "db" / "nifty100.db"
sys.path.insert(0, str(ROOT / "src" / "etl"))


@pytest.fixture(scope="module")
def conn():
    if not DB_PATH.exists():
        pytest.skip("nifty100.db not built yet — run `make load` first")
    c = sqlite3.connect(DB_PATH)
    c.execute("PRAGMA foreign_keys = ON")
    yield c
    c.close()


# ---------------------------------------------------------------------
# Exit-criteria checks
# ---------------------------------------------------------------------
def test_companies_count_is_92(conn):
    n = conn.execute("SELECT COUNT(*) FROM companies").fetchone()[0]
    assert n == 92

def test_foreign_key_check_zero_violations(conn):
    violations = conn.execute("PRAGMA foreign_key_check").fetchall()
    assert len(violations) == 0

def test_load_audit_has_zero_critical_rejections():
    audit = pd.read_csv(ROOT / "output" / "load_audit.csv")
    # Rejections should be zero everywhere except the documented,
    # intentional balance_sheet dedup (which is a reconciliation, not a data-loss rejection)
    non_bs = audit[audit["table"] != "balance_sheet"]
    assert (non_bs["rows_rejected"] == 0).all()

def test_all_ten_tables_exist(conn):
    tables = {r[0] for r in conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
    expected = {"sectors", "companies", "profit_and_loss", "balance_sheet", "cash_flow",
                "financial_ratios", "stock_prices", "peer_groups", "documents", "pros_and_cons"}
    assert expected.issubset(tables)


# ---------------------------------------------------------------------
# Row-count sanity checks
# ---------------------------------------------------------------------
def test_profit_and_loss_has_rows(conn):
    n = conn.execute("SELECT COUNT(*) FROM profit_and_loss").fetchone()[0]
    assert n > 1000

def test_balance_sheet_has_rows(conn):
    n = conn.execute("SELECT COUNT(*) FROM balance_sheet").fetchone()[0]
    assert n > 1000

def test_cash_flow_has_rows(conn):
    n = conn.execute("SELECT COUNT(*) FROM cash_flow").fetchone()[0]
    assert n > 900

def test_stock_prices_has_rows(conn):
    n = conn.execute("SELECT COUNT(*) FROM stock_prices").fetchone()[0]
    assert n > 5000

def test_sectors_count_reasonable(conn):
    n = conn.execute("SELECT COUNT(*) FROM sectors").fetchone()[0]
    assert 5 <= n <= 50


# ---------------------------------------------------------------------
# Primary key / composite key integrity
# ---------------------------------------------------------------------
def test_companies_pk_unique(conn):
    df = pd.read_sql("SELECT company_id FROM companies", conn)
    assert df["company_id"].is_unique

def test_companies_ticker_unique(conn):
    df = pd.read_sql("SELECT ticker FROM companies", conn)
    assert df["ticker"].is_unique

def test_profit_and_loss_composite_key_unique(conn):
    df = pd.read_sql("SELECT company_id, fiscal_year FROM profit_and_loss", conn)
    assert not df.duplicated().any()

def test_balance_sheet_composite_key_unique(conn):
    df = pd.read_sql("SELECT company_id, fiscal_year FROM balance_sheet", conn)
    assert not df.duplicated().any()

def test_cash_flow_composite_key_unique(conn):
    df = pd.read_sql("SELECT company_id, fiscal_year FROM cash_flow", conn)
    assert not df.duplicated().any()

def test_financial_ratios_composite_key_unique(conn):
    df = pd.read_sql("SELECT company_id, fiscal_year FROM financial_ratios", conn)
    assert not df.duplicated().any()

def test_stock_prices_composite_key_unique(conn):
    df = pd.read_sql("SELECT company_id, price_date FROM stock_prices", conn)
    assert not df.duplicated().any()


# ---------------------------------------------------------------------
# Referential integrity (spot checks beyond PRAGMA foreign_key_check)
# ---------------------------------------------------------------------
def test_all_pl_company_ids_valid(conn):
    valid = set(pd.read_sql("SELECT company_id FROM companies", conn)["company_id"])
    pl_ids = set(pd.read_sql("SELECT DISTINCT company_id FROM profit_and_loss", conn)["company_id"])
    assert pl_ids.issubset(valid)

def test_all_bs_company_ids_valid(conn):
    valid = set(pd.read_sql("SELECT company_id FROM companies", conn)["company_id"])
    bs_ids = set(pd.read_sql("SELECT DISTINCT company_id FROM balance_sheet", conn)["company_id"])
    assert bs_ids.issubset(valid)

def test_all_companies_have_a_valid_sector(conn):
    valid_sectors = set(pd.read_sql("SELECT sector_id FROM sectors", conn)["sector_id"])
    co_sectors = set(pd.read_sql("SELECT DISTINCT sector_id FROM companies", conn)["sector_id"])
    assert co_sectors.issubset(valid_sectors)

def test_peer_groups_reference_valid_companies(conn):
    valid = set(pd.read_sql("SELECT company_id FROM companies", conn)["company_id"])
    peers = pd.read_sql("SELECT company_id, peer_company_id FROM peer_groups", conn)
    assert set(peers["company_id"]).issubset(valid)
    assert set(peers["peer_company_id"]).issubset(valid)

def test_documents_reference_valid_companies(conn):
    valid = set(pd.read_sql("SELECT company_id FROM companies", conn)["company_id"])
    doc_ids = set(pd.read_sql("SELECT DISTINCT company_id FROM documents", conn)["company_id"])
    assert doc_ids.issubset(valid)


# ---------------------------------------------------------------------
# Business-rule sanity checks (aligned with DQ rules)
# ---------------------------------------------------------------------
def test_all_sales_positive(conn):
    n_bad = conn.execute("SELECT COUNT(*) FROM profit_and_loss WHERE sales_cr <= 0").fetchone()[0]
    assert n_bad == 0

def test_balance_sheet_balances_within_tolerance(conn):
    df = pd.read_sql("SELECT total_liabilities_cr, total_assets_cr FROM balance_sheet", conn)
    pct_diff = ((df["total_liabilities_cr"] - df["total_assets_cr"]).abs()
                / df["total_liabilities_cr"].abs()) * 100
    assert (pct_diff <= 1.0).all()

def test_stock_prices_ohlc_consistency(conn):
    df = pd.read_sql("SELECT open, high, low, close FROM stock_prices", conn)
    assert (df["high"] >= df[["open", "close", "low"]].max(axis=1)).all()
    assert (df["low"] <= df[["open", "close", "high"]].min(axis=1)).all()

def test_stock_prices_volume_non_negative(conn):
    n_bad = conn.execute("SELECT COUNT(*) FROM stock_prices WHERE volume < 0").fetchone()[0]
    assert n_bad == 0

def test_no_self_referencing_peer_rows(conn):
    n_bad = conn.execute(
        "SELECT COUNT(*) FROM peer_groups WHERE company_id = peer_company_id").fetchone()[0]
    assert n_bad == 0

def test_fiscal_years_within_valid_range(conn):
    for table in ["profit_and_loss", "balance_sheet", "cash_flow", "financial_ratios"]:
        n_bad = conn.execute(
            f"SELECT COUNT(*) FROM {table} WHERE fiscal_year < 2000 OR fiscal_year > 2035").fetchone()[0]
        assert n_bad == 0, f"{table} has out-of-range fiscal years"

def test_documents_have_recognized_types(conn):
    df = pd.read_sql("SELECT DISTINCT doc_type FROM documents", conn)
    assert set(df["doc_type"]).issubset({"Annual Report", "Credit Rating"})

def test_pros_and_cons_type_is_valid(conn):
    df = pd.read_sql("SELECT DISTINCT type FROM pros_and_cons", conn)
    assert set(df["type"]).issubset({"Pro", "Con"})
