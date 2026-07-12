#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""AI 饮食管家 - 饮食日志分析

读取一份饮食日志（JSON），按食物库汇总全天热量与宏量营养素，再与目标对比，
输出缺口 / 盈余及可执行的改善建议。

日志格式（assets/diet_log_template.json 为模板）：
  {
    "date": "2026-07-11",
    "entries": [
      {"meal": "早餐", "food": "鸡胸肉", "grams": 150},
      {"meal": "早餐", "food": "燕麦(干)", "grams": 50}
    ]
  }
也可直接传 entries 数组（不含外层对象）。

用法：
  python diet_analyze.py --log log.json --target-kcal 1800 --protein-g 130 --carb-g 200 --fat-g 50
  python diet_analyze.py --log log.json --profile profile.json   # profile 由 nutrition.py 生成
"""

import argparse
import json
import os
import sys

# 让脚本可直接 import 同目录的 food_db
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from food_db import nutrition_for  # noqa: E402


def load_log(path):
    with open(path, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    if isinstance(data, dict) and "entries" in data:
        return data.get("date"), data["entries"]
    if isinstance(data, list):
        return None, data
    raise ValueError("日志格式不正确：需为 entries 数组或含 entries 字段的对象")


def aggregate(entries):
    totals = {"kcal": 0.0, "p": 0.0, "c": 0.0, "f": 0.0, "fib": 0.0}
    detail = []
    unknown = []
    for e in entries:
        name = e.get("food") or e.get("name")
        grams = float(e.get("grams", 0) or 0)
        if not name or grams <= 0:
            continue
        n = nutrition_for(name, grams)
        if not n:
            unknown.append(name)
            continue
        for k in ("kcal", "p", "c", "f", "fib"):
            totals[k] += n[k]
        detail.append({
            "meal": e.get("meal", "—"),
            "food": n["name"],
            "grams": grams,
            "kcal": n["kcal"], "p": n["p"], "c": n["c"], "f": n["f"],
        })
    for k in totals:
        totals[k] = round(totals[k], 1)
    return totals, detail, unknown


def analyze(totals, target):
    t_kcal = target.get("kcal", 0)
    t_p = target.get("protein_g", 0)
    t_c = target.get("carb_g", 0)
    t_f = target.get("fat_g", 0)

    kcal_diff = round(totals["kcal"] - t_kcal, 1)
    p_diff = round(totals["p"] - t_p, 1)
    c_diff = round(totals["c"] - t_c, 1)
    f_diff = round(totals["f"] - t_f, 1)

    # 实际宏量供能占比
    p_kcal = totals["p"] * 4
    c_kcal = totals["c"] * 4
    f_kcal = totals["f"] * 9
    sum_k = p_kcal + c_kcal + f_kcal or 1
    ratio = {
        "protein_pct": round(p_kcal / sum_k * 100, 0),
        "carb_pct": round(c_kcal / sum_k * 100, 0),
        "fat_pct": round(f_kcal / sum_k * 100, 0),
    }

    suggestions = []
    if abs(kcal_diff) <= 150:
        suggestions.append("总热量接近目标，节奏保持得不错。")
    elif kcal_diff < -150:
        suggestions.append(
            f"总热量低于目标 {abs(kcal_diff)} kcal，长期偏低可能掉肌肉、代谢下降；"
            f"建议加餐（如一杯牛奶≈65kcal / 一小把杏仁≈30g≈174kcal）。")
    else:
        suggestions.append(
            f"总热量超出目标 {kcal_diff} kcal，减脂期需适当控制；"
            f"优先减少烹饪油和精制碳水。")

    if p_diff < -15:
        suggestions.append(
            f"蛋白质缺口 {abs(p_diff)}g，建议加瘦肉/蛋/豆（如 +100g 鸡胸肉≈24g 蛋白）。")
    elif p_diff > 20:
        suggestions.append(
            f"蛋白质超出 {p_diff}g，通常无害，注意别因此总热量超标。")

    if f_diff > 15:
        suggestions.append(f"脂肪超出 {f_diff}g，留意烹饪油与坚果用量。")
    elif f_diff < -10:
        suggestions.append(
            f"脂肪偏低 {abs(f_diff)}g，可补优质脂肪（橄榄油 / 牛油果 / 坚果）。")

    if c_diff > 30:
        suggestions.append(
            f"碳水超出 {c_diff}g，可用粗粮替换部分精米白面。")
    elif c_diff < -30:
        suggestions.append(
            f"碳水偏低 {abs(c_diff)}g，运动量大时易乏力，建议补薯类/全谷物。")

    return {
        "total": totals,
        "target": {"kcal": t_kcal, "protein_g": t_p, "carb_g": t_c, "fat_g": t_f},
        "diff": {"kcal": kcal_diff, "protein_g": p_diff,
                 "carb_g": c_diff, "fat_g": f_diff},
        "macro_ratio_pct": ratio,
        "suggestions": suggestions,
    }


def main():
    p = argparse.ArgumentParser(description="AI 饮食管家 - 饮食日志分析")
    p.add_argument("--log", required=True, help="饮食日志 JSON 路径")
    p.add_argument("--target-kcal", type=float, default=0, help="目标热量 kcal")
    p.add_argument("--protein-g", type=float, default=0, help="目标蛋白 g")
    p.add_argument("--carb-g", type=float, default=0, help="目标碳水 g")
    p.add_argument("--fat-g", type=float, default=0, help="目标脂肪 g")
    p.add_argument("--profile", help="由 nutrition.py --json 生成的 profile JSON")
    p.add_argument("--json", action="store_true", help="以 JSON 输出")
    args = p.parse_args()

    target = {"kcal": args.target_kcal, "protein_g": args.protein_g,
              "carb_g": args.carb_g, "fat_g": args.fat_g}
    if args.profile:
        with open(args.profile, "r", encoding="utf-8") as fh:
            prof = json.load(fh)
        m = prof.get("macros", {})
        target = {
            "kcal": prof.get("target_kcal", target["kcal"]),
            "protein_g": m.get("protein_g", target["protein_g"]),
            "carb_g": m.get("carb_g", target["carb_g"]),
            "fat_g": m.get("fat_g", target["fat_g"]),
        }

    try:
        date, entries = load_log(args.log)
    except Exception as exc:  # noqa: BLE001
        print(f"读取日志失败: {exc}")
        return 1

    totals, detail, unknown = aggregate(entries)
    report = analyze(totals, target)
    report["date"] = date
    report["unknown_foods"] = unknown

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"日期: {date or '未注明'}")
        print(f"汇总  -> 热量 {totals['kcal']}kcal | 蛋白 {totals['p']}g | "
              f"碳水 {totals['c']}g | 脂肪 {totals['f']}g | 纤维 {totals['fib']}g")
        print(f"目标  -> 热量 {target['kcal']}kcal | 蛋白 {target['protein_g']}g | "
              f"碳水 {target['carb_g']}g | 脂肪 {target['fat_g']}g")
        d = report["diff"]
        print(f"差额  -> 热量 {d['kcal']} | 蛋白 {d['protein_g']}g | "
              f"碳水 {d['carb_g']}g | 脂肪 {d['fat_g']}g")
        r = report["macro_ratio_pct"]
        print(f"供能比-> 蛋白 {r['protein_pct']}% | 碳水 {r['carb_pct']}% | 脂肪 {r['fat_pct']}%")
        if unknown:
            print(f"未识别食物（已忽略）: {', '.join(unknown)}")
        print("建议:")
        for s in report["suggestions"]:
            print(f"  - {s}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
