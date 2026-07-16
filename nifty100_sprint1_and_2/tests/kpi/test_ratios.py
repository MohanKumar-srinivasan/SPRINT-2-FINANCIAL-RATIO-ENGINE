"""
tests/kpi/test_ratios.py
Sprint 2, Day 08-09 unit tests for src/analytics/ratios.py
16 tests total (8 profitability + 8 leverage/efficiency), per daily task spec.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import pytest
from src.analytics.ratios import (
    net_profit_margin, operating_profit_margin, return_on_equity,
    return_on_capital_employed, return_on_assets, debt_to_equity,
    high_leverage_flag, interest_coverage_ratio, net_debt, asset_turnover,
)


# ===================== Day 08 — Profitability (8 tests) =====================
def test_net_profit_margin_normal_case():
    assert net_profit_margin(100, 1000) == 10.0


def test_net_profit_margin_zero_sales_returns_none():
    assert net_profit_margin(100, 0) is None


def test_operating_profit_margin_normal_case():
    assert operating_profit_margin(200, 1000) == 20.0


def test_operating_profit_margin_crosscheck_logs_mismatch():
    logged = []
    operating_profit_margin(200, 1000, reported_opm_pct=15.0,
                             log_fn=lambda x: logged.append(x), context={"company_id": 1})
    assert len(logged) == 1
    assert logged[0]["rule"] == "OPM_CROSSCHECK_MISMATCH"


def test_operating_profit_margin_crosscheck_no_log_within_tolerance():
    logged = []
    operating_profit_margin(200, 1000, reported_opm_pct=20.5,
                             log_fn=lambda x: logged.append(x))
    assert len(logged) == 0


def test_return_on_equity_normal_case():
    assert return_on_equity(100, 500, 300) == pytest.approx(12.5)


def test_return_on_equity_zero_denominator_returns_none():
    assert return_on_equity(100, 0, 0) is None


def test_return_on_equity_negative_equity_returns_none():
    assert return_on_equity(100, -500, -300) is None


def test_return_on_capital_employed_normal_case():
    result = return_on_capital_employed(300, 500, 300, 200)
    assert result["roce_pct"] == 30.0


def test_return_on_assets_normal_case():
    assert return_on_assets(100, 1000) == 10.0


def test_return_on_assets_zero_total_assets_returns_none():
    assert return_on_assets(100, 0) is None


# ===================== Day 09 — Leverage & Efficiency (8 tests) =====================
def test_debt_to_equity_normal_case():
    assert debt_to_equity(200, 500, 300) == pytest.approx(0.25)


def test_debt_to_equity_debt_free_returns_zero_not_none():
    result = debt_to_equity(0, 500, 300)
    assert result == 0
    assert result is not None


def test_high_leverage_flag_triggers_for_non_financials():
    assert high_leverage_flag(6.0, "Non-Financials") is True


def test_high_leverage_flag_suppressed_for_financials():
    assert high_leverage_flag(6.0, "Financials") is False


def test_high_leverage_flag_false_below_threshold():
    assert high_leverage_flag(3.0, "Non-Financials") is False


def test_interest_coverage_ratio_normal_case():
    result = interest_coverage_ratio(200, 20, 50)
    assert result["icr"] == pytest.approx(4.4)
    assert result["icr_label"] is None


def test_interest_coverage_ratio_zero_interest_returns_none_with_debt_free_label():
    result = interest_coverage_ratio(200, 20, 0)
    assert result["icr"] is None
    assert result["icr_label"] == "Debt Free"


def test_interest_coverage_ratio_low_icr_warning_flag():
    result = interest_coverage_ratio(50, 0, 40)
    assert result["icr_warning_flag"] is True


def test_net_debt_normal_case():
    assert net_debt(500, 200) == 300


def test_asset_turnover_normal_case():
    assert asset_turnover(1000, 500) == 2.0


def test_asset_turnover_zero_total_assets_returns_none():
    assert asset_turnover(1000, 0) is None
