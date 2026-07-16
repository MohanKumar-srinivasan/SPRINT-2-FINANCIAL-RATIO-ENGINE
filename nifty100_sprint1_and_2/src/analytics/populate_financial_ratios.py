"""
src/analytics/populate_financial_ratios.py
Sprint 2, Day 12 — Runs the full Ratio Engine for all 92 companies across all
available years, writes 17 KPI columns into financial_ratios, and also
produces output/capital_allocation.csv (Day 11 deliverable).
"""
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import pandas as pd
import numpy as np

from src.analytics.ratios import (
    net_profit_margin, operating_profit_margin, return_on_equity,
    return_on_capital_employed, return_on_assets, debt_to_equity,
    high_leverage_flag, interest_coverage_ratio, net_debt, asset_turnover,
    FINANCIALS_BROAD_SECTOR,
)
from src.analytics.cagr import compute_growth_metric_windows
from src.analytics.cashflow_kpis import (
    free_cash_flow, cfo_quality_score, capex_intensity,
    fcf_conversion_rate, capital_allocation_pattern,
)

DB_PATH = "db/nifty100.db"
OUTPUT_DIR = Path("output")
OUTPUT_DIR.mkdir(exist_ok=True)

NEW_RATIO_COLUMNS = [
    ("net_profit_margin_pct", "REAL"), ("operating_profit_margin_pct", "REAL"),
    ("return_on_equity_pct", "REAL"), ("return_on_assets_pct", "REAL"),
    ("interest_coverage", "REAL"), ("icr_label", "TEXT"), ("icr_warning_flag", "INTEGER"),
    ("high_leverage_flag", "INTEGER"), ("asset_turnover", "REAL"), ("net_debt_cr", "REAL"),
    ("free_cash_flow_cr", "REAL"), ("capex_cr", "REAL"), ("capex_intensity_pct", "REAL"),
    ("capex_intensity_label", "TEXT"), ("fcf_conversion_rate_pct", "REAL"),
    ("earnings_per_share", "REAL"), ("book_value_per_share", "REAL"),
    ("dividend_payout_ratio_pct", "REAL"), ("total_debt_cr", "REAL"),
    ("cash_from_operations_cr", "REAL"),
    ("revenue_cagr_3yr", "REAL"), ("revenue_cagr_3yr_flag", "TEXT"),
    ("revenue_cagr_5yr", "REAL"), ("revenue_cagr_5yr_flag", "TEXT"),
    ("revenue_cagr_10yr", "REAL"), ("revenue_cagr_10yr_flag", "TEXT"),
    ("pat_cagr_3yr", "REAL"), ("pat_cagr_3yr_flag", "TEXT"),
    ("pat_cagr_5yr", "REAL"), ("pat_cagr_5yr_flag", "TEXT"),
    ("pat_cagr_10yr", "REAL"), ("pat_cagr_10yr_flag", "TEXT"),
    ("eps_cagr_3yr", "REAL"), ("eps_cagr_3yr_flag", "TEXT"),
    ("eps_cagr_5yr", "REAL"), ("eps_cagr_5yr_flag", "TEXT"),
    ("eps_cagr_10yr", "REAL"), ("eps_cagr_10yr_flag", "TEXT"),
    ("cfo_quality_ratio", "REAL"), ("cfo_quality_label", "TEXT"),
    ("composite_quality_score", "REAL"),
]


def ensure_columns(conn):
    existing = [r[1] for r in conn.execute("PRAGMA table_info(financial_ratios)").fetchall()]
    for col, coltype in NEW_RATIO_COLUMNS:
        if col not in existing:
            conn.execute(f"ALTER TABLE financial_ratios ADD COLUMN {col} {coltype}")
    conn.commit()


def load_all(conn):
    companies = pd.read_sql("SELECT * FROM companies", conn)
    pl = pd.read_sql("SELECT * FROM profit_and_loss", conn)
    bs = pd.read_sql("SELECT * FROM balance_sheet", conn)
    cf = pd.read_sql("SELECT * FROM cash_flow", conn)
    return companies, pl, bs, cf


def sector_median_roce(pl, bs, companies, broad_sector_map):
    """Precompute a rough sector-median ROCE (Financials only) for benchmarking."""
    fin_ids = [cid for cid, bs_ in broad_sector_map.items() if bs_ == FINANCIALS_BROAD_SECTOR]
    roce_vals = []
    for cid in fin_ids:
        p = pl[pl.company_id == cid].sort_values("fiscal_year")
        b = bs[bs.company_id == cid].sort_values("fiscal_year")
        if p.empty or b.empty:
            continue
        latest_p, latest_b = p.iloc[-1], b.iloc[-1]
        ebit = latest_p["ebitda_cr"] - latest_p["depreciation_cr"]
        denom = latest_b["equity_capital_cr"] + latest_b["reserves_cr"] + latest_b["borrowings_cr"]
        if denom > 0:
            roce_vals.append(ebit / denom * 100)
    return float(np.median(roce_vals)) if roce_vals else None


