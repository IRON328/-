#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""AI 饮食管家 - 特殊人群硬阈值评估（P1 新增）

把一顿饭按特殊人群模板（糖尿病/高血压/孕期/肾病）的硬阈值做客观判定，
输出「达标/需注意/超标」结论与针对性建议。适合「我有糖尿病，这顿炒米粉+烤肉能不能吃」类场景。

用法：
  python eval_population.py --template 糖尿病 "炒米粉 1份" "烤肉 200g"
  python eval_population.py --template 高血压 "泡面(红烧) 1份" "火腿" --meal 午餐
  python eval_population.py --template 肾病 "炖牛肉 200g" "白米饭(熟) 300" --profile profile.json

说明：
  - items 用与 quick_eval 相同的口语格式（支持「1份/200g/鸡胸肉 150 炒」）。
  - --profile 可选，由 nutrition.py --json 生成；提供体重后肾病蛋白上限更精确。
  - 阈值属参考级，不替代医生/营养师诊断。
"""

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from food_db import meal_aggregate  # noqa: E402
from templates import get_template, judge_meal  # noqa: E402

_LEVEL_ICON = {"ok": "良好", "warn": "注意", "bad": "警告", "info": "提示"}


def main():
    p = argparse.ArgumentParser(description="AI 饮食管家 - 特殊人群硬阈值评估")
    p.add_argument("--template", required=True,
                   help="人群模板：糖尿病 / 高血压 / 孕期 / 肾病")
    p.add_argument("items", nargs="+", help="餐项，如 '炒米粉 1份' '烤肉 200g'")
    p.add_argument("--meal", default="晚餐", help="餐次（仅用于展示）")
    p.add_argument("--profile", default=None, help="nutrition.py --json 生成的 profile 路径")
    p.add_argument("--json", action="store_true", help="以 JSON 输出")
    args = p.parse_args()

    tmpl = get_template(args.template)
    if not tmpl:
        print(f"未识别模板: {args.template}（可选：糖尿病 / 高血压 / 孕期 / 肾病）")
        return 1

    profile = None
    if args.profile:
        with open(args.profile, "r", encoding="utf-8") as fh:
            profile = json.load(fh)

    agg = meal_aggregate(args.items)
    t = agg["total"]
    findings = judge_meal(agg, tmpl, profile)

    if args.json:
        print(json.dumps({"template": tmpl["label"], "meal": args.meal,
                          "total": t, "findings": findings},
                         ensure_ascii=False, indent=2))
        return 0

    print(f"模板：{tmpl['label']}（{tmpl['desc']}）")
    print(f"餐次：{args.meal}")
    print(f"合计：热量 {t['kcal']} kcal | 蛋白 {t['p']}g | 碳水 {t['c']}g | "
          f"脂肪 {t['f']}g | 纤维 {t['fib']}g")
    print(f"      钠 {t['na']}mg | 胆固醇 {t['chol']}mg | 升糖负荷 GL {t['gl']}")
    print("明细：")
    for d in agg["detail"]:
        gi_s = f"GI{d['gi']}" if d.get("gi") else "GI-"
        print(f"  - {d['name']} {d['grams']}g : {d['kcal']} kcal | 钠{d['na']}mg | {gi_s}")
    if agg["unknown"]:
        print(f"未识别（已忽略）：{', '.join(agg['unknown'])}")
    print(f"\n针对「{tmpl['label']}」的判定：")
    for level, msg in findings:
        print(f"  [{_LEVEL_ICON.get(level, level)}] {msg}")
    print("\n通用建议：")
    for a in tmpl["advice"]:
        print(f"  · {a}")
    print("\n（阈值属参考级，不替代医生/营养师诊断）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
