"""
tests/kpi/test_cagr.py
Sprint 2, Day 10 unit tests for src/analytics/cagr.py
10 tests: normal CAGR, and all 6 edge case flags, plus window-computation tests.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import pytest
from src.analytics.cagr import compute_cagr, compute_growth_metric_windows


def test_cagr_normal_case():
    cagr, flag = compute_cagr(100, 200, 5, 5)
    assert flag is None
    assert cagr == pytest.approx(14.8698, abs=1e-3)


def test_cagr_turnaround_flag():
    cagr, flag = compute_cagr(-50, 100, 5, 5)
    assert cagr is None
    assert flag == "TURNAROUND"


def test_cagr_decline_to_loss_flag():
    cagr, flag = compute_cagr(100, -50, 5, 5)
    assert cagr is None
    assert flag == "DECLINE_TO_LOSS"


def test_cagr_both_negative_flag():
    cagr, flag = compute_cagr(-50, -20, 5, 5)
    assert cagr is None
    assert flag == "BOTH_NEGATIVE"


def test_cagr_zero_base_flag():
    cagr, flag = compute_cagr(0, 100, 5, 5)
    assert cagr is None
    assert flag == "ZERO_BASE"


def test_cagr_insufficient_data_flag():
    cagr, flag = compute_cagr(100, 200, 5, 3)
    assert cagr is None
    assert flag == "INSUFFICIENT"


def test_cagr_positive_positive_3yr_window():
    cagr, flag = compute_cagr(1000, 1331, 3, 3)
    assert flag is None
    assert cagr == pytest.approx(10.0, abs=1e-2)


def test_growth_metric_windows_normal_full_history():
    series = {2015: 100, 2018: 133.1, 2020: 161.05, 2025: 259.37}
    result = compute_growth_metric_windows(series, windows=(3, 5, 10))
    assert result["cagr_5yr"][1] is None  # 2025-5=2020 present
    assert result["cagr_5yr"][0] == pytest.approx(9.9998, abs=1e-2)


def test_growth_metric_windows_missing_start_year_insufficient():
    series = {2020: 100, 2025: 200}  # only 5yr window has both endpoints
    result = compute_growth_metric_windows(series, windows=(3, 5, 10))
    assert result["cagr_3yr"][1] == "INSUFFICIENT"
    assert result["cagr_10yr"][1] == "INSUFFICIENT"
    assert result["cagr_5yr"][1] is None


def test_growth_metric_windows_empty_series():
    result = compute_growth_metric_windows({}, windows=(3, 5, 10))
    assert all(v[1] == "INSUFFICIENT" for v in result.values())
