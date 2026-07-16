"""
tests/kpi/test_cashflow_kpis.py
Sprint 2, Day 11 unit tests for src/analytics/cashflow_kpis.py
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import pytest
from src.analytics.cashflow_kpis import (
    free_cash_flow, cfo_quality_score, capex_intensity,
    fcf_conversion_rate, capital_allocation_pattern,
)


def test_free_cash_flow_normal_case():
    assert free_cash_flow(100, -40) == 60


def test_free_cash_flow_negative_allowed():
    assert free_cash_flow(20, -60) == -40


def test_cfo_quality_score_high_quality():
    result = cfo_quality_score(120, 100)
    assert result["cfo_quality_label"] == "High Quality"


def test_cfo_quality_score_moderate():
    result = cfo_quality_score(70, 100)
    assert result["cfo_quality_label"] == "Moderate"


def test_cfo_quality_score_accrual_risk():
    result = cfo_quality_score(30, 100)
    assert result["cfo_quality_label"] == "Accrual Risk"


def test_cfo_quality_score_zero_pat_returns_none():
    result = cfo_quality_score(50, 0)
    assert result["cfo_quality_ratio"] is None


def test_capex_intensity_asset_light():
    result = capex_intensity(-20, 1000)
    assert result["capex_intensity_label"] == "Asset Light"


def test_capex_intensity_capital_intensive():
    result = capex_intensity(-90, 1000)
    assert result["capex_intensity_label"] == "Capital Intensive"


def test_fcf_conversion_rate_normal_case():
    assert fcf_conversion_rate(60, 200) == 30.0


def test_fcf_conversion_rate_zero_operating_profit_returns_none():
    assert fcf_conversion_rate(60, 0) is None


def test_capital_allocation_pattern_cash_accumulator():
    result = capital_allocation_pattern(100, 40, 20)
    assert result["pattern_label"] == "Cash Accumulator"


def test_capital_allocation_pattern_distress_signal():
    result = capital_allocation_pattern(-50, 40, 30)
    assert result["pattern_label"] == "Distress Signal"


def test_capital_allocation_pattern_shareholder_returns_override():
    result = capital_allocation_pattern(100, -40, -20, cfo_quality_ratio=1.5)
    assert result["pattern_label"] == "Shareholder Returns"


def test_capital_allocation_pattern_reinvestor_when_quality_low():
    result = capital_allocation_pattern(100, -40, -20, cfo_quality_ratio=0.4)
    assert result["pattern_label"] == "Reinvestor"
