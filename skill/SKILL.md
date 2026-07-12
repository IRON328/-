---
name: ai-diet-manager
description: "AI 饮食管家：覆盖「营养计算 + 饮食记录分析 + 个性化餐单规划」三位一体的日常饮食管理技能。当用户需要计算 BMI/BMR/TDEE、设定减脂/增肌/维持目标热量与宏量营养素、记录并分析每日三餐营养缺口、或按目标生成一日/一周可执行餐单时使用。触发语包括：帮我算一下基础代谢或每天该吃多少卡、我在减脂或增肌给我定个饮食计划、记一下我今天吃了什么或分析我今天的饮食、给我一份一周减脂餐单、这个食物多少热量。使用中文。"
agent_created: true
---

# AI 饮食管家（AI Diet Manager）

## Overview

本技能把 WorkBuddy 变成一个可持续使用的「饮食管家」：既能做**确定性的营养计算**（BMI、BMR、TDEE、
目标热量、宏量分配），也能**分析用户的饮食记录**（汇总热量/蛋白/碳水/脂肪、对比目标、给出改善建议），
还能**生成个性化餐单**（按减脂/维持/增肌目标产出一日或一周食谱）。计算逻辑由内置 Python 脚本保证可复现，
营养知识与规划方法由 references 文档提供，模板由 assets 提供。

## 何时使用

- 计算类：「我基础代谢多少」「我减脂每天能吃多少卡」「我的蛋白该吃多少克」。
- 查询类：「鸡胸肉 200 克多少热量」「香蕉热量多少」。
- 记录分析类：「记一下我今天的饮食」「分析我今天的营养够不够」。
- 即时评估类：「我刚吃了炒米粉+烤肉，热量多少、健不健康」「这顿行不行」。
- 互换推荐类：「这顿太油/太升糖了，我该换成什么」「减脂的话米粉换成啥更好」。
- 规划类：「给我定个增肌饮食计划」「出一份一周减脂餐单」。

## 核心能力（Capabilities-Based）

### 1. 营养计算（脚本驱动，确定性）

调用 `scripts/nutrition.py`：

```bash
python scripts/nutrition.py --weight 70 --height 175 --age 30 --sex male \
       --activity moderate --goal lose --json
```

输出 BMI 与分级、BMR、TDEE、目标热量、宏量（蛋白/脂肪/碳水克数）。
参数说明见脚本内 `ACTIVITY_FACTORS` 与 `GOAL_ADJUST`。

### 2. 食物营养查询（脚本驱动）

调用 `scripts/food_db.py`，内置约 120+ 种常见食物每 100g 营养：

```bash
python scripts/food_db.py search 鸡      # 模糊搜索
python scripts/food_db.py calc 鸡胸肉 200  # 指定克数营养
python scripts/food_db.py list           # 列出全部
```

支持别名与模糊匹配（如「鸡胸」「燕麦」「牛奶」）。完整食物清单与字段含义见
`references/diet_logging_format.md` 第 4 节。

### 2.5 成品菜 / 外卖库 + 烹饪系数（P0 新增）

库内另含约 38 道常见外卖 / 餐厅 / 家常成品菜（分类 `成品菜`，如 炒米粉、烤肉、黄焖鸡米饭、
螺蛳粉、麻辣烫、汉堡、炸鸡等）。数值为每 100g 含常规用油的**估算值**，可直接回答
「我刚吃了 XXX 多少卡」，无需再把成品菜拆回生鲜生重。典型一份重量见 `food_db.DISH_PORTIONS`。

```bash
python scripts/food_db.py search 烤肉      # 搜成品菜
python scripts/food_db.py calc 炒米粉 400   # 按克数（一份约 400g）
python scripts/food_db.py cooked 鸡胸肉 150 炒   # 生鲜按烹饪方式折算（含用油）
```

`cooked` 子命令用 `COOKING_FACTORS` / `OIL_ADD` 把生鲜生重折算成熟食：炒/炸/烤/红烧/蒸/煮
等不同做法对应不同的热量浓缩系数与额外用油量（如「炒」默认每 100g 加 8g 油）。

### 3. 饮食记录与分析（脚本驱动）

