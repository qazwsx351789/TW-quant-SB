"""我們要抓的 FinMind 資料集，以及它們各自的意義。

每個資料集用一個簡短的名稱（key）代表，存檔時也用這個名稱當資料夾。
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Dataset:
    key: str  # 我們自己用的短名稱
    finmind_name: str  # FinMind API 的資料集名稱
    per_stock: bool  # True = 要逐檔股票抓；False = 一次抓整個市場
    description: str
    # 去除重複紀錄時用的欄位（同一天同一檔股票只該有一筆）
    unique_cols: tuple[str, ...] = ("date", "stock_id")


DATASETS: dict[str, Dataset] = {
    d.key: d
    for d in [
        Dataset(
            "info",
            "TaiwanStockInfo",
            per_stock=False,
            description="股票清單：代號、名稱、產業別、上市(twse)或上櫃(tpex)",
            unique_cols=("stock_id", "type", "industry_category"),
        ),
        Dataset(
            "price",
            "TaiwanStockPrice",
            per_stock=True,
            description="日線價量（未還原）：開高低收、成交股數、成交金額",
        ),
        Dataset(
            "price_adj",
            "TaiwanStockPriceAdj",
            per_stock=True,
            description="日線價量（還原權值）：除權息後的價格會往回調整，算報酬率用這個",
        ),
        Dataset(
            "institutional",
            "TaiwanStockInstitutionalInvestorsBuySell",
            per_stock=True,
            description="三大法人買賣超：外資、投信、自營商每日買進/賣出股數",
            unique_cols=("date", "stock_id", "name"),
        ),
        Dataset(
            "margin",
            "TaiwanStockMarginPurchaseShortSale",
            per_stock=True,
            description="融資融券：每日餘額與增減",
        ),
        Dataset(
            "revenue",
            "TaiwanStockMonthRevenue",
            per_stock=True,
            description="月營收：台股特有、每月 10 日前公布，是很常用的基本面訊號",
        ),
        Dataset(
            "financials",
            "TaiwanStockFinancialStatements",
            per_stock=True,
            description="綜合損益表：營收、毛利、EPS 等（季資料）",
            unique_cols=("date", "stock_id", "type"),
        ),
    ]
}
