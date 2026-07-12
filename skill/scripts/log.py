#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""AI 饮食管家 - 自动饮食日志（P2）

把「随手记」变成「可持续记录」：每顿吃完顺手一句口语就能追加到日志，
月底/周底用 trend.py 看趋势、用 plan.py 收次日餐单。

日志文件采用单文件多日结构（便于趋势跨日分析），同时兼容 diet_analyze 的
单日 {date, entries:[{meal, food, grams}]} 格式（可通过 export 导出）。

默认日志路径：技能根目录 diet_log.json（可用 --log 覆盖）。

用法：
  python log.py add --meal 晚餐 "炒米粉 1份" "烤肉 200g"
  python log.py add --date 2026-07-12 --meal 午餐 "鸡胸肉 150 炒" "糙米饭(熟) 200"
  python log.py show --date 2026-07-12
  python log.py week --days 7
  python log.py set-profile --weight 70 --height 175 --age 30 --sex male --activity 久坐 --goal 减脂
  python log.py export --date 2026-07-11 --out day.json
"""

import argparse
import json
import os
import re
import sys
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from food_db import full_nutrition, meal_aggregate, COOK_METHODS, FOOD_DB  # noqa: E402

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_LOG = os.path.join(SKILL_DIR, "diet_log.json")


# ---------- 日志读写 ----------
def load_log(path):
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as fh:
            d = json.load(fh)
        if not isinstance(d, dict) or "days" not in d:
            # 兼容旧的单日格式 {date, entries:[...]}
            if isinstance(d, dict) and "entries" in d:
                return {"days": {d.get("date", date.today().isoformat()): d["entries"]}}
            return {"days": {}}
        return d
    return {"days": {}}


def save_log(path, data):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)


def latest_day(data):
    if not data.get("days"):
        return None
    return sorted(data["days"].keys())[-1]


def aggregate_day(entries):
    """聚合一天的 entries 为完整营养（含 gi/na/chol/gl），用 raw 重算以保留烹饪系数。"""
    items = []
    for e in entries:
        raw = e.get("raw")
        if raw:
            items.append(raw)
        else:
            items.append(f"{e['food']} {e['grams']}")
    return meal_aggregate(items)


# ---------- 解析餐项成 entry ----------
def entry_from_text(text, meal):
    """把口语餐项解析成日志 entry：{meal, food, grams, raw, cook}。"""
    n = full_nutrition(text)
    if not n:
        return None
    name = n["name"]                       # 如 "鸡胸肉(生)(炒)" 或 "燕麦(干)"
    # 仅当括号里是真正的烹饪方法（炒/炸/烤...）时才剥离，拿到基础规范名
    # （避免把「燕麦(干)」「牛奶(全脂)」这类品种后缀误删，供 diet_analyze 识别）
    cook = None
    mm = re.search(r"\(([^()]*)\)$", name)
    if mm and mm.group(1) in COOK_METHODS:
        cook = mm.group(1)
        base = re.sub(r"\([^()]*\)$", "", name).strip()
    else:
        base = name
    grams = round(n.get("grams") or 100)
    return {"meal": meal, "food": base, "grams": grams, "raw": text, "cook": cook}


# ---------- 子命令 ----------
def cmd_add(args):
    data = load_log(args.log)
    d = args.date or date.today().isoformat()
    entries = data["days"].setdefault(d, [])
    added = []
    for it in args.items:
        e = entry_from_text(it, args.meal)
        if not e:
            print(f"  未识别，已跳过：{it}")
            continue
        entries.append(e)
        added.append(e)
    save_log(args.log, data)
    print(f"已记录 {len(added)} 项到 {d}（{args.meal}），日志：{args.log}")
    for e in added:
        cook_hint = f"[{e['cook']}]" if e["cook"] else ""
        print(f"  · {e['meal']} | {e['food']}{cook_hint} {e['grams']}g")
    return 0


def cmd_show(args):
    data = load_log(args.log)
    d = args.date or latest_day(data)
    if not d or d not in data["days"]:
        print("该日无记录。")
        return 0
    entries = data["days"][d]
    print(f"{d} 饮食记录（共 {len(entries)} 项）：")
    # 按餐次分组
    by_meal = {}
    for e in entries:
        by_meal.setdefault(e["meal"], []).append(e)
    agg_all = aggregate_day(entries)
    t = agg_all["total"]
    for meal in ["早餐", "午餐", "晚餐", "加餐"]:
        es = by_meal.get(meal)
        if not es:
            continue
        print(f"\n  【{meal}】")
        for e in es:
            cook_hint = f"[{e['cook']}]" if e["cook"] else ""
            print(f"    - {e['food']}{cook_hint} {e['grams']}g")
    print(f"\n  全天合计：热量 {t['kcal']} kcal | 蛋白 {t['p']}g | 碳水 {t['c']}g | "
          f"脂肪 {t['f']}g | 纤维 {t['fib']}g")
    if agg_all["unknown"]:
        print(f"  （未识别：{', '.join(agg_all['unknown'])}）")
    return 0


def cmd_week(args):
    data = load_log(args.log)
    days = sorted(data["days"].keys())
    if not days:
        print("暂无任何记录。先用 `log.py add` 记一顿吧。")
        return 0
    recent = days[-args.days:]
    target = None
    prof = data.get("profile")
    if isinstance(prof, dict):
        target = prof.get("target_kcal")
    print(f"最近 {len(recent)} 天趋势（热量 / 蛋白 / 碳水 / 脂肪）：")
    tot_k = []
    for d in recent:
        t = aggregate_day(data["days"][d])["total"]
        tot_k.append(t["kcal"])
        line = f"  {d}: {t['kcal']} kcal | P {t['p']}g C {t['c']}g F {t['f']}g"
        if target:
            diff = round(t["kcal"] - target)
            arrow = "↑" if diff > 0 else ("↓" if diff < 0 else "＝")
            line += f"  (目标 {target}, {arrow}{abs(diff)})"
        print(line)
    if tot_k:
        print(f"\n  均值：{round(sum(tot_k)/len(tot_k))} kcal/日  "
              f"（最高 {max(tot_k)} / 最低 {min(tot_k)}）")
    return 0


def cmd_set_profile(args):
    from nutrition import full_profile, ACTIVITY_CN, GOAL_CN  # noqa: E402
    activity = ACTIVITY_CN.get(args.activity, args.activity)
    if activity not in ("sedentary", "light", "moderate", "active", "very_active"):
        activity = "moderate"
    goal = GOAL_CN.get(args.goal, args.goal)
    if goal not in ("lose", "lose_fast", "maintain", "gain", "gain_fast"):
        goal = "maintain"
    prof = full_profile(args.weight, args.height, args.age, args.sex, activity, goal)
    data = load_log(args.log)
    data["profile"] = prof
    save_log(args.log, data)
    m = prof["macros"]
    print(f"已写入身体档案：目标 {prof['target_kcal']} kcal（{prof['goal_label']}）")
    print(f"   宏量：蛋白 {m['protein_g']}g | 脂肪 {m['fat_g']}g | 碳水 {m['carb_g']}g")
    print(f"   （week/trend/plan 将自动引用此目标）")
    return 0


def cmd_export(args):
    data = load_log(args.log)
    d = args.date or latest_day(data)
    if not d or d not in data["days"]:
        print("该日无记录，无法导出。")
        return 1
    out = {
        "date": d,
        "entries": [{"meal": e["meal"], "food": e["food"], "grams": e["grams"]}
                    for e in data["days"][d]],
    }
    save_log(args.out, out)
    print(f"已导出单日日志到 {args.out}（可直接喂给 diet_analyze.py）")
    return 0


def cmd_days(args):
    data = load_log(args.log)
    if not data["days"]:
        print("暂无任何记录。")
        return 0
    print("已有记录的日子：")
    for d in sorted(data["days"].keys()):
        n = len(data["days"][d])
        k = aggregate_day(data["days"][d])["total"]["kcal"]
        print(f"  {d}: {n} 项 | {k} kcal")
    return 0


def main():
    p = argparse.ArgumentParser(description="AI 饮食管家 - 自动饮食日志（P2）")
    # 全局 --log 用 parent 让每个子命令都能接收（可放在子命令之后）
    parent = argparse.ArgumentParser(add_help=False)
    parent.add_argument("--log", default=DEFAULT_LOG,
                        help="日志文件路径（默认技能根目录 diet_log.json）")
    sub = p.add_subparsers(dest="cmd", required=True)

    pa = sub.add_parser("add", parents=[parent], help="追加一餐到日志")
    pa.add_argument("--date", help="日期 YYYY-MM-DD，缺省为今天")
    pa.add_argument("--meal", default="晚餐",
                    choices=["早餐", "午餐", "晚餐", "加餐"], help="餐次")
    pa.add_argument("items", nargs="+", help="餐项，如 '炒米粉 1份' '烤肉 200g'")
    pa.set_defaults(func=cmd_add)

    ps = sub.add_parser("show", parents=[parent], help="查看某日记录与营养")
    ps.add_argument("--date", help="日期 YYYY-MM-DD，缺省为最近一天")
    ps.set_defaults(func=cmd_show)

    pw = sub.add_parser("week", parents=[parent], help="最近 N 天趋势汇总")
    pw.add_argument("--days", type=int, default=7, help="天数，默认 7")
    pw.set_defaults(func=cmd_week)

    pp = sub.add_parser("set-profile", parents=[parent], help="写入身体档案（目标热量/宏量）")
    pp.add_argument("--weight", type=float, required=True, help="体重 kg")
    pp.add_argument("--height", type=float, required=True, help="身高 cm")
    pp.add_argument("--age", type=int, required=True, help="年龄")
    pp.add_argument("--sex", choices=["male", "female"], required=True, help="性别")
    pp.add_argument("--activity", default="moderate",
                    help="久坐/轻度/中度/高度/极高（或英文）")
    pp.add_argument("--goal", default="maintain",
                    help="减脂/维持/增肌/快速减脂/快速增肌（或英文）")
    pp.set_defaults(func=cmd_set_profile)

    pe = sub.add_parser("export", parents=[parent], help="导出单日日志为 diet_analyze 格式")
    pe.add_argument("--date", help="日期 YYYY-MM-DD，缺省为最近一天")
    pe.add_argument("--out", required=True, help="输出 JSON 路径")
    pe.set_defaults(func=cmd_export)

    pd = sub.add_parser("days", parents=[parent], help="列出所有有记录的日子")
    pd.set_defaults(func=cmd_days)

    args = p.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
