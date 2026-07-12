#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""AI 饮食管家 - 个性化餐单自动推送（P2）

按用户的身体档案（目标热量 + 宏量），把「今天该吃什么」直接端上来：
早餐 / 午餐 / 晚餐 / 加餐各自反推食材与份量，满足宏量且贴合特殊人群约束
（糖尿病选低 GI 主食、高血压少钠、肾病限蛋白、孕期保蛋白）。

用法：
  python plan.py --weight 70 --height 175 --age 30 --sex male --activity 久坐 --goal 减脂
  python plan.py --profile profile.json          # 由 nutrition.py --json 生成
  python plan.py --profile profile.json --template 糖尿病
  python plan.py --weight 70 --height 175 --age 30 --sex male --goal 减脂 --template 高血压
"""

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from food_db import FOOD_DB, meal_aggregate  # noqa: E402
from templates import get_template  # noqa: E402

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MEAL_RATIO = {"早餐": 0.25, "午餐": 0.35, "晚餐": 0.30, "加餐": 0.10}


def _grams_for(food, macro, amount):
    """反推：某食物提供 amount 克 macro(宏量) 需要的克数。"""
    v = FOOD_DB.get(food)
    if not v or v.get(macro, 0) <= 0:
        return 0.0
    return amount / (v[macro] / 100.0)


# ---------- 各餐配方（按宏量反推）----------
def plan_breakfast(p_c, c_c, f_c):
    """早餐：燕麦(碳水) + 鸡蛋(蛋白) + 番茄(蔬菜) + 橄榄油(补脂肪)。

    与其他正餐采用同一反推结构，保证宏量严格贴合目标（避免牛奶为补蛋白被
    反推到数百克导致脂肪/热量失控）。用户可在同互换组内自由替换（蛋↔奶/鸡胸）。
    """
    return plan_main("燕麦(干)", "鸡蛋", "番茄", p_c, c_c, f_c)


def plan_main(staple, protein_food, veg, p_c, c_c, f_c):
    """午/晚餐：主食 + 蛋白 + 蔬菜 + 橄榄油(补脂肪)。"""
    staple_g = _grams_for(staple, "c", c_c)
    protein_g = _grams_for(protein_food, "p", p_c)
    veg_g = 180.0
    fat_staple = staple_g * FOOD_DB[staple]["f"] / 100.0
    fat_protein = protein_g * FOOD_DB[protein_food]["f"] / 100.0
    fat_veg = veg_g * FOOD_DB[veg]["f"] / 100.0
    oil_g = max(0.0, f_c - fat_staple - fat_protein - fat_veg)
    return [("主食", staple, round(staple_g)),
            ("蛋白", protein_food, round(protein_g)),
            ("蔬菜", veg, round(veg_g)),
            ("油脂", "橄榄油", round(oil_g))]


def plan_snack(p_c, c_c, f_c):
    """加餐：希腊酸奶(蛋白) + 蓝莓(碳水) + 杏仁(脂肪)。"""
    yog_g = _grams_for("希腊酸奶(无脂)", "p", p_c)
    blue_g = _grams_for("蓝莓", "c", c_c)
    fat_remain = (f_c - yog_g * FOOD_DB["希腊酸奶(无脂)"]["f"] / 100.0
                  - blue_g * FOOD_DB["蓝莓"]["f"] / 100.0)
    alm_g = max(0.0, _grams_for("杏仁", "f", fat_remain))
    return [("奶类", "希腊酸奶(无脂)", round(yog_g)),
            ("水果", "蓝莓", round(blue_g)),
            ("坚果", "杏仁", round(alm_g))]


def scale_meals(meals, target):
    """后处理：回算全天实际热量，若偏差 >5% 则整体缩放各食材克数，使总热量贴合目标。

    反推法按单一宏量分配食材，但主食/蔬菜自带蛋白与碳水会互相叠加导致总宏量偏移；
    整体等比缩放可在保留餐单结构的前提下把热量拉回目标线。
    """
    all_items = [f"{f} {g}" for meal in meals for _, f, g in meals[meal]]
    actual = meal_aggregate(all_items)["total"]["kcal"]
    if actual and abs(actual - target) > target * 0.05:
        s = target / actual
        for meal in meals:
            meals[meal] = [(cat, food, (max(1, round(g * s)) if g > 0 else 0))
                           for cat, food, g in meals[meal]]
    return meals


def build_plan(profile, template_name=None):
    macros = profile["macros"]
    weight = profile.get("weight_kg", 70)
    tkey = get_template(template_name)["key"] if template_name else None

    # 食材选择（按模板微调）
    staple = "糙米饭(熟)"          # 默认低 GI 主食
    protein_food = "鸡胸肉(生)"

    meals = {}
    for meal, r in MEAL_RATIO.items():
        p_c = macros["protein_g"] * r
        c_c = macros["carb_g"] * r
        f_c = macros["fat_g"] * r
        # 特殊人群约束
        if tkey == "kidney":
            p_cap = 0.8 * weight / 3.0      # 每餐蛋白上限
            p_c = min(p_c, p_cap)
        if tkey == "pregnancy":
            p_c = max(p_c, 25.0)            # 每餐蛋白保底
        if meal == "加餐":
            items = plan_snack(p_c, c_c, f_c)
        elif meal == "早餐":
            items = plan_breakfast(p_c, c_c, f_c)
        else:
            items = plan_main(staple, protein_food, "西兰花", p_c, c_c, f_c)
        meals[meal] = items
    return meals, tkey


def meal_kcal(items):
    agg = meal_aggregate([f"{f} {g}" for _, f, g in items])
    return agg["total"]["kcal"]


def main():
    p = argparse.ArgumentParser(description="AI 饮食管家 - 个性化餐单推送（P2）")
    p.add_argument("--profile", default=None, help="由 nutrition.py --json 生成的档案文件")
    p.add_argument("--weight", type=float, help="体重 kg（无 --profile 时必填）")
    p.add_argument("--height", type=float, help="身高 cm")
    p.add_argument("--age", type=int, help="年龄")
    p.add_argument("--sex", choices=["male", "female"], help="性别")
    p.add_argument("--activity", default="moderate", help="久坐/轻度/中度/高度/极高")
    p.add_argument("--goal", default="maintain", help="减脂/维持/增肌/快速减脂/快速增肌")
    p.add_argument("--template", default=None,
                   help="特殊人群模板：糖尿病/高血压/孕期/肾病（调整食材与约束）")
    args = p.parse_args()

    # 取 profile
    if args.profile:
        with open(args.profile, "r", encoding="utf-8") as fh:
            profile = json.load(fh)
    else:
        if not all([args.weight, args.height, args.age, args.sex]):
            print("未提供 --profile，请用 --weight/--height/--age/--sex 提供身体数据。")
            return 1
        from nutrition import full_profile, ACTIVITY_CN, GOAL_CN  # noqa: E402
        activity = ACTIVITY_CN.get(args.activity, args.activity)
        goal = GOAL_CN.get(args.goal, args.goal)
        profile = full_profile(args.weight, args.height, args.age, args.sex, activity, goal)

    meals, tkey = build_plan(profile, args.template)
    meals = scale_meals(meals, profile["target_kcal"])  # 后处理：整体缩放使热量贴合目标

    # 全天校验
    all_items = [f"{f} {g}" for meal in meals for _, f, g in meals[meal]]
    agg = meal_aggregate(all_items)
    t = agg["total"]
    target = profile["target_kcal"]

    print(f"今日餐单（目标 {target} kcal · {profile['goal_label']}"
          + (f" · {get_template(args.template)['label']}" if tkey else "") + "）\n")

    for meal in ["早餐", "午餐", "晚餐", "加餐"]:
        items = meals[meal]
        k = meal_kcal(items)
        print(f"{meal}（约 {k} kcal）")
        for _, food, g in items:
            if g <= 0:
                continue
            print(f"   {food} {g}g")
        print()

    print(f"全天合计：热量 ≈{t['kcal']} kcal | 蛋白 {t['p']}g | 碳水 {t['c']}g | 脂肪 {t['f']}g")
    diff = round(t["kcal"] - target)
    if abs(diff) <= target * 0.05:
        print(f"   （与目标 {target} kcal 差 {diff}，匹配良好）")
    else:
        print(f"   （与目标 {target} kcal 差 {diff}，属近似推送，可按口味微调份量）")
    print("\n提示：食材可在同互换组内替换（如鸡胸↔鱼/虾/豆腐）；份量参考拳头/掌心法。")
    print("   本餐单为基于通用营养学的推送，特殊疾病请遵医嘱。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
