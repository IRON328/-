# -*- coding: utf-8 -*-
"""
生成约 1000 条饮食测试样本，用于验证 ai-diet-manager skill 的各项功能。

输出（默认写入脚本同目录，即桌面「实训作业」文件夹）：
  1) diet_test_dataset.json  —— 数组，每条约 {case_id, date, meal, user, items, raw, tags}
  2) diet_test_dataset.csv   —— 便于人工抽查
  3) diet_log_bulk.json      —— log.py 兼容格式（单一合成 profile），可直接喂 trend.py 看趋势

设计原则：
  - 所有食物名均来自 food_db.FOOD_DB（运行前断言校验），保证 skill 可识别、可解析；
  - 覆盖多种「用户画像」与「餐型模板」，使 quick_eval / eval_population / swap / trend / plan 都能被触达；
  - 数据可复现（固定随机种子）。
"""
import sys
import os
import json
import csv
import random
import datetime

# ---- 指向 skill 脚本目录（绝对路径，跨环境稳定）----
SKILL_SCRIPTS = r"C:\Users\30356\.workbuddy\skills\ai-diet-manager\scripts"
sys.path.insert(0, SKILL_SCRIPTS)

from food_db import FOOD_DB, DISH_PORTIONS, full_nutrition  # noqa: E402

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
SEED = 20260712
N = 1000
random.seed(SEED)

# ----------------------------------------------------------------------------
# 1) 餐型模板：覆盖各功能验证场景
#    tags 为「期望特征」参考标记（仅用于报告标注，不强制比对 skill 输出）
#    preferred_condition: 该模板为某特殊人群「典型/风险」餐，生成时把 user.condition 设为它
# ----------------------------------------------------------------------------
TEMPLATES = [
    {"key": "healthy_breakfast", "meal": "早餐", "w": 4,
     "items": ["燕麦(干) 50", "鸡蛋 100", "牛奶(全脂) 250"],
     "tags": {"high_cal": 0, "high_na": 0, "high_gi": 0, "low_protein": 0}},
    {"key": "healthy_lunch", "meal": "午餐", "w": 4,
     "items": ["糙米饭(熟) 250", "鸡胸肉 150 炒", "西兰花 200"],
     "tags": {"high_cal": 0, "high_na": 0, "high_gi": 0, "low_protein": 0}},
    {"key": "healthy_dinner", "meal": "晚餐", "w": 4,
     "items": ["红薯 200", "三文鱼 150", "菠菜 150"],
     "tags": {"high_cal": 0, "high_na": 0, "high_gi": 0, "low_protein": 0}},
    {"key": "takeout_highcal", "meal": "晚餐", "w": 3,
     "items": ["炒米粉 1份", "烤肉(肥) 200g"],
     "tags": {"high_cal": 1, "high_na": 1, "high_gi": 1, "low_protein": 0}},
    {"key": "takeout_noodle", "meal": "午餐", "w": 3,
     "items": ["螺蛳粉 1份", "炸鸡(原味) 1份"],
     "tags": {"high_cal": 1, "high_na": 1, "high_gi": 1, "low_protein": 0}},
    {"key": "diabetes_safe", "meal": "午餐", "w": 3,
     "preferred_condition": "糖尿病",
     "items": ["糙米饭(熟) 200", "鸡胸肉 150 炒", "西兰花 200", "蓝莓 100"],
     "tags": {"high_cal": 0, "high_na": 0, "high_gi": 0, "low_protein": 0}},
    {"key": "diabetes_risky", "meal": "晚餐", "w": 3,
     "preferred_condition": "糖尿病",
     "items": ["炒米粉 1份", "烤肉(瘦) 200g"],
     "tags": {"high_cal": 1, "high_na": 1, "high_gi": 1, "low_protein": 0}},
    {"key": "htn_highna", "meal": "午餐", "w": 3,
     "preferred_condition": "高血压",
     "items": ["泡面(红烧) 1份", "火腿 100", "咸鸭蛋 1个"],
     "tags": {"high_cal": 0, "high_na": 1, "high_gi": 0, "low_protein": 0}},
    {"key": "htn_safe", "meal": "晚餐", "w": 2,
     "preferred_condition": "高血压",
     "items": ["糙米饭(熟) 200", "鸡胸肉 150 炒", "西兰花 200"],
     "tags": {"high_cal": 0, "high_na": 0, "high_gi": 0, "low_protein": 0}},
    {"key": "pregnancy_protein", "meal": "午餐", "w": 2,
     "preferred_condition": "孕期",
     "items": ["牛肉(瘦,生) 150", "糙米饭(熟) 200", "西兰花 200", "牛奶(全脂) 250"],
     "tags": {"high_cal": 0, "high_na": 0, "high_gi": 0, "low_protein": 0}},
    {"key": "ckd_lowpro", "meal": "晚餐", "w": 2,
     "preferred_condition": "肾病",
     "items": ["白米饭(熟) 300", "冬瓜 200", "茄子 150"],
     "tags": {"high_cal": 0, "high_na": 0, "high_gi": 0, "low_protein": 1}},
    {"key": "ckd_highpro", "meal": "晚餐", "w": 2,
     "preferred_condition": "肾病",
     "items": ["牛肉(瘦,生) 200", "白米饭(熟) 300"],
     "tags": {"high_cal": 0, "high_na": 0, "high_gi": 0, "low_protein": 0}},
    {"key": "snack_fruit", "meal": "加餐", "w": 2,
     "items": ["苹果 1个", "酸奶(原味) 100"],
     "tags": {"high_cal": 0, "high_na": 0, "high_gi": 0, "low_protein": 0}},
    {"key": "snack_nut", "meal": "加餐", "w": 2,
     "items": ["核桃 30", "牛奶(全脂) 250"],
     "tags": {"high_cal": 0, "high_na": 0, "high_gi": 0, "low_protein": 0}},
    {"key": "veg_only", "meal": "午餐", "w": 2,
     "items": ["西兰花 200", "菠菜 150", "冬瓜 150"],
     "tags": {"high_cal": 0, "high_na": 0, "high_gi": 0, "low_protein": 1}},
    {"key": "high_fat_meal", "meal": "晚餐", "w": 2,
     "items": ["红烧肉 150", "白米饭(熟) 300", "青椒 150 炒"],
     "tags": {"high_cal": 1, "high_na": 1, "high_gi": 0, "low_protein": 0}},
]

