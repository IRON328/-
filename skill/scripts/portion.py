#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""AI 饮食管家 - 份量可视化（消除"克 / 份"的认知鸿沟）

把抽象的"200g 烤肉""1 份炒米粉"换算成餐桌上的日常参照物（拳头 / 掌心 / 汤匙），
并用文字量化呈现，让没有称量习惯的人也能秒懂"我吃了多少"。

用法：
  python portion.py "炒米粉 1份"
  python portion.py "烤肉 200g"
  python portion.py "鸡胸肉 150 炒" "糙米饭(熟) 200" "西兰花 200"
  python portion.py "橄榄油 12" --json

说明：参照系采用营养学常用的"拳头法 / 手掌法"，仅作直观估算，非精确测量。
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from food_db import viz_portion  # noqa: E402


def render(v):
    """把 viz_portion 的字典渲染成可读文本块（纯文字，不使用 emoji）。"""
    lines = []
    lines.append(f"{v['name']} ≈ {v['grams']}g")
    if v["refs"]:
        ref_str = "  ≈ ".join(
            f"{r['count']} 个{r['unit']}" for r in v["refs"])
        lines.append(f"  参照物：{ref_str}")
    else:
        lines.append("  参照物：暂无合适参照，按上述克数估算。")
    return "\n".join(lines)


def main():
    p = argparse.ArgumentParser(description="AI 饮食管家 - 份量可视化（拳头/掌心/汤匙）")
    p.add_argument("items", nargs="+", help="餐项，如 '炒米粉 1份' '烤肉 200g'")
    p.add_argument("--json", action="store_true", help="以 JSON 输出")
    args = p.parse_args()

    out = []
    for it in args.items:
        v = viz_portion(it)
        if v:
            out.append(v)
        else:
            out.append({"error": f"未识别食物: {it}"})

    if args.json:
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 0

    print("份量可视化（用日常物品做参照，仅作直观估算）：")
    for v in out:
        if "error" in v:
            print(f"  · {v['error']}")
            continue
        print("─" * 40)
        print(render(v))
    print("─" * 40)
    print("说明：参照采用营养学『拳头法/手掌法』——1 拳头≈100g 熟主食/生蔬，"
          "1 掌心≈40g 生肉，1 拇指尖油≈10g。实际手大小有差异，供直观参考。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
