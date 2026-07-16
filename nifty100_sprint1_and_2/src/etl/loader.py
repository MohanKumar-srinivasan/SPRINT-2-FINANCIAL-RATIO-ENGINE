"""
loader.py
Day 02 / Day 05 deliverable — reads all 12 raw source Excel files, applies
normalization (normalize_year, normalize_ticker), builds the 10-table SQLite
schema, loads all data, and writes output/load_audit.csv with per-table row
counts and rejection counts.
"""
import sqlite3
import sys
from pathlib import Path
import pandas as pd
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from normaliser import normalize_year, normalize_ticker, normalize_currency_cr, normalize_company_name

ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "data" / "raw"
DB_PATH = ROOT / "db" / "nifty100.db"
SCHEMA_PATH = ROOT / "db" / "schema.sql"
OUTPUT_DIR = ROOT / "output"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

LOAD_ORDER = [
    "sectors", "companies", "profit_and_loss", "balance_sheet", "cash_flow",
    "financial_ratios", "stock_prices", "peer_groups", "documents", "pros_and_cons",
]

audit_rows = []


def _log(table, source_files, rows_read, rows_loaded, rows_rejected, notes=""):
    audit_rows.append({
        "table": table, "source_files": source_files,
        "rows_read": rows_read, "rows_loaded": rows_loaded,
        "rows_rejected": rows_rejected, "notes": notes,
    })


def init_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    if DB_PATH.exists():
        DB_PATH.unlink()
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    with open(SCHEMA_PATH) as f:
        conn.executescript(f.read())
    conn.commit()
    return conn


def load_sectors(conn):
    df = pd.read_excel(RAW_DIR / "sectors.xlsx")
    rows_read = len(df)
    df = df.dropna(subset=["sector_id", "sector_name"])
    df.to_sql("sectors", conn, if_exists="append", index=False)
    _log("sectors", "sectors.xlsx", rows_read, len(df), rows_read - len(df))


def load_companies(conn):
    df = pd.read_excel(RAW_DIR / "companies.xlsx")
    rows_read = len(df)
    rejected = 0
    clean_rows = []
    for _, r in df.iterrows():
        try:
            ticker = normalize_ticker(r["ticker"])
            name = normalize_company_name(r["company_name"])
            clean_rows.append({
                "company_id": int(r["company_id"]), "company_name": name, "ticker": ticker,
                "sector_id": int(r["sector_id"]), "isin": r.get("isin"),
                "listing_date": r.get("listing_date"), "market_cap_cr": r.get("market_cap_cr"),
            })
        except (ValueError, TypeError):
            rejected += 1
    clean_df = pd.DataFrame(clean_rows)
    clean_df.to_sql("companies", conn, if_exists="append", index=False)
    _log("companies", "companies.xlsx", rows_read, len(clean_df), rejected)


def load_fact_table(conn, table_name, source_file, numeric_cols=None):
    df = pd.read_excel(RAW_DIR / source_file)
    rows_read = len(df)
    rejected = 0
    clean_rows = []
    valid_company_ids = set(pd.read_sql("SELECT company_id FROM companies", conn)["company_id"])
    for _, r in df.iterrows():
        try:
            cid = int(r["co_code"])
            if cid not in valid_company_ids:
                rejected += 1
                continue
            fy = normalize_year(r["fy"])
            row = {"company_id": cid, "fiscal_year": fy}
            for col in numeric_cols:
                row[col] = normalize_currency_cr(r[col]) if col in r else None
            clean_rows.append(row)
        except (ValueError, TypeError, KeyError):
            rejected += 1
    clean_df = pd.DataFrame(clean_rows)
    dupes_dropped = 0
    if len(clean_df):
        if table_name == "balance_sheet" and "total_liabilities_cr" in clean_df.columns:
            # Reconciliation rule: when multiple rows exist for the same
            # (company_id, fiscal_year) — e.g. original + restated filings —
            # keep the row whose balance sheet actually balances
            # (|total_liabilities - total_assets| smallest), not just "last seen".
            clean_df["_balance_gap"] = (
                clean_df["total_liabilities_cr"] - clean_df["total_assets_cr"]
            ).abs()
            clean_df = (clean_df.sort_values("_balance_gap")
                                 .drop_duplicates(subset=["company_id", "fiscal_year"], keep="first")
                                 .drop(columns="_balance_gap"))
        else:
            clean_df = clean_df.drop_duplicates(subset=["company_id", "fiscal_year"], keep="last")
    dupes_dropped = (rows_read - rejected) - len(clean_df)
    clean_df.to_sql(table_name, conn, if_exists="append", index=False)
    _log(table_name, source_file, rows_read, len(clean_df), rejected + dupes_dropped,
         notes=f"{dupes_dropped} duplicate (company,fy) rows collapsed — kept best-balancing row" if dupes_dropped else "")


