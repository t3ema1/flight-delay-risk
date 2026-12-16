"""Pricing rules that the memo depends on. No database needed."""
import numpy as np
import pandas as pd
import pytest

from src.analysis import shock
from src.analysis.q3_q4_risk_pricing import price


@pytest.mark.parametrize("claim_rate, expected", [(0.0153, 2.99), (0.0315, 5.99), (0.0570, 9.99), (0.0845, 14.99)])
def test_price_is_claims_over_loss_ratio_rounded_up(claim_rate, expected):
    assert price(claim_rate) == pytest.approx(expected)


@pytest.mark.parametrize("amount, expected", [(4.03, 3.99), (7.02, 6.99), (10.71, 10.99), (17.13, 16.99), (0.10, 0.99)])
def test_nearest_99(amount, expected):
    assert shock.nearest_99(amount) == pytest.approx(expected)


def flights(rise) -> pd.DataFrame:
    """100 risk groups of 10,000 flights; `rise` turns the expected claim rate into the real one."""
    p = np.linspace(0.01, 0.10, 100)
    return pd.DataFrame({"p": p, "flights": 10_000, "claims": 10_000 * rise(p)})


def test_a_flat_rise_is_recognised():
    t = shock.shape_of_rise(flights(lambda p: p + 0.01))
    assert t.points == pytest.approx(1.0)
    assert t.error_flat == pytest.approx(0, abs=1e-9) and t.error_share > 0.1


def test_a_proportional_rise_is_recognised():
    t = shock.shape_of_rise(flights(lambda p: p * 1.3))
    assert t.ratio == pytest.approx(1.3)
    assert t.error_share == pytest.approx(0, abs=1e-9) and t.error_flat > 0.1


def test_flat_charge_reaches_the_target():
    n, claims, exact = np.array([900, 100]), np.array([27, 8]), np.array([2.5, 10.0])
    extra = shock.flat_charge(n, claims, exact, payout=100, loss_ratio=0.60)
    assert claims.sum() * 100 / (n * (exact + extra)).sum() == pytest.approx(0.60)
