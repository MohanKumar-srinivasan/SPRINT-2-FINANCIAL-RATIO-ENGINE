"""
src/analytics/cashflow_kpis.py
Sprint 2, Day 11 — Cash Flow KPIs & Capital Allocation Pattern Classifier.

Capital allocation labeling — assumption documented here since the sprint
brief's 8 labels mapped to only 7 distinct (CFO,CFI,CFF) sign combinations
(two labels were both attached to the (-,-,-) pattern in the source doc).
This implementation resolves the ambiguity as follows, covering all 8
possible sign combinations exactly once:

    CFO CFI CFF  Label
    +   -   -    Reinvestor            (or 'Shareholder Returns' if CFO/PAT >= 1.0, i.e. high cash quality)
    +   +   -    Liquidating Assets
    +   -   +    Mixed
    +   +   +    Cash Accumulator
    -   +   +    Distress Signal
    -   +   -    Asset-Sale Repayment  (not named in brief; filled to cover all 8 combos)
    -   -   +    Growth Funded by Debt (CFF positive = raising financing while burning cash ops+investing)
    -   -   -    Pre-Revenue           (burning cash on all three fronts)
"""
from typing import Optional

CAPITAL_ALLOCATION_LABELS = {
    (1, -1, -1): "Reinvestor",              # overridden to 'Shareholder Returns' when cfo_quality high
    (1, 1, -1): "Liquidating Assets",
    (1, -1, 1): "Mixed",
    (1, 1, 1): "Cash Accumulator",
    (-1, 1, 1): "Distress Signal",
    (-1, 1, -1): "Asset-Sale Repayment",
    (-1, -1, 1): "Growth Funded by Debt",
    (-1, -1, -1): "Pre-Revenue",
}


def free_cash_flow(cf_operations_cr: float, cf_investing_cr: float) -> float:
    """FCF = operating_activity + investing_activity. Negative values are allowed."""
    return round((cf_operations_cr or 0) + (cf_investing_cr or 0), 4)


def cfo_quality_score(avg_cfo_5yr: Optional[float], avg_pat_5yr: Optional[float]) -> dict:
    """
    CFO Quality Score = average(CFO)/average(PAT) over a 5-year window.
      >1.0        -> 'High Quality'
      0.5 - 1.0   -> 'Moderate'
      <0.5        -> 'Accrual Risk'
    Returns None for the ratio if PAT == 0 (undefined denominator).
    """
    if avg_pat_5yr is None or avg_pat_5yr == 0:
        return {"cfo_quality_ratio": None, "cfo_quality_label": None}
    ratio = round(avg_cfo_5yr / avg_pat_5yr, 4)
    if ratio > 1.0:
        label = "High Quality"
    elif ratio >= 0.5:
        label = "Moderate"
    else:
        label = "Accrual Risk"
    return {"cfo_quality_ratio": ratio, "cfo_quality_label": label}


def capex_intensity(cf_investing_cr: float, sales_cr: float) -> dict:
    """
    CapEx Intensity = abs(investing_activity) / sales x 100.
      <3%   -> Asset Light
      3-8%  -> Moderate
      >8%   -> Capital Intensive
    """
    if not sales_cr:
        return {"capex_intensity_pct": None, "capex_intensity_label": None}
    pct = round(abs(cf_investing_cr or 0) / sales_cr * 100, 4)
    if pct < 3:
        label = "Asset Light"
    elif pct <= 8:
        label = "Moderate"
    else:
        label = "Capital Intensive"
    return {"capex_intensity_pct": pct, "capex_intensity_label": label}


def fcf_conversion_rate(fcf_cr: float, operating_profit_cr: float) -> Optional[float]:
    """FCF Conversion Rate = FCF / operating_profit x 100. None if operating_profit == 0."""
    if not operating_profit_cr:
        return None
    return round(fcf_cr / operating_profit_cr * 100, 4)


def capital_allocation_pattern(cfo: float, cfi: float, cff: float,
                                cfo_quality_ratio: Optional[float] = None) -> dict:
    """
    Classifies a company-year into one of 8 capital-allocation patterns based
    on the signs of (CFO, CFI, CFF). Returns the signs plus the label.
    """
    cfo_sign = 1 if (cfo or 0) >= 0 else -1
    cfi_sign = 1 if (cfi or 0) >= 0 else -1
    cff_sign = 1 if (cff or 0) >= 0 else -1

    label = CAPITAL_ALLOCATION_LABELS.get((cfo_sign, cfi_sign, cff_sign), "Unclassified")
    if (cfo_sign, cfi_sign, cff_sign) == (1, -1, -1) and cfo_quality_ratio is not None and cfo_quality_ratio >= 1.0:
        label = "Shareholder Returns"

    return {
        "cfo_sign": cfo_sign, "cfi_sign": cfi_sign, "cff_sign": cff_sign,
        "pattern_label": label,
    }
