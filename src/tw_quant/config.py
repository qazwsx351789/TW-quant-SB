"""全域設定：資料存放位置與 FinMind token。

兩個設定都可以用環境變數覆蓋：
- TWQ_DATA_DIR：資料存放資料夾（預設是 repo 根目錄下的 data/）
- FINMIND_TOKEN：FinMind 的 API token（沒有也能用，但每小時請求次數較少）
"""

from __future__ import annotations

import os
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]


def data_dir() -> Path:
    path = Path(os.environ.get("TWQ_DATA_DIR", REPO_ROOT / "data"))
    path.mkdir(parents=True, exist_ok=True)
    return path


def finmind_token() -> str | None:
    return os.environ.get("FINMIND_TOKEN") or None