def load_profit_and_loss(conn):
    cols = ["sales_cr","other_income_cr","opm_pct","ebitda_cr","depreciation_cr",
            "interest_cr","pbt_cr","tax_cr","net_profit_cr","eps"]
    load_fact_table(conn, "profit_and_loss", "profit_and_loss.xlsx", cols)


def load_balance_sheet(conn):
    cols = ["equity_capital_cr","reserves_cr","borrowings_cr","other_liabilities_cr",
            "total_liabilities_cr","net_block_cr","capital_wip_cr","investments_cr",
            "other_assets_cr","total_assets_cr"]
    load_fact_table(conn, "balance_sheet", "balance_sheet.xlsx", cols)


def load_cash_flow(conn):
    cols = ["cf_operations_cr","cf_investing_cr","cf_financing_cr","net_cash_flow_cr"]
    load_fact_table(conn, "cash_flow", "cash_flow.xlsx", cols)


def load_financial_ratios(conn):
    ratios_df = pd.read_excel(RAW_DIR / "financial_ratios.xlsx")
    share_df = pd.read_excel(RAW_DIR / "shareholding_pattern.xlsx")
    rows_read = len(ratios_df)

    merged = ratios_df.merge(
        share_df[["co_code","fy","promoter_pct","fii_pct","dii_pct","public_pct"]],
        on=["co_code","fy"], how="left"
    )
    valid_company_ids = set(pd.read_sql("SELECT company_id FROM companies", conn)["company_id"])
    rejected = 0
    clean_rows = []
    for _, r in merged.iterrows():
        try:
            cid = int(r["co_code"])
            if cid not in valid_company_ids:
                rejected += 1
                continue
            fy = normalize_year(r["fy"])
            clean_rows.append({
                "company_id": cid, "fiscal_year": fy,
                "roe_pct": r.get("roe_pct"), "roce_pct": r.get("roce_pct"),
                "debt_to_equity": r.get("debt_to_equity"), "current_ratio": r.get("current_ratio"),
                "pe_ratio": r.get("pe_ratio"), "pb_ratio": r.get("pb_ratio"),
                "dividend_yield_pct": r.get("dividend_yield_pct"),
                "promoter_pct": r.get("promoter_pct"), "fii_pct": r.get("fii_pct"),
                "dii_pct": r.get("dii_pct"), "public_pct": r.get("public_pct"),
            })
        except (ValueError, TypeError):
            rejected += 1
    clean_df = pd.DataFrame(clean_rows).drop_duplicates(subset=["company_id","fiscal_year"], keep="last")
    clean_df.to_sql("financial_ratios", conn, if_exists="append", index=False)
    _log("financial_ratios", "financial_ratios.xlsx + shareholding_pattern.xlsx",
         rows_read, len(clean_df), rejected)


def load_stock_prices(conn):
    df = pd.read_excel(RAW_DIR / "stock_prices.xlsx")
    rows_read = len(df)
    valid_company_ids = set(pd.read_sql("SELECT company_id FROM companies", conn)["company_id"])
    rejected = 0
    clean_rows = []
    for _, r in df.iterrows():
        try:
            cid = int(r["co_code"])
            if cid not in valid_company_ids:
                rejected += 1
                continue
            clean_rows.append({
                "company_id": cid, "price_date": str(r["price_date"])[:10],
                "open": r.get("open"), "high": r.get("high"), "low": r.get("low"),
                "close": r.get("close"), "volume": r.get("volume"),
            })
        except (ValueError, TypeError):
            rejected += 1
    clean_df = pd.DataFrame(clean_rows).drop_duplicates(subset=["company_id","price_date"], keep="last")
    clean_df.to_sql("stock_prices", conn, if_exists="append", index=False)
    _log("stock_prices", "stock_prices.xlsx", rows_read, len(clean_df), rejected)


