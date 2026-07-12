# AI 饮食管家（ai-diet-manager）

一个**可直接复用**的饮食管理技能：覆盖「营养计算 + 食物营养查询 + 饮食记录分析 + 个性化餐单规划」。
两类使用方式：

- **作为 WorkBuddy 技能**：AI 在相关对话中自动调用（见下方「安装为技能」）。
- **命令行独立使用**：纯 Python 标准库，无需安装任何依赖，拿到文件夹即可运行。

---

## 环境要求

- Python 3.8 及以上
- **无需 `pip install` 任何第三方包**（仅用标准库：`argparse` / `json` / `os` / `sys`）
- 跨平台：Windows / macOS / Linux 均可，所有跨文件引用均为相对路径

---

## 目录结构

```
ai-diet-manager/
├── README.md                    ← 本文件（人类可读入口）
├── SKILL.md                     ← 技能元数据与流程（供 AI 读取）
├── requirements.txt             ← 依赖声明（零依赖）
├── scripts/                     ← 全部可独立运行的脚本
│   ├── nutrition.py             # 营养计算：BMI/BMR/TDEE/目标热量/宏量
│   ├── food_db.py               # 食物营养库（120+ 种）：查询/模糊搜/按克计算
│   ├── diet_analyze.py          # 饮食记录分析：汇总对比+改善建议
│   └── gen_cheatsheet.py        # 由食物库自动生成热量速查表
├── references/                  ← 详细文档
│   ├── usage_examples.md        # 配置示例 + 使用说明 + 最佳实践
│   ├── nutrition_principles.md  # 营养学基础与中国膳食指南要点
│   ├── meal_planning.md         # 餐单规划方法、盘子法、食物互换
│   ├── diet_logging_format.md   # 饮食日志 JSON 格式规范
│   └── calorie_cheatsheet.md    # 热量速查表（每 100g 营养，自动生成）
└── assets/                      ← 模板与示例
    ├── diet_log_template.json   # 每日饮食记录模板（可复制填写）
    ├── example_diet_log.json    # 可直接运行的示例日志
    └── weekly_plan_template.md  # 一周餐单模板
```

---

## 快速开始（命令行）

> 进入 `ai-diet-manager` 目录后，用 `python`（或 `python3`）运行下面任意命令。

### 1. 计算个人营养目标

```bash
python scripts/nutrition.py --weight 70 --height 175 --age 30 \
       --sex male --activity moderate --goal lose --json > profile.json
```

生成 `profile.json`，含 BMI、BMR、TDEE、目标热量与宏量（蛋白/脂肪/碳水克数）。

### 2. 查询食物营养

```bash
python scripts/food_db.py search 鸡        # 模糊搜索含「鸡」的食物
python scripts/food_db.py calc 鸡胸肉 200   # 鸡胸肉 200g 的营养
python scripts/food_db.py list              # 列出全部食物
```

### 3. 记录并分析一天饮食

先复制模板填写，或直接用内置示例：

```bash
# 方式 A：目标数值直接给
python scripts/diet_analyze.py --log assets/example_diet_log.json \
       --target-kcal 2056 --protein-g 140 --carb-g 245 --fat-g 57

# 方式 B：复用第 1 步生成的 profile.json（推荐）
python scripts/diet_analyze.py --log assets/example_diet_log.json --profile profile.json
```

输出全天汇总、对比目标的缺口/盈余、宏量供能比，以及可执行建议。

### 4. 生成餐单

参照 `assets/weekly_plan_template.md` 与 `references/meal_planning.md`，
用「蛋白 + 主食 + 蔬菜」盘子结构 + 食物互换法产出一周食谱，再用第 3 步回测校准。

---

## 安装为 WorkBuddy 技能（可选）

把整个 `ai-diet-manager` 文件夹放到以下任一位置，WorkBuddy 会依据 `SKILL.md`
的 `description` 在相关对话中自动触发：

- 用户级（所有项目可用）：`~/.workbuddy/skills/ai-diet-manager/`
- 项目级（仅当前仓库）：`<项目>/.workbuddy/skills/ai-diet-manager/`

---

## 如何扩展（保持可复用）

- **新增食物**：编辑 `scripts/food_db.py` 的 `FOOD_DB` 字典，按每 100g 填入
  `kcal / p / c / f / fib`（热量/蛋白/碳水/脂肪/纤维）。可同步在 `ALIASES` 加别名。
  改完后运行 `python scripts/gen_cheatsheet.py` 重新生成 `references/calorie_cheatsheet.md`，
  保证速查表与数据一致。
- **调整公式或目标**：编辑 `scripts/nutrition.py` 的 `ACTIVITY_FACTORS`（活动系数）、
  `GOAL_ADJUST`（目标热量差）、`macros()`（宏量分配）。
- **扩展文档**：在 `references/` 增加 `.md`；模板在 `assets/` 调整即可，无需改代码。

---

## 完整示例（端到端跑通）

```bash
cd ai-diet-manager
python scripts/nutrition.py --weight 70 --height 175 --age 30 --sex male \
       --activity moderate --goal lose --json > profile.json
python scripts/diet_analyze.py --log assets/example_diet_log.json --profile profile.json
```

两条命令即可看到「目标 → 实际 → 建议」的完整闭环。
