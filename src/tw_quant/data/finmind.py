"""FinMind API 用戶端。

FinMind（https://finmindtrade.com）把台股各種公開資料整理成統一的 API：
    GET https://api.finmindtrade.com/api/v4/data
        ?dataset=<資料集名稱>&data_id=<股票代號>&start_date=YYYY-MM-DD&end_date=YYYY-MM-DD

回傳 JSON：{"msg": "success", "status": 200, "data": [ {...}, {...} ]}
其中 data 是一列一列的紀錄，可以直接轉成 pandas DataFrame。

限制：沒有 token 每小時約 300 次請求，註冊（免費）後約 600 次。
超過時 API 會回 HTTP 402，這裡的做法是等一段時間再重試。
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field

import pandas as pd
import requests

API_URL = "https://api.finmindtrade.com/api/v4/data"


class FinMindError(RuntimeError):
    """API 回傳錯誤（不是暫時性的流量限制）。"""


@dataclass
class FinMindClient:
    token: str | None = None
    timeout: float = 30.0
    max_retries: int = 3
    rate_limit_wait: float = 60.0  # 碰到流量限制時，每次等待的秒數
    session: requests.Session = field(default_factory=requests.Session)

    def fetch(
        self,
        dataset: str,
        start_date: str,
        end_date: str | None = None,
        data_id: str | None = None,
    ) -> pd.DataFrame:
        """抓一個資料集，回傳 DataFrame（沒有資料時回傳空的 DataFrame）。"""
        params = {"dataset": dataset, "start_date": start_date}
        if end_date:
            params["end_date"] = end_date
        if data_id:
            params["data_id"] = data_id
        headers = {"Authorization": f"Bearer {self.token}"} if self.token else {}

        for attempt in range(self.max_retries + 1):
            resp = self.session.get(API_URL, params=params, headers=headers, timeout=self.timeout)
            if resp.status_code == 402 and attempt < self.max_retries:
                # 402 = 這個小時的請求額度用完了，等一下再試
                time.sleep(self.rate_limit_wait)
                continue
            if resp.status_code >= 500 and attempt < self.max_retries:
                time.sleep(2**attempt)
                continue
            break

        if resp.status_code != 200:
            raise FinMindError(f"{dataset} {data_id or ''}: HTTP {resp.status_code} {resp.text[:200]}")
        payload = resp.json()
        if payload.get("status") != 200:
            raise FinMindError(f"{dataset} {data_id or ''}: {payload.get('msg')}")

        df = pd.DataFrame(payload.get("data", []))
        if "date" in df.columns:
            df["date"] = pd.to_datetime(df["date"])
        return df
