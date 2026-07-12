#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""AI 饮食管家 - 特殊人群模板与硬阈值判定

为「急需饮食建议」的特殊人群（糖尿病 / 高血压 / 孕期 / 肾病）提供针对性的硬阈值，
把健康判断从「通用建议」升级成「针对身体数据的客观判定」。

数据来源：基于通用临床营养学常识与膳食指南的常见阈值（如糖尿病单餐 GL<20、
高血压单餐钠<600~800mg、肾病蛋白 0.6-0.8g/kg/日）。属参考级，不替代医嘱。

用法（作为模块）：
  from templates import get_template, judge_meal
  tmpl = get_template("糖尿病")
  findings = judge_meal(agg, tmpl, profile)   # agg 来自 food_db.meal_aggregate
"""

# 四类特殊人群模板。thresholds 为参考阈值（法官逻辑在 judge_meal 中按 key 实现）。
SPECIAL_TEMPLATES = {
    "糖尿病": {
        "key": "diabetes",
        "label": "糖尿病 / 血糖管理",
        "desc": "重点看升糖负荷(GL)与高 GI 食物，控制餐后血糖波动。",
        "focus": ["gl", "gi", "carb"],
        "advice": [
            "主食优先低 GI：糙米、燕麦、荞麦、藜麦、全麦，替换白米/白面/米粉。",
            "先吃菜和蛋白、后吃主食，或主食搭配大量蔬菜+优质蛋白，延缓升糖。",
            "避开含糖饮料、甜点；水果选低 GI（莓类、苹果、樱桃、柚子）。",
            "单餐 GL 建议 ≤20，高 GI 主食（白米饭、年糕、米粉）限量。",
        ],
    },
    "高血压": {
        "key": "hypertension",
        "label": "高血压 / 控钠",
        "desc": "重点看钠摄入，严格控盐控酱，避开隐藏钠。",
        "focus": ["sodium"],
        "advice": [
            "单餐钠建议 ≤600mg（全天 <2000mg）；警惕酱油、蚝油、泡菜、泡面、加工肉。",
            "多用蒸、煮、白灼，少用红烧、麻辣、酱爆；蘸料改醋、柠檬、蒜泥。",
            "避开高钠成品：培根、香肠、咸鸭蛋、泡面、麻辣香锅、烤鱼。",
            "多吃富钾蔬菜（菠菜、西兰花、土豆）帮助排钠，但肾功能不全者需遵医嘱限钾。",
        ],
    },
    "孕期": {
        "key": "pregnancy",
        "label": "孕期 / 母婴营养",
        "desc": "保证优质蛋白、钙、铁与适度热量盈余，控钠防水肿。",
        "focus": ["protein", "calcium", "sodium"],
        "advice": [
            "优质蛋白要足（瘦肉、鱼、蛋、奶、豆制品），全日约 70-100g。",
            "补足铁（红肉、动物血、深绿蔬菜）与钙（奶、豆制品、芝麻）。",
            "热量在孕前基础上 +300~350 kcal/日，勿盲目进补。",
            "控盐防水肿；避开生冷/未熟、高汞鱼类（如大型金枪鱼）与酒精咖啡因过量。",
        ],
    },
    "肾病": {
        "key": "kidney",
        "label": "慢性肾病 / 低蛋白限盐",
        "desc": "重点限制蛋白总量与钠，优选优质低量蛋白。",
        "focus": ["protein", "sodium"],
        "advice": [
            "蛋白限量（通常 0.6-0.8 g/kg/日），优选鸡蛋、牛奶、瘦肉等优质蛋白且少量。",
            "严格限盐（全天 <2000mg），避开加工肉、咸蛋、泡面、酱料。",
            "限制高磷（可乐、加工食品、内脏）与高钾（需遵医嘱，依肾功能分期）。",
            "具体蛋白/钾/磷上限请遵医嘱，本工具仅作日常参考。",
        ],
    },
}


def get_template(name):
    """按中文名/标签/key 解析模板；找不到返回 None。"""
    if not name:
        return None
    key = name.strip()
    if key in SPECIAL_TEMPLATES:
        return SPECIAL_TEMPLATES[key]
    for t in SPECIAL_TEMPLATES.values():
        if key in (t["label"], t["key"]):
            return t
    # 模糊包含
    for t in SPECIAL_TEMPLATES.values():
        if key in t["label"]:
            return t
    return None


def _macro_pct(total):
    p_k = total["p"] * 4
    c_k = total["c"] * 4
    f_k = total["f"] * 9
    s = p_k + c_k + f_k or 1
    return round(p_k / s * 100), round(c_k / s * 100), round(f_k / s * 100)


def judge_meal(agg, tmpl, profile=None):
    """对一餐聚合结果按模板硬阈值判定，返回 [(level, msg), ...]。

    level ∈ {ok, warn, bad, info}。ok=达标, warn=需注意, bad=超标/不建议, info=提示。
    agg 由 food_db.meal_aggregate 返回；profile 为 nutrition.py 的 full_profile 字典（可选）。
    """
    total = agg["total"]
    findings = []
    key = tmpl["key"]

    if key == "diabetes":
        gl = total["gl"]
        if gl > 20:
            findings.append(("bad",
                f"升糖负荷 GL 达 {gl}，超过每餐 20 的警戒线，餐后血糖易飙升。"
                f"建议减少精制米面、把主食换成糙米/燕麦/荞麦，并搭配蛋白+蔬菜延缓吸收。"))
        elif gl >= 15:
            findings.append(("warn",
                f"升糖负荷 GL 为 {gl}（接近 20 警戒线），主食量或精制程度偏高，"
                f"下一餐用低 GI 食物平衡一下。"))
        else:
            findings.append(("ok", f"升糖负荷 GL 为 {gl}，控制在 20 以内，对血糖友好。"))
        if agg["high_gi_items"]:
            findings.append(("warn",
                f"含高 GI 食物（GI≥70）：{', '.join(agg['high_gi_items'])}，升糖快，"
                f"建议替换或减半并配菜。"))
        _, carb_pct, _ = _macro_pct(total)
        if carb_pct > 65:
            findings.append(("warn",
                f"碳水供能比 {carb_pct}% 偏高，建议提高蛋白与蔬菜占比以稳血糖。"))

    elif key == "hypertension":
        na = total["na"]
        if na > 800:
            findings.append(("bad",
                f"钠 {na}mg 超单餐 800mg 警戒线（≈全天 2000mg 的 40%），盐/酱偏多。"
                f"建议换蒸煮、避开腌制/加工肉与泡面，蘸料改醋或柠檬。"))
        elif na > 600:
            findings.append(("warn",
                f"钠 {na}mg 偏高（单餐建议 ≤600mg），全天别再重口，多用天然香辛料代替盐。"))
        else:
            findings.append(("ok", f"钠 {na}mg，单餐控钠达标。"))

    elif key == "pregnancy":
        if total["p"] < 25:
            findings.append(("warn",
                f"蛋白仅 {total['p']}g，孕期需求更高（约 70-100g/日）。"
                f"建议加瘦肉/蛋/奶/豆制品。"))
        else:
            findings.append(("ok", f"蛋白 {total['p']}g，单餐供给充足。"))
        na = total["na"]
        if na > 800:
            findings.append(("warn", f"钠 {na}mg 偏高，孕期易水肿，建议控盐。"))
        if profile:
            findings.append(("info",
                f"孕期通常需在孕前基础上 +300~350 kcal/日（当前目标 {profile['target_kcal']} kcal），"
                f"注意本餐热量占全天比例合理、勿盲目进补。"))

    elif key == "kidney":
        if profile and profile.get("weight_kg"):
            limit = 0.8 * profile["weight_kg"] / 3.0
            if total["p"] > limit * 1.25:
                findings.append(("bad",
                    f"蛋白 {total['p']}g 明显超过肾病单餐建议上限（约 {round(limit)}g，"
                    f"按 0.8g/kg÷3 餐）。需严格限量优质蛋白，具体遵医嘱。"))
            elif total["p"] > limit:
                findings.append(("warn",
                    f"蛋白 {total['p']}g 略超单餐建议（约 {round(limit)}g）。"
                    f"肾病需低蛋白饮食，下餐再减些。"))
            else:
                findings.append(("ok", f"蛋白 {total['p']}g，控制在单餐建议（约 {round(limit)}g）内。"))
        else:
            if total["p"] > 30:
                findings.append(("warn",
                    f"蛋白 {total['p']}g 偏高，肾病通常需限制（约 0.6-0.8g/kg/日）。"
                    f"提供体重可算精确上限。"))
            else:
                findings.append(("ok", f"蛋白 {total['p']}g，单餐不过量。"))
        na = total["na"]
        if na > 600:
            findings.append(("bad",
                f"钠 {na}mg 超单餐 600mg，肾病常伴水肿/高血压，需严格限盐（<2000mg/日）。"))
        elif na > 400:
            findings.append(("warn", f"钠 {na}mg 偏高，建议更清淡。"))
        else:
            findings.append(("ok", f"钠 {na}mg 控盐达标。"))

    # 通用尾部：纤维（多数慢病都受益）
    if total["fib"] < 3:
        findings.append(("warn",
            f"膳食纤维仅 {total['fib']}g，对血糖/血压/肠道都不利，建议配一份青菜或杂粮。"))

    return findings