用户提供一份 JSON 日志（格式见 `references/diet_logging_format.md` 与
`assets/diet_log_template.json`），调用 `scripts/diet_analyze.py`：

```bash
# 直接给目标
python scripts/diet_analyze.py --log diet_2026-07-11.json \
       --target-kcal 2056 --protein-g 140 --carb-g 245 --fat-g 57

# 或由 nutrition.py 生成的 profile 自动带入目标
python scripts/diet_analyze.py --log diet_2026-07-11.json --profile profile.json
```

输出：全天汇总、对比目标的缺口/盈余、宏量供能比、以及可执行的改善建议（如「蛋白缺口 23g，
建议加 100g 鸡胸肉」）。未识别食物会被忽略并在 `unknown_foods` 中提示。

### 3.5 即时餐食评估（对话式「这顿行不行」，P0 新增）

免建日志，直接吃一句口语就能出结论，适合随口问「我刚吃了炒米粉+烤肉，热量多少、健不健康」。

```bash
python scripts/quick_eval.py "炒米粉 1份" "烤肉 200g"
python scripts/quick_eval.py "黄焖鸡米饭" "西红柿炒蛋 1份" --meal 午餐
python scripts/quick_eval.py "鸡胸肉 150 炒" "糙米饭(熟) 200" --budget 700
```

输出：总热量/宏量、供能比，以及即时判断（热量是否超本餐预算、脂肪是否偏高、蛋白/纤维是否不足）。
未提供目标时用通用餐次预算做粗略判定；传入 `--profile`（由 `nutrition.py --json` 生成）则按用户目标判定。
生鲜写法可带做法后缀（如「鸡胸肉 150 炒」）自动走烹饪系数折算。

**HTML 报告（用户视角最终交付物）**：加 `--html` 把上述热量计算 / 膳食均衡 / 饮食建议渲染成一份自包含网页，
可直接在浏览器打开或发给用户。配合 `--template` / `--swap` / `--viz` 时，报告中会同步包含人群硬阈值判定、食物互换推荐、份量可视化。

```bash
# 默认文件名 ./饮食分析报告.html
python scripts/quick_eval.py "炒米粉 1份" "烤肉 200g" --html
# 指定输出路径，并叠加人群模板 + 互换 + 份量
python scripts/quick_eval.py "炒米粉 1份" "烤肉 200g" --template 糖尿病 --swap --viz --html 报告.html
```

### 3.6 特殊人群模式（P1 新增）

为「急需饮食建议」的特殊人群，把健康判断从通用建议升级成**针对身体数据的硬阈值判定**。
食物库新增 `GI`（升糖指数）、`钠(mg)`、`胆固醇(mg)` 字段（见 `food_db.FOOD_MICRO`），
`meal_aggregate` 自动聚合出一餐的 GL（升糖负荷）、钠、胆固醇。

四类模板（阈值属参考级，不替代医生/营养师诊断）：

- **糖尿病 / 血糖管理**：单餐 GL 建议 ≤20，标记高 GI 食物（GI≥70），提示碳水供能比。
- **高血压 / 控钠**：单餐钠建议 ≤600mg（>800mg 为超标），避开腌制/加工肉与泡面。
- **孕期 / 母婴营养**：保证优质蛋白（单餐 <25g 提示不足）、控钠防水肿、提示热量盈余。
- **肾病 / 低蛋白限盐**：蛋白限量（提供体重后按 0.8g/kg÷3 餐算精确上限）、严格限盐。

两种用法：

```bash
# 1) 独立硬阈值评估
python scripts/eval_population.py --template 糖尿病 "炒米粉 1份" "烤肉 200g"
python scripts/eval_population.py --template 肾病 "炖牛肉 200g" "白米饭(熟) 300" --profile profile.json

# 2) 在即时评估里直接带模板
python scripts/quick_eval.py "炒米粉 1份" "烤肉 200g" --template 糖尿病
```

`--profile` 由 `nutrition.py --json` 生成；提供体重后肾病蛋白上限更精确。
阈值与微量数据来源见 `scripts/templates.py` 与 `scripts/food_db.py` 的 `FOOD_MICRO`，数值为常见参考值，属估算。

