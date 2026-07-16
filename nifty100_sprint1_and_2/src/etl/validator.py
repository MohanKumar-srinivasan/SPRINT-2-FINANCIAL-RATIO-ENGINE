"""
validator.py
Day 03 deliverable — implements 16 data quality (DQ) rules against the loaded
nifty100.db and writes output/validation_failures.csv with severity levels
(CRITICAL / WARNING). CRITICAL failures must be resolved before Day 05 load
sign-off per the sprint exit criteria.
"""
import sqlite3
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DB_PATH = ROOT / "db" / "nifty100.db"
OUTPUT_DIR = ROOT / "output"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

BS_BALANCE_TOLERANCE_PCT = 1.0
OPM_TOLERANCE_PCT = 2.0

failures = []


def _flag(rule_id, severity, table, description, offending_df):
    n = len(offending_df)
    if n > 0:
        failures.append({
            "rule_id": rule_id, "severity": severity, "table": table,
            "description": description, "rows_affected": n,
            "sample_keys": ", ".join(map(str, offending_df.head(5).to_dict("records"))),
        })
    else:
        failures.append({
            "rule_id": rule_id, "severity": severity, "table": table,
            "description": description, "rows_affected": 0, "sample_keys": "",
        })


def run_validation(db_path=DB_PATH):
    global failures
    failures = []
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON")

    companies = pd.read_sql("SELECT * FROM companies", conn)
    pl = pd.read_sql("SELECT * FROM profit_and_loss", conn)
    bs = pd.read_sql("SELECT * FROM balance_sheet", conn)
    cf = pd.read_sql("SELECT * FROM cash_flow", conn)
    ratios = pd.read_sql("SELECT * FROM financial_ratios", conn)
    prices = pd.read_sql("SELECT * FROM stock_prices", conn)
    peers = pd.read_sql("SELECT * FROM peer_groups", conn)
    docs = pd.read_sql("SELECT * FROM documents", conn)

    # DQ-01: PK uniqueness on companies.company_id
    dupe_co = companies[companies.duplicated("company_id", keep=False)][["company_id"]]
    _flag("DQ-01", "CRITICAL", "companies", "Primary key (company_id) must be unique", dupe_co)

    # DQ-02: (company_id, fiscal_year) composite PK uniqueness across all fact tables
    for name, df in [("profit_and_loss", pl), ("balance_sheet", bs), ("cash_flow", cf), ("financial_ratios", ratios)]:
        dupe = df[df.duplicated(["company_id", "fiscal_year"], keep=False)][["company_id", "fiscal_year"]]
        _flag("DQ-02", "CRITICAL", name, "(company_id, fiscal_year) composite key must be unique", dupe)

    # DQ-03: FK integrity — every fact-table company_id must exist in companies
    valid_ids = set(companies["company_id"])
    for name, df in [("profit_and_loss", pl), ("balance_sheet", bs), ("cash_flow", cf),
                      ("financial_ratios", ratios), ("stock_prices", prices),
                      ("peer_groups", peers), ("documents", docs)]:
        orphans = df[~df["company_id"].isin(valid_ids)][["company_id"]]
        _flag("DQ-03", "CRITICAL", name, "company_id must exist in companies (FK integrity)", orphans)

    # DQ-04: Balance sheet must balance within tolerance
    #   total_liabilities_cr ≈ total_assets_cr (within 1%)
    bs_check = bs.copy()
    bs_check["pct_diff"] = (
        (bs_check["total_liabilities_cr"] - bs_check["total_assets_cr"]).abs()
        / bs_check["total_liabilities_cr"].abs().replace(0, pd.NA)
    ) * 100
    bs_fail = bs_check[bs_check["pct_diff"] > BS_BALANCE_TOLERANCE_PCT][["company_id", "fiscal_year", "pct_diff"]]
    _flag("DQ-04", "CRITICAL", "balance_sheet",
          f"total_liabilities_cr vs total_assets_cr must balance within {BS_BALANCE_TOLERANCE_PCT}%", bs_fail)

    # DQ-05: OPM cross-check — reported opm_pct ≈ ebitda_cr / sales_cr * 100 (within tolerance)
    pl_check = pl.copy()
    pl_check["implied_opm"] = (pl_check["ebitda_cr"] / pl_check["sales_cr"].replace(0, pd.NA)) * 100
    pl_check["opm_diff"] = (pl_check["opm_pct"] - pl_check["implied_opm"]).abs()
    opm_fail = pl_check[pl_check["opm_diff"] > OPM_TOLERANCE_PCT][["company_id", "fiscal_year", "opm_diff"]]
    _flag("DQ-05", "WARNING", "profit_and_loss",
          f"Reported opm_pct vs implied (ebitda/sales) must match within {OPM_TOLERANCE_PCT}pp", opm_fail)

    # DQ-06: Positive sales
    neg_sales = pl[pl["sales_cr"] <= 0][["company_id", "fiscal_year", "sales_cr"]]
    _flag("DQ-06", "CRITICAL", "profit_and_loss", "sales_cr must be strictly positive", neg_sales)

    # DQ-07: Non-null critical fields in companies
    null_crit = companies[companies["company_name"].isna() | companies["ticker"].isna()]
    _flag("DQ-07", "CRITICAL", "companies", "company_name and ticker must not be null", null_crit)

    # DQ-08: fiscal_year within valid range
    for name, df in [("profit_and_loss", pl), ("balance_sheet", bs), ("cash_flow", cf), ("financial_ratios", ratios)]:
        bad_fy = df[(df["fiscal_year"] < 2000) | (df["fiscal_year"] > 2035)][["company_id", "fiscal_year"]]
        _flag("DQ-08", "CRITICAL", name, "fiscal_year must be within [2000, 2035]", bad_fy)

    # DQ-09: stock_prices — high >= low, high >= open, high >= close, low <= open, low <= close
    price_bad = prices[(prices["high"] < prices["low"]) |
                        (prices["high"] < prices["open"]) |
                        (prices["high"] < prices["close"]) |
                        (prices["low"] > prices["open"]) |
                        (prices["low"] > prices["close"])][["company_id", "price_date"]]
    _flag("DQ-09", "CRITICAL", "stock_prices", "OHLC values must satisfy high>=all, low<=all", price_bad)

    # DQ-10: stock_prices — non-negative volume
    neg_vol = prices[prices["volume"] < 0][["company_id", "price_date", "volume"]]
    _flag("DQ-10", "CRITICAL", "stock_prices", "volume must be non-negative", neg_vol)

    # DQ-11: financial_ratios — current_ratio must be positive
    neg_cr = ratios[ratios["current_ratio"] <= 0][["company_id", "fiscal_year", "current_ratio"]]
    _flag("DQ-11", "WARNING", "financial_ratios", "current_ratio should be positive", neg_cr)

    # DQ-12: financial_ratios — shareholding percentages should sum to ~100%
    ratios_check = ratios.copy()
    ratios_check["holding_sum"] = (ratios_check[["promoter_pct","fii_pct","dii_pct","public_pct"]]
                                    .sum(axis=1, skipna=True))
    holding_fail = ratios_check[(ratios_check["holding_sum"] - 100).abs() > 2][
        ["company_id", "fiscal_year", "holding_sum"]]
    _flag("DQ-12", "WARNING", "financial_ratios", "promoter+fii+dii+public pct should sum to ~100%", holding_fail)

    # DQ-13: peer_groups — company_id must differ from peer_company_id (no self-peering)
    self_peer = peers[peers["company_id"] == peers["peer_company_id"]][["peer_id","company_id"]]
    _flag("DQ-13", "CRITICAL", "peer_groups", "company_id must not equal peer_company_id", self_peer)

    # DQ-14: peer_groups — peer_company_id must exist in companies (explicit second FK check)
    orphan_peers = peers[~peers["peer_company_id"].isin(valid_ids)][["peer_id","peer_company_id"]]
    _flag("DQ-14", "CRITICAL", "peer_groups", "peer_company_id must exist in companies", orphan_peers)

    # DQ-15: documents — doc_type must be a recognized value
    valid_doc_types = {"Annual Report", "Credit Rating"}
    bad_doc_type = docs[~docs["doc_type"].isin(valid_doc_types)][["doc_id","doc_type"]]
    _flag("DQ-15", "WARNING", "documents", "doc_type must be one of the recognized values", bad_doc_type)

    # DQ-16: cash_flow — net_cash_flow_cr should equal sum of the three components (within rounding)
    cf_check = cf.copy()
    cf_check["implied_net"] = cf_check["cf_operations_cr"] + cf_check["cf_investing_cr"] + cf_check["cf_financing_cr"]
    cf_check["diff"] = (cf_check["net_cash_flow_cr"] - cf_check["implied_net"]).abs()
    cf_fail = cf_check[cf_check["diff"] > 0.5][["company_id","fiscal_year","diff"]]
    _flag("DQ-16", "WARNING", "cash_flow",
          "net_cash_flow_cr should equal cf_operations+cf_investing+cf_financing (±0.5cr rounding)", cf_fail)

    conn.close()

    failures_df = pd.DataFrame(failures)
    failures_df.to_csv(OUTPUT_DIR / "validation_failures.csv", index=False)

    critical_failures = failures_df[(failures_df["severity"] == "CRITICAL") & (failures_df["rows_affected"] > 0)]
    print(failures_df.to_string(index=False))
    print(f"\nTotal DQ rules evaluated: {failures_df['rule_id'].nunique()}")
    print(f"CRITICAL rules with violations: {len(critical_failures)}")
    print(f"Validation report written to {OUTPUT_DIR / 'validation_failures.csv'}")

    return failures_df, critical_failures


if __name__ == "__main__":
    run_validation()