def run_engine():
    conn = sqlite3.connect(DB_PATH)
    ensure_columns(conn)
    companies, pl, bs, cf = load_all(conn)

    broad_sector_map = dict(zip(companies.company_id, companies.broad_sector))
    sector_roce_median = sector_median_roce(pl, bs, companies, broad_sector_map)

    capital_allocation_rows = []
    updates = 0

    for cid in companies.company_id:
        broad_sector = broad_sector_map[cid]
        p = pl[pl.company_id == cid].sort_values("fiscal_year").set_index("fiscal_year")
        b = bs[bs.company_id == cid].sort_values("fiscal_year").set_index("fiscal_year")
        c = cf[cf.company_id == cid].sort_values("fiscal_year").set_index("fiscal_year")

        revenue_series = p["sales_cr"].to_dict()
        pat_series = p["net_profit_cr"].to_dict()
        eps_series = p["eps"].to_dict()
        revenue_cagr = compute_growth_metric_windows(revenue_series)
        pat_cagr = compute_growth_metric_windows(pat_series)
        eps_cagr = compute_growth_metric_windows(eps_series)

        years = sorted(set(p.index) & set(b.index))
        for yr in years:
            prow, brow = p.loc[yr], b.loc[yr]
            crow = c.loc[yr] if yr in c.index else None

            ebit = prow["ebitda_cr"] - prow["depreciation_cr"]
            npm = net_profit_margin(prow["net_profit_cr"], prow["sales_cr"])
            opm = operating_profit_margin(ebit, prow["sales_cr"])
            roe = return_on_equity(prow["net_profit_cr"], brow["equity_capital_cr"], brow["reserves_cr"])
            roce_out = return_on_capital_employed(
                ebit, brow["equity_capital_cr"], brow["reserves_cr"], brow["borrowings_cr"],
                broad_sector=broad_sector, sector_median_roce=sector_roce_median,
            )
            roa = return_on_assets(prow["net_profit_cr"], brow["total_assets_cr"])

            de = debt_to_equity(brow["borrowings_cr"], brow["equity_capital_cr"], brow["reserves_cr"])
            hlf = high_leverage_flag(de, broad_sector)
            icr_out = interest_coverage_ratio(ebit, prow["other_income_cr"], prow["interest_cr"])
            ndebt = net_debt(brow["borrowings_cr"], brow["investments_cr"])
            aturn = asset_turnover(prow["sales_cr"], brow["total_assets_cr"])

            if crow is not None:
                fcf = free_cash_flow(crow["cf_operations_cr"], crow["cf_investing_cr"])
                capex = crow["cf_investing_cr"]
                capex_out = capex_intensity(crow["cf_investing_cr"], prow["sales_cr"])
                fcf_conv = fcf_conversion_rate(fcf, ebit)
                cfo_cr = crow["cf_operations_cr"]
                dividends = crow.get("dividends_paid_cr", None)

                cap_pattern = capital_allocation_pattern(
                    crow["cf_operations_cr"], crow["cf_investing_cr"], crow["cf_financing_cr"],
                )
                capital_allocation_rows.append({
                    "company_id": int(cid), "fiscal_year": int(yr),
                    "cfo_sign": cap_pattern["cfo_sign"], "cfi_sign": cap_pattern["cfi_sign"],
                    "cff_sign": cap_pattern["cff_sign"], "pattern_label": cap_pattern["pattern_label"],
                })
            else:
                fcf = capex = fcf_conv = cfo_cr = dividends = None
                capex_out = {"capex_intensity_pct": None, "capex_intensity_label": None}

            # 5yr CFO quality: average CFO / average PAT over trailing 5 years on file
            trailing_years = [y for y in years if yr - 4 <= y <= yr]
            cfo_vals = [c.loc[y]["cf_operations_cr"] for y in trailing_years if y in c.index]
            pat_vals = [p.loc[y]["net_profit_cr"] for y in trailing_years if y in p.index]
            avg_cfo = np.mean(cfo_vals) if cfo_vals else None
            avg_pat = np.mean(pat_vals) if pat_vals else None
            cfo_q = cfo_quality_score(avg_cfo, avg_pat) if (avg_cfo is not None and avg_pat is not None) else \
                {"cfo_quality_ratio": None, "cfo_quality_label": None}

            shares_cr = (prow["net_profit_cr"] / prow["eps"]) if prow["eps"] else None
            bvps = ((brow["equity_capital_cr"] + brow["reserves_cr"]) / shares_cr) if shares_cr else None
            payout = (dividends / prow["net_profit_cr"] * 100) if (dividends is not None and prow["net_profit_cr"]) else None

            composite = np.nanmean([x for x in [
                roe, roce_out["roce_pct"], (100 if icr_out["icr"] and icr_out["icr"] > 3 else 50 if icr_out["icr"] else None),
                (cfo_q["cfo_quality_ratio"] * 50 if cfo_q["cfo_quality_ratio"] else None),
            ] if x is not None]) if any(x is not None for x in [roe, roce_out["roce_pct"]]) else None

            conn.execute("""
                UPDATE financial_ratios SET
                    net_profit_margin_pct=?, operating_profit_margin_pct=?, return_on_equity_pct=?,
                    return_on_assets_pct=?, interest_coverage=?, icr_label=?, icr_warning_flag=?,
                    high_leverage_flag=?, asset_turnover=?, net_debt_cr=?, free_cash_flow_cr=?,
                    capex_cr=?, capex_intensity_pct=?, capex_intensity_label=?, fcf_conversion_rate_pct=?,
                    earnings_per_share=?, book_value_per_share=?, dividend_payout_ratio_pct=?,
                    total_debt_cr=?, cash_from_operations_cr=?,
                    revenue_cagr_3yr=?, revenue_cagr_3yr_flag=?, revenue_cagr_5yr=?, revenue_cagr_5yr_flag=?,
                    revenue_cagr_10yr=?, revenue_cagr_10yr_flag=?,
                    pat_cagr_3yr=?, pat_cagr_3yr_flag=?, pat_cagr_5yr=?, pat_cagr_5yr_flag=?,
                    pat_cagr_10yr=?, pat_cagr_10yr_flag=?,
                    eps_cagr_3yr=?, eps_cagr_3yr_flag=?, eps_cagr_5yr=?, eps_cagr_5yr_flag=?,
                    eps_cagr_10yr=?, eps_cagr_10yr_flag=?,
                    cfo_quality_ratio=?, cfo_quality_label=?, composite_quality_score=?,
                    roce_pct=?, debt_to_equity=?
                WHERE company_id=? AND fiscal_year=?
            """, (
                npm, opm, roe, roa, icr_out["icr"], icr_out["icr_label"], int(icr_out["icr_warning_flag"]),
                int(hlf), aturn, ndebt, fcf, capex, capex_out["capex_intensity_pct"], capex_out["capex_intensity_label"],
                fcf_conv, prow["eps"], bvps, payout, brow["borrowings_cr"], cfo_cr,
                revenue_cagr["cagr_3yr"][0], revenue_cagr["cagr_3yr"][1],
                revenue_cagr["cagr_5yr"][0], revenue_cagr["cagr_5yr"][1],
                revenue_cagr["cagr_10yr"][0], revenue_cagr["cagr_10yr"][1],
                pat_cagr["cagr_3yr"][0], pat_cagr["cagr_3yr"][1],
                pat_cagr["cagr_5yr"][0], pat_cagr["cagr_5yr"][1],
                pat_cagr["cagr_10yr"][0], pat_cagr["cagr_10yr"][1],
                eps_cagr["cagr_3yr"][0], eps_cagr["cagr_3yr"][1],
                eps_cagr["cagr_5yr"][0], eps_cagr["cagr_5yr"][1],
                eps_cagr["cagr_10yr"][0], eps_cagr["cagr_10yr"][1],
                cfo_q["cfo_quality_ratio"], cfo_q["cfo_quality_label"],
                float(composite) if composite is not None else None,
                roce_out["roce_pct"], de,
                int(cid), int(yr),
            ))
            updates += 1

    conn.commit()

    cap_df = pd.DataFrame(capital_allocation_rows)
    cap_df.to_csv(OUTPUT_DIR / "capital_allocation.csv", index=False)

    row_count = conn.execute("SELECT COUNT(*) FROM financial_ratios").fetchone()[0]
    conn.close()
    print(f"Updated {updates} company-year rows in financial_ratios")
    print(f"financial_ratios row count: {row_count}")
    print(f"capital_allocation.csv written with {len(cap_df)} rows")
    return row_count


if __name__ == "__main__":
    run_engine()
