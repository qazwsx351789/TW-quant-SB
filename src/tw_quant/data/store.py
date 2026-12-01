"""本機資料庫：把抓下來的資料存成 Parquet 檔，並支援「只補抓新的部分」。

檔案結構：
    data/
      info.parquet                 ← 全市場一次抓的資料集
      price/2330.parquet           ← 逐檔股票的資料集，一檔一個檔案
      price_adj/2330.parquet
      ...

為什麼用 Parquet 而不是 CSV：
- 讀寫快很多，檔案也小很多
- 會保留欄位型別（日期就是日期，不會變成字串）
"""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

import pandas as pd

from tw_quant.config import data_dir
from tw_quant.data.datasets import DATASETS, Dataset
from tw_quant.data.finmind import FinMindClient


class DataStore:
    def __init__(self, client: FinMindClient | None = None, root: Path | None = None):
        self.client = client or FinMindClient()
        self.root = Path(root) if root else data_dir()

    # ---------- 路徑 ----------
    def path(self, ds: Dataset, stock_id: str | None = None) -> Path:
        if ds.per_stock:
            if not stock_id:
                raise ValueError(f"{ds.key} 是逐檔資料集，需要 stock_id")
            return self.root / ds.key / f"{stock_id}.parquet"
        return self.root / f"{ds.key}.parquet"

    # ---------- 讀取 ----------
    def load(self, key: str, stock_id: str | None = None) -> pd.DataFrame:
        """讀取本機已存的資料；沒有的話回傳空的 DataFrame。"""
        p = self.path(DATASETS[key], stock_id)
        return pd.read_parquet(p) if p.exists() else pd.DataFrame()

    # ---------- 更新 ----------
    def update(self, key: str, stock_id: str | None = None, start: str = "2010-01-01") -> int:
        """把資料補到最新。回傳這次新增的筆數。

        增量更新的邏輯：
        1. 本機已有資料 → 從最後一天的「隔天」開始抓
        2. 本機沒有資料 → 從 start 開始抓
        3. 新舊資料合併、去除重複、依日期排序後存回去
        """
        ds = DATASETS[key]
        p = self.path(ds, stock_id)
        old = pd.read_parquet(p) if p.exists() else pd.DataFrame()

        fetch_start = start
        if ds.per_stock and not old.empty and "date" in old.columns:
            fetch_start = (old["date"].max().date() + timedelta(days=1)).isoformat()
            if fetch_start > date.today().isoformat():
                return 0  # 已經是最新的

        new = self.client.fetch(ds.finmind_name, start_date=fetch_start, data_id=stock_id)
        if new.empty:
            return 0

        merged = pd.concat([old, new], ignore_index=True) if not old.empty else new
        keys = [c for c in ds.unique_cols if c in merged.columns]
        merged = merged.drop_duplicates(subset=keys or None, keep="last")
        if "date" in merged.columns:
            merged = merged.sort_values(keys or "date").reset_index(drop=True)

        p.parent.mkdir(parents=True, exist_ok=True)
        merged.to_parquet(p, index=False)
        return len(merged) - len(old)

    # ---------- 股票清單 ----------
    def stock_universe(self, include_tpex: bool = True) -> list[str]:
        """從 info 資料集取出普通股代號（1-9 開頭的 4 位數字，排除 00 開頭的 ETF、權證等）。"""
        info = self.load("info")
        if info.empty:
            raise RuntimeError("還沒有股票清單，請先執行：twq update info")
        types = {"twse", "tpex"} if include_tpex else {"twse"}
        mask = info["type"].isin(types) & info["stock_id"].str.fullmatch(r"[1-9]\d{3}")
        return sorted(info.loc[mask, "stock_id"].unique())
