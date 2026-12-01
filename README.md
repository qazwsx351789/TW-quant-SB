# TW-quant-SB

台股量化研究專案：從資料管線、回測框架、因子研究，到機器學習模型與實盤。

## 一年計畫

| 階段 | 時間 | 內容 | 狀態 |
|---|---|---|---|
| 1 | 第 1–3 月 | 台股資料庫、研究環境、金融統計基礎 | 進行中 |
| 2 | 第 3–6 月 | 自建回測框架（含真實交易成本），研究經典因子 | |
| 3 | 第 6–9 月 | 機器學習模型（截面報酬排序、walk-forward 驗證） | |
| 4 | 第 9–12 月 | 模擬交易、小額實盤、整理作品集 | |

## 安裝

```bash
git clone https://github.com/qazwsx351789/TW-quant-SB.git
cd TW-quant-SB
python -m venv .venv
source .venv/bin/activate          # Windows：.venv\Scripts\activate
pip install -e ".[dev]"
```

建議到 [FinMind](https://finmindtrade.com/) 免費註冊拿 API token（請求額度會變兩倍），然後設定環境變數：

```bash
export FINMIND_TOKEN="你的token"   # Windows PowerShell：$env:FINMIND_TOKEN="你的token"
```

## 下載資料

```bash
twq list                                              # 看有哪些資料集
twq update info                                       # 股票清單
twq update price_adj --stocks 2330 0050 --start 2015-01-01
twq update institutional --stocks 2330
```

資料存在 `data/`（不會上傳到 GitHub）。再次執行同一個指令只會補抓新的日期。

## 專案結構

```
src/tw_quant/
  config.py            設定（資料夾位置、token）
  cli.py               命令列工具 twq
  data/
    finmind.py         FinMind API 用戶端（含流量限制重試）
    datasets.py        要抓哪些資料集、各自的意義
    store.py           本機 Parquet 資料庫、增量更新、股票清單
  analysis/
    metrics.py         報酬率、年化波動、夏普比率、最大回撤
notebooks/
  01_explore.ipynb     第一份探索分析：台積電 vs 0050
docs/
  01-資料管線.md        資料管線怎麼運作、量化研究常見的資料陷阱
tests/                 單元測試（pytest，不需網路）
```

## 測試

```bash
pytest
```
