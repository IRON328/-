#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""AI 饮食管家 - 饮食趋势图（P2）

把日志里「每天吃了多少」变成一眼可见的趋势：既输出终端字符趋势（ASCII sparkline），
又生成一张零依赖的 SVG 折线图（可直接用浏览器打开），标注目标线与均值线。
目标热量来自日志中的 profile（由 log.py set-profile 写入）。

用法：
  python trend.py                       # 最近 7 天热量趋势 + 生成 trend.svg
  python trend.py --days 14 --metric protein   # 最近 14 天蛋白趋势
  python trend.py --out my_trend.svg --no-term  # 只生成 SVG
  python trend.py --metric na          # 看钠摄入趋势（控压人群）
"""

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from food_db import meal_aggregate  # noqa: E402

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_LOG = os.path.join(SKILL_DIR, "diet_log.json")
METRICS = {
    "kcal": "热量(kcal)", "p": "蛋白(g)", "c": "碳水(g)", "f": "脂肪(g)",
    "fib": "纤维(g)", "na": "钠(mg)", "chol": "胆固醇(mg)", "gl": "升糖负荷GL",
}


def load_log(path):
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as fh:
            d = json.load(fh)
        if isinstance(d, dict) and "days" in d:
            return d
        if isinstance(d, dict) and "entries" in d:
            from datetime import date
            return {"days": {d.get("date", date.today().isoformat()): d["entries"]}}
    return {"days": {}}


def aggregate_day(entries):
    items = [e.get("raw") or f"{e['food']} {e['grams']}" for e in entries]
    return meal_aggregate(items)


def build_series(data, days, metric):
    keys = sorted(data["days"].keys())[-days:]
    series = []
    for d in keys:
        t = aggregate_day(data["days"][d])["total"]
        series.append((d, t.get(metric, 0)))
    return series


def print_terminal(series, metric, target):
    label = METRICS.get(metric, metric)
    print(f"\n{label} 趋势（共 {len(series)} 天）：")
    if not series:
        print("  （无数据）")
        return
    vals = [v for _, v in series]
    lo, hi = min(vals), max(vals)
    # ASCII sparkline
    bars = "▁▂▃▄▅▆▇█"
    span = (hi - lo) or 1
    line = ""
    for _, v in series:
        idx = int(round((v - lo) / span * (len(bars) - 1)))
        line += bars[idx]
    print(f"  {line}  {label}")
    for d, v in series:
        diff = ""
        if target is not None:
            dd = round(v - target)
            arrow = "↑" if dd > 0 else ("↓" if dd < 0 else "＝")
            diff = f"  目标 {target} {arrow}{abs(dd)}"
        print(f"  {d}: {v}  {diff}")
    avg = round(sum(vals) / len(vals))
    print(f"  均值 {avg}  | 最高 {hi} / 最低 {lo}")


def build_svg(series, metric, target, title):
    """生成零依赖 SVG 折线图字符串。"""
    label = METRICS.get(metric, metric)
    W, H = 760, 380
    pad_l, pad_r, pad_t, pad_b = 64, 24, 30, 56
    plot_w = W - pad_l - pad_r
    plot_h = H - pad_t - pad_b
    vals = [v for _, v in series] or [0]
    hi = max(vals + ([target] if target else [0])) * 1.1 or 1
    lo = 0
    n = len(series)
    x = lambda i: pad_l + (plot_w * i / max(n - 1, 1))
    y = lambda v: pad_t + plot_h * (1 - (v - lo) / (hi - lo))

    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
             f'viewBox="0 0 {W} {H}" font-family="Segoe UI, Microsoft YaHei, sans-serif">']
    # 背景
    parts.append(f'<rect x="0" y="0" width="{W}" height="{H}" fill="#fbfcfe"/>')
    parts.append(f'<text x="{pad_l}" y="20" font-size="15" fill="#222" '
                 f'font-weight="bold">{title}</text>')
    # y 轴刻度（5 条）
    for i in range(6):
        v = lo + (hi - lo) * i / 5
        yy = y(v)
        parts.append(f'<line x1="{pad_l}" y1="{yy:.1f}" x2="{W-pad_r}" y2="{yy:.1f}" '
                     f'stroke="#e2e8f0" stroke-width="1"/>')
        parts.append(f'<text x="{pad_l-8}" y="{yy+4:.1f}" font-size="11" fill="#64748b" '
                     f'text-anchor="end">{round(v)}</text>')
    # 目标线
    if target is not None:
        ty = y(target)
        parts.append(f'<line x1="{pad_l}" y1="{ty:.1f}" x2="{W-pad_r}" y2="{ty:.1f}" '
                     f'stroke="#ef4444" stroke-width="1.5" stroke-dasharray="6 4"/>')
        parts.append(f'<text x="{W-pad_r}" y="{ty-6:.1f}" font-size="11" fill="#ef4444" '
                     f'text-anchor="end">目标 {target}</text>')
    # 面积 + 折线
    if n > 0:
        pts = " ".join(f"{x(i):.1f},{y(v):.1f}" for i, (_, v) in enumerate(series))
        area = f"{pad_l},{y(lo):.1f} " + pts + f" {x(n-1):.1f},{y(lo):.1f}"
        parts.append(f'<polygon points="{area}" fill="#22c55e" fill-opacity="0.10"/>')
        parts.append(f'<polyline points="{pts}" fill="none" stroke="#22c55e" '
                     f'stroke-width="2.5" stroke-linejoin="round"/>')
        for i, (d, v) in enumerate(series):
            parts.append(f'<circle cx="{x(i):.1f}" cy="{y(v):.1f}" r="3.5" fill="#16a34a"/>')
            # x 标签（隔日，避免拥挤）
            if n <= 10 or i % 2 == 0:
                parts.append(f'<text x="{x(i):.1f}" y="{H-pad_b+18:.1f}" font-size="10" '
                             f'fill="#475569" text-anchor="middle">{d[5:]}</text>')
    # 轴标题
    parts.append(f'<text x="{pad_l+plot_w/2:.1f}" y="{H-8}" font-size="11" fill="#475569" '
                 f'text-anchor="middle">{label}</text>')
    parts.append('</svg>')
    return "\n".join(parts)


def main():
    p = argparse.ArgumentParser(description="AI 饮食管家 - 饮食趋势图（P2）")
    p.add_argument("--log", default=DEFAULT_LOG, help="日志文件路径")
    p.add_argument("--days", type=int, default=7, help="天数，默认 7")
    p.add_argument("--metric", default="kcal", choices=list(METRICS.keys()),
                   help="指标：kcal/蛋白/碳水/脂肪/纤维/钠/胆固醇/GL")
    p.add_argument("--out", default=os.path.join(SKILL_DIR, "trend.svg"),
                   help="SVG 输出路径（默认技能根目录 trend.svg）")
    p.add_argument("--no-term", action="store_true", help="不打印终端字符趋势")
    p.add_argument("--title", default=None, help="SVG 标题，默认按指标生成")
    args = p.parse_args()

    data = load_log(args.log)
    series = build_series(data, args.days, args.metric)
    target = None
    prof = data.get("profile")
    if isinstance(prof, dict):
        if args.metric == "kcal":
            target = prof.get("target_kcal")
        elif args.metric in ("p", "c", "f") and isinstance(prof.get("macros"), dict):
            target = prof["macros"].get(args.metric + "_g")
    title = args.title or f"饮食趋势 · {METRICS.get(args.metric, args.metric)}"

    if not args.no_term:
        print_terminal(series, args.metric, target)

    svg = build_svg(series, args.metric, target, title)
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as fh:
        fh.write(svg)
    print(f"\nSVG 趋势图已生成：{args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
