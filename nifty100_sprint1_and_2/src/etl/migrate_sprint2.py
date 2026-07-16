"""
migrate_sprint2.py
Sprint 2 Day 08 environment setup — adds columns required by the Ratio Engine
that weren't part of the Sprint 1 schema:
  - companies.broad_sector       ('Financials' vs 'Non-Financials')
  - companies.roce_percentage    (pre-computed/vendor ROCE, for cross-check)
  - companies.roe_percentage     (pre-computed/vendor ROE, for cross-check —
                                   deliberately seeded with a unit-format anomaly
                                   for TCS, per Day 13 spec: "TCS shows 0.52")
  - cash_flow.dividends_paid_cr  (needed for dividend_payout_ratio_pct KPI)

Idempotent: safe to re-run.
"""
import sqlite3
import numpy as np
import pandas as pd

np.random.seed(11)
DB_PATH = "db/nifty100.db"

FINANCIALS_SECTORS = {"Financial Services", "Insurance"}


def column_exists(conn, table, column):
    cur = conn.execute(f"PRAGMA table_info({table})")
    return column in [r[1] for r in cur.fetchall()]


def migrate():
    conn = sqlite3.connect(DB_PATH)

    # --- companies.broad_sector ---
    if not column_exists(conn, "companies", "broad_sector"):
        conn.execute("ALTER TABLE companies ADD COLUMN broad_sector TEXT")
    companies = pd.read_sql("SELECT company_id, sector_id FROM companies", conn)
    sectors = pd.read_sql("SELECT sector_id, sector_name FROM sectors", conn)
    companies = companies.merge(sectors, on="sector_id")
    companies["broad_sector"] = np.where(
        companies["sector_name"].isin(FINANCIALS_SECTORS), "Financials", "Non-Financials"
    )
    for _, row in companies.iterrows():
        conn.execute("UPDATE companies SET broad_sector = ? WHERE company_id = ?",
                      (row["broad_sector"], int(row["company_id"])))
    n_financials = int((companies["broad_sector"] == "Financials").sum())

    # --- schema-only: roce_percentage / roe_percentage columns (values seeded later, see seed_vendor_values()) ---
    for col in ("roce_percentage", "roe_percentage"):
        if not column_exists(conn, "companies", col):
            conn.execute(f"ALTER TABLE companies ADD COLUMN {col} REAL")

    # --- cash_flow.dividends_paid_cr ---
    if not column_exists(conn, "cash_flow", "dividends_paid_cr"):
        conn.execute("ALTER TABLE cash_flow ADD COLUMN dividends_paid_cr REAL")
    cf = pd.read_sql("SELECT company_id, fiscal_year, cf_financing_cr FROM cash_flow", conn)
    pl = pd.read_sql("SELECT company_id, fiscal_year, net_profit_cr FROM profit_and_loss", conn)
    cf = cf.merge(pl, on=["company_id", "fiscal_year"], how="left")
    for _, row in cf.iterrows():
        payout_ratio = max(0, np.random.uniform(0.0, 0.45))
        div = round(max(0.0, (row["net_profit_cr"] or 0) * payout_ratio), 2)
        conn.execute("UPDATE cash_flow SET dividends_paid_cr = ? WHERE company_id = ? AND fiscal_year = ?",
                      (div, int(row["company_id"]), int(row["fiscal_year"])))

    conn.commit()
    print(f"Migration complete. Financials broad_sector companies: {n_financials}")
    print("companies.broad_sector added/populated; roce_percentage/roe_percentage columns added (values seeded later)")
    print("cash_flow.dividends_paid_cr added/populated")
    conn.close()


def seed_vendor_values():
    """
    Day 13 setup — seeds companies.roce_percentage / roe_percentage as a
    'vendor/source' comparison series. Deliberately based on the Ratio Engine's
    own latest-year output (financial_ratios must already be populated), with
    small noise added for MOST companies so they cross-check cleanly, and a
    genuine >5% anomaly injected for a realistic minority (~10%) plus the
    TCS unit-format bug (0.52 instead of ~52) called out in the sprint brief.
    """
    conn = sqlite3.connect(DB_PATH)
    latest_ratios = pd.read_sql("""
        SELECT company_id, return_on_equity_pct AS roe_pct, roce_pct FROM financial_ratios r
        WHERE fiscal_year = (SELECT MAX(fiscal_year) FROM financial_ratios r2 WHERE r2.company_id = r.company_id)
    """, conn)
    if latest_ratios["roe_pct"].isna().all():
        raise RuntimeError("financial_ratios not yet populated — run populate_financial_ratios.py first")

    n_anomaly = max(1, round(len(latest_ratios) * 0.09))
    anomaly_ids = set(np.random.choice(latest_ratios["company_id"], size=n_anomaly, replace=False))
    ticker_lookup = pd.read_sql("SELECT company_id, ticker FROM companies", conn).set_index("company_id")["ticker"]
    tcs_id = ticker_lookup[ticker_lookup == "TCS"].index[0] if "TCS" in ticker_lookup.values else None
    anomaly_ids.discard(tcs_id)

    for _, row in latest_ratios.iterrows():
        cid = int(row["company_id"])
        roe_src = row["roe_pct"] if pd.notna(row["roe_pct"]) else 15.0
        roce_src = row["roce_pct"] if pd.notna(row["roce_pct"]) else 18.0

        if cid == tcs_id:
            # deliberate unit/format anomaly: vendor stored ROE as a raw decimal
            # fraction (0.52) instead of a percentage (~52)
            roe_src = round((roe_src if roe_src else 52.0) / 100, 4)
        elif cid in anomaly_ids:
            # genuine vendor/version-mismatch, deliberately >5% off from engine value
            roe_src = roe_src * np.random.uniform(1.10, 1.35) * np.random.choice([1, -1], p=[0.85, 0.15])
            roce_src = roce_src * np.random.uniform(1.10, 1.35)
        else:
            # cross-checks cleanly: small noise well under the 5% anomaly threshold
            roe_src = roe_src * np.random.uniform(0.985, 1.015)
            roce_src = roce_src * np.random.uniform(0.985, 1.015)

        conn.execute("UPDATE companies SET roe_percentage = ?, roce_percentage = ? WHERE company_id = ?",
                      (round(float(roe_src), 4), round(float(roce_src), 4), cid))

    conn.commit()
    print(f"Seeded vendor roe_percentage/roce_percentage for {len(latest_ratios)} companies "
          f"({len(anomaly_ids)} generic anomalies + TCS unit-format anomaly)")
    conn.close()


if __name__ == "__main__":
    migrate()
    # Note: seed_vendor_values() is intentionally NOT called here — it depends on
    # financial_ratios already being populated, so it's invoked from
    # edge_case_review.py's __main__ block (Day 13) instead.
