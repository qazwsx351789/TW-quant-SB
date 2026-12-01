"""命令列工具：twq

用法範例：
    twq update info                                   # 先抓股票清單
    twq update price_adj --stocks 2330 2317 2454      # 指定幾檔股票
    twq update price_adj --all --start 2015-01-01     # 全部上市櫃普通股（很久，會受流量限制）
    twq list                                          # 列出可用的資料集
"""

from __future__ import annotations

import argparse
import sys

from tw_quant.config import finmind_token
from tw_quant.data.datasets import DATASETS
from tw_quant.data.finmind import FinMindClient, FinMindError
from tw_quant.data.store import DataStore


def cmd_list(_: argparse.Namespace) -> int:
    for ds in DATASETS.values():
        scope = "逐檔" if ds.per_stock else "全市場"
        print(f"{ds.key:<14}[{scope}] {ds.description}")
    return 0


def cmd_update(args: argparse.Namespace) -> int:
    store = DataStore(FinMindClient(token=finmind_token()))
    ds = DATASETS[args.dataset]

    if not ds.per_stock:
        n = store.update(ds.key, start=args.start)
        print(f"{ds.key}: +{n} 筆")
        return 0

    stocks = store.stock_universe() if args.all else args.stocks
    if not stocks:
        print("請用 --stocks 指定股票代號，或用 --all 抓全部", file=sys.stderr)
        return 2

    failed = []
    for i, sid in enumerate(stocks, 1):
        try:
            n = store.update(ds.key, stock_id=sid, start=args.start)
            print(f"[{i}/{len(stocks)}] {sid}: +{n} 筆")
        except FinMindError as e:
            failed.append(sid)
            print(f"[{i}/{len(stocks)}] {sid}: 失敗 {e}", file=sys.stderr)
    if failed:
        print(f"共 {len(failed)} 檔失敗：{' '.join(failed)}", file=sys.stderr)
        return 1
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="twq", description="台股量化研究工具")
    sub = parser.add_subparsers(dest="command", required=True)

    p_list = sub.add_parser("list", help="列出可用的資料集")
    p_list.set_defaults(func=cmd_list)

    p_up = sub.add_parser("update", help="下載或增量更新資料")
    p_up.add_argument("dataset", choices=sorted(DATASETS))
    p_up.add_argument("--stocks", nargs="*", default=[], help="股票代號，例如 2330 2317")
    p_up.add_argument("--all", action="store_true", help="抓全部上市櫃普通股")
    p_up.add_argument("--start", default="2010-01-01", help="第一次抓時的起始日期")
    p_up.set_defaults(func=cmd_update)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
