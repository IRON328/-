# -*- coding: utf-8 -*-
"""
验证 ai-diet-manager skill 是否能正确处理 diet_test_dataset.json（约1000条）。
逐条调用 skill 核心函数，统计：可解析率、宏量计算、特殊人群硬阈值判定分布、
食物互换命中率、异常率，并用 bulk 日志跑一次趋势图演示。

用法：python validate_skill.py
依赖：同目录 diet_test_dataset.json / diet_log_bulk.json
"""
import sys
import os
import json
import subprocess
from collections import Counter, defaultdict

SKILL_SCRIPTS = r"C:\Users\30356\.workbuddy\skills\ai-diet-manager\scripts"
sys.path.insert(0, SKILL_SCRIPTS)

from food_db import full_nutrition, meal_aggregate, swap_suggestions  # noqa: E402
from templates import get_template, judge_meal  # noqa: E402
from nutrition import full_profile  # noqa: E402
import quick_eval as qe  # noqa: E402  (用于边界解析测试 _resolve_item)

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "diet_test_dataset.json")
BULK = os.path.join(HERE, "diet_log_bulk.json")

# condition -> swap focus
FOCUS_MAP = {"糖尿病": "diabetes", "高血压": "hypertension"}
COND_LABEL = {"糖尿病": "糖尿病", "高血压": "高血压", "孕期": "孕期", "肾病": "肾病", None: "普通"}

report = {
    "total_cases": 0,
    "parse": {},
    "nutrition": {},
    "population": {},
    "swap": {},
    "edge": {},
    "errors": [],
}

# ---------------------------------------------------------------------------
cases = json.load(open(DATA, encoding="utf-8"))
report["total_cases"] = len(cases)

unknown_total = 0
kcal_list = []
fat_pct_list = []
carb_pct_list = []
protein_pct_list = []
error_cases = 0

pop_verdict = defaultdict(Counter)        # condition -> Counter(ok/warn/bad)
pop_count = Counter()                      # condition -> 样本数
swap_hit = Counter()                       # condition -> 有推荐条数
swap_total = Counter()                     # condition -> 调用条数

for c in cases:
    cond = c["user"]["condition"]
    items = c["items"]
    try:
        # 1) 解析：每条 item 用 food_db.full_nutrition
        for it in items:
            if full_nutrition(it) is None:
                unknown_total += 1
        # 2) 宏量聚合
        agg = meal_aggregate(items)
        t = agg["total"]
        kcal_list.append(t["kcal"])
        r = agg["ratio"] if "ratio" in agg else None
        # 供能比：自己算
        pk = t["p"] * 4
        ck = t["c"] * 4
        fk = t["f"] * 9
        s = pk + ck + fk or 1
        protein_pct_list.append(round(pk / s * 100, 1))
        carb_pct_list.append(round(ck / s * 100, 1))
        fat_pct_list.append(round(fk / s * 100, 1))
        # 3) 特殊人群硬阈值判定
        if cond:
            tmpl = get_template(cond)
            prof = full_profile(c["user"]["weight"], c["user"]["height"],
                                c["user"]["age"], c["user"]["sex"],
                                c["user"]["activity"], c["user"]["goal"])
            findings = judge_meal(agg, tmpl, prof)
            levels = [lv for lv, _ in findings]
            # 取最严重级别
            if "bad" in levels:
                worst = "bad"
            elif "warn" in levels:
                worst = "warn"
            else:
                worst = "ok"
            pop_verdict[cond][worst] += 1
            pop_count[cond] += 1
            # 4) 食物互换推荐
            focus = FOCUS_MAP.get(cond, "weight")
            sw = swap_suggestions(items, focus=focus)
            swap_total[cond] += 1
            if sw:
                swap_hit[cond] += 1
    except Exception as e:  # noqa
        error_cases += 1
        if len(report["errors"]) < 10:
            report["errors"].append({"case_id": c["case_id"], "error": str(e)})

# ---------------------------------------------------------------------------
# 汇总
report["parse"] = {
    "unknown_items_total": unknown_total,
    "unknown_rate_pct": round(unknown_total / max(1, sum(len(c["items"]) for c in cases)) * 100, 3),
    "error_cases": error_cases,
}
report["nutrition"] = {
    "kcal_min": min(kcal_list), "kcal_max": max(kcal_list),
    "kcal_avg": round(sum(kcal_list) / len(kcal_list), 1),
    "fat_pct_avg": round(sum(fat_pct_list) / len(fat_pct_list), 1),
    "carb_pct_avg": round(sum(carb_pct_list) / len(carb_pct_list), 1),
    "protein_pct_avg": round(sum(protein_pct_list) / len(protein_pct_list), 1),
}
report["population"] = {
    COND_LABEL[k]: {"n": pop_count[k],
                    "ok": pop_verdict[k]["ok"],
                    "warn": pop_verdict[k]["warn"],
                    "bad": pop_verdict[k]["bad"]}
    for k in pop_count
}
report["swap"] = {
    COND_LABEL[k]: {
        "n": swap_total[k],
        "hit": swap_hit[k],
        "hit_rate_pct": round(swap_hit[k] / max(1, swap_total[k]) * 100, 1),
    }
    for k in swap_total
}