# 运行前校验：模板里出现的每个食物名都必须能被 full_nutrition 解析
print(">> 校验模板食物可识别...")
for t in TEMPLATES:
    for it in t["items"]:
        n = full_nutrition(it)
        if not n:
            raise SystemExit(f"[错误] 模板 {t['key']} 的食物无法识别: {it}")
print(f"   校验通过，共 {sum(len(t['items']) for t in TEMPLATES)} 个餐项写法可用。")

# ----------------------------------------------------------------------------
# 2) 用户画像生成
# ----------------------------------------------------------------------------
SEXES = ["male", "female"]
ACTIVITIES = ["久坐", "轻度", "中度", "高度", "极高"]
GOALS = ["减脂", "维持", "增肌", "快速减脂"]
CONDITIONS = [None, None, None, "糖尿病", "高血压", "孕期", "肾病"]


def gen_user(force_condition=None):
    sex = random.choice(SEXES)
    if sex == "male":
        height = random.randint(165, 185)
        weight = random.randint(60, 95)
    else:
        height = random.randint(152, 172)
        weight = random.randint(45, 75)
    age = random.randint(18, 68)
    activity = random.choice(ACTIVITIES)
    goal = random.choice(GOALS)
    condition = force_condition if force_condition else random.choice(CONDITIONS)
    return {"sex": sex, "age": age, "height": height, "weight": weight,
            "activity": activity, "goal": goal, "condition": condition}


# ----------------------------------------------------------------------------
# 3) 生成 N 条
# ----------------------------------------------------------------------------
start = datetime.date(2026, 6, 1)
dates = [start + datetime.timedelta(days=i) for i in range(40)]  # 6/1 ~ 7/10
weights = [t["w"] for t in TEMPLATES]