### 3.7 食物互换即时推荐（P1 新增）

把「你超标了」变成「你该换成这个」。对餐食中的每一项，在同互换组内推荐
**同等克数下更优**的食物，并给出明确的节省量，让建议可直接执行。

互换组（`food_db.SWAP_GROUP`）跨「生鲜 / 成品菜」归类：主食组（白米饭、糙米饭、面条、红薯…
以及炒米粉/螺蛳粉等淀粉类成品菜）、蛋白组（鸡胸、瘦肉、鱼、虾…以及宫保鸡丁/烤肉等肉类成品菜）、
蔬菜组、水果组、奶类组、油脂坚果组。组内可互相替换，成品菜按营养主体归入对应组
（如炒米粉以碳水为主→主食组，便于「炒米粉→糙米饭」这类跨分类替换）。

三种侧重（由 `--focus` 或 `--template` 自动选择）：

- `weight`（默认，减脂/少热量）：推荐同等克数下更低卡的替换。
- `diabetes`（稳血糖）：推荐升糖指数 GI 降幅最大的替换。
- `hypertension`（控血压）：推荐钠降幅最大的替换。

```bash
# 独立互换推荐
python scripts/swap.py "炒米粉 1份" "烤肉 200g"            # 默认按热量节省
python scripts/swap.py "炒米粉 1份" --focus diabetes        # 按 GI 降幅（稳血糖）
python scripts/swap.py "泡面(红烧) 1份" --focus hypertension  # 按钠降幅（控血压）

# 在即时评估里直接带互换推荐（--template 自动决定侧重）
python scripts/quick_eval.py "炒米粉 1份" "烤肉 200g" --swap
python scripts/quick_eval.py "炒米粉 1份" "烤肉 200g" --swap --template 糖尿病
```

为避免过度离谱的建议，组内做了**相似性过滤**：主食组要求碳水相近（避免「米粉→南瓜」这类
不顶饱的替换），蛋白组要求蛋白不大幅缩水（保证替换后仍有饱腹与蛋白）。替换值为同等克数估算，
餐厅用油/份量差异较大，仅供参考。核心逻辑见 `food_db.swap_suggestions`。

### 3.8 份量可视化（P1 最后一项：消除"克/份"认知鸿沟）

很多「急需饮食建议」的人没有称量习惯，"110g 干粉""200g 烤肉"对他们是无意义的数字。
本模块把抽象克数换算成餐桌上的日常参照物（营养学「拳头法/手掌法」），并用纯文字量化呈现，
让"我吃了多少"一眼可见。

参照系（仅作直观估算，非精确测量）：
- 主食：1 拳头(熟重) ≈ 100g；1 平碗 ≈ 300g
- 蛋白：1 掌心(生肉,不含手指) ≈ 40g；1 中等鸡蛋 ≈ 50g
- 蔬菜：1 拳头(生重) ≈ 100g；1 双手捧 ≈ 100g
- 水果：1 拳头(中等个) ≈ 150g
- 奶类：1 杯(250ml) ≈ 250g
- 坚果：1 掌心(一小把) ≈ 30g
- 油脂：1 拇指尖(末节,油) ≈ 10g；1 汤匙 ≈ 10g

```bash
# 独立份量可视化
python scripts/portion.py "炒米粉 1份"
python scripts/portion.py "烤肉 200g"
python scripts/portion.py "鸡胸肉 150 炒" "糙米饭(熟) 200" "西兰花 200"

# 在即时评估里直接带份量条
python scripts/quick_eval.py "炒米粉 1份" "烤肉 200g" --viz
```

`portion.py` 输出每道餐项的参照物文字倍数；`food_db.viz_portion` 可 import，
返回 `{name, grams, emoji(空), stack(空), refs}`。参照物定义见 `food_db.PORTION_VIZ`。

> 说明：参照系基于通用手型尺寸估算，实际手大小因人而异，仅作直观参考，不替代称量。

### 3.9 自动日志 · 趋势图 · 餐单推送（P2：从工具变陪伴）

把"单次分析"升级成"持续陪伴"：用户不用每次都从头描述，而是**随手记、看趋势、收餐单**。

