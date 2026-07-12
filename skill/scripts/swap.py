#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""AI 饮食管家 - 食物互换即时推荐（P1）

把「你超标了」变成「你该换成这个」。对餐食中的每一项，在同互换组内
推荐同等克数下更优的替换，并给出明确的节省量。

用法：
  python swap.py "炒米粉 1份"                       # 默认按热量节省
  python swap.py "炒米粉 1份" "烤肉 200g"           # 多项目
  python swap.py "炒米粉 1份" --focus diabetes       # 按 GI 降幅（稳血糖）
  python swap.py "泡面(红烧) 1份" --focus hypertension  # 按钠降幅（控血压）
  python swap.py "炒米粉 1份" --json

说明：
  - 每个参数是一道餐项，支持「食物名 + 数量单位」：克(g)、份/个/碗...
  - focus=weight 推荐更低卡替换；diabetes 推荐更低 GI；hypertension 推荐更低钠。
  - 互换组跨越「生鲜/成品菜」：如炒米粉(成品菜)可与糙米饭(主食)互换。
"""

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from food_db import swap_suggestions  # noqa: E402


FOCUS_LABEL = {
    "weight": "减脂/少热量",
    "diabetes": "稳血糖(降GI)",
    "hypertension": "控血压(降钠)",
}


def main():
    p = argparse.ArgumentParser(description="AI 饮食管家 - 食物互换即时推荐")
    p.add_argument("items", nargs="+", help="餐项，如 '炒米粉 1份' '烤肉 200g'")
    p.add_argument("--focus", default="weight",
                   choices=list(FOCUS_LABEL.keys()),
                   help="推荐侧重：weight(少热量)/diabetes(降GI)/hypertension(降钠)")
    p.add_argument("--json", action="store_true", help="以 JSON 输出")
    args = p.parse_args()

    swaps = swap_suggestions(args.items, focus=args.focus)

    if args.json:
        print(json.dumps(swaps, ensure_ascii=False, indent=2))
        return 0

    print(f"互换推荐（侧重：{FOCUS_LABEL.get(args.focus, args.focus)}）")
    if not swaps:
        print("  · 当前餐项中暂无更优的同组替换可推荐（已是比较均衡的选择）。")
        return 0
    print(f"  共 {len(swaps)} 条建议：")
    for s in swaps:
        extra = ""
        if s["save_gi"]:
            extra += f"  [GI↓{s['save_gi']}]"
        if s["save_na"]:
            extra += f"  [钠↓{s['save_na']}mg]"
        print(f"  · {s['item']}（{s['group']}）{extra}")
        print(f"      → {s['reason']}")
    print("\n（替换值为同等克数下的估算，餐厅用油/份量差异较大，仅供参考）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
