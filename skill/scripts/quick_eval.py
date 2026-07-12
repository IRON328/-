#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""AI 饮食管家 - 即时餐食评估（对话式「这顿行不行」）

免建日志，直接吃一句口语就能出结论。适合用户随口问「我刚吃了炒米粉+烤肉，
热量多少、健不健康」这类场景。

用法：
  python quick_eval.py "炒米粉 1份" "烤肉 200g"
  python quick_eval.py "黄焖鸡米饭" "西红柿炒蛋 1份" --meal 午餐
  python quick_eval.py "鸡胸肉 150 炒" "糙米饭(熟) 200" --budget 700

说明：
  - 每个参数是一道餐项，支持「食物名 + 数量单位」：克(g)、份/个/碗/根/包/片/串...
  - 成品菜（如炒米粉、烤肉）已含常规用油，直接查库；
  - 生鲜可加做法后缀（如「鸡胸肉 150 炒」）按烹饪系数折算。
  - 未提供目标热量时，用通用餐次预算（早25%/午35%/晚30%/加餐10% of 2000kcal）
    做粗略 verdict；提供 --budget 或 --profile 则按用户目标判定。
"""

import argparse
import datetime as _dt
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from food_db import meal_item_nutrition, nutrition_for, cooked_nutrition, _resolve, meal_aggregate, swap_suggestions, viz_portion  # noqa: E402
from templates import get_template, judge_meal  # noqa: E402
from log import entry_from_text, load_log, save_log, DEFAULT_LOG  # noqa: E402

# 通用餐次预算（占 2000 kcal/日 的比例），仅用于无目标时的粗略参考
MEAL_BUDGET_RATIO = {"早餐": 0.25, "午餐": 0.35, "晚餐": 0.30, "加餐": 0.10}
DAY_KCAL_REF = 2000

# ---------------------------------------------------------------------------
# HTML 报告（用户视角的最终交付物）：把热量计算 / 膳食均衡 / 饮食建议
# 渲染成一份自包含、可直接在浏览器打开的报告。
# ---------------------------------------------------------------------------
_HTML_CSS = """<style>
:root{--bg:#f6f8fb;--card:#fff;--ink:#1f2933;--muted:#64748b;--line:#e2e8f0;
  --brand:#16a34a;--warn:#d97706;--bad:#ef4444;--ok:#15803d}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);
  font-family:"Segoe UI","Microsoft YaHei",system-ui,sans-serif;line-height:1.6;font-size:15px}
