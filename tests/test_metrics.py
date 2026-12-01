import numpy as np
import pandas as pd
import pytest

from tw_quant.analysis import metrics as m


def test_returns_from_prices():
    close = pd.Series([100.0, 110.0, 99.0])
    assert m.daily_returns(close).tolist() == pytest.approx([0.10, -0.10])
    # 對數報酬可以相加：總和 = ln(99/100)
    assert m.log_returns(close).sum() == pytest.approx(np.log(0.99))


def test_annualized_return_constant_growth():
    r = pd.Series([0.001] * m.TRADING_DAYS)
    assert m.annualized_return(r) == pytest.approx(1.001**m.TRADING_DAYS - 1)


def test_max_drawdown():
    # 100 → 120 → 60 → 90：從 120 跌到 60，回撤 -50%
    r = pd.Series([0.2, -0.5, 0.5])
    assert m.max_drawdown(r) == pytest.approx(-0.5)


def test_sharpe_of_noise_is_near_zero():
    rng = np.random.default_rng(0)
    r = pd.Series(rng.normal(0, 0.01, 100_000))
    assert abs(m.sharpe_ratio(r, risk_free_annual=0)) < 0.2


def test_summary_keys():
    r = pd.Series([0.01, -0.02, 0.015, 0.0])
    assert set(m.summary(r).index) == {"年化報酬", "年化波動", "夏普比率", "最大回撤", "交易日數"}
