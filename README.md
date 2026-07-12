# AI 饮食管家（ai-diet-manager）— 结课提交项目

> AI 个人系统实践 · Hermes Agent Skill 选题：**自拟题目「AI 饮食管家」**
> 一个覆盖「营养计算 + 饮食记录分析 + 个性化餐单规划」的可复用技能，
> 并针对「急需饮食建议的人群」做了 P0→P2 多轮迭代与 HTML 报告交付。

---

## 一、选题与 AI 核心价值

**选题**：把"我今晚吃了炒米粉加烤肉，这顿健不健康、多少热量？"这类高频、碎片化、非结构化的饮食咨询，
封装成一个能**即时解析口语餐项 → 计算营养 → 给出可执行建议**的 AI 技能。

**为什么必须有 AI（不是套壳的传统功能）**：
- 用户输入是**口语 + 做法 + 份量混写**（如「鸡胸肉 150 炒」「炒米粉 1 份」），需要 AI/规则做实体解析、烹饪系数折算、括号后缀剥离——传统计算器做不到。
- 建议是**按人群动态生成**的：糖尿病看升糖负荷(GL)、高血压看钠、孕期看蛋白缺口、肾病按体重算蛋白上限；同一顿饭对不同人结论相反。
- **1000 条测试数据批量回归**、趋势分析、个性化餐单推送，都是"数据 + 规则 + AI 调度"才能稳定交付的能力。

---

## 二、功能简介

| 模块 | 能力 |
|---|---|
| 营养计算 | BMI / BMR（Mifflin-St Jeor）/ TDEE / 目标热量与宏量（蛋白/脂肪/碳水） |
| 食物营养库 | 120+ 种食物（每 100g 的 kcal/蛋白/碳水/脂肪/纤维），模糊搜索、按克计算；含成品菜/外卖库与烹饪用油系数 |
| 即时评估 | 输入一顿饭，秒出热量/供能比/「这顿行不行」的彩色评判 |
| 份量可视化 | 把抽象克数换算成「拳头/掌心/汤匙」日常参照（纯文字，无 emoji） |
| 特殊人群 | 糖尿病/高血压/孕期/肾病 四类硬阈值模板，触发 ok/warn/bad 三级判定 |
| 食物互换 | 超标时即时推荐「该换成什么」（同组低热量/低 GI/低钠替换） |
| 自动日志 | 随手记每日饮食，周汇总、单日导出（兼容 `diet_analyze.py`） |
| 趋势图 | 基于日志生成热量/宏量趋势 SVG |
| 个性化餐单 | 按目标与人群模板生成一日/一周餐单，热量匹配目标 |
| **HTML 报告** | 输入即出**自包含网页报告**（热量卡片 + 供能比图 + 明细 + 均衡评判 + 人群判定 + 互换推荐），零 emoji |

---

## 三、仓库结构（符合提交要求）

```
ai-diet-manager-skill/
├── skill/                    # Skill 文件（Hermes Agent 技能）
│   ├── SKILL.md              # 技能定义（含 yaml 前端配置）
│   ├── README.md             # 技能使用说明
│   ├── requirements.txt      # 依赖声明（零第三方依赖）
│   ├── scripts/              # 12 个可独立运行的脚本
│   │   ├── nutrition.py  food_db.py  diet_analyze.py  gen_cheatsheet.py
│   │   ├── quick_eval.py  swap.py  portion.py  templates.py
│   │   ├── eval_population.py  log.py  trend.py  plan.py
│   ├── references/           # 参考文档/最佳实践
│   │   ├── usage_examples.md  nutrition_principles.md  meal_planning.md
│   │   └── diet_logging_format.md  calorie_cheatsheet.md
│   └── assets/               # 模板与示例
│       ├── diet_log_template.json  example_diet_log.json  weekly_plan_template.md
├── data/                     # 测试数据
│   ├── diet_test_dataset.json   # 1000 条功能回归数据集
│   ├── diet_test_dataset.csv    # 同数据 CSV 版
│   ├── diet_log_bulk.json       # 40 天批量日志（趋势图压测）
│   └── README.md                # 数据说明
├── tests/                    # 测试记录
│   ├── test_record.md           # 测试记录（环境/步骤/日志/截图）
│   ├── test_record.html         # 同一记录的 HTML 版（内嵌截图与趋势图）
│   ├── test_log.txt             # 全部用例真实终端日志
│   ├── demo_report.html         # quick_eval --html 生成的报告样例
│   ├── diet_trend.svg           # 趋势图视觉产物
│   ├── 屏幕截图 2026-07-12 103728.png  # 执行结果截图
│   ├── gen_test_data.py         # 测试数据生成器
│   ├── validate_skill.py        # 回归校验脚本
│   └── validate_report.json     # 校验报告（结构化指标）
├── iteration/                # 迭代升级说明
│   └── iteration_log.md         # 5 步迭代法：6 轮迭代记录
└── README.md                 # 本文件
```

---

## 四、使用方式

### 方式 A：作为 WorkBuddy 技能（推荐）
把 `skill/` 整个文件夹放到：
- 用户级：`~/.workbuddy/skills/ai-diet-manager/`
- 项目级：`<项目>/.workbuddy/skills/ai-diet-manager/`

WorkBuddy 会依据 `SKILL.md` 的 `description` 在相关对话中自动触发。

### 方式 B：命令行独立使用（零依赖）
```bash
cd skill
python scripts/nutrition.py --weight 70 --height 175 --age 30 --sex male \
       --activity moderate --goal lose --json > profile.json
python scripts/diet_analyze.py --log assets/example_diet_log.json --profile profile.json
# 即时评估并出网页报告：
python scripts/quick_eval.py "炒米粉 300 炒" "烤肉 200 烤" \
       --template 糖尿病 --swap --viz --html report.html
```
> 仅需 Python 3.8+，无需 `pip install` 任何包；Windows / macOS / Linux 通用。

### 复跑测试
```bash
cd skill
python ../tests/validate_skill.py        # 1000 条回归校验
python ../tests/gen_test_data.py         # 重新生成数据集
```

---

## 五、交付物索引

| 提交项 | 位置 |
|---|---|
| 1. Skill 文件 | `skill/`（SKILL.md + scripts/ + references/ + assets/） |
| 2. 测试数据 | `data/`（1000 条 + 40 天日志） |
| 3. 测试记录 | `tests/`（test_record.md / .html + 日志 + 截图） |
| 4. 迭代升级说明 | `iteration/iteration_log.md`（6 轮 5 步迭代法） |
| 5. GitHub 仓库 | 见仓库 URL（本 README 顶部仓库地址） |

---

*本项目为课程实训作品，食物营养与人群阈值为常见参考值估算，用于相对判定与直观参考，不替代医生/营养师诊断。*