# ---------------------------------------------------------------------------
# 边界测试：quick_eval._resolve_item 能否解析 food_db 不支持的「带括号名+做法」
edge_samples = [
    "牛肉(瘦,生) 200 炖", "猪里脊(生) 150 炒", "鸡腿肉(生) 120 烤",
    "牛腩(生) 180 红烧", "羊肉(瘦,生) 160 煮",
]
edge_ok = 0
edge_detail = []
for s in edge_samples:
    # food_db 直接解析（预期失败）
    fb = full_nutrition(s)
    # quick_eval 的 _resolve_item（预期成功）
    try:
        qr = qe._resolve_item(s)
    except Exception:
        qr = None
    ok = qr is not None
    edge_ok += 1 if ok else 0
    edge_detail.append({"sample": s, "food_db_raw": fb is not None,
                        "quick_eval_resolve": ok})
report["edge"] = {
    "samples": edge_detail,
    "quick_eval_recognized": edge_ok,
    "quick_eval_recognized_rate_pct": round(edge_ok / len(edge_samples) * 100, 1),
}

# ---------------------------------------------------------------------------
# 输出报告
rep_path = os.path.join(HERE, "validate_report.json")
json.dump(report, open(rep_path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

print("=" * 60)
print("ai-diet-manager 功能验证报告（数据集 %d 条）" % report["total_cases"])
print("=" * 60)
print("\n[1] 可解析性")
print("  未识别餐项数:", report["parse"]["unknown_items_total"],
      " 未识别率: %.3f%%" % report["parse"]["unknown_rate_pct"])
print("  解析异常 case 数:", report["parse"]["error_cases"])
print("\n[2] 宏量计算（全量均值）")
print("  热量: 均值 %.1f / 范围 %d~%d kcal" % (
    report["nutrition"]["kcal_avg"], report["nutrition"]["kcal_min"],
    report["nutrition"]["kcal_max"]))
print("  供能比: 蛋白 %.1f%% / 碳水 %.1f%% / 脂肪 %.1f%%" % (
    report["nutrition"]["protein_pct_avg"], report["nutrition"]["carb_pct_avg"],
    report["nutrition"]["fat_pct_avg"]))
print("\n[3] 特殊人群硬阈值判定分布")
for k, v in report["population"].items():
    print("  %-6s n=%-4d  ok=%-4d warn=%-4d bad=%-4d" % (
        k, v["n"], v["ok"], v["warn"], v["bad"]))
print("\n[4] 食物互换推荐命中率（按人群侧重）")
for k, v in report["swap"].items():
    print("  %-6s n=%-4d 命中 %-4d (%.1f%%)" % (
        k, v["n"], v["hit"], v["hit_rate_pct"]))
print("\n[5] 边界解析（food_db 不支持、quick_eval._resolve_item 支持）")
print("  quick_eval 识别率: %.1f%% (%d/%d)" % (
    report["edge"]["quick_eval_recognized_rate_pct"],
    report["edge"]["quick_eval_recognized"], len(edge_samples)))
for d in edge_detail:
    print("    %-22s food_db=%-5s quick_eval=%-5s" % (
        d["sample"], d["food_db_raw"], d["quick_eval_resolve"]))
print("\n报告详情 ->", rep_path)

# ---------------------------------------------------------------------------
# 趋势图演示：用 bulk 日志跑 skill 的 trend.py
print("\n[6] 趋势图演示（trend.py on diet_log_bulk.json）")
svg_out = os.path.join(HERE, "diet_trend.svg")
trend_py = os.path.join(SKILL_SCRIPTS, "trend.py")
try:
    r = subprocess.run(
        [sys.executable, trend_py, "--log", BULK, "--out", svg_out, "--no-term"],
        capture_output=True, text=True, timeout=120)
    if r.returncode == 0 and os.path.exists(svg_out):
        print("  trend.py 运行成功 ->", svg_out,
              "(%d bytes)" % os.path.getsize(svg_out))
    else:
        print("  trend.py 返回码", r.returncode, "stderr:", r.stderr[:300])
except Exception as e:  # noqa
    print("  trend.py 调用失败:", e)
