# 使用说明与最佳实践（AI 饮食管家）

本文件集中给出本技能的**配置示例、使用说明、最佳实践**，便于直接上手与评分对照。
所有脚本位于 `scripts/`，需在 Python 3 环境运行：

```bash
python scripts/nutrition.py  ...
python scripts/food_db.py    ...
python scripts/diet_analyze.py ...
```

---

## 1. 配置示例（Config Examples）

### 1.1 个体营养档案（由 nutrition.py 生成，作为后续目标来源）

```bash
python scripts/nutrition.py --weight 70 --height 175 --age 30 \
       --sex male --activity moderate --goal lose --json
```

输出示例（`profile.json`）：

```json
{
  "bmi": 22.9, "bmi_category": "正常",
  "bmr_kcal": 1649, "tdee_kcal": 2556, "target_kcal": 2056,
  "goal": "lose", "goal_label": "减脂",
  "macros": {"protein_g": 140.0, "fat_g": 57.1, "carb_g": 245.4,
             "protein_kcal": 560, "fat_kcal": 514, "carb_kcal": 982}
}
```

### 1.2 饮食日志（diet_analyze.py 的输入，详见 diet_logging_format.md）

```json
{
  "date": "2026-07-11",
  "entries": [
    {"meal": "早餐", "food": "鸡蛋", "grams": 100},
    {"meal": "午餐", "food": "鸡胸肉(生)", "grams": 200},
    {"meal": "午餐", "food": "糙米饭(熟)", "grams": 250}
  ]
}
```

### 1.3 参数取值表

| 参数 | 取值 | 含义 |
|------|------|------|
| `--activity` | sedentary/light/moderate/active/very_active | 久坐/轻度/中度/高度/极高 |
| `--goal` | lose/lose_fast/maintain/gain/gain_fast | 减脂/快速减脂/维持/增肌/快速增肌 |
| `--sex` | male/female | 性别 |

---

## 2. 使用说明（Usage Instructions）

### 2.1 营养计算

```bash
python scripts/nutrition.py --weight 70 --height 175 --age 30 \
       --sex male --activity moderate --goal lose
```

### 2.2 食物营养查询

```bash
python scripts/food_db.py search 鸡        # 模糊搜索含「鸡」的食物
python scripts/food_db.py calc 鸡胸肉 200   # 鸡胸肉 200g 的营养
python scripts/food_db.py list              # 列出全部食物
```

### 2.3 饮食记录分析（两种目标传入方式）

```bash
# 方式 A：直接给目标数值
python scripts/diet_analyze.py --log diet_2026-07-11.json \
       --target-kcal 2056 --protein-g 140 --carb-g 245 --fat-g 57

# 方式 B：复用 nutrition.py 生成的 profile.json
python scripts/diet_analyze.py --log diet_2026-07-11.json --profile profile.json
```

输出示例：

```
日期: 2026-07-11
汇总  -> 热量 1640.9kcal | 蛋白 117.1g | 碳水 175.5g | 脂肪 52.6g | 纤维 22.5g
目标  -> 热量 2056.0kcal | 蛋白 140.0g | 碳水 245.0g | 脂肪 57.0g
差额  -> 热量 -415.1 | 蛋白 -22.9g | 碳水 -69.5g | 脂肪 -4.4g
供能比-> 蛋白 28.0% | 碳水 43.0% | 脂肪 29.0%
建议:
  - 总热量低于目标 415.1 kcal，长期偏低可能掉肌肉、代谢下降；建议加餐...
  - 蛋白质缺口 22.9g，建议加瘦肉/蛋/豆（如 +100g 鸡胸肉≈24g 蛋白）。
  - 碳水偏低 69.5g，运动量大时易乏力，建议补薯类/全谷物。
```

### 2.4 典型工作流

1. **算基线**：跑 `nutrition.py` 得到目标热量与宏量（profile.json）。
2. **规划餐单**：参照 `meal_planning.md` 与 `assets/weekly_plan_template.md` 出草案。
3. **记录执行**：用户按 `assets/diet_log_template.json` 记录实际进餐。
4. **回测分析**：`diet_analyze.py` 对比目标，给改善建议，形成闭环。

---

## 3. 最佳实践参考（Best Practices）

- **计算交给脚本，判断交给模型**：所有数值用脚本保证可复现；定性建议（可持续性、
  食物替换、生活方式）由模型结合 `nutrition_principles.md` 给出，避免只报数字。
- **先算后评再规划**：首次咨询先收集体重/身高/年龄/性别/活动量/目标，跑 `nutrition.py`
  得到基线；记录分析前确保已有目标（可由上一步提供）。
- **安全红线**：减脂期每日摄入不低于 BMR，否则易代谢受损、肌肉流失（脚本已内置下限保护）。
- **记录用生重/可食部**：熟食与生食热量差异大；别遗漏油、酱等高密度调味品。
- **食物名用规范名或别名**：如「鸡胸」「燕麦」「牛奶」均可被 `food_db.py` 识别；
  未识别食物会被忽略并在 `unknown_foods` 提示，不会中断分析。
- **餐单结构稳定、食材轮换**：固定「蛋白+主食+蔬菜」盘子结构，每天换食材提升依从性。
- **中文输出**：面向用户的结论用简体中文，热量用 kcal，重量用 g/kg。