cases = []
for i in range(1, N + 1):
    t = random.choices(TEMPLATES, weights=weights, k=1)[0]
    user = gen_user(t.get("preferred_condition"))
    date = random.choice(dates)
    meal = t["meal"] if t["meal"] else random.choice(["早餐", "午餐", "晚餐", "加餐"])
    items = list(t["items"])
    raw = "，".join(items)
    cases.append({
        "case_id": i,
        "date": date.isoformat(),
        "meal": meal,
        "user": user,
        "items": items,
        "raw": raw,
        "tags": t["tags"],
        "template": t["key"],
    })

# ----------------------------------------------------------------------------
# 4) 输出 JSON + CSV
# ----------------------------------------------------------------------------
json_path = os.path.join(OUT_DIR, "diet_test_dataset.json")
csv_path = os.path.join(OUT_DIR, "diet_test_dataset.csv")
with open(json_path, "w", encoding="utf-8") as f:
    json.dump(cases, f, ensure_ascii=False, indent=1)
print(f">> 已写出 {len(cases)} 条 -> {json_path}")

with open(csv_path, "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f)
    w.writerow(["case_id", "date", "meal", "sex", "age", "height", "weight",
                "activity", "goal", "condition", "raw", "template",
                "tag_high_cal", "tag_high_na", "tag_high_gi", "tag_low_protein"])
    for c in cases:
        u = c["user"]
        tg = c["tags"]
        w.writerow([c["case_id"], c["date"], c["meal"], u["sex"], u["age"], u["height"],
                    u["weight"], u["activity"], u["goal"], u["condition"], c["raw"],
                    c["template"], tg["high_cal"], tg["high_na"], tg["high_gi"], tg["low_protein"]])
print(f">> 已写出 CSV -> {csv_path}")

# ----------------------------------------------------------------------------
# 5) 额外输出 log.py 兼容的 bulk 日志（单一合成 profile，用于 trend 演示）
# ----------------------------------------------------------------------------
# 合成 profile：取数据集中出现最多的画像组合（这里用一个固定代表值，保证 trend 有 target 线）
profile = {
    "sex": "male", "age": 30, "height": 175, "weight": 70,
    "activity": "久坐", "goal": "减脂",
    "bmi": 22.9, "bmi_label": "正常", "bmr_kcal": 1604.5,
    "tdee_kcal": 1925.4, "target_kcal": 1649,
    "target_macros": {"protein_g": 140, "carb_g": 206, "fat_g": 46},
    "goal_label": "减脂",
}
days = {}
for c in cases:
    entry_list = []
    for it in c["items"]:
        n = full_nutrition(it)
        if not n:
            continue
        name = n["name"]
        # 去掉烹饪/品种括号取基础规范名（log.py 同样逻辑）
        import re
        base = re.sub(r"\([^()]*\)$", "", name).strip()
        grams = round(n.get("grams") or 100)
        entry_list.append({"meal": c["meal"], "food": base, "grams": grams,
                           "raw": it, "cook": None})
    days.setdefault(c["date"], []).extend(entry_list)

bulk = {"profile": profile, "days": days}
bulk_path = os.path.join(OUT_DIR, "diet_log_bulk.json")
with open(bulk_path, "w", encoding="utf-8") as f:
    json.dump(bulk, f, ensure_ascii=False, indent=1)
print(f">> 已写出 log.py 兼容 bulk 日志（{len(days)} 天）-> {bulk_path}")

# ----------------------------------------------------------------------------
# 6) 输出分布摘要
# ----------------------------------------------------------------------------
from collections import Counter
cond_dist = Counter(c["user"]["condition"] for c in cases)
meal_dist = Counter(c["meal"] for c in cases)
tpl_dist = Counter(c["template"] for c in cases)
print("\n== 数据集分布摘要 ==")
print("总条数:", len(cases))
print("餐次分布:", dict(meal_dist))
print("特殊人群分布:", dict(cond_dist))
print("模板分布:", dict(tpl_dist))
print("日期范围:", cases[0]["date"], "~ (共 %d 天)" % len(days))
