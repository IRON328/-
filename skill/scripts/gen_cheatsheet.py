#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""AI 饮食管家 - 热量速查表生成器

从 `food_db.FOOD_DB` 自动生成 `references/calorie_cheatsheet.md`，
保证速查表与食物库数据永远一致，避免手工维护导致的数值脱节。

用法：
    python scripts/gen_cheatsheet.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from food_db import FOOD_DB, micro_for  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..",
                   "references", "calorie_cheatsheet.md")

# 分类顺序与中文标题
CAT_ORDER = ["主食", "蛋白", "蔬菜", "水果", "奶类", "坚果", "油脂", "其他", "成品菜"]
CAT_LABEL = {
    "主食": "主食 / 谷物",
    "蛋白": "蛋白类（肉 / 蛋 / 豆）",
    "蔬菜": "蔬菜",
    "水果": "水果",
    "奶类": "奶 / 豆制品饮",
    "坚果": "坚果",
    "油脂": "油脂 / 调味",
    "其他": "其他（甜料 / 干货等）",
    "成品菜": "成品菜 / 外卖 / 餐厅菜（每 100g 含常规用油，估算值）",
}

# 常见「一份」估算（静态，典型值，便于快速心算）
PORTIONS = [
    ("鸡蛋", "1 个 ≈ 50g", 72),
    ("鸡胸肉(生)", "1 块 ≈ 150g", 200),
    ("白米饭(熟)", "1 碗 ≈ 150g", 174),
    ("香蕉", "1 根 ≈ 120g", 112),
    ("苹果", "1 个 ≈ 180g", 94),
    ("全麦面包", "1 片 ≈ 40g", 98),
    ("牛奶(全脂)", "1 杯 ≈ 250ml", 163),
    ("牛油果", "半个 ≈ 70g", 112),
    ("杏仁", "一小把 ≈ 30g", 174),
    ("橄榄油", "1 汤匙 ≈ 10g", 88),
    ("炒米粉", "1 份 ≈ 400g", 660),
    ("烤肉(肥)", "1 份 ≈ 200g", 600),
    ("黄焖鸡米饭", "1 份 ≈ 500g", 750),
    ("汉堡(牛肉)", "1 个 ≈ 200g", 500),
]


def main():
    lines = []
    lines.append("# 热量速查表（AI 饮食管家）\n")
    lines.append("> 本表由 `scripts/gen_cheatsheet.py` 从 `scripts/food_db.py` **自动生成**，"
                 "数值为**每 100g 可食部**的近似营养（热量 kcal / 蛋白 g / 碳水 g / 脂肪 g / 膳食纤维 g）。"
                 "修改食物库后重跑该脚本即可同步，无需手动改表。\n")

    lines.append("## 常见一份约多少（快速心算）\n")
    lines.append("| 食物 | 常见一份 | 约热量 |")
    lines.append("|------|----------|--------|")
    for name, portion, kcal in PORTIONS:
        lines.append(f"| {name} | {portion} | {kcal} |")
    lines.append("")

    for cat in CAT_ORDER:
        items = [(k, v) for k, v in FOOD_DB.items() if v["cat"] == cat]
        if not items:
            continue
        items.sort(key=lambda x: -x[1]["kcal"])
        lines.append(f"## {CAT_LABEL.get(cat, cat)}\n")
        lines.append("| 食物 | 热量 | 蛋白 | 碳水 | 脂肪 | 纤维 | GI | 钠mg/100g(估) |")
        lines.append("|------|------|------|------|------|------|----|------|")
        for k, v in items:
            mic = micro_for(k)
            gi = mic["gi"] if mic["gi"] else "-"
            lines.append(
                f"| {k} | {v['kcal']} | {v['p']} | {v['c']} | {v['f']} | {v['fib']} | {gi} | {mic['na']} |")
        lines.append("")

    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print(f"已生成: {os.path.abspath(OUT)}  共 {len(FOOD_DB)} 种食物")


if __name__ == "__main__":
    raise SystemExit(main())
