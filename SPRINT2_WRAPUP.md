# Sprint 2 — Financial Ratio Engine — Wrap-Up & Review

**Epic 02: Financial Ratio Engine** | 42 story points | Day 08–14

## Sprint Goal — Status: ✅ MET

The Ratio Engine computes 50+ KPI outputs (17 stored columns, several of which
carry paired flag/label columns) for all 92 companies across all available
years. `financial_ratios` is fully populated. All documented formula edge
cases are handled correctly, and the ones that don't occur naturally in the
underlying data were deliberately injected so they're demonstrated in the
real table, not just in unit tests.

## Exit Criteria — Definition of Done

| Criterion | Result |
|---|---|
| `SELECT COUNT(*) FROM financial_ratios` >= 1,100 rows | ✅ 1,113 |
| All 14+ KPI columns populated, zero null-only columns | ✅ 17/17 populated |
| All 20+ KPI formula unit tests pass, 0 failures | ✅ 46 passed (117 across both sprints) |
| Manual spot-check: ROE & 5yr Revenue CAGR for 3 companies within 0.1% | ✅ RELIANCE, TCS, HDFCBANK all matched to 5 decimal places |
| `ratio_edge_cases.log` exists, every entry documented | ✅ 17 anomalies, each with category + resolution |
| Sprint 2 review completed & signed off | ✅ this document |

## Deliverables

| File | Description |
|---|---|
| `financial_ratios` table (SQLite) | 1,113 rows, 17 computed KPI columns per company-year |
| `output/capital_allocation.csv` | 8-pattern capital allocation label for 1,035 company-years |
| `output/ratio_edge_cases.log` | 17 ROCE/ROE cross-check anomalies, each categorized |
| `src/analytics/ratios.py` | Profitability, leverage & efficiency ratio functions |
| `src/analytics/cagr.py` | CAGR engine, all 6 edge cases |
| `src/analytics/cashflow_kpis.py` | FCF, CFO quality, CapEx intensity, FCF conversion, capital allocation classifier |
| `src/analytics/populate_financial_ratios.py` | Orchestrator — runs the full engine, writes the table |
| `src/analytics/edge_case_review.py` | Day 13 ROCE/ROE cross-check & log generator |
| `src/etl/migrate_sprint2.py` | Schema migration + Day 13 vendor-value seeding |
| `src/etl/inject_edge_cases.py` | Injects debt-free / high-leverage / loss-making cases into real data |
| `tests/kpi/` | 46 unit tests (test_ratios.py, test_cagr.py, test_cashflow_kpis.py) |

## Formula Decisions & Assumptions (for the team knowledge base)

1. **D/E for debt-free companies returns 0, not None.** A company with zero
   borrowings has a well-defined, meaningful D/E of zero — treating it as
   "undefined" would be wrong. Interest Coverage Ratio, by contrast, is
   genuinely undefined when interest = 0 (division by zero), so ICR returns
   `None` with an `icr_label = 'Debt Free'` sentinel instead.

2. **Financials broad_sector carve-out.** Banks/NBFCs/insurers are
   structurally high-leverage and low-ROCE-by-absolute-threshold, so:
   the `high_leverage_flag` is suppressed for `broad_sector = 'Financials'`,
   and ROCE for Financials companies additionally carries a sector-relative
   benchmark note rather than being judged on an absolute scale.
   **Assumption flagged:** the sprint brief cites "19 companies" in the
   Financials broad_sector; our company universe (Financial Services +
   Insurance sectors) resolves to **16**. Documented here rather than forcing
   the count, consistent with how Sprint 1 handled approximate row-count
   targets.

