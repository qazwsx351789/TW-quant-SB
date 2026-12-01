"""資料管線測試：用假的 API 回應，不需要網路。"""

from __future__ import annotations

import pandas as pd
import pytest

from tw_quant.data.finmind import FinMindClient, FinMindError
from tw_quant.data.store import DataStore


class FakeResponse:
    def __init__(self, status_code, payload):
        self.status_code = status_code
        self._payload = payload
        self.text = str(payload)

    def json(self):
        return self._payload


class FakeSession:
    """依序回傳預先準備好的回應，並記錄每次請求的參數。"""

    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def get(self, url, params=None, headers=None, timeout=None):
        self.calls.append({"params": params, "headers": headers})
        return self.responses.pop(0)


def price_rows(dates, stock="2330", start_close=500.0):
    return [
        {"date": d, "stock_id": stock, "open": start_close + i, "close": start_close + i, "Trading_Volume": 1000}
        for i, d in enumerate(dates)
    ]


def ok(rows):
    return FakeResponse(200, {"msg": "success", "status": 200, "data": rows})


def test_fetch_parses_dates_and_sends_token():
    session = FakeSession([ok(price_rows(["2024-01-02", "2024-01-03"]))])
    client = FinMindClient(token="abc", session=session)
    df = client.fetch("TaiwanStockPrice", "2024-01-01", data_id="2330")
    assert len(df) == 2
    assert pd.api.types.is_datetime64_any_dtype(df["date"])
    assert session.calls[0]["headers"] == {"Authorization": "Bearer abc"}
    assert session.calls[0]["params"]["data_id"] == "2330"


def test_fetch_retries_on_rate_limit():
    session = FakeSession([FakeResponse(402, {}), ok(price_rows(["2024-01-02"]))])
    client = FinMindClient(session=session, rate_limit_wait=0)
    assert len(client.fetch("TaiwanStockPrice", "2024-01-01")) == 1
    assert len(session.calls) == 2


def test_fetch_raises_on_api_error():
    session = FakeSession([FakeResponse(200, {"msg": "bad dataset", "status": 400})])
    with pytest.raises(FinMindError, match="bad dataset"):
        FinMindClient(session=session).fetch("Nope", "2024-01-01")


def test_incremental_update(tmp_path):
    session = FakeSession(
        [
            ok(price_rows(["2024-01-02", "2024-01-03"])),
            # 第二次只回傳新的一天（加上一天重疊，測試去重）
            ok(price_rows(["2024-01-03", "2024-01-04"], start_close=501.0)),
        ]
    )
    store = DataStore(FinMindClient(session=session), root=tmp_path)

    assert store.update("price", "2330", start="2024-01-01") == 2
    assert store.update("price", "2330") == 1
    # 第二次請求應該從最後一天的隔天開始
    assert session.calls[1]["params"]["start_date"] == "2024-01-04"

    df = store.load("price", "2330")
    assert list(df["date"].dt.strftime("%Y-%m-%d")) == ["2024-01-02", "2024-01-03", "2024-01-04"]
    assert df["date"].is_monotonic_increasing


def test_stock_universe_filters_etfs(tmp_path):
    info = [
        {"stock_id": "2330", "stock_name": "台積電", "type": "twse", "industry_category": "半導體業"},
        {"stock_id": "0050", "stock_name": "元大台灣50", "type": "twse", "industry_category": "ETF"},
        {"stock_id": "6488", "stock_name": "環球晶", "type": "tpex", "industry_category": "半導體業"},
        {"stock_id": "03011P", "stock_name": "權證", "type": "twse", "industry_category": "權證"},
    ]
    store = DataStore(FinMindClient(session=FakeSession([ok(info)])), root=tmp_path)
    store.update("info")
    assert store.stock_universe() == ["2330", "6488"]
    assert store.stock_universe(include_tpex=False) == ["2330"]
