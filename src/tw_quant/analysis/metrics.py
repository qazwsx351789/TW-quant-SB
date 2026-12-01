"""績效指標：之後評估每個策略都會用到這幾個數字。

慣例：
- 輸入是「每日報酬率」的 Series（例如 0.01 代表當天漲 1%）
- 台股一年大約 245 個交易日，年化時用 TRADING_DAYS
"""

from __future__ import annotations

import numpy as np
import pandas as pd

TRADING_DAYS = 245


def daily_returns(close: pd.Series) -> pd.Series:
    """簡單報酬率 r_t = P_t / P_{t-1} - 1。請用還原權值的收盤價，否則除息日會看起來像大跌。"""
    return close.pct_change().dropna()


def log_returns(close: pd.Series) -> pd.Series:
    """對數報酬率 ln(P_t / P_{t-1})。好處是可以直接相加：多日報酬 = 每日對數報酬的總和。"""
    return np.log(close / close.shift(1)).dropna()


def annualized_return(r: pd.Series) -> float:
    """年化報酬率（複利）：(1 + 總報酬)^(245 / 天數) - 1"""
    total = (1 + r).prod()
    return float(total ** (TRADING_DAYS / len(r)) - 1)


def annualized_volatility(r: pd.Series) -> float:
    """年化波動度：每日標準差 × √245。假設每天報酬獨立，變異數會隨天數線性增加。"""
    return float(r.std(ddof=1) * np.sqrt(TRADING_DAYS))


def sharpe_ratio(r: pd.Series, risk_free_annual: float = 0.015) -> float:
    """夏普比率：(年化報酬 - 無風險利率) / 年化波動度。衡量「每承擔一單位風險，多賺多少」。

    預設無風險利率 1.5%，大約是台灣一年期定存的水準。
    """
    rf_daily = (1 + risk_free_annual) ** (1 / TRADING_DAYS) - 1
    excess = r - rf_daily
    sd = excess.std(ddof=1)
    if sd == 0 or np.isnan(sd):
        return float("nan")
    return float(excess.mean() / sd * np.sqrt(TRADING_DAYS))


def max_drawdown(r: pd.Series) -> float:
    """最大回撤：資產從最高點跌到最低點的最大跌幅（回傳負數，例如 -0.35 = 曾經從高點跌 35%）。"""
    wealth = (1 + r).cumprod()
    peak = wealth.cummax()
    return float((wealth / peak - 1).min())


def summary(r: pd.Series, risk_free_annual: float = 0.015) -> pd.Series:
    """一次算出所有指標。"""
    return pd.Series(
        {
            "年化報酬": annualized_return(r),
            "年化波動": annualized_volatility(r),
            "夏普比率": sharpe_ratio(r, risk_free_annual),
            "最大回撤": max_drawdown(r),
            "交易日數": len(r),
        }
    )