#### 自动日志 `log.py`（随手记）
单文件多日结构（默认技能根目录 `diet_log.json`，可用 `--log` 覆盖），兼容 `diet_analyze`
的单日 `{date, entries}` 格式（用 `export` 导出）。带烹饪后缀的口语项会被规整为规范名 +
`cook` 字段，趋势聚合时用 `raw` 原文重算以保留用油。

```bash
python scripts/log.py set-profile --weight 70 --height 175 --age 30 --sex male --activity 久坐 --goal 减脂
python scripts/log.py add --meal 晚餐 "炒米粉 1份" "烤肉 200g"
python scripts/log.py add --date 2026-07-12 --meal 午餐 "鸡胸肉 150 炒" "糙米饭(熟) 250"
python scripts/log.py show --date 2026-07-12
python scripts/log.py week --days 7          # 最近 7 天热量/宏量，对比目标
```

> 顺手记：即时评估时加 `--log` 即把该餐自动写入日志（如
> `python scripts/quick_eval.py "炒米粉 1份" "烤肉 200g" --log`），实现"边吃边记"。

#### 趋势图 `trend.py`（看规律）
零依赖，既输出终端字符趋势（ASCII sparkline），又生成一张可直接用浏览器打开的 SVG
折线图，标注目标线与均值线。目标热量来自日志 `profile`（由 `set-profile` 写入）。

```bash
python scripts/trend.py                       # 最近 7 天热量趋势 + trend.svg
python scripts/trend.py --metric protein       # 看蛋白摄入趋势
python scripts/trend.py --metric na --days 14   # 看钠趋势（控压人群）
python scripts/trend.py --out my.svg --no-term  # 只生成 SVG
```

#### 个性化餐单推送 `plan.py`（收次日餐单）
按身体档案（目标热量 + 宏量）把"今天该吃什么"直接端上来：三餐 + 加餐各自反推食材与
份量，满足宏量且贴合特殊人群约束（糖尿病选低 GI 主食、高血压少钠、肾病限蛋白、孕期保蛋白）。
反推后再整体缩放使总热量贴合目标。

```bash
python scripts/plan.py --weight 70 --height 175 --age 30 --sex male --activity 久坐 --goal 减脂
python scripts/plan.py --profile profile.json               # 由 nutrition.py --json 生成
python scripts/plan.py --profile profile.json --template 糖尿病
```

闭环：记几天 → `trend.py` 看破功规律 → `plan.py` 收一份贴合目标与身体状况的餐单 →
吃完再 `--log` 记回去。日志与 profile 在 `diet_log.json` 中统一管理。

### 4. 个性化餐单规划（知识流程 + 脚本校验）

1. 用 `nutrition.py --json` 得到目标热量与宏量。
2. 按 `references/meal_planning.md` 的「餐次分配」「盘子法」「食物互换」构建餐单。
3. 用 `food_db.py calc` 估算分量，使累计接近目标。
4. 把草案写成日志 JSON，用 `diet_analyze.py` 回算差额并微调。
5. 套用 `assets/weekly_plan_template.md` 输出给用户。

规划时遵循 `references/nutrition_principles.md` 的中国居民膳食指南要点（食物多样、全谷、足量蔬果、
控盐油糖）与目标设定红线（减脂不低于 BMR）。

## 实践要点

- **引导式问卷（P0 新增）**：首次咨询不必让用户背数字。用选择题收集信息——
  「性别？男/女」「平时活动量？久坐/偶尔运动/经常运动/高强度」「目标？减脂/维持/增肌」。
  中文选项经 `nutrition.py` 的 `ACTIVITY_CN` / `GOAL_CN` 直接映射成内部参数，
  用户说「我久坐、想减脂」也能一步算出基线。
- **先算后评再规划**：用户首次咨询时，先收集体重/身高/年龄/性别/活动量/目标，跑 `nutrition.py`
  得到基线；记录分析前确保已有目标（可由上一步提供）。
- **计算交给脚本，判断交给模型**：数值一律用脚本，定性建议（可持续性、生活方式、食物替换）由模型结合
  references 给出，避免只报数字。
