#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""AI 饮食管家 - 常见食物营养库

内置常见食物每 100g 的营养数据（热量 kcal、蛋白 g、碳水 g、脂肪 g、膳食纤维 g），
数据基于通用食物成分表，适合日常估算。提供查询、模糊搜索、按分量计算等函数，
可作为模块 import，也可作为命令行工具运行。

字段说明（每 100g）：
  kcal   热量(千卡)
  p      蛋白质(克)
  c      碳水化合物(克)
  f      脂肪(克)
  fib    膳食纤维(克)
"""

import argparse
import json
import re

# 食物库：key 为规范名，含分类与每 100g 营养
FOOD_DB = {
    # ---------- 主食 / 谷物 ----------
    "白米饭(熟)":   {"cat": "主食", "kcal": 116, "p": 2.6, "c": 25.9, "f": 0.3, "fib": 0.3},
    "糙米饭(熟)":   {"cat": "主食", "kcal": 123, "p": 2.8, "c": 25.6, "f": 1.0, "fib": 1.8},
    "馒头":         {"cat": "主食", "kcal": 223, "p": 7.0, "c": 47.0, "f": 1.1, "fib": 1.5},
    "面条(熟)":     {"cat": "主食", "kcal": 110, "p": 4.0, "c": 22.0, "f": 0.4, "fib": 1.0},
    "全麦面包":     {"cat": "主食", "kcal": 246, "p": 8.5, "c": 41.0, "f": 4.0, "fib": 6.0},
    "燕麦(干)":     {"cat": "主食", "kcal": 389, "p": 16.9, "c": 66.3, "f": 6.9, "fib": 10.6},
    "白米(干)":     {"cat": "主食", "kcal": 346, "p": 7.4, "c": 77.9, "f": 0.8, "fib": 0.7},
    "糙米(干)":     {"cat": "主食", "kcal": 368, "p": 7.9, "c": 76.7, "f": 2.9, "fib": 3.5},
    "红薯":         {"cat": "主食", "kcal": 86,  "p": 1.6, "c": 20.1, "f": 0.1, "fib": 3.0},
    "土豆":         {"cat": "主食", "kcal": 77,  "p": 2.0, "c": 17.0, "f": 0.1, "fib": 2.2},
    "玉米":         {"cat": "主食", "kcal": 106, "p": 4.0, "c": 22.8, "f": 1.2, "fib": 2.9},

    # ---------- 蛋白类（肉/蛋/豆）----------
    "鸡胸肉(生)":   {"cat": "蛋白", "kcal": 133, "p": 24.0, "c": 0.0, "f": 5.0, "fib": 0.0},
    "鸡腿肉(生)":   {"cat": "蛋白", "kcal": 181, "p": 19.0, "c": 0.0, "f": 11.0, "fib": 0.0},
    "牛肉(瘦,生)":  {"cat": "蛋白", "kcal": 125, "p": 20.2, "c": 1.2, "f": 4.2, "fib": 0.0},
    "猪里脊(生)":   {"cat": "蛋白", "kcal": 155, "p": 20.2, "c": 1.5, "f": 7.9, "fib": 0.0},
    "三文鱼":       {"cat": "蛋白", "kcal": 208, "p": 20.0, "c": 0.0, "f": 13.0, "fib": 0.0},
    "虾":           {"cat": "蛋白", "kcal": 93,  "p": 18.6, "c": 1.0, "f": 1.4, "fib": 0.0},
    "鸡蛋":         {"cat": "蛋白", "kcal": 144, "p": 13.3, "c": 1.5, "f": 8.8, "fib": 0.0},
    "鸡蛋白":       {"cat": "蛋白", "kcal": 60,  "p": 11.6, "c": 3.1, "f": 0.1, "fib": 0.0},
    "豆腐(北)":     {"cat": "蛋白", "kcal": 116, "p": 12.2, "c": 1.5, "f": 4.8, "fib": 0.5},
    "豆腐(嫩)":     {"cat": "蛋白", "kcal": 87,  "p": 8.1,  "c": 3.8, "f": 3.7, "fib": 0.4},
    "黄豆(干)":     {"cat": "蛋白", "kcal": 390, "p": 35.0, "c": 18.7, "f": 16.0, "fib": 15.5},

    # ---------- 蔬菜 ----------
    "西兰花":       {"cat": "蔬菜", "kcal": 34, "p": 4.1, "c": 4.3, "f": 0.6, "fib": 1.6},
    "菠菜":         {"cat": "蔬菜", "kcal": 23, "p": 2.9, "c": 3.6, "f": 0.4, "fib": 2.2},
    "番茄":         {"cat": "蔬菜", "kcal": 18, "p": 0.9, "c": 3.9, "f": 0.2, "fib": 1.2},
    "黄瓜":         {"cat": "蔬菜", "kcal": 16, "p": 0.8, "c": 2.9, "f": 0.2, "fib": 0.5},
    "胡萝卜":       {"cat": "蔬菜", "kcal": 41, "p": 0.9, "c": 9.6, "f": 0.2, "fib": 2.8},
    "生菜":         {"cat": "蔬菜", "kcal": 15, "p": 1.4, "c": 2.9, "f": 0.2, "fib": 1.3},
    "白菜":         {"cat": "蔬菜", "kcal": 17, "p": 1.5, "c": 3.2, "f": 0.1, "fib": 1.2},
    "西葫芦":       {"cat": "蔬菜", "kcal": 18, "p": 1.0, "c": 3.4, "f": 0.2, "fib": 1.0},
    "冬瓜":         {"cat": "蔬菜", "kcal": 11, "p": 0.4, "c": 2.6, "f": 0.2, "fib": 0.7},
    "蘑菇(鲜)":     {"cat": "蔬菜", "kcal": 22, "p": 3.1, "c": 3.3, "f": 0.3, "fib": 1.0},

    # ---------- 水果 ----------
    "苹果":         {"cat": "水果", "kcal": 52, "p": 0.3, "c": 13.5, "f": 0.2, "fib": 1.2},
    "香蕉":         {"cat": "水果", "kcal": 93, "p": 1.4, "c": 22.0, "f": 0.2, "fib": 1.2},
    "蓝莓":         {"cat": "水果", "kcal": 57, "p": 0.7, "c": 14.5, "f": 0.3, "fib": 2.4},
    "橙子":         {"cat": "水果", "kcal": 47, "p": 0.8, "c": 11.1, "f": 0.2, "fib": 0.6},
    "草莓":         {"cat": "水果", "kcal": 32, "p": 0.7, "c": 7.7, "f": 0.2, "fib": 2.0},
    "西瓜":         {"cat": "水果", "kcal": 30, "p": 0.6, "c": 7.6, "f": 0.1, "fib": 0.4},
    "猕猴桃":       {"cat": "水果", "kcal": 61, "p": 1.1, "c": 14.7, "f": 0.5, "fib": 2.6},

    # ---------- 奶 / 豆制品饮 ----------
    "牛奶(全脂)":   {"cat": "奶类", "kcal": 65, "p": 3.2, "c": 4.8, "f": 3.6, "fib": 0.0},
    "酸奶(原味)":   {"cat": "奶类", "kcal": 72, "p": 2.5, "c": 9.3, "f": 2.7, "fib": 0.0},
    "希腊酸奶(无脂)": {"cat": "奶类", "kcal": 59, "p": 10.0, "c": 3.6, "f": 0.4, "fib": 0.0},
    "豆浆(无糖)":   {"cat": "奶类", "kcal": 31, "p": 3.0, "c": 1.2, "f": 1.6, "fib": 0.5},

    # ---------- 坚果 / 油脂 ----------
    "杏仁":         {"cat": "坚果", "kcal": 579, "p": 21.0, "c": 21.6, "f": 49.9, "fib": 12.5},
    "核桃":         {"cat": "坚果", "kcal": 654, "p": 15.0, "c": 13.7, "f": 65.2, "fib": 6.7},
    "花生":         {"cat": "坚果", "kcal": 567, "p": 25.8, "c": 16.1, "f": 49.2, "fib": 8.5},
    "橄榄油":       {"cat": "油脂", "kcal": 884, "p": 0.0, "c": 0.0, "f": 100.0, "fib": 0.0},
    "牛油果":       {"cat": "坚果", "kcal": 160, "p": 2.0, "c": 8.5, "f": 14.7, "fib": 6.7},

    # ---------- 主食 / 谷物（补充）----------
    "小米(干)":     {"cat": "主食", "kcal": 358, "p": 9.0, "c": 73.5, "f": 3.1, "fib": 1.6},
    "荞麦(干)":     {"cat": "主食", "kcal": 337, "p": 12.3, "c": 66.7, "f": 2.7, "fib": 6.5},
    "藜麦(熟)":     {"cat": "主食", "kcal": 120, "p": 4.4, "c": 18.5, "f": 1.9, "fib": 2.8},
    "意面(熟)":     {"cat": "主食", "kcal": 131, "p": 5.0, "c": 25.0, "f": 1.1, "fib": 1.8},
    "米粉(干)":     {"cat": "主食", "kcal": 346, "p": 7.8, "c": 78.0, "f": 0.6, "fib": 0.8},
    "包子(猪肉)":   {"cat": "主食", "kcal": 220, "p": 11.0, "c": 26.0, "f": 8.0, "fib": 1.5},
    "饺子(猪肉)":   {"cat": "主食", "kcal": 250, "p": 11.0, "c": 28.0, "f": 11.0, "fib": 1.0},
    "油条":         {"cat": "主食", "kcal": 388, "p": 6.9, "c": 51.0, "f": 17.6, "fib": 1.5},
    "烙饼":         {"cat": "主食", "kcal": 255, "p": 7.5, "c": 40.0, "f": 7.0, "fib": 1.5},
    "紫薯":         {"cat": "主食", "kcal": 82,  "p": 1.5, "c": 19.0, "f": 0.2, "fib": 2.5},
    "山药":         {"cat": "主食", "kcal": 57,  "p": 1.9, "c": 12.4, "f": 0.2, "fib": 1.4},
    "南瓜":         {"cat": "主食", "kcal": 26,  "p": 0.7, "c": 5.3, "f": 0.1, "fib": 0.8},
    "莲藕":         {"cat": "主食", "kcal": 74,  "p": 1.9, "c": 16.4, "f": 0.1, "fib": 2.2},
    "年糕":         {"cat": "主食", "kcal": 156, "p": 3.3, "c": 34.7, "f": 0.4, "fib": 0.7},

    # ---------- 蛋白类（补充）----------
    "猪瘦肉(生)":   {"cat": "蛋白", "kcal": 143, "p": 20.3, "c": 1.5, "f": 6.2, "fib": 0.0},
    "牛腩(生)":     {"cat": "蛋白", "kcal": 250, "p": 18.0, "c": 0.0, "f": 20.0, "fib": 0.0},
    "羊肉(瘦,生)":  {"cat": "蛋白", "kcal": 118, "p": 20.5, "c": 0.2, "f": 3.9, "fib": 0.0},
    "鸭肉(生)":     {"cat": "蛋白", "kcal": 240, "p": 15.5, "c": 0.0, "f": 19.7, "fib": 0.0},
    "鱿鱼":         {"cat": "蛋白", "kcal": 92,  "p": 15.6, "c": 2.5, "f": 1.6, "fib": 0.0},
    "蟹":           {"cat": "蛋白", "kcal": 103, "p": 17.5, "c": 2.3, "f": 2.6, "fib": 0.0},
    "蛤蜊":         {"cat": "蛋白", "kcal": 62,  "p": 10.1, "c": 2.5, "f": 1.1, "fib": 0.0},
    "鸽子肉":       {"cat": "蛋白", "kcal": 201, "p": 16.5, "c": 0.0, "f": 14.2, "fib": 0.0},
    "午餐肉":       {"cat": "蛋白", "kcal": 229, "p": 9.0, "c": 12.0, "f": 15.0, "fib": 0.0},
    "香肠":         {"cat": "蛋白", "kcal": 406, "p": 14.0, "c": 5.0, "f": 35.0, "fib": 0.0},
    "培根":         {"cat": "蛋白", "kcal": 500, "p": 11.0, "c": 1.4, "f": 49.0, "fib": 0.0},
    "火腿":         {"cat": "蛋白", "kcal": 145, "p": 16.0, "c": 1.5, "f": 8.0,  "fib": 0.0},
    "毛豆":         {"cat": "蛋白", "kcal": 131, "p": 13.1, "c": 10.5, "f": 5.0, "fib": 4.0},
    "鹰嘴豆(熟)":   {"cat": "蛋白", "kcal": 164, "p": 8.9, "c": 27.4, "f": 2.6, "fib": 7.6},
    "黑豆(干)":     {"cat": "蛋白", "kcal": 341, "p": 21.6, "c": 62.4, "f": 1.3, "fib": 15.5},
    "扁豆(干)":     {"cat": "蛋白", "kcal": 326, "p": 22.6, "c": 58.5, "f": 1.3, "fib": 11.5},
    "皮蛋":         {"cat": "蛋白", "kcal": 171, "p": 12.5, "c": 4.2, "f": 11.3, "fib": 0.0},
    "咸鸭蛋":       {"cat": "蛋白", "kcal": 190, "p": 12.7, "c": 6.3, "f": 12.7, "fib": 0.0},

    # ---------- 蔬菜（补充）----------
    "芹菜":         {"cat": "蔬菜", "kcal": 14, "p": 0.8, "c": 2.7, "f": 0.1, "fib": 1.4},
    "茄子":         {"cat": "蔬菜", "kcal": 23, "p": 1.0, "c": 4.9, "f": 0.2, "fib": 1.9},
    "青椒":         {"cat": "蔬菜", "kcal": 20, "p": 0.9, "c": 4.0, "f": 0.2, "fib": 1.7},
    "洋葱":         {"cat": "蔬菜", "kcal": 39, "p": 1.1, "c": 8.1, "f": 0.1, "fib": 1.7},
    "韭菜":         {"cat": "蔬菜", "kcal": 26, "p": 2.4, "c": 3.2, "f": 0.4, "fib": 1.8},
    "油麦菜":       {"cat": "蔬菜", "kcal": 15, "p": 1.4, "c": 1.7, "f": 0.4, "fib": 1.0},
    "紫甘蓝":       {"cat": "蔬菜", "kcal": 19, "p": 1.4, "c": 3.7, "f": 0.2, "fib": 1.6},
    "芦笋":         {"cat": "蔬菜", "kcal": 20, "p": 2.2, "c": 2.6, "f": 0.1, "fib": 1.8},
    "秋葵":         {"cat": "蔬菜", "kcal": 33, "p": 1.9, "c": 5.4, "f": 0.2, "fib": 2.5},
    "苦瓜":         {"cat": "蔬菜", "kcal": 19, "p": 1.0, "c": 3.5, "f": 0.1, "fib": 2.6},
    "豆芽(绿豆)":   {"cat": "蔬菜", "kcal": 19, "p": 2.1, "c": 2.1, "f": 0.1, "fib": 0.8},
    "海带(鲜)":     {"cat": "蔬菜", "kcal": 13, "p": 1.1, "c": 2.2, "f": 0.1, "fib": 0.8},
    "木耳(干)":     {"cat": "蔬菜", "kcal": 265, "p": 12.1, "c": 35.7, "f": 1.5, "fib": 29.9},
    "金针菇":       {"cat": "蔬菜", "kcal": 26, "p": 2.4, "c": 3.3, "f": 0.4, "fib": 2.7},
    "杏鲍菇":       {"cat": "蔬菜", "kcal": 31, "p": 2.1, "c": 4.4, "f": 0.2, "fib": 2.3},

    # ---------- 水果（补充）----------
    "葡萄":         {"cat": "水果", "kcal": 43, "p": 0.5, "c": 9.9, "f": 0.2, "fib": 0.4},
    "芒果":         {"cat": "水果", "kcal": 60, "p": 0.8, "c": 14.8, "f": 0.4, "fib": 1.3},
    "菠萝":         {"cat": "水果", "kcal": 50, "p": 0.5, "c": 12.6, "f": 0.1, "fib": 1.4},
    "木瓜":         {"cat": "水果", "kcal": 39, "p": 0.7, "c": 9.5, "f": 0.1, "fib": 1.7},
    "哈密瓜":       {"cat": "水果", "kcal": 34, "p": 0.8, "c": 7.9, "f": 0.1, "fib": 0.8},
    "桃子":         {"cat": "水果", "kcal": 42, "p": 0.6, "c": 9.8, "f": 0.2, "fib": 1.0},
    "李子":         {"cat": "水果", "kcal": 36, "p": 0.7, "c": 8.2, "f": 0.2, "fib": 0.9},
    "樱桃":         {"cat": "水果", "kcal": 63, "p": 1.1, "c": 14.3, "f": 0.2, "fib": 0.4},
    "柚子":         {"cat": "水果", "kcal": 42, "p": 0.8, "c": 9.5, "f": 0.2, "fib": 0.4},
    "火龙果":       {"cat": "水果", "kcal": 60, "p": 1.1, "c": 13.0, "f": 0.2, "fib": 1.6},
    "椰子肉":       {"cat": "水果", "kcal": 200, "p": 4.0, "c": 9.0, "f": 12.0, "fib": 4.0},
    "桑葚":         {"cat": "水果", "kcal": 57, "p": 1.7, "c": 12.4, "f": 0.4, "fib": 4.1},
    "石榴":         {"cat": "水果", "kcal": 72, "p": 1.4, "c": 16.6, "f": 0.2, "fib": 4.8},
    "百香果":       {"cat": "水果", "kcal": 97, "p": 2.2, "c": 23.4, "f": 0.7, "fib": 10.4},

    # ---------- 奶 / 豆制品饮（补充）----------
    "奶酪(切达)":   {"cat": "奶类", "kcal": 403, "p": 25.0, "c": 1.3, "f": 33.0, "fib": 0.0},
    "黄油":         {"cat": "奶类", "kcal": 717, "p": 0.9, "c": 0.1, "f": 81.0, "fib": 0.0},
    "炼乳(甜)":     {"cat": "奶类", "kcal": 331, "p": 7.3, "c": 54.4, "f": 8.8, "fib": 0.0},
    "椰奶(无糖)":   {"cat": "奶类", "kcal": 20,  "p": 0.2, "c": 1.5, "f": 1.5, "fib": 0.2},

    # ---------- 坚果 / 油脂 / 其他（补充）----------
    "腰果":         {"cat": "坚果", "kcal": 553, "p": 18.2, "c": 30.2, "f": 43.9, "fib": 3.3},
    "榛子":         {"cat": "坚果", "kcal": 628, "p": 14.1, "c": 16.7, "f": 60.8, "fib": 9.6},
    "松子":         {"cat": "坚果", "kcal": 673, "p": 13.4, "c": 13.5, "f": 68.4, "fib": 12.5},
    "南瓜子":       {"cat": "坚果", "kcal": 582, "p": 30.2, "c": 10.4, "f": 49.1, "fib": 5.2},
    "葵花籽":       {"cat": "坚果", "kcal": 601, "p": 21.3, "c": 20.0, "f": 52.8, "fib": 8.6},
    "芝麻(白)":     {"cat": "坚果", "kcal": 573, "p": 18.4, "c": 21.7, "f": 48.0, "fib": 11.7},
    "可可粉(无糖)": {"cat": "其他", "kcal": 228, "p": 20.3, "c": 57.9, "f": 13.6, "fib": 36.9},
    "黑巧克力(70%)":{"cat": "其他", "kcal": 598, "p": 7.8, "c": 45.9, "f": 42.6, "fib": 11.3},
    "蜂蜜":         {"cat": "其他", "kcal": 304, "p": 0.3, "c": 82.4, "f": 0.0, "fib": 0.2},
    "白砂糖":       {"cat": "其他", "kcal": 400, "p": 0.0, "c": 100.0, "f": 0.0, "fib": 0.0},
    "红糖":         {"cat": "其他", "kcal": 389, "p": 0.2, "c": 96.6, "f": 0.0, "fib": 0.0},
    "沙拉酱":       {"cat": "其他", "kcal": 480, "p": 1.0, "c": 7.0, "f": 50.0, "fib": 0.0},
    "蛋黄酱":       {"cat": "其他", "kcal": 680, "p": 1.0, "c": 1.5, "f": 75.0, "fib": 0.0},
    "银耳(干)":     {"cat": "其他", "kcal": 200, "p": 10.0, "c": 36.0, "f": 1.4, "fib": 30.0},
    "枸杞":         {"cat": "其他", "kcal": 258, "p": 13.9, "c": 47.2, "f": 1.5, "fib": 16.9},
}

# ---------- 成品菜 / 外卖 / 餐厅菜（每 100g 典型值，含常规用油，属估算值）----------
# 与「生鲜生重」库不同，用于直接回答「我刚吃了 XXX 多少卡」。典型份量见 DISH_PORTIONS。
PREPARED_DB = {
    "炒米粉":        {"cat": "成品菜", "kcal": 165, "p": 4.5,  "c": 27.0, "f": 4.8,  "fib": 0.8},
    "炒面":          {"cat": "成品菜", "kcal": 170, "p": 6.0,  "c": 26.0, "f": 5.0,  "fib": 1.0},
    "蛋炒饭":        {"cat": "成品菜", "kcal": 180, "p": 5.0,  "c": 28.0, "f": 5.0,  "fib": 0.8},
    "炒河粉":        {"cat": "成品菜", "kcal": 175, "p": 5.0,  "c": 28.0, "f": 5.0,  "fib": 0.8},
    "牛肉面":        {"cat": "成品菜", "kcal": 120, "p": 6.0,  "c": 16.0, "f": 2.5,  "fib": 1.0},
    "炸酱面":        {"cat": "成品菜", "kcal": 190, "p": 7.0,  "c": 30.0, "f": 5.0,  "fib": 1.2},
    "凉皮":          {"cat": "成品菜", "kcal": 140, "p": 4.0,  "c": 24.0, "f": 3.0,  "fib": 0.6},
    "酸辣粉":        {"cat": "成品菜", "kcal": 110, "p": 2.0,  "c": 24.0, "f": 2.0,  "fib": 0.8},
    "螺蛳粉":        {"cat": "成品菜", "kcal": 140, "p": 4.0,  "c": 25.0, "f": 3.0,  "fib": 0.8},
    "麻辣烫(清汤)":  {"cat": "成品菜", "kcal": 95,  "p": 5.0,  "c": 9.0,  "f": 4.0,  "fib": 1.5},
    "黄焖鸡米饭":    {"cat": "成品菜", "kcal": 150, "p": 10.0, "c": 15.0, "f": 6.0,  "fib": 1.0},
    "盖浇饭(荤)":    {"cat": "成品菜", "kcal": 170, "p": 9.0,  "c": 22.0, "f": 5.0,  "fib": 1.0},
    "宫保鸡丁":      {"cat": "成品菜", "kcal": 180, "p": 12.0, "c": 8.0,  "f": 11.0, "fib": 1.0},
    "鱼香肉丝":      {"cat": "成品菜", "kcal": 150, "p": 9.0,  "c": 9.0,  "f": 9.0,  "fib": 1.2},
    "青椒肉丝":      {"cat": "成品菜", "kcal": 140, "p": 10.0, "c": 5.0,  "f": 9.0,  "fib": 1.5},
    "西红柿炒蛋":    {"cat": "成品菜", "kcal": 95,  "p": 5.0,  "c": 6.0,  "f": 6.0,  "fib": 0.8},
    "麻婆豆腐":      {"cat": "成品菜", "kcal": 120, "p": 7.0,  "c": 6.0,  "f": 8.0,  "fib": 1.0},
    "红烧肉":        {"cat": "成品菜", "kcal": 350, "p": 9.0,  "c": 5.0,  "f": 32.0, "fib": 0.5},
    "糖醋里脊":      {"cat": "成品菜", "kcal": 280, "p": 12.0, "c": 25.0, "f": 14.0, "fib": 0.5},
    "回锅肉":        {"cat": "成品菜", "kcal": 330, "p": 11.0, "c": 5.0,  "f": 30.0, "fib": 1.0},
    "烤鱼(麻辣)":    {"cat": "成品菜", "kcal": 200, "p": 16.0, "c": 4.0,  "f": 13.0, "fib": 0.5},
    "火锅(荤食)":    {"cat": "成品菜", "kcal": 150, "p": 12.0, "c": 3.0,  "f": 10.0, "fib": 1.0},
    "烤肉(肥)":      {"cat": "成品菜", "kcal": 300, "p": 13.0, "c": 1.0,  "f": 27.0, "fib": 0.0},
    "烤肉(瘦)":      {"cat": "成品菜", "kcal": 180, "p": 16.0, "c": 1.0,  "f": 12.0, "fib": 0.0},
    "烧烤(羊肉串)":  {"cat": "成品菜", "kcal": 280, "p": 14.0, "c": 2.0,  "f": 24.0, "fib": 0.0},
    "煎饼果子":      {"cat": "成品菜", "kcal": 230, "p": 8.0,  "c": 30.0, "f": 8.0,  "fib": 1.5},
    "肉夹馍":        {"cat": "成品菜", "kcal": 230, "p": 11.0, "c": 28.0, "f": 8.0,  "fib": 1.5},
    "汉堡(牛肉)":    {"cat": "成品菜", "kcal": 250, "p": 12.0, "c": 25.0, "f": 11.0, "fib": 1.5},
    "炸鸡(原味)":    {"cat": "成品菜", "kcal": 300, "p": 16.0, "c": 12.0, "f": 20.0, "fib": 0.0},
    "披萨(芝士培根)":{"cat": "成品菜", "kcal": 250, "p": 11.0, "c": 28.0, "f": 11.0, "fib": 1.5},
    "寿司(加州卷)":  {"cat": "成品菜", "kcal": 150, "p": 6.0,  "c": 25.0, "f": 3.0,  "fib": 1.0},
    "沙县拌面":      {"cat": "成品菜", "kcal": 200, "p": 7.0,  "c": 30.0, "f": 6.0,  "fib": 1.0},
    "沙县蒸饺":      {"cat": "成品菜", "kcal": 220, "p": 9.0,  "c": 28.0, "f": 8.0,  "fib": 1.0},
    "肠粉(虾/牛肉)": {"cat": "成品菜", "kcal": 130, "p": 6.0,  "c": 22.0, "f": 2.0,  "fib": 0.8},
    "生煎包":        {"cat": "成品菜", "kcal": 250, "p": 9.0,  "c": 30.0, "f": 10.0, "fib": 1.0},
    "葱油饼":        {"cat": "成品菜", "kcal": 300, "p": 7.0,  "c": 40.0, "f": 13.0, "fib": 1.5},
    "泡面(红烧)":    {"cat": "成品菜", "kcal": 450, "p": 8.0,  "c": 55.0, "f": 22.0, "fib": 1.0},
    "麻辣香锅":      {"cat": "成品菜", "kcal": 180, "p": 10.0, "c": 7.0,  "f": 12.0, "fib": 2.0},
}
FOOD_DB.update(PREPARED_DB)  # 合并进主库，使 search / calc / list 直接可用

# 成品菜「一份」的典型可食重量（克），供 quick_eval 与「1份/个/碗」等口语单位换算
DISH_PORTIONS = {
    "炒米粉": 400, "炒面": 400, "蛋炒饭": 300, "炒河粉": 400, "牛肉面": 500,
    "炸酱面": 400, "凉皮": 400, "酸辣粉": 400, "螺蛳粉": 500, "麻辣烫(清汤)": 500,
    "黄焖鸡米饭": 500, "盖浇饭(荤)": 500, "宫保鸡丁": 250, "鱼香肉丝": 250,
    "青椒肉丝": 250, "西红柿炒蛋": 200, "麻婆豆腐": 250, "红烧肉": 150,
    "糖醋里脊": 200, "回锅肉": 200, "烤鱼(麻辣)": 400, "火锅(荤食)": 500,
    "烤肉(肥)": 200, "烤肉(瘦)": 200, "烧烤(羊肉串)": 150, "煎饼果子": 300,
    "肉夹馍": 200, "汉堡(牛肉)": 200, "炸鸡(原味)": 150, "披萨(芝士培根)": 300,
    "寿司(加州卷)": 300, "沙县拌面": 300, "沙县蒸饺": 200, "肠粉(虾/牛肉)": 300,
    "生煎包": 200, "葱油饼": 120, "泡面(红烧)": 100, "麻辣香锅": 400,
    # 常见生鲜/主食的「一份」典型重量，便于「2个鸡蛋」「1碗米饭」等口语换算
    "鸡蛋": 50, "香蕉": 120, "苹果": 180, "牛奶(全脂)": 250, "全麦面包": 40,
    "牛油果": 70, "杏仁": 30, "橄榄油": 10, "鸡胸肉(生)": 150, "白米饭(熟)": 150,
    "红薯": 150, "玉米": 200,
}

# 烹饪方式系数：把「生鲜生重」按做法折算成熟食的热量/脂肪。
# kcal_factor：因水分流失导致的浓度系数；oil_add：每 100g 食材额外加入的食用油（克）。
COOKING_FACTORS = {
    "生": 1.0, "白灼": 1.0, "水煮": 1.0, "蒸": 1.0, "炖": 1.05,
    "焖": 1.05, "红烧": 1.05, "烤": 1.05, "煎": 1.0, "炒": 1.0, "炸": 1.0,
}
OIL_ADD = {
    "生": 0.0, "白灼": 0.0, "水煮": 0.0, "蒸": 0.0, "炖": 1.0,
    "焖": 4.0, "红烧": 6.0, "烤": 3.0, "煎": 6.0, "炒": 8.0, "炸": 15.0,
}
# 口语份量单位 -> 默认克数（仅当食物不在 DISH_PORTIONS 时使用）
DEFAULT_PORTION = {
    "份": 200, "个": 200, "碗": 300, "根": 150, "包": 100, "片": 40,
    "串": 30, "条": 200, "杯": 250,     "块": 50, "盘": 300, "盒": 350,
}

# 烹饪带来的「额外钠」估算（每 100g 食材因调味增加的钠 mg）。用于生鲜按做法折算时叠加。
NA_ADD = {
    "生": 0, "白灼": 10, "水煮": 10, "蒸": 15, "炖": 40,
    "焖": 70, "红烧": 90, "烤": 50, "煎": 55, "炒": 45, "炸": 25,
}
# 已知烹饪方式后缀（用于口语「食物名 克数 做法」解析）
COOK_METHODS = ["红烧", "白灼", "炒", "炸", "烤", "蒸", "煮", "焖", "煎"]

# 分类缺省微量值（GI 仅碳水食物有意义；钠/胆固醇为常见量级估算）
_MICRO_DEFAULT = {
    "主食": {"gi": None, "na": 5, "chol": 0},
    "蛋白": {"gi": None, "na": 60, "chol": 60},
    "蔬菜": {"gi": None, "na": 5, "chol": 0},
    "水果": {"gi": None, "na": 2, "chol": 0},
    "奶类": {"gi": None, "na": 40, "chol": 15},
    "坚果": {"gi": None, "na": 5, "chol": 0},
    "油脂": {"gi": None, "na": 0, "chol": 0},
    "其他": {"gi": None, "na": 30, "chol": 0},
    "成品菜": {"gi": None, "na": 350, "chol": 30},
}

# 食物微量营养素补充（每 100g）：GI 升糖指数(0-100)、na 钠(mg)、chol 胆固醇(mg)。
# 仅写需要覆盖缺省的项，未写字段沿用 _MICRO_DEFAULT。数值为常见参考值，属估算。
FOOD_MICRO = {
    # 主食 GI（精制米面高、全谷杂豆低）
    "白米饭(熟)": {"gi": 83}, "糙米饭(熟)": {"gi": 50}, "馒头": {"gi": 85},
    "面条(熟)": {"gi": 55}, "全麦面包": {"gi": 50}, "燕麦(干)": {"gi": 55},
    "白米(干)": {"gi": 83}, "糙米(干)": {"gi": 50}, "红薯": {"gi": 77},
    "土豆": {"gi": 78}, "玉米": {"gi": 55}, "米粉(干)": {"gi": 80},
    "年糕": {"gi": 85}, "油条": {"gi": 75}, "烙饼": {"gi": 70},
    "紫薯": {"gi": 70}, "南瓜": {"gi": 75}, "藜麦(熟)": {"gi": 53},
    "意面(熟)": {"gi": 49}, "荞麦(干)": {"gi": 54}, "小米(干)": {"gi": 71},
    "山药": {"gi": 51}, "莲藕": {"gi": 38},
    # 水果 GI
    "苹果": {"gi": 36}, "香蕉": {"gi": 51}, "蓝莓": {"gi": 53}, "橙子": {"gi": 43},
    "草莓": {"gi": 40}, "西瓜": {"gi": 72}, "猕猴桃": {"gi": 50}, "葡萄": {"gi": 53},
    "芒果": {"gi": 51}, "菠萝": {"gi": 59}, "木瓜": {"gi": 60}, "哈密瓜": {"gi": 65},
    "桃子": {"gi": 42}, "李子": {"gi": 24}, "樱桃": {"gi": 22}, "柚子": {"gi": 25},
    "火龙果": {"gi": 48}, "椰子肉": {"gi": 45}, "百香果": {"gi": 30}, "石榴": {"gi": 35},
    # 成品菜 GI + 钠（同一食物合并，避免重复键覆盖）
    "炒米粉": {"gi": 70, "na": 400}, "炒面": {"gi": 60, "na": 400},
    "蛋炒饭": {"gi": 70, "na": 450}, "炒河粉": {"gi": 70, "na": 400},
    "牛肉面": {"gi": 60, "na": 500}, "炸酱面": {"gi": 65, "na": 600},
    "凉皮": {"gi": 60, "na": 400}, "酸辣粉": {"gi": 65, "na": 600},
    "螺蛳粉": {"gi": 70, "na": 800}, "黄焖鸡米饭": {"gi": 65, "na": 500},
    "盖浇饭(荤)": {"gi": 65, "na": 550}, "汉堡(牛肉)": {"gi": 60, "na": 500},
    "披萨(芝士培根)": {"gi": 60, "na": 650}, "寿司(加州卷)": {"gi": 55, "na": 450},
    "泡面(红烧)": {"gi": 70, "na": 1700}, "沙县拌面": {"gi": 65, "na": 550},
    "生煎包": {"gi": 65, "na": 500}, "葱油饼": {"gi": 70, "na": 500},
    "肠粉(虾/牛肉)": {"gi": 55, "na": 400}, "煎饼果子": {"gi": 65, "na": 500},
    "肉夹馍": {"gi": 65, "na": 500},
    # 成品菜 钠（低/无显著碳水，仅标钠）
    "麻辣烫(清汤)": {"na": 500}, "宫保鸡丁": {"na": 500}, "鱼香肉丝": {"na": 550},
    "青椒肉丝": {"na": 450}, "西红柿炒蛋": {"na": 350}, "麻婆豆腐": {"na": 600},
    "红烧肉": {"na": 500}, "糖醋里脊": {"na": 500}, "回锅肉": {"na": 600},
    "烤鱼(麻辣)": {"na": 700}, "火锅(荤食)": {"na": 600}, "烤肉(肥)": {"na": 500},
    "烤肉(瘦)": {"na": 450}, "烧烤(羊肉串)": {"na": 600}, "麻辣香锅": {"na": 700},
    "炸鸡(原味)": {"na": 700}, "沙县蒸饺": {"na": 450}, "沙拉酱": {"na": 700},
    "蛋黄酱": {"na": 600}, "炼乳(甜)": {"na": 120},
    # 动物性食物 钠 + 胆固醇（合并）
    "午餐肉": {"na": 900, "chol": 60}, "香肠": {"na": 1100, "chol": 60},
    "培根": {"na": 1500, "chol": 100}, "咸鸭蛋": {"na": 2700, "chol": 680},
    "皮蛋": {"na": 500, "chol": 560},
    # 动物性食物 胆固醇（无特殊钠）
    "鸡胸肉(生)": {"chol": 60}, "鸡腿肉(生)": {"chol": 90}, "牛肉(瘦,生)": {"chol": 60},
    "猪里脊(生)": {"chol": 55}, "三文鱼": {"chol": 60}, "虾": {"chol": 190},
    "鸡蛋": {"chol": 372}, "鸡蛋白": {"chol": 0}, "豆腐(北)": {"chol": 0},
    "豆腐(嫩)": {"chol": 0}, "猪瘦肉(生)": {"chol": 80}, "牛腩(生)": {"chol": 90},
    "羊肉(瘦,生)": {"chol": 70}, "鸭肉(生)": {"chol": 90}, "鱿鱼": {"chol": 230},
    "蟹": {"chol": 125}, "蛤蜊": {"chol": 50}, "鸽子肉": {"chol": 75},
    "奶酪(切达)": {"chol": 105}, "黄油": {"chol": 215}, "牛奶(全脂)": {"chol": 14},
    "酸奶(原味)": {"chol": 14}, "希腊酸奶(无脂)": {"chol": 5},
    "火腿": {"na": 1100, "chol": 60},
}


def micro_for(name):
    """返回某食物的微量参考 {gi, na, chol}（每 100g）。

    gi 为升糖指数（仅碳水食物有意义，其余为 None）；na 钠(mg)、chol 胆固醇(mg)。
    缺省取分类常见量级，FOOD_MICRO 中的值会覆盖缺省。
    """
    key = _resolve(name) or name
    cat = FOOD_DB.get(key, {}).get("cat")
    d = dict(_MICRO_DEFAULT.get(cat, {"gi": None, "na": 5, "chol": 0}))
    extra = FOOD_MICRO.get(key)
    if extra:
        d.update(extra)
    return d


def gl_value(gi, carbs_g):
    """升糖负荷 GL = GI × 可利用碳水(g) / 100。无 GI 时返回 0。"""
    if not gi:
        return 0.0
    return gi * max(carbs_g, 0) / 100.0


def full_nutrition(text):
    """解析一个口语餐项并返回完整营养字典（含 gi/na/chol/gl）。

    兼容「食物名 克数 做法」后缀（如「鸡胸肉 150 炒」），做法取自 COOK_METHODS。
    返回字段：name, grams, kcal, p, c, f, fib, gi, na, chol, gl。
    无法识别返回 None。
    """
    text = (text or "").strip()
    if not text:
        return None
    # 1) 带烹饪方式后缀：「食物名 克数 [g/克] 做法」
    m = re.match(r"^(.*?)\s*(\d+(?:\.\d+)?)\s*(g|克)?\s*(红烧|白灼|炒|炸|烤|蒸|煮|焖|煎)$", text)
    if m:
        raw, grams, _, method = m.group(1).strip(), float(m.group(2)), m.group(3), m.group(4)
        if _resolve(raw):
            nutr = cooked_nutrition(raw, grams, method)
            raw_key = _resolve(raw)
            mic = micro_for(raw_key)
            na = mic["na"] * grams / 100.0 + NA_ADD.get(method, 0) * grams / 100.0
            chol = mic["chol"] * grams / 100.0
            nutr["gi"] = mic["gi"]
            nutr["na"] = round(na, 1)
            nutr["chol"] = round(chol, 1)
            nutr["gl"] = round(gl_value(mic["gi"], nutr["c"]), 1)
            return nutr
    # 2) 普通餐项（成品菜/生鲜/水果）
    nutr = meal_item_nutrition(text)
    if not nutr:
        return None
    mic = micro_for(nutr["name"])
    nutr["gi"] = mic["gi"]
    nutr["na"] = round(mic["na"] * nutr["grams"] / 100.0, 1)
    nutr["chol"] = round(mic["chol"] * nutr["grams"] / 100.0, 1)
    nutr["gl"] = round(gl_value(mic["gi"], nutr["c"]), 1)
    return nutr


def meal_aggregate(items):
    """聚合多个餐项的完整营养（含 gi/na/chol/gl）。

    返回 {total:{kcal,p,c,f,fib,na,chol,gl}, detail:[...], unknown:[...], high_gi_items:[...]}。
    total 各字段已四舍五入；high_gi_items 为 GI>=70 且碳水>10g 的成品/主食项（升糖快）。
    """
    total = {"kcal": 0.0, "p": 0.0, "c": 0.0, "f": 0.0,
             "fib": 0.0, "na": 0.0, "chol": 0.0, "gl": 0.0}
    detail, unknown = [], []
    for it in items:
        n = full_nutrition(it)
        if not n:
            unknown.append(it)
            continue
        for k in total:
            total[k] += n.get(k, 0)
        detail.append(n)
    for k in total:
        total[k] = round(total[k], 1)
    high_gi = [d["name"] for d in detail
               if d.get("gi") and d["gi"] >= 70 and d.get("c", 0) > 10]
    return {"total": total, "detail": detail, "unknown": unknown,
            "high_gi_items": high_gi}

# ---------- 食物互换组（P1 食物互换即时推荐）----------
# 每个食物归属一个互换组，组内可互相替换（同等克数下比较更优项）。
# 成品菜按营养主体归入 staple/protein/veg：如炒米粉以碳水为主→staple；
# 宫保鸡丁以蛋白为主→protein；西红柿炒蛋以蔬菜为主→veg。
SWAP_GROUP = {}
for _k, _v in FOOD_DB.items():
    _c = _v["cat"]
    SWAP_GROUP[_k] = {"主食": "staple", "蛋白": "protein", "蔬菜": "veg",
                      "水果": "fruit", "奶类": "dairy", "坚果": "fat",
                      "油脂": "fat", "其他": "other", "成品菜": "other"}.get(_c, "other")
# 成品菜的互换组覆盖（按营养主体），使「炒米粉→糙米饭」这类跨分类替换成为可能
SWAP_OVERRIDE = {
    "炒米粉": "staple", "炒面": "staple", "蛋炒饭": "staple", "炒河粉": "staple",
    "牛肉面": "staple", "炸酱面": "staple", "凉皮": "staple", "酸辣粉": "staple",
    "螺蛳粉": "staple", "黄焖鸡米饭": "staple", "盖浇饭(荤)": "staple", "泡面(红烧)": "staple",
    "沙县拌面": "staple", "生煎包": "staple", "葱油饼": "staple", "肉夹馍": "staple",
    "煎饼果子": "staple", "披萨(芝士培根)": "staple", "汉堡(牛肉)": "staple",
    "寿司(加州卷)": "staple", "肠粉(虾/牛肉)": "staple", "沙县蒸饺": "staple",
    "宫保鸡丁": "protein", "鱼香肉丝": "protein", "青椒肉丝": "protein", "红烧肉": "protein",
    "糖醋里脊": "protein", "回锅肉": "protein", "烤鱼(麻辣)": "protein", "火锅(荤食)": "protein",
    "烤肉(肥)": "protein", "烤肉(瘦)": "protein", "烧烤(羊肉串)": "protein",
    "炸鸡(原味)": "protein", "麻辣香锅": "protein",
    "西红柿炒蛋": "veg", "麻婆豆腐": "veg", "麻辣烫(清汤)": "veg",
}
SWAP_GROUP.update(SWAP_OVERRIDE)
SWAP_LABEL = {"staple": "主食", "protein": "蛋白", "veg": "蔬菜", "fruit": "水果",
              "dairy": "奶类", "fat": "油脂/坚果", "other": "其他"}


def swap_suggestions(items, focus="weight"):
    """对餐食中的每一项，给出同组更优替换与节省量（P1 食物互换即时推荐）。

    focus:
      'weight'       （默认）按热量节省排序，推荐同等克数下更低卡的替换
      'diabetes'     按升糖指数(GI)降幅排序，推荐更稳血糖的替换
      'hypertension' 按钠降幅排序，推荐更低钠的替换
    返回建议列表，每条：{item, from, to, group, grams, save_kcal, save_gi, save_na, reason}
    """
    focus = (focus or "weight").lower()
    out = []
    for it in items:
        n = full_nutrition(it)
        if not n:
            continue
        key = n["name"]
        grp = SWAP_GROUP.get(key)
        if grp in (None, "other"):
            continue
        grams = n["grams"] or portion_grams(key) or 100
        base_kcal = n["kcal"]
        base_gi = n.get("gi")
        base_na = n.get("na")
        base_c = n.get("c") or 0
        base_p = n.get("p") or 0
        for k, v in FOOD_DB.items():
            if k == key or SWAP_GROUP.get(k) != grp:
                continue
            ck = micro_for(k)
            c_kcal = v["kcal"] * grams / 100.0
            c_c = v["c"] * grams / 100.0
            c_p = v["p"] * grams / 100.0
            c_gi = ck["gi"]
            c_na = ck["na"] * grams / 100.0
            # 同组相似性过滤：避免「米粉→南瓜」这类不满足饱腹/蛋白需求的替换
            if grp == "staple" and base_c > 10 and not (0.4 * base_c <= c_c <= 2.0 * base_c):
                continue
            if grp == "protein" and base_p > 5 and c_p < 0.6 * base_p:
                continue
            save_kcal = round(base_kcal - c_kcal, 1)
            save_gi = round(base_gi - c_gi, 1) if (base_gi and c_gi) else None
            save_na = round(base_na - c_na, 1) if (base_na is not None and c_na is not None) else None
            if focus == "diabetes":
                if not (save_gi and save_gi >= 5):
                    continue
                reason = f"换成「{k}」（同等约 {round(grams)}g）升糖指数 {base_gi}→{c_gi}，更稳血糖"
            elif focus == "hypertension":
                if not (save_na and save_na >= 200):
                    continue
                reason = f"换成「{k}」（同等约 {round(grams)}g）钠少约 {save_na} mg"
            else:  # weight / 其他默认按热量
                if save_kcal < 50:
                    continue
                reason = f"换成「{k}」（同等约 {round(grams)}g）可少约 {save_kcal} kcal"
            out.append({"item": it, "from": key, "to": k, "group": SWAP_LABEL.get(grp, grp),
                        "grams": round(grams), "save_kcal": save_kcal,
                        "save_gi": save_gi, "save_na": save_na, "reason": reason})
    # 排序：focus 决定主排序指标
    def _key(s):
        if focus == "diabetes":
            return (s["save_gi"] or 0)
        if focus == "hypertension":
            return (s["save_na"] or 0)
        return s["save_kcal"]
    out.sort(key=_key, reverse=True)
    # 每个原食物最多保留 top 2
    top, cnt = [], {}
    for s in out:
        c = cnt.get(s["item"], 0)
        if c < 2:
            top.append(s)
            cnt[s["item"]] = c + 1
    return top


# ---------- 份量可视化（P1 最后一项：消除"生重/克数"认知鸿沟）----------
# 用餐桌上的日常物品做参照（营养学常用的「拳头法/手掌法」），把抽象的克数变成
# "约等于几个拳头 / 掌心 / 汤匙"，并以文字量化呈现。仅作直观参照，非精确测量。
FOOD_EMOJI_DEFAULT = {
    "主食": "", "蛋白": "", "蔬菜": "", "水果": "",
    "奶类": "", "坚果": "", "油脂": "", "其他": "", "成品菜": "",
}
# 食物 emoji 缺省（已统一去 emoji，保留空串以兼容旧字段）
FOOD_EMOJI = {
    # 主食
    "白米饭(熟)": "", "糙米饭(熟)": "", "面条(熟)": "", "米粉(干)": "",
    "馒头": "", "全麦面包": "", "燕麦(干)": "", "年糕": "",
    "油条": "", "烙饼": "", "小米(干)": "", "荞麦(干)": "",
    "藜麦(熟)": "", "意面(熟)": "", "红薯": "", "紫薯": "",
    "土豆": "", "山药": "", "南瓜": "", "莲藕": "", "玉米": "",
    # 成品菜 - 主食类
    "炒米粉": "", "炒面": "", "蛋炒饭": "", "炒河粉": "", "牛肉面": "",
    "炸酱面": "", "凉皮": "", "酸辣粉": "", "螺蛳粉": "",
    "黄焖鸡米饭": "", "盖浇饭(荤)": "", "沙县拌面": "", "生煎包": "",
    "葱油饼": "", "肉夹馍": "", "煎饼果子": "", "泡面(红烧)": "",
    "肠粉(虾/牛肉)": "", "寿司(加州卷)": "", "披萨(芝士培根)": "",
    "汉堡(牛肉)": "", "麻辣香锅": "", "麻辣烫(清汤)": "",
    # 蛋白
    "鸡胸肉(生)": "", "鸡腿肉(生)": "", "鸡蛋白": "", "鸡蛋": "",
    "牛肉(瘦,生)": "", "猪瘦肉(生)": "", "猪里脊(生)": "", "牛腩(生)": "",
    "羊肉(瘦,生)": "", "鸭肉(生)": "", "鸽子肉": "", "培根": "",
    "香肠": "", "火腿": "", "午餐肉": "", "咸鸭蛋": "", "皮蛋": "",
    "三文鱼": "", "虾": "", "蟹": "", "鱿鱼": "", "蛤蜊": "",
    "豆腐(北)": "", "豆腐(嫩)": "", "毛豆": "", "黄豆(干)": "",
    "鹰嘴豆(熟)": "", "黑豆(干)": "", "扁豆(干)": "",
    # 成品菜 - 蛋白类
    "烤肉(肥)": "", "烤肉(瘦)": "", "烧烤(羊肉串)": "", "炸鸡(原味)": "",
    "红烧肉": "", "糖醋里脊": "", "回锅肉": "", "宫保鸡丁": "",
    "鱼香肉丝": "", "青椒肉丝": "", "烤鱼(麻辣)": "", "火锅(荤食)": "",
    "麻婆豆腐": "", "西红柿炒蛋": "",
    # 蔬菜
    "西兰花": "", "番茄": "", "黄瓜": "", "胡萝卜": "", "茄子": "",
    "洋葱": "", "菠菜": "", "生菜": "", "白菜": "", "油麦菜": "",
    "紫甘蓝": "", "青椒": "", "韭菜": "", "芹菜": "", "芦笋": "",
    "秋葵": "", "苦瓜": "", "豆芽(绿豆)": "", "海带(鲜)": "",
    "木耳(干)": "", "金针菇": "", "杏鲍菇": "", "蘑菇(鲜)": "",
    # 水果
    "苹果": "", "香蕉": "", "蓝莓": "", "橙子": "", "草莓": "",
    "西瓜": "", "猕猴桃": "", "葡萄": "", "芒果": "", "菠萝": "",
    "桃子": "", "李子": "", "樱桃": "", "柚子": "", "火龙果": "",
    "椰子肉": "", "桑葚": "", "石榴": "", "百香果": "", "木瓜": "",
    "哈密瓜": "",
    # 奶类
    "牛奶(全脂)": "", "酸奶(原味)": "", "希腊酸奶(无脂)": "",
    "奶酪(切达)": "", "黄油": "", "炼乳(甜)": "", "椰奶(无糖)": "",
    "豆浆(无糖)": "",
    # 坚果 / 油脂 / 其他
    "杏仁": "", "核桃": "", "腰果": "", "榛子": "", "松子": "",
    "南瓜子": "", "葵花籽": "", "芝麻(白)": "", "牛油果": "",
    "橄榄油": "", "可可粉(无糖)": "", "黑巧克力(70%)": "",
    "蜂蜜": "", "白砂糖": "", "红糖": "", "沙拉酱": "", "蛋黄酱": "",
    "银耳(干)": "", "枸杞": "",
}
# 各分类的「一份参照物」：用日常物品指代克数（营养学拳头法/手掌法）
PORTION_VIZ = {
    "主食": [{"unit": "拳头(熟重)", "grams": 100, "emoji": ""},
             {"unit": "平碗(约一平碗)", "grams": 300, "emoji": ""}],
    "蛋白": [{"unit": "掌心(生肉,不含手指)", "grams": 40, "emoji": ""},
             {"unit": "中等鸡蛋", "grams": 50, "emoji": ""}],
    "蔬菜": [{"unit": "拳头(生重)", "grams": 100, "emoji": ""},
             {"unit": "双手捧", "grams": 100, "emoji": ""}],
    "水果": [{"unit": "拳头(中等个)", "grams": 150, "emoji": ""}],
    "奶类": [{"unit": "杯(250ml)", "grams": 250, "emoji": ""}],
    "坚果": [{"unit": "掌心(一小把)", "grams": 30, "emoji": ""}],
    "油脂": [{"unit": "拇指尖(末节,油)", "grams": 10, "emoji": ""},
             {"unit": "汤匙", "grams": 10, "emoji": ""}],
    "其他": [{"unit": "汤匙", "grams": 15, "emoji": ""}],
    "成品菜": [{"unit": "拳头(约一拳大小)", "grams": 100, "emoji": ""},
               {"unit": "平碗", "grams": 300, "emoji": ""}],
}
# 堆叠参照：每个参照单元代表多少克（按分类，避免堆叠过长；已统一去 emoji）
VIZ_STACK_UNIT = {"主食": 100, "蛋白": 40, "蔬菜": 100, "水果": 150,
                  "奶类": 250, "坚果": 30, "油脂": 10, "其他": 15, "成品菜": 100}
VIZ_STACK_MAX = 15  # 超过则截断并用 ×N 表示


def viz_portion(text):
    """把口语餐项换算成直观的份量参照（拳头/掌心/汤匙），并以文字量化呈现。

    用于消除"110g 干粉是多少""200g 烤肉多大"这类认知鸿沟。返回字典：
      name, grams, emoji(空), stack(空), stack_unit_g, stack_count,
      cat, refs[{unit, emoji(空), count, desc}]
    无法识别返回 None。
    """
    n = full_nutrition(text) or meal_item_nutrition(text)
    if not n:
        return None
    name = n["name"]
    # 去掉烹饪方式后缀（如「鸡胸肉(生)(炒)」→「鸡胸肉(生)」），以便查 emoji/分类
    base_name = re.sub(r"\([^()]*\)$", "", name).strip()
    grams = n.get("grams") or 100
    cat = FOOD_DB.get(name, {}).get("cat") or FOOD_DB.get(base_name, {}).get("cat")
    emoji = (FOOD_EMOJI.get(name) or FOOD_EMOJI.get(base_name)
             or FOOD_EMOJI_DEFAULT.get(cat, ""))
    unit = VIZ_STACK_UNIT.get(cat, 100)
    cnt = max(1, round(grams / unit))
    if cnt <= VIZ_STACK_MAX:
        stack = emoji * cnt
    else:
        stack = f"{emoji * VIZ_STACK_MAX} …(×{cnt})"
    refs = []
    for ref in PORTION_VIZ.get(cat, []):
        n_ref = grams / ref["grams"]
        if n_ref >= 0.1:
            refs.append({"unit": ref["unit"], "emoji": ref["emoji"],
                         "count": round(n_ref, 1), "desc": ref["unit"]})
    return {"name": name, "grams": round(grams), "emoji": emoji,
            "stack": stack, "stack_unit_g": unit, "stack_count": cnt,
            "cat": cat, "refs": refs}


# 别名映射（用户可能使用的叫法 -> 规范名）
ALIASES = {
    "米饭": "白米饭(熟)", "糙米": "糙米饭(熟)", "燕麦": "燕麦(干)",
    "鸡胸": "鸡胸肉(生)", "鸡腿": "鸡腿肉(生)", "牛肉": "牛肉(瘦,生)",
    "里脊": "猪里脊(生)", "鸡蛋": "鸡蛋", "豆腐": "豆腐(北)",
    "西兰花": "西兰花", "蓝莓": "蓝莓", "牛油果": "牛油果",
    "全麦": "全麦面包", "全麦吐司": "全麦面包", "吐司": "全麦面包",
    "牛奶": "牛奶(全脂)", "酸奶": "酸奶(原味)", "豆浆": "豆浆(无糖)",
    "小米": "小米(干)", "荞麦": "荞麦(干)", "藜麦": "藜麦(熟)",
    "意面": "意面(熟)", "意大利面": "意面(熟)", "米粉": "米粉(干)",
    "包子": "包子(猪肉)", "饺子": "饺子(猪肉)", "猪肉": "猪瘦肉(生)",
    "牛腩": "牛腩(生)", "羊肉": "羊肉(瘦,生)", "鸭肉": "鸭肉(生)",
    "炖牛肉": "牛肉(瘦,生)", "卤牛肉": "牛肉(瘦,生)", "红烧牛肉": "牛肉(瘦,生)",
    "水煮牛肉": "牛肉(瘦,生)", "牛肉片": "牛肉(瘦,生)", "炖羊肉": "羊肉(瘦,生)",
    "鹰嘴豆": "鹰嘴豆(熟)", "黑豆": "黑豆(干)", "扁豆": "扁豆(干)",
    "豆芽": "豆芽(绿豆)", "海带": "海带(鲜)", "木耳": "木耳(干)",
    "桃": "桃子", "椰子": "椰子肉", "奶酪": "奶酪(切达)",
    "炼乳": "炼乳(甜)", "椰奶": "椰奶(无糖)", "瓜子": "葵花籽",
    "芝麻": "芝麻(白)", "可可粉": "可可粉(无糖)", "黑巧克力": "黑巧克力(70%)",
    "白糖": "白砂糖", "糖": "白砂糖", "银耳": "银耳(干)",
    # 成品菜口语别名
    "炒粉": "炒米粉", "烤肉": "烤肉(肥)", "肥牛": "烤肉(肥)", "五花烤肉": "烤肉(肥)",
    "瘦肉烤肉": "烤肉(瘦)", "羊肉串": "烧烤(羊肉串)", "汉堡": "汉堡(牛肉)",
    "炸鸡": "炸鸡(原味)", "泡面": "泡面(红烧)", "凉皮": "凉皮", "螺蛳粉": "螺蛳粉",
    "酸辣粉": "酸辣粉", "麻辣烫": "麻辣烫(清汤)", "黄焖鸡": "黄焖鸡米饭",
    "盖浇饭": "盖浇饭(荤)", "宫保鸡丁": "宫保鸡丁", "红烧肉": "红烧肉",
    "回锅肉": "回锅肉", "烤鱼": "烤鱼(麻辣)", "火锅": "火锅(荤食)",
    "煎饼": "煎饼果子", "肉夹馍": "肉夹馍", "披萨": "披萨(芝士培根)",
    "寿司": "寿司(加州卷)", "肠粉": "肠粉(虾/牛肉)", "生煎": "生煎包",
    "葱油饼": "葱油饼", "麻辣香锅": "麻辣香锅", "沙县拌面": "沙县拌面",
    "沙县蒸饺": "沙县蒸饺", "炒河粉": "炒河粉", "牛肉面": "牛肉面", "炸酱面": "炸酱面",
}

_KEYS_LOWER = {k.lower(): k for k in FOOD_DB}
_ALIAS_LOWER = {k.lower(): v for k, v in ALIASES.items()}


def _resolve(name):
    """将用户传入的食物名解析为规范名（支持别名与大小写/空格）"""
    n = name.strip().lower()
    if n in _KEYS_LOWER:
        return _KEYS_LOWER[n]
    if n in _ALIAS_LOWER:
        return _ALIAS_LOWER[n]
    # 部分匹配：规范名或别名包含关键字
    for k, v in _ALIAS_LOWER.items():
        if n in k:
            return v
    for k in _KEYS_LOWER:
        if n in k:
            return _KEYS_LOWER[k]
    return None


def lookup(name):
    """返回某食物的规范信息字典；找不到返回 None"""
    key = _resolve(name)
    if not key:
        return None
    item = dict(FOOD_DB[key])
    item["name"] = key
    return item


def search(keyword):
    """按关键字模糊搜索，返回匹配的食物列表"""
    kw = keyword.strip().lower()
    out = []
    for k in FOOD_DB:
        if kw in k.lower():
            item = dict(FOOD_DB[k])
            item["name"] = k
            out.append(item)
    return out


def nutrition_for(name, grams):
    """计算某食物指定克数的营养（按比例缩放每 100g 数据）"""
    key = _resolve(name)
    if not key:
        return None
    base = FOOD_DB[key]
    factor = grams / 100.0
    return {
        "name": key,
        "grams": grams,
        "kcal": round(base["kcal"] * factor, 1),
        "p": round(base["p"] * factor, 1),
        "c": round(base["c"] * factor, 1),
        "f": round(base["f"] * factor, 1),
        "fib": round(base["fib"] * factor, 1),
    }


def cooked_nutrition(raw_name, grams, method="炒"):
    """把生鲜生重按烹饪方式折算成熟食营养（含额外用油）。

    method 取自 COOKING_FACTORS / OIL_ADD：炒/炸/烤/蒸/煮/红烧/炖/焖/煎/白灼。
    返回字典含 name / grams / kcal / p / c / f / fib / oil_added_g。
    """
    key = _resolve(raw_name)
    if not key:
        return None
    base = nutrition_for(key, grams)
    kf = COOKING_FACTORS.get(method, 1.0)
    oil_g = OIL_ADD.get(method, 0.0) * grams / 100.0
    kcal = base["kcal"] * kf + oil_g * 9.0
    fat = base["f"] + oil_g
    return {
        "name": f"{key}({method})",
        "grams": grams,
        "kcal": round(kcal, 1),
        "p": base["p"],
        "c": base["c"],
        "f": round(fat, 1),
        "fib": base["fib"],
        "oil_added_g": round(oil_g, 1),
    }


def portion_grams(name):
    """返回某食物「一份」的典型克数（找不到返回 None）"""
    key = _resolve(name)
    if not key:
        return None
    return DISH_PORTIONS.get(key)


def meal_item_nutrition(text):
    """解析一个口语餐项（如「炒米粉 1份」「烤肉 200g」「鸡胸肉 150」），
    返回 nutrition_for 风格的字典；无法识别返回 None。
    """
    text = (text or "").strip()
    if not text:
        return None
    m = re.match(r"^(.*?)\s*(\d+(?:\.\d+)?)\s*(g|克|份|个|碗|根|包|片|串|条|杯|块|盘|盒)?$",
                 text)
    if not m:
        name, num, unit = text, None, None
    else:
        name, num, unit = m.group(1).strip(), float(m.group(2)), m.group(3)

    key = _resolve(name)
    if not key:
        return None

    if num is None:
        grams = DISH_PORTIONS.get(key) or 200
    elif unit in (None, "g", "克"):
        grams = num
    else:
        per = DISH_PORTIONS.get(key) or DEFAULT_PORTION.get(unit, 100)
        grams = num * per
    return nutrition_for(key, grams)


def main():
    p = argparse.ArgumentParser(description="AI 饮食管家 - 食物营养库查询")
    sub = p.add_subparsers(dest="cmd", required=True)

    p_search = sub.add_parser("search", help="按关键字搜索食物")
    p_search.add_argument("keyword", help="关键字，如 '鸡' '奶'")

    p_calc = sub.add_parser("calc", help="计算某食物指定克数的营养")
    p_calc.add_argument("name", help="食物名")
    p_calc.add_argument("grams", type=float, help="克数")

    p_list = sub.add_parser("list", help="列出全部食物")

    p_cooked = sub.add_parser("cooked", help="生鲜按烹饪方式折算（含用油），如: cooked 鸡胸肉 150 炒")
    p_cooked.add_argument("name", help="生鲜食物名")
    p_cooked.add_argument("grams", type=float, help="克数")
    p_cooked.add_argument("method", nargs="?", default="炒", help="做法: 炒/炸/烤/蒸/煮/红烧...")

    args = p.parse_args()
    if args.cmd == "search":
        res = search(args.keyword)
        print(json.dumps(res, ensure_ascii=False, indent=2))
    elif args.cmd == "calc":
        res = nutrition_for(args.name, args.grams)
        if not res:
            print(f"未找到食物: {args.name}")
            return 1
        print(json.dumps(res, ensure_ascii=False, indent=2))
    elif args.cmd == "cooked":
        res = cooked_nutrition(args.name, args.grams, args.method)
        if not res:
            print(f"未找到食物: {args.name}")
            return 1
        print(json.dumps(res, ensure_ascii=False, indent=2))
    elif args.cmd == "list":
        items = [dict(v, name=k) for k, v in FOOD_DB.items()]
        print(json.dumps(items, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