.wrap{max-width:880px;margin:0 auto;padding:28px 20px 50px}
header{background:linear-gradient(135deg,#16a34a,#22c55e);color:#fff;border-radius:14px;
  padding:24px 28px;box-shadow:0 8px 22px rgba(22,163,74,.18)}
header h1{margin:0 0 4px;font-size:22px}
header p{margin:0;opacity:.95;font-size:13.5px}
.meta{margin-top:12px;display:flex;gap:8px;flex-wrap:wrap}
.meta span{background:rgba(255,255,255,.18);padding:4px 11px;border-radius:18px;font-size:12px}
section{background:var(--card);border:1px solid var(--line);border-radius:12px;
  padding:18px 22px;margin-top:18px;box-shadow:0 2px 8px rgba(15,23,42,.04)}
h2{font-size:17px;margin:0 0 12px;padding-left:11px;border-left:4px solid var(--brand)}
h3{font-size:15px;margin:16px 0 8px}
.cards{display:grid;grid-template-columns:repeat(5,1fr);gap:10px}
@media(max-width:640px){.cards{grid-template-columns:repeat(2,1fr)}}
.card{background:#f8fafc;border:1px solid var(--line);border-radius:10px;padding:12px;text-align:center}
.card .v{font-size:20px;font-weight:700;color:#0f172a}
.card .l{font-size:12px;color:var(--muted);margin-top:2px}
.card.over .v{color:var(--bad)} .card.ok .v{color:var(--ok)} .card.warn .v{color:var(--warn)}
table{width:100%;border-collapse:collapse;margin:8px 0;font-size:13px}
th,td{border:1px solid var(--line);padding:7px 9px;text-align:left}
th{background:#f1f5f9;color:#334155}
.bar{background:#eef2f7;border-radius:6px;height:18px;overflow:hidden;position:relative;margin-top:3px}
.bar span{display:block;height:100%;color:#fff;font-size:11px;text-align:right;padding-right:4px;line-height:18px}
.chip{background:#f0fdf4;border:1px solid #bbf7d0;color:#166534;border-radius:8px;
  padding:8px 12px;margin:6px 0;font-size:13.5px}
.warn{background:#fff7ed;border:1px solid #fed7aa;color:#9a3412;border-radius:8px;
  padding:8px 12px;margin:8px 0;font-size:13.5px}
.finding{border-radius:8px;padding:7px 11px;margin:5px 0;font-size:13.5px}
.finding.ok{background:#f0fdf4;color:#166534;border:1px solid #bbf7d0}
.finding.warn{background:#fffbeb;color:#92400e;border:1px solid #fde68a}
.finding.bad{background:#fef2f2;color:#991b1b;border:1px solid #fecaca}
.finding.info{background:#eff6ff;color:#1e40af;border:1px solid #bfdbfe}
.advice{background:#f8fafc;border:1px solid var(--line);border-radius:8px;padding:10px 14px;margin-top:8px;font-size:13px}
.viz{display:flex;gap:12px;align-items:center;background:#f8fafc;border:1px solid var(--line);
  border-radius:9px;padding:10px 12px;margin:6px 0}
.vstack{font-size:20px;letter-spacing:2px}
.vtxt{font-size:13px}
.swap{background:#f8fafc;border:1px solid var(--line);border-radius:8px;padding:9px 12px;margin:6px 0;font-size:13px}
.tag{display:inline-block;background:#dcfce7;color:#15803d;border-radius:12px;padding:1px 8px;font-size:11px;margin-left:4px}
.muted{color:var(--muted)}
footer{text-align:center;color:var(--muted);font-size:12px;margin-top:22px}
</style>"""


def _esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


def build_html(rep, args, tmpl):
    """根据评估结果生成自包含 HTML 报告字符串。"""
    t = rep["total"]
    r = rep["macro_ratio_pct"]
    meal = rep["meal"]
    budget = rep["budget_kcal"]
    today = _dt.date.today().isoformat()

    kcal_cls = ("over" if t["kcal"] > budget * 1.25
                else "ok" if t["kcal"] <= budget else "warn")

    # 明细表
    rows = ""
    for d in rep["detail"]:
        rows += (f"<tr><td>{_esc(d['item'])}</td><td>{_esc(d['name'])}</td>"
                 f"<td>{d['grams']}g</td><td>{d['kcal']}</td>"
                 f"<td>{d['p']}</td><td>{d['c']}</td><td>{d['f']}</td></tr>")

    unknown = rep.get("unknown_items") or []
    unknown_html = (f"<div class='warn'>以下餐项未能识别，已忽略："
                    f"{_esc('、'.join(unknown))}</div>") if unknown else ""

    # 膳食均衡评判
    verdict_html = "".join(f"<div class='chip'>{_esc(v)}</div>" for v in rep["verdict"])

    # 份量可视化（纯文字参照，不使用 emoji）
    viz_html = ""
    if args.viz:
        blocks = ""
        for d in rep["detail"]:
            v = viz_portion(d["item"])
            if not v:
                continue
            refs = " + ".join(f"{rr['count']}个{rr['unit']}" for rr in v["refs"])
            blocks += (f"<div class='viz'><div class='vtxt'><b>{_esc(d['item'])}</b> ≈ {v['grams']}g"
                       f"<br><span class='muted'>{_esc(refs)}</span></div></div>")
        if blocks:
            viz_html = f"<h3>份量可视化（拳头/掌心法，仅作直观估算）</h3>{blocks}"

    # 特殊人群硬阈值判定
    tmpl_html = ""
    if tmpl:
        findings = rep.get("template_findings") or []
        tag = {"ok": "良好", "warn": "注意", "bad": "警告", "info": "提示"}
        fhtml = ""
        for level, msg in findings:
            cls = {"ok": "ok", "warn": "warn", "bad": "bad", "info": "info"}.get(level, "info")
            fhtml += f"<div class='finding {cls}'>[{tag.get(level,'·')}] {_esc(msg)}</div>"
        advice = "".join(f"<li>{_esc(a)}</li>" for a in tmpl["advice"])
        tmpl_html = (f"<h3>针对「{_esc(tmpl['label'])}」的硬阈值判定</h3>{fhtml}"
                     f"<div class='advice'><b>通用建议：</b><ul>{advice}</ul>"
                     f"<p class='muted'>（阈值属参考级，不替代医生/营养师诊断）</p></div>")

    # 食物互换推荐
    swap_html = ""
    if args.swap:
        swaps = rep.get("swaps") or []
        focus = rep.get("swap_focus", "weight")
        flabel = {"weight": "减脂/少热量", "diabetes": "稳血糖(降GI)",
                  "hypertension": "控血压(降钠)"}.get(focus, focus)
        if swaps:
            sitems = ""
            for s in swaps:
                extra = ""
                if s.get("save_gi"):
                    extra += f" <span class='tag'>GI↓{s['save_gi']}</span>"
                if s.get("save_na"):
                    extra += f" <span class='tag'>钠↓{s['save_na']}mg</span>"
                sitems += (f"<div class='swap'><b>{_esc(s['item'])}</b> "
                           f"<span class='muted'>({_esc(s['group'])})</span>{extra}"
                           f"<br><span class='muted'>{_esc(s['reason'])}</span></div>")
            swap_html = f"<h3>食物互换推荐（侧重：{_esc(flabel)}）</h3>{sitems}"
        else:
            swap_html = (f"<h3>食物互换推荐（侧重：{_esc(flabel)}）</h3>"
                         f"<div class='chip'>当前餐项中暂无更优的同组替换可推荐（已是比较均衡的选择）。</div>")

    html = f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>饮食分析报告 · {_esc(meal)}</title>
{_HTML_CSS}</head>
<body><div class="wrap">
<header>
  <h1>饮食分析报告</h1>
  <p>AI 饮食管家 · 即时餐食评估</p>
  <div class="meta">
    <span>日期 {today}</span>
    <span>餐次：{_esc(meal)}</span>
    <span>本餐预算：{budget} kcal</span>
  </div>
</header>

<section>
  <h2>一、热量与营养素合计</h2>
  <div class="cards">
    <div class="card {kcal_cls}"><div class="v">{t['kcal']}</div><div class="l">热量 kcal</div></div>
    <div class="card"><div class="v">{t['p']}g</div><div class="l">蛋白</div></div>
    <div class="card"><div class="v">{t['c']}g</div><div class="l">碳水</div></div>
    <div class="card"><div class="v">{t['f']}g</div><div class="l">脂肪</div></div>
    <div class="card"><div class="v">{t['fib']}g</div><div class="l">膳食纤维</div></div>
  </div>
  <h3>宏量供能比</h3>
  <div class="bar"><span style="width:{r['protein_pct']}%;background:#3b82f6">{r['protein_pct']}%</span></div>
  <div class="bar"><span style="width:{r['carb_pct']}%;background:#22c55e">{r['carb_pct']}%</span></div>
  <div class="bar"><span style="width:{r['fat_pct']}%;background:#f59e0b">{r['fat_pct']}%</span></div>
  <p class="muted">蛋白 {r['protein_pct']}% · 碳水 {r['carb_pct']}% · 脂肪 {r['fat_pct']}%（参考：蛋白 15~30% / 碳水 45~65% / 脂肪 20~35%）</p>
</section>

<section>
  <h2>二、餐食明细</h2>
  <table>
    <tr><th>输入餐项</th><th>匹配食物</th><th>份量</th><th>热量</th><th>蛋白</th><th>碳水</th><th>脂肪</th></tr>
    {rows}
  </table>
  {unknown_html}
</section>

<section>
  <h2>三、膳食均衡评判</h2>
  {verdict_html}
</section>

{viz_html}
{tmpl_html}
{swap_html}

<footer>本报告由 AI 饮食管家 Skill 生成，营养数据基于内置食物库（Atwater 系数 + 烹饪折算），仅供日常管理参考，不替代医生/营养师诊断。</footer>
</div></body></html>"""
    return html


def _resolve_item(text):
    """兼容「鸡胸肉 150 炒」这种带做法后缀的写法，返回营养字典。"""
    import re
    # 先尝试匹配「食物名 克数 [g/克] 做法」，做法取自已知烹饪方式
    m = re.match(r"^(.*?)\s*(\d+(?:\.\d+)?)\s*(g|克)?\s*(红烧|白灼|炒|炸|烤|蒸|煮|焖|煎)$", text)
    if m:
        name, grams, _, method = m.group(1).strip(), float(m.group(2)), m.group(3), m.group(4)
        if _resolve(name):
            return cooked_nutrition(name, grams, method)
    return meal_item_nutrition(text)


def evaluate(items, meal="晚餐", budget=None, profile=None):
    totals = {"kcal": 0.0, "p": 0.0, "c": 0.0, "f": 0.0, "fib": 0.0}
    detail, unknown = [], []
    for it in items:
        n = _resolve_item(it)
        if not n:
            unknown.append(it)
            continue
        for k in ("kcal", "p", "c", "f", "fib"):
            totals[k] += n[k]
        detail.append({"item": it, "name": n["name"], "grams": n["grams"],
                       "kcal": n["kcal"], "p": n["p"], "c": n["c"], "f": n["f"]})
    for k in totals:
        totals[k] = round(totals[k], 1)

    # 目标/预算
    if profile:
        budget = profile.get("target_kcal")
    if budget is None:
        budget = round(DAY_KCAL_REF * MEAL_BUDGET_RATIO.get(meal, 0.30))

    # 宏量供能比
    p_k = totals["p"] * 4
    c_k = totals["c"] * 4
    f_k = totals["f"] * 9
    s = p_k + c_k + f_k or 1
    ratio = {
        "protein_pct": round(p_k / s * 100),
        "carb_pct": round(c_k / s * 100),
        "fat_pct": round(f_k / s * 100),
    }

    # 即时 verdict
    verdict = []
    if totals["kcal"] <= budget * 1.0:
        verdict.append(f"热量 OK：{totals['kcal']} kcal ≤ 本餐预算 {budget} kcal，量合适。")
    elif totals["kcal"] <= budget * 1.25:
        verdict.append(f"热量略多：{totals['kcal']} kcal，比预算 {budget} kcal 高约 "
                       f"{round(totals['kcal'] - budget)} kcal，注意全天别再超标。")
    else:
        verdict.append(f"热量偏多：{totals['kcal']} kcal，超预算 {budget} kcal 约 "
                       f"{round((totals['kcal'] - budget) / budget * 100)}%，建议减油/减份量或下一餐清淡些。")

    if ratio["fat_pct"] >= 40:
        verdict.append(f"脂肪供能比 {ratio['fat_pct']}% 偏高（>40%），油/肥肉偏多，下次少油少肥。")
    if ratio["protein_pct"] < 15:
        verdict.append(f"蛋白供能比 {ratio['protein_pct']}% 偏低，这顿肉/蛋/豆不够，可加点瘦肉或蛋。")
    if totals["fib"] < 3:
        verdict.append(f"膳食纤维仅 {totals['fib']}g，蔬菜/全谷太少，建议配一份青菜或杂粮。")

    return {
        "meal": meal,
        "budget_kcal": budget,
        "total": totals,
        "macro_ratio_pct": ratio,
        "detail": detail,
        "unknown_items": unknown,
        "verdict": verdict,
    }


def main():
    p = argparse.ArgumentParser(description="AI 饮食管家 - 即时餐食评估（这顿行不行）")
    p.add_argument("items", nargs="+", help="餐项，如 '炒米粉 1份' '烤肉 200g'")
    p.add_argument("--meal", default="晚餐", choices=list(MEAL_BUDGET_RATIO.keys()),
                   help="餐次（影响通用预算）")
    p.add_argument("--budget", type=float, default=None, help="自定义本餐预算 kcal")
    p.add_argument("--profile", default=None, help="由 nutrition.py --json 生成的 profile，按用户目标判定")
    p.add_argument("--template", default=None,
                   help="特殊人群模板：糖尿病/高血压/孕期/肾病，按硬阈值追加判定")
    p.add_argument("--swap", action="store_true",
                   help="附加「食物互换即时推荐」：把超标项换成更优的同组食物")
    p.add_argument("--swap-focus", default=None,
                   choices=["weight", "diabetes", "hypertension"],
                   help="互换侧重：weight(少热量)/diabetes(降GI)/hypertension(降钠)，"
                        "默认随 --template 自动（糖尿病→降GI，高血压→降钠），否则按热量")
    p.add_argument("--json", action="store_true", help="以 JSON 输出")
    p.add_argument("--viz", action="store_true",
                   help="附加「份量可视化」：把每道餐项换算成拳头/掌心等日常参照（纯文字，不使用 emoji）")
    p.add_argument("--log", nargs="?", const=DEFAULT_LOG, default=None,
                   help="即时评估后顺手写入日志（默认技能根目录 diet_log.json）；"
                        "加 --log 使用默认路径，--log 路径 指定文件；不传则不记录")
    p.add_argument("--html", nargs="?", const="饮食分析报告.html", default=None,
                   help="生成 HTML 报告（用户视角最终交付物）：把热量计算/膳食均衡/饮食建议"
                        "渲染成自包含网页。--html 用默认名，--html 路径 指定文件；不传则只输出文本")
    args = p.parse_args()

    profile = None
    if args.profile:
        with open(args.profile, "r", encoding="utf-8") as fh:
            profile = json.load(fh)

    rep = evaluate(args.items, meal=args.meal, budget=args.budget, profile=profile)

    # 特殊人群硬阈值判定（P1）
    tmpl = get_template(args.template) if args.template else None
    tmpl_findings = []
    if tmpl:
        agg = meal_aggregate(args.items)
        tmpl_findings = judge_meal(agg, tmpl, profile)
        rep["template"] = tmpl["label"]
        rep["template_findings"] = tmpl_findings

    # 食物互换即时推荐（P1）：先算好放进 rep，便于 --json 携带，非 json 模式再打印
    swap_focus = args.swap_focus
    if args.swap and not swap_focus:
        if args.template == "糖尿病":
            swap_focus = "diabetes"
        elif args.template == "高血压":
            swap_focus = "hypertension"
        else:
            swap_focus = "weight"
    if args.swap:
        rep["swaps"] = swap_suggestions(args.items, focus=swap_focus)
        rep["swap_focus"] = swap_focus

    # 即时评估后顺手记入日志（P2 自动日志）：--log 开启（默认路径或指定文件）
    if args.log:
        try:
            from datetime import date as _date
            data = load_log(args.log)
            d = _date.today().isoformat()
            entries = data["days"].setdefault(d, [])
            added = 0
            for it in args.items:
                e = entry_from_text(it, args.meal)
                if e:
                    entries.append(e)
                    added += 1
            if added:
                save_log(args.log, data)
                print(f"\n已顺手记入日志（{d} / {args.meal} {added} 项）：{args.log}")
        except Exception as ex:  # 记录失败不影响评估主流程
            print(f"\n自动记录日志失败：{ex}")

    # HTML 报告（用户视角的最终交付物）：热量计算 / 膳食均衡 / 饮食建议 渲染成网页
    if args.html:
        try:
            html_out = build_html(rep, args, tmpl)
            with open(args.html, "w", encoding="utf-8") as fh:
                fh.write(html_out)
            print(f"\n已生成 HTML 报告：{args.html}")
        except Exception as ex:
            print(f"\nHTML 报告生成失败：{ex}")

    if args.json:
        print(json.dumps(rep, ensure_ascii=False, indent=2))
        return 0

    t = rep["total"]
    r = rep["macro_ratio_pct"]
    print(f"餐次：{rep['meal']}　本餐预算：{rep['budget_kcal']} kcal")
    print(f"合计：热量 {t['kcal']} kcal | 蛋白 {t['p']}g | 碳水 {t['c']}g | 脂肪 {t['f']}g | 纤维 {t['fib']}g")
    print(f"供能比：蛋白 {r['protein_pct']}% | 碳水 {r['carb_pct']}% | 脂肪 {r['fat_pct']}%")
    print("明细：")
    for d in rep["detail"]:
        print(f"  - {d['item']} → {d['name']} {d['grams']}g : {d['kcal']} kcal")
    if rep["unknown_items"]:
        print(f"未识别（已忽略）：{', '.join(rep['unknown_items'])}")

    # 份量可视化（P1 最后一项）：把每道餐项换算成日常参照（纯文字，不使用 emoji）
    if args.viz:
        print("\n份量可视化（用日常物品做参照，仅作直观估算）：")
        for d in rep["detail"]:
            v = viz_portion(d["item"])
            if not v:
                continue
            refs = "  ".join(f"{r['count']}个{r['unit']}" for r in v["refs"])
            ref_line = f"  ≈ {refs}" if refs else ""
            print(f"  {d['item']} → {v['grams']}g{ref_line}")

    print("即时判断：")
    for v in rep["verdict"]:
        print(f"  · {v}")

    if tmpl:
        print(f"\n针对「{tmpl['label']}」的硬阈值判定：")
        tag = {"ok": "良好", "warn": "注意", "bad": "警告", "info": "提示"}
        for level, msg in tmpl_findings:
            print(f"  [{tag.get(level,'·')}] {msg}")
        print("通用建议：")
        for a in tmpl["advice"]:
            print(f"  · {a}")
        print("（阈值属参考级，不替代医生/营养师诊断）")

    # 食物互换即时推荐（P1）—— 数据已在上面算好放进 rep["swaps"]
    if args.swap:
        swaps = rep.get("swaps", [])
        swap_focus = rep.get("swap_focus", "weight")
        focus_label = {"weight": "减脂/少热量", "diabetes": "稳血糖(降GI)",
                       "hypertension": "控血压(降钠)"}.get(swap_focus, swap_focus)
        print(f"\n食物互换推荐（侧重：{focus_label}）：")
        if not swaps:
            print("  · 当前餐项中暂无更优的同组替换可推荐（已是比较均衡的选择）。")
        else:
            for s in swaps:
                extra = ""
                if s.get("save_gi"):
                    extra += f"  [GI↓{s['save_gi']}]"
                if s.get("save_na"):
                    extra += f"  [钠↓{s['save_na']}mg]"
                print(f"  · {s['item']}（{s['group']}）{extra}")
                print(f"      → {s['reason']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
