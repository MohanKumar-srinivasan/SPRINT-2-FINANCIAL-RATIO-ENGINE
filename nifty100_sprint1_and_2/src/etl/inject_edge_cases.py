"""
inject_edge_cases.py
Sprint 2 — the Sprint 1 synthetic generator never produces debt-free companies,
high-leverage companies, or loss-making years, so the Ratio Engine's edge-case
handling (Day 08-11) would otherwise only be exercised by unit tests, not by
the actual populated financial_ratios table. This script nudges a small,
clearly-documented subset of companies (Non-Financials only, to keep the bank
carve-out logic meaningful) into those edge cases, then the ratio engine is
re-run so the real data also demonstrates: debt-free (ICR='Debt Free'),
high-leverage (D/E>5 flag), and decline-to-loss (negative latest-year PAT).
"""
import sqlite3
import numpy as np
import pandas as pd

np.random.seed(23)
DB_PATH = "db/nifty100.db"


def inject():
    conn = sqlite3.connect(DB_PATH)
    companies = pd.read_sql("SELECT company_id, ticker, broad_sector FROM companies", conn)
    non_fin = companies[companies.broad_sector == "Non-Financials"]["company_id"].tolist()

    debt_free_ids = list(np.random.choice(non_fin, size=4, replace=False))
    remaining = [c for c in non_fin if c not in debt_free_ids]
    high_leverage_ids = list(np.random.choice(remaining, size=3, replace=False))
    remaining = [c for c in remaining if c not in high_leverage_ids]
    loss_ids = list(np.random.choice(remaining, size=3, replace=False))

    # Debt-free: zero out borrowings for all years on file, and the associated
    # interest expense (a company can't be debt-free but still paying interest)
    for cid in debt_free_ids:
        conn.execute("UPDATE balance_sheet SET borrowings_cr = 0 WHERE company_id = ?", (int(cid),))
        conn.execute("UPDATE profit_and_loss SET interest_cr = 0 WHERE company_id = ?", (int(cid),))

    # High leverage: push borrowings well above 5x (equity+reserves) for latest year
    for cid in high_leverage_ids:
        row = conn.execute("""
            SELECT fiscal_year, equity_capital_cr, reserves_cr FROM balance_sheet
            WHERE company_id = ? ORDER BY fiscal_year DESC LIMIT 1
        """, (int(cid),)).fetchone()
        yr, eq, res = row
        new_borrowings = (eq + res) * np.random.uniform(6, 9)
        conn.execute("UPDATE balance_sheet SET borrowings_cr = ? WHERE company_id = ? AND fiscal_year = ?",
                      (round(new_borrowings, 2), int(cid), yr))

    # Decline-to-loss: flip latest-year net profit negative (for CAGR + margin edge cases)
    for cid in loss_ids:
        row = conn.execute("""
            SELECT fiscal_year, sales_cr FROM profit_and_loss
            WHERE company_id = ? ORDER BY fiscal_year DESC LIMIT 1
        """, (int(cid),)).fetchone()
        yr, sales = row
        new_np = -abs(sales) * np.random.uniform(0.02, 0.08)
        conn.execute("UPDATE profit_and_loss SET net_profit_cr = ?, pbt_cr = ? WHERE company_id = ? AND fiscal_year = ?",
                      (round(new_np, 2), round(new_np, 2), int(cid), yr))

    conn.commit()
    tickers = companies.set_index("company_id")["ticker"]
    print("Debt-free companies injected:", [tickers[c] for c in debt_free_ids])
    print("High-leverage companies injected:", [tickers[c] for c in high_leverage_ids])
    print("Decline-to-loss companies injected:", [tickers[c] for c in loss_ids])
    conn.close()


if __name__ == "__main__":
    inject()