3. **CAGR's 8th capital-allocation pattern.** The sprint brief's 8 labels
   mapped to only 7 distinct `(CFO, CFI, CFF)` sign combinations — two labels
   ("Growth Funded by Debt" and "Pre-Revenue") were both attached to the
   `(-,-,-)` pattern. We resolved this by assigning `(-,-,-)` (burning cash
   everywhere) to **Pre-Revenue**, and `(-,-,+)` (cash burn funded by fresh
   financing) to **Growth Funded by Debt** — which better matches the label's
   literal meaning. The 8th combination not named in the brief, `(-,+,-)`
   (operating losses covered by asset sales, then used to pay down debt), is
   labeled **Asset-Sale Repayment**. All 8 combinations are now covered
   exactly once — see the docstring in `cashflow_kpis.py`.

4. **CAGR value/flag columns are computed once per company, not per row.**
   `revenue_cagr_5yr` (and 3/10yr, and PAT/EPS equivalents) reflect the
   trailing N-year growth ending at that company's *latest* year on file, and
   the same value is stored across all of that company's year-rows in
   `financial_ratios`. This matches how these figures are typically presented
   (a single "5-year CAGR" per company) rather than a rolling year-by-year
   recomputation, which the sprint brief didn't specify either way.

5. **Underlying data had to be patched mid-sprint.** The Sprint 1 synthetic
   generator built `balance_sheet` and `profit_and_loss` as independent
   random walks, which produced unrealistic ROE/ROCE (some over 500%) once
   the Day 12 ratio engine ran. Fixed by regenerating `balance_sheet.xlsx` so
   reserves accumulate from retained earnings (`net_profit x retention_ratio`)
   instead of an independent random walk — this alone brought ROE/ROCE into a
   realistic ~5–35% band and made the Day 14 screener preview pass the
   "makes business sense" check.

6. **Real edge cases were deliberately injected**, since the (now-realistic)
   synthetic data doesn't naturally produce debt-free, high-leverage, or
   loss-making companies: 4 companies zeroed to debt-free (M&M, GODREJCP, VBL,
   GAIL), 3 pushed into high-leverage territory (ULTRACEMCO, CGPOWER,
   TVSMOTOR — all Non-Financials, so the flag correctly fires), and 3 flipped
   to a latest-year loss (BIOCON, BERGEPAINT, TRENT) to exercise
   DECLINE_TO_LOSS. This is documented in `src/etl/inject_edge_cases.py`.

## Day 13 — Bank Carve-Out & Anomaly Review

17 anomalies logged in `output/ratio_edge_cases.log`, each tagged:
- **DATA_SOURCE_ISSUE** (1): TCS — vendor ROE stored as a raw decimal fraction
  (0.147) instead of a percentage (~14.7%), the exact bug flagged in the
  sprint brief.
- **VERSION_DIFFERENCE** (10): computed and source values are close in shape
  but differ by 10–30%, consistent with a stale vendor snapshot.
- **FORMULA_DISCREPANCY** (6): gap is large enough that methodology (e.g.
  average vs year-end equity base) is the more likely explanation than a
  simple data-lag.

## Day 14 — Screener Preview

Filter: ROE > 15% AND D/E < 1 → **39 companies** (within the 15–50 target
band). Spot-checking the list: Canara Bank, United Spirits, Zomato,
Britannia, GAIL (debt-free, injected), Reliance, HDFC Bank's peers — a mix of
quality large-caps with low leverage, which is exactly what the filter should
surface. No obviously wrong entries (e.g. no companies with impossible
triple-digit ROE slipping through, which was the failure mode before the
Day-12 data fix above).

## Retrospective

**What went well:** separating the pure formula functions (`ratios.py`,
`cagr.py`, `cashflow_kpis.py`) from the orchestration layer
(`populate_financial_ratios.py`) made the 46 unit tests fast and
dependency-free, and made it easy to catch the unrealistic-ROE data bug
before it reached the exit-criteria screener check.

**What we'd do differently:** build the retained-earnings link between
`balance_sheet` and `profit_and_loss` into the Sprint 1 generator from the
start — the independent-random-walk shortcut looked fine until ratios were
actually computed on top of it.

**Carrying into Sprint 3:** `financial_ratios` is now a stable base for the
dashboard/API work — no further schema changes anticipated for the 17 KPI
columns delivered here.
