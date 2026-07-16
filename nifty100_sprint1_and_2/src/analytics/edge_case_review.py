"""
src/analytics/edge_case_review.py
Sprint 2, Day 13 — Bank ROCE Carve-Out & Edge Case Log.

Cross-checks the Ratio Engine's computed ROCE/ROE (latest fiscal year) against
the pre-computed vendor/source values on companies.roce_percentage /
roe_percentage. Anomalies (diff > 5% relative, or the TCS-style unit-format
issue) are written to output/ratio_edge_cases.log, each tagged with a category:
  - DATA_SOURCE_ISSUE   : the vendor/source figure itself looks wrong (e.g.
                           a percentage stored as a raw decimal fraction)
  - VERSION_DIFFERENCE  : figures are close in shape but off by a scale/timing
                           difference consistent with a stale vendor snapshot
  - FORMULA_DISCREPANCY : both figures are plausible in scale, so the gap is
                           most likely a methodology difference (e.g. average
                           vs year-end equity base, EBIT vs EBITDA numerator)
"""
import sqlite3
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.etl.migrate_sprint2 import seed_vendor_values

DB_PATH = "db/nifty100.db"
LOG_PATH = Path("output/ratio_edge_cases.log")
ANOMALY_THRESHOLD_PCT = 5.0


def categorize(computed: float, source: float) -> str:
    if source is not None and abs(source) < 5 and abs(computed) > 20:
        # e.g. 0.52 vendor value vs ~52 computed — off by ~100x, classic
        # percentage-vs-decimal-fraction storage bug
        return "DATA_SOURCE_ISSUE"
    rel_diff = abs(computed - source) / abs(computed) if computed else None
    if rel_diff is not None and rel_diff < 0.30:
        return "VERSION_DIFFERENCE"
    return "FORMULA_DISCREPANCY"


def run_review():
    seed_vendor_values()
    conn = sqlite3.connect(DB_PATH)
    rows = conn.execute("""
        SELECT c.company_id, c.ticker, c.company_name, c.roce_percentage, c.roe_percentage,
               r.roce_pct, r.return_on_equity_pct, r.fiscal_year
        FROM companies c
        JOIN financial_ratios r ON r.company_id = c.company_id
        WHERE r.fiscal_year = (SELECT MAX(fiscal_year) FROM financial_ratios r2 WHERE r2.company_id = c.company_id)
    """).fetchall()

    log_lines = [
        "Sprint 2 Day 13 — Ratio Edge Case Log",
        "Cross-check: engine-computed ROCE/ROE (latest fiscal year) vs companies.xlsx pre-computed values",
        f"Anomaly threshold: >{ANOMALY_THRESHOLD_PCT}% relative difference",
        "=" * 90,
        "",
    ]
    n_anomalies = 0

    for (cid, ticker, name, roce_src, roe_src, roce_computed, roe_computed, fy) in rows:
        for metric_name, computed, source in (
            ("ROCE", roce_computed, roce_src),
            ("ROE", roe_computed, roe_src),
        ):
            if computed is None or source is None or computed == 0:
                continue
            rel_diff_pct = abs(computed - source) / abs(computed) * 100
            if rel_diff_pct > ANOMALY_THRESHOLD_PCT:
                n_anomalies += 1
                category = categorize(computed, source)
                line = (
                    f"[{ticker}] {name} | FY{fy} | metric={metric_name} | "
                    f"engine_value={computed:.2f}% | source_value={source} | "
                    f"rel_diff={rel_diff_pct:.1f}% | category={category} | "
                    f"resolution=used engine value for analytics; source value shown for display only"
                )
                log_lines.append(line)

    log_lines.append("")
    log_lines.append(f"Total anomalies logged: {n_anomalies}")
    LOG_PATH.parent.mkdir(exist_ok=True)
    LOG_PATH.write_text("\n".join(log_lines))
    conn.close()
    print(f"Wrote {n_anomalies} anomalies to {LOG_PATH}")
    return n_anomalies


if __name__ == "__main__":
    run_review()