def load_peer_groups(conn):
    df = pd.read_excel(RAW_DIR / "peer_groups.xlsx")
    rows_read = len(df)
    valid_company_ids = set(pd.read_sql("SELECT company_id FROM companies", conn)["company_id"])
    rejected = 0
    clean_rows = []
    for _, r in df.iterrows():
        cid, peer_id_ = r.get("company_id"), r.get("peer_company_id")
        if cid in valid_company_ids and peer_id_ in valid_company_ids:
            clean_rows.append(r.to_dict())
        else:
            rejected += 1
    clean_df = pd.DataFrame(clean_rows)
    clean_df.to_sql("peer_groups", conn, if_exists="append", index=False)
    _log("peer_groups", "peer_groups.xlsx", rows_read, len(clean_df), rejected)


def load_documents(conn):
    ar_df = pd.read_excel(RAW_DIR / "annual_reports.xlsx")
    cr_df = pd.read_excel(RAW_DIR / "credit_ratings.xlsx")
    rows_read = len(ar_df) + len(cr_df)
    valid_company_ids = set(pd.read_sql("SELECT company_id FROM companies", conn)["company_id"])

    combined = pd.concat([ar_df, cr_df], ignore_index=True)
    if "rating" not in combined.columns:
        combined["rating"] = None
    rejected = 0
    clean_rows = []
    for _, r in combined.iterrows():
        cid = r.get("co_code")
        if cid not in valid_company_ids:
            rejected += 1
            continue
        clean_rows.append({
            "doc_id": r["doc_id"], "company_id": cid, "doc_type": r["doc_type"],
            "doc_year": r.get("doc_year"), "filed_date": r.get("filed_date"),
            "doc_url": r.get("doc_url"), "rating": r.get("rating"),
        })
    clean_df = pd.DataFrame(clean_rows)
    clean_df.to_sql("documents", conn, if_exists="append", index=False)
    _log("documents", "annual_reports.xlsx + credit_ratings.xlsx", rows_read, len(clean_df), rejected)


def load_pros_and_cons(conn):
    df = pd.read_excel(RAW_DIR / "pros_and_cons.xlsx")
    rows_read = len(df)
    valid_company_ids = set(pd.read_sql("SELECT company_id FROM companies", conn)["company_id"])
    rejected = 0
    clean_rows = []
    for _, r in df.iterrows():
        cid = r.get("co_code")
        if cid not in valid_company_ids or r.get("type") not in ("Pro", "Con"):
            rejected += 1
            continue
        clean_rows.append({
            "pc_id": r["pc_id"], "company_id": cid, "type": r["type"], "statement": r["statement"],
        })
    clean_df = pd.DataFrame(clean_rows)
    clean_df.to_sql("pros_and_cons", conn, if_exists="append", index=False)
    _log("pros_and_cons", "pros_and_cons.xlsx", rows_read, len(clean_df), rejected)


def run_full_load():
    conn = init_db()
    load_sectors(conn)
    load_companies(conn)
    load_profit_and_loss(conn)
    load_balance_sheet(conn)
    load_cash_flow(conn)
    load_financial_ratios(conn)
    load_stock_prices(conn)
    load_peer_groups(conn)
    load_documents(conn)
    load_pros_and_cons(conn)
    conn.commit()

    fk_violations = conn.execute("PRAGMA foreign_key_check").fetchall()

    audit_df = pd.DataFrame(audit_rows)
    audit_df.to_csv(OUTPUT_DIR / "load_audit.csv", index=False)

    print(audit_df.to_string(index=False))
    print(f"\nPRAGMA foreign_key_check violations: {len(fk_violations)}")
    print(f"Load audit written to {OUTPUT_DIR / 'load_audit.csv'}")

    conn.close()
    return audit_df, fk_violations


if __name__ == "__main__":
    run_full_load()