- **中文输出**：所有面向用户的结论用简体中文，热量单位用 kcal，重量用 g/kg。
- **随手记 → 看趋势 → 收餐单（P2 闭环）**：首次咨询用 `nutrition.py` 拿到 profile 后，
  用 `log.py set-profile` 写入日志；之后每次吃完用 `quick_eval.py ... --log` 顺手记；
  周期性用 `trend.py` 看破功规律，再用 `plan.py` 收一份贴合目标与身体状况的餐单。
  全部数据在 `diet_log.json` 中统一管理，无需重复描述。

## Resources

用户拿到本技能即可直接使用：`README.md` 提供人类可读的快速上手与扩展说明；
`requirements.txt` 声明零第三方依赖；`assets/example_diet_log.json` 是一份可直接运行的示例日志。

### scripts/
- `nutrition.py` — BMI/BMR/TDEE/目标热量/宏量计算（CLI + 可 import）。
- `food_db.py` — 常见食物营养库（含成品菜/外卖），支持查询/模糊搜索/按分量计算/`cooked` 烹饪折算。
- `diet_analyze.py` — 读取饮食日志 JSON，汇总并对比目标，输出差额与建议。
- `quick_eval.py` — 即时餐食评估（对话式「这顿行不行」），免建日志直接出结论；支持 `--template` / `--swap` / `--viz` / `--html`（生成自包含 HTML 报告）。
- `swap.py` — 食物互换即时推荐（P1），把超标项换成更优同组食物并给出节省量。
- `portion.py` — 份量可视化（P1），把克/份换算成拳头/掌心等日常参照（纯文字，无 emoji）。
- `templates.py` — 特殊人群模板（糖尿病/高血压/孕期/肾病）与硬阈值判定逻辑（P1）。
- `eval_population.py` — 特殊人群硬阈值评估 CLI，按模板输出达标/超标结论（P1）。
- `log.py` — 自动饮食日志（P2）：随手记多餐、查看/汇总、写入身体档案；单文件多日结构。
- `trend.py` — 饮食趋势图（P2）：零依赖 SVG 折线图 + 终端字符趋势，按指标画趋势并标目标线。
- `plan.py` — 个性化餐单自动推送（P2）：按身体档案反推三餐食材与份量，满足宏量并可套特殊人群约束。

### references/
- `nutrition_principles.md` — 宏量营养、热量评估、目标设定、膳食指南要点。
- `meal_planning.md` — 餐次分配、盘子法、食物互换、一日/一周规划方法。
- `diet_logging_format.md` — 饮食日志 JSON 字段规范与匹配规则。
- `calorie_cheatsheet.md` — 热量速查表（按分类列出每 100g 营养，由 `gen_cheatsheet.py` 自动生成）。

### 速查表生成（保持数据同步）
食物库 `scripts/food_db.py` 更新后，运行 `python scripts/gen_cheatsheet.py` 即可重新生成
`references/calorie_cheatsheet.md`，确保速查表与脚本数据永不脱节。

### assets/
- `diet_log_template.json` — 每日饮食记录模板。
- `example_diet_log.json` — 可直接运行的示例日志（配合 `--profile` 演示端到端流程）。
- `weekly_plan_template.md` — 一周餐单模板（含替换速查）。

### 照片 / 拍照录入（未来接入，P0 预留）

本技能当前为纯 Python、零第三方依赖，不具备 OCR 能力。P0 方向中的「拍照一键录入」建议作为
后续接入点：由图像识别 / 多模态能力先把餐盘识别成文字餐项（如「炒米粉 1份, 烤肉 200g」），
再直接喂给 `quick_eval.py`。当前阶段请让用户用自然语言口述餐项，模型负责解析并调用脚本。

### 数据说明

- 生鲜库数值偏「标准食物成分表」；**成品菜/外卖库为每 100g 含常规用油的估算值**，餐厅用油、
  份量差异较大，仅作日常参考，不宜当作精确营养标签。
- **GI / 钠 / 胆固醇**（`FOOD_MICRO`）为常见参考值估算，用于特殊人群的相对判定，非精确实验室数据；
  同类食物不同做法/品牌的数值会有差异。
- 任何食物库更新后，运行 `python scripts/gen_cheatsheet.py` 重新生成速查表以保持同步。
