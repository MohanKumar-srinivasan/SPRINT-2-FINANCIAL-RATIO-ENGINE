"""
src/analytics/ratios.py
Sprint 2, Day 08-09 — Profitability, Leverage & Efficiency Ratios.

All functions operate on a single company-year record (dict-like with the
raw financial fields) and return either a numeric value or None per the
documented edge-case rules. Logging of cross-check mismatches (e.g. OPM)
is handled by the caller (populate_financial_ratios.py), which passes a
`log_fn` callback so this module stays side-effect-free and unit-testable.

Note on Financials-sector handling: several ratios treat companies in the
'Financials' broad_sector differently (sector-relative ROCE benchmark,
suppressed high-leverage flag) because high leverage/low ROCE-by-absolute-
threshold is structurally normal for banks/NBFCs/insurers.
"""
from typing import Optional, Callable

FINANCIALS_BROAD_SECTOR = "Financials"
HIGH_DE_THRESHOLD = 5.0
LOW_ICR_THRESHOLD = 1.5
OPM_CROSSCHECK_TOLERANCE_PP = 1.0  # percentage points


# =====================================================================
# DAY 08 — Profitability Ratios
# =====================================================================
def net_profit_margin(net_profit_cr: float, sales_cr: float) -> Optional[float]:
    """Net Profit Margin = net_profit / sales x 100. None if sales == 0."""
    if sales_cr is None or sales_cr == 0:
        return None
    return round((net_profit_cr / sales_cr) * 100, 4)


def operating_profit_margin(ebit_cr: float, sales_cr: float,
                             reported_opm_pct: Optional[float] = None,
                             log_fn: Optional[Callable] = None,
                             context: Optional[dict] = None) -> Optional[float]:
    """
    Operating Profit Margin = operating_profit (EBIT) / sales x 100.
    Cross-checks the computed value against the reported opm_pct field
    (from the P&L source) and calls log_fn if they differ by > 1 percentage point.
    """
    if sales_cr is None or sales_cr == 0:
        return None
    computed = round((ebit_cr / sales_cr) * 100, 4)
    if reported_opm_pct is not None and log_fn is not None:
        diff = abs(computed - reported_opm_pct)
        if diff > OPM_CROSSCHECK_TOLERANCE_PP:
            log_fn({
                "rule": "OPM_CROSSCHECK_MISMATCH",
                "computed_opm_pct": computed,
                "reported_opm_pct": reported_opm_pct,
                "diff_pp": round(diff, 4),
                **(context or {}),
            })
    return computed


def return_on_equity(net_profit_cr: float, equity_capital_cr: float, reserves_cr: float) -> Optional[float]:
    """ROE = net_profit / (equity_capital + reserves) x 100. None if equity+reserves <= 0."""
    denom = (equity_capital_cr or 0) + (reserves_cr or 0)
    if denom <= 0:
        return None
    return round((net_profit_cr / denom) * 100, 4)


def return_on_capital_employed(ebit_cr: float, equity_capital_cr: float, reserves_cr: float,
                                borrowings_cr: float, broad_sector: str = "Non-Financials",
                                sector_median_roce: Optional[float] = None) -> Optional[dict]:
    """
    ROCE = EBIT / (equity_capital + reserves + borrowings) x 100.
    For companies in the Financials broad_sector, an absolute-threshold reading is
    misleading (capital structure is structurally different), so we also attach a
    sector-relative benchmark comparison rather than judging ROCE on its own.
    Returns a dict: {'roce_pct': float|None, 'benchmark_note': str|None}
    """
    denom = (equity_capital_cr or 0) + (reserves_cr or 0) + (borrowings_cr or 0)
    if denom <= 0:
        return {"roce_pct": None, "benchmark_note": None}
    roce = round((ebit_cr / denom) * 100, 4)

    note = None
    if broad_sector == FINANCIALS_BROAD_SECTOR and sector_median_roce is not None:
        note = "above sector median" if roce >= sector_median_roce else "below sector median"
    return {"roce_pct": roce, "benchmark_note": note}


def return_on_assets(net_profit_cr: float, total_assets_cr: float) -> Optional[float]:
    """ROA = net_profit / total_assets x 100. None if total_assets == 0."""
    if total_assets_cr is None or total_assets_cr == 0:
        return None
    return round((net_profit_cr / total_assets_cr) * 100, 4)


# =====================================================================
# DAY 09 — Leverage & Efficiency Ratios
# =====================================================================
def debt_to_equity(borrowings_cr: float, equity_capital_cr: float, reserves_cr: float) -> float:
    """
    D/E = borrowings / (equity_capital + reserves).
    Returns 0 (NOT None) if borrowings == 0 — a debt-free company has a
    well-defined D/E of zero, unlike ratios whose denominator is undefined.
    """
    denom = (equity_capital_cr or 0) + (reserves_cr or 0)
    if not borrowings_cr:
        return 0.0
    if denom <= 0:
        return float("inf")
    return round(borrowings_cr / denom, 4)


def high_leverage_flag(de_ratio: float, broad_sector: str) -> bool:
    """True if D/E > 5 AND company is NOT in the Financials broad_sector."""
    if broad_sector == FINANCIALS_BROAD_SECTOR:
        return False
    return de_ratio is not None and de_ratio > HIGH_DE_THRESHOLD


def interest_coverage_ratio(operating_profit_cr: float, other_income_cr: float,
                             interest_cr: float) -> dict:
    """
    ICR = (operating_profit + other_income) / interest.
    Debt-free companies (interest == 0) get icr=None with icr_label='Debt Free'
    rather than an error or an infinite value.
    Returns {'icr': float|None, 'icr_label': str|None, 'icr_warning_flag': bool}
    """
    if not interest_cr:
        return {"icr": None, "icr_label": "Debt Free", "icr_warning_flag": False}
    icr = round(((operating_profit_cr or 0) + (other_income_cr or 0)) / interest_cr, 4)
    return {"icr": icr, "icr_label": None, "icr_warning_flag": icr < LOW_ICR_THRESHOLD}


def net_debt(borrowings_cr: float, investments_cr: float) -> float:
    """Net Debt = borrowings - investments (investments used as a liquid-asset proxy)."""
    return round((borrowings_cr or 0) - (investments_cr or 0), 4)


def asset_turnover(sales_cr: float, total_assets_cr: float) -> Optional[float]:
    """Asset Turnover = sales / total_assets. None if total_assets == 0."""
    if total_assets_cr is None or total_assets_cr == 0:
        return None
    return round(sales_cr / total_assets_cr, 4)
