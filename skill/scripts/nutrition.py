#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""AI 饮食管家 - 营养计算核心脚本

提供以下确定性计算：
  - BMI（身体质量指数）及中国标准分级
  - BMR（基础代谢率，Mifflin-St Jeor 公式）
  - TDEE（每日总能量消耗，含活动系数）
  - 目标热量（按减脂/维持/增肌做热量差调整，含安全下限）
  - 宏量营养素分配（蛋白/脂肪/碳水，单位克）

既可作为模块 import，也可作为命令行工具直接运行。
"""

import argparse
import json

# 身体活动水平系数（对应 TDEE 计算）
ACTIVITY_FACTORS = {
    "sedentary": 1.2,      # 久坐，几乎不运动
    "light": 1.375,        # 轻度活动：每周运动 1-3 天
    "moderate": 1.55,      # 中度活动：每周运动 3-5 天
    "active": 1.725,       # 高度活动：每周运动 6-7 天
    "very_active": 1.9,    # 极高强度：体力劳动 / 专业训练
}

# 目标对应的热量调整（相对 TDEE 的热量差，单位 kcal）
GOAL_ADJUST = {
    "lose": -500,          # 减脂：约每周 0.5kg
    "lose_fast": -750,     # 快速减脂：约每周 0.75kg
    "maintain": 0,         # 维持体重
    "gain": 300,           # 增肌：轻度盈余
    "gain_fast": 500,      # 快速增肌
}

GOAL_LABELS = {
    "lose": "减脂",
    "lose_fast": "快速减脂",
    "maintain": "维持体重",
    "gain": "增肌",
    "gain_fast": "快速增肌",
}

# 中文标签 -> 内部 key（引导式问卷用，用户说「久坐」「减脂」也能识别）
ACTIVITY_CN = {
    "久坐": "sedentary", "几乎不运动": "sedentary",
    "轻度": "light", "轻度活动": "light", "偶尔运动": "light",
    "中度": "moderate", "中等": "moderate", "经常运动": "moderate",
    "高度": "active", "高度活动": "active", "高强度": "active", "每周6-7天": "active",
    "极高": "very_active", "极高强度": "very_active", "体力劳动": "very_active",
}
GOAL_CN = {
    "减脂": "lose", "减肥": "lose",
    "快速减脂": "lose_fast", "快速减肥": "lose_fast",
    "维持": "maintain", "维持体重": "maintain", "保持": "maintain",
    "增肌": "gain", "增重": "gain",
    "快速增肌": "gain_fast", "快速增重": "gain_fast",
}


def bmi(weight_kg, height_cm):
    """计算 BMI = 体重(kg) / 身高(m)^2"""
    h = height_cm / 100.0
    return weight_kg / (h * h)


def bmi_category(bmi_val):
    """中国成人 BMI 分级（中国肥胖问题工作组标准）"""
    if bmi_val < 18.5:
        return "偏瘦"
    elif bmi_val < 24:
        return "正常"
    elif bmi_val < 28:
        return "超重"
    else:
        return "肥胖"


def bmr(weight_kg, height_cm, age, sex):
    """Mifflin-St Jeor 公式（较 MBR 公式更贴近现代人）"""
    s = 5 if sex.lower() in ("male", "m", "男") else -161
    return 10 * weight_kg + 6.25 * height_cm - 5 * age + s


def tdee(bmr_val, activity):
    factor = ACTIVITY_FACTORS.get(activity, ACTIVITY_FACTORS["moderate"])
    return bmr_val * factor


def target_calories(tdee_val, goal, bmr_val):
    """按目标计算每日目标热量，减脂不低于 BMR 安全下限"""
    adj = GOAL_ADJUST.get(goal, GOAL_ADJUST["maintain"])
    target = tdee_val + adj
    if goal.startswith("lose") and target < bmr_val:
        target = bmr_val
    return target


def macros(calories, goal, weight_kg):
    """按目标分配宏量营养素（克）。
    蛋白：减重/维持/增肌统一取 2.0 g/kg（保肌优先）；
    脂肪：占总热量 25%；
    碳水：补足剩余热量。
    """
    protein_g = weight_kg * 2.0
    fat_pct = 0.25
    fat_kcal = calories * fat_pct
    fat_g = fat_kcal / 9.0
    protein_kcal = protein_g * 4.0
    carb_kcal = calories - protein_kcal - fat_kcal
    carb_g = max(carb_kcal, 0) / 4.0
    return {
        "protein_g": round(protein_g, 1),
        "fat_g": round(fat_g, 1),
        "carb_g": round(carb_g, 1),
        "protein_kcal": round(protein_kcal, 0),
        "fat_kcal": round(fat_kcal, 0),
        "carb_kcal": round(carb_kcal, 0),
    }


def full_profile(weight_kg, height_cm, age, sex, activity, goal):
    b = bmi(weight_kg, height_cm)
    bmr_val = bmr(weight_kg, height_cm, age, sex)
    tdee_val = tdee(bmr_val, activity)
    tgt = target_calories(tdee_val, goal, bmr_val)
    m = macros(tgt, goal, weight_kg)
    return {
        "bmi": round(b, 1),
        "bmi_category": bmi_category(b),
        "bmr_kcal": round(bmr_val, 0),
        "tdee_kcal": round(tdee_val, 0),
        "target_kcal": round(tgt, 0),
        "weight_kg": weight_kg,
        "goal": goal,
        "goal_label": GOAL_LABELS.get(goal, goal),
        "macros": m,
    }


def goal_label(goal):
    return GOAL_LABELS.get(goal, goal)


def main():
    p = argparse.ArgumentParser(description="AI 饮食管家 - 营养计算 (BMI/BMR/TDEE/宏量)")
    p.add_argument("--weight", type=float, required=True, help="体重 kg")
    p.add_argument("--height", type=float, required=True, help="身高 cm")
    p.add_argument("--age", type=int, required=True, help="年龄")
    p.add_argument("--sex", choices=["male", "female"], required=True, help="性别")
    p.add_argument("--activity", default="moderate",
                   help="活动水平：久坐/轻度/中度/高度/极高（或 sedentary/light/moderate/active/very_active）")
    p.add_argument("--goal", default="maintain",
                   help="目标：减脂/快速减脂/维持/增肌/快速增肌（或 lose/lose_fast/maintain/gain/gain_fast）")
    p.add_argument("--json", action="store_true", help="以 JSON 格式输出")
    args = p.parse_args()

    # 支持中文标签（引导式问卷用）：如「久坐」「减脂」
    activity = ACTIVITY_CN.get(args.activity, args.activity)
    if activity not in ACTIVITY_FACTORS:
        activity = "moderate"
    goal = GOAL_CN.get(args.goal, args.goal)
    if goal not in GOAL_ADJUST:
        goal = "maintain"

    prof = full_profile(args.weight, args.height, args.age, args.sex,
                        activity, goal)
    if args.json:
        print(json.dumps(prof, ensure_ascii=False, indent=2))
    else:
        m = prof["macros"]
        print(f"BMI       : {prof['bmi']} ({prof['bmi_category']})")
        print(f"BMR       : {prof['bmr_kcal']} kcal")
        print(f"TDEE      : {prof['tdee_kcal']} kcal")
        print(f"目标热量  : {prof['target_kcal']} kcal ({prof['goal_label']})")
        print(f"宏量营养素: 蛋白 {m['protein_g']}g | 脂肪 {m['fat_g']}g | 碳水 {m['carb_g']}g")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
