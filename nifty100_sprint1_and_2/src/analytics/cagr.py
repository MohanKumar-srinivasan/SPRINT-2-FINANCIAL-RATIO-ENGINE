"""
src/analytics/cagr.py
Sprint 2, Day 10 — CAGR Engine for Revenue, PAT, and EPS growth metrics.

CAGR = ((end/start)^(1/n) - 1) x 100

Six edge cases, each returning (None, flag) instead of a numeric CAGR when
the math would be misleading or undefined:
  1. Positive start, Positive end  -> compute normally, flag=None
  2. Positive start, Negative end  -> None, flag='DECLINE_TO_LOSS'
  3. Negative start, Positive end  -> None, flag='TURNAROUND'
  4. Negative start, Negative end  -> None, flag='BOTH_NEGATIVE'
  5. start == 0                    -> None, flag='ZERO_BASE'
  6. fewer than n years of data    -> None, flag='INSUFFICIENT'

The CAGR value and its flag are always returned as a pair so callers can
store them in adjacent columns (e.g. revenue_cagr_5yr, revenue_cagr_5yr_flag).
"""
from typing import Optional, Tuple


def compute_cagr(start_value: Optional[float], end_value: Optional[float],
                  n_years: int, years_available: int) -> Tuple[Optional[float], Optional[str]]:
    """
    Returns (cagr_pct, flag). cagr_pct is None whenever flag is not None.
    n_years: the requested window (3, 5, or 10).
    years_available: how many years of data actually separate start and end
                      (must be >= n_years, else INSUFFICIENT).
    """
    if years_available < n_years or start_value is None or end_value is None:
        return None, "INSUFFICIENT"

    if start_value == 0:
        return None, "ZERO_BASE"

    if start_value > 0 and end_value > 0:
        cagr = ((end_value / start_value) ** (1.0 / n_years) - 1) * 100
        return round(cagr, 4), None

    if start_value > 0 and end_value < 0:
        return None, "DECLINE_TO_LOSS"

    if start_value < 0 and end_value > 0:
        return None, "TURNAROUND"

    if start_value < 0 and end_value < 0:
        return None, "BOTH_NEGATIVE"

    # end_value == 0 with start != 0 falls through to a plain-vanilla case only
    # when start > 0; treat as decline-to-(near)zero, i.e. DECLINE_TO_LOSS-style
    if start_value > 0 and end_value == 0:
        return None, "DECLINE_TO_LOSS"

    return None, "INSUFFICIENT"  # defensive fallback, should not normally hit


def compute_growth_metric_windows(series_by_year: dict, windows=(3, 5, 10)) -> dict:
    """
    series_by_year: {fiscal_year: value} for a single company & single metric
                     (revenue, PAT, or EPS), sorted or unsorted.
    Returns a dict like:
      {'cagr_3yr': (val, flag), 'cagr_5yr': (val, flag), 'cagr_10yr': (val, flag)}
    using the latest year as the 'end' and (latest - window) as the 'start',
    when that start year is present in the series.
    """
    if not series_by_year:
        return {f"cagr_{w}yr": (None, "INSUFFICIENT") for w in windows}

    years_sorted = sorted(series_by_year.keys())
    end_year = years_sorted[-1]
    end_value = series_by_year[end_year]

    results = {}
    for w in windows:
        start_year = end_year - w
        years_available = end_year - years_sorted[0]
        if start_year in series_by_year:
            start_value = series_by_year[start_year]
            cagr, flag = compute_cagr(start_value, end_value, w, years_available)
        else:
            cagr, flag = None, "INSUFFICIENT"
        results[f"cagr_{w}yr"] = (cagr, flag)
    return results
