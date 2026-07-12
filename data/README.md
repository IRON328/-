# 测试数据说明（data/）

本目录存放用于验证 `ai-diet-manager` 技能功能的测试数据集。

## 1. `diet_test_dataset.json` —— 功能回归主数据集（1000 条）

由 `tests/gen_test_data.py`（固定随机种子，保证可复现）生成，覆盖 16 类餐食模板 × 5 类人群档案 × 40 天分布。

每条记录结构：

| 字段 | 说明 |
|---|---|
| `case_id` | 用例序号（1–1000） |
| `date` | 模拟日期 |
| `meal` | 餐次（早餐/午餐/晚餐/加餐） |
| `user` | 用户画像：`sex / age / height / weight / activity / goal / condition` |
| `items` | 餐项列表（如 `["糙米饭(熟) 250", "鸡胸肉 150 炒", "西兰花 200"]`） |
| `raw` | 原始口语输入串 |
| `tags` | 标注标签：`high_cal / high_na / high_gi / low_protein`（0/1） |
| `template` | 对应人群/场景模板名（如 `healthy_lunch` / `糖尿病` 等） |

用途：批量喂给 `scripts/quick_eval.py` / `swap.py` / `eval_population.py`，验证「未识别率、宏量估算、人群阈值、互换命中率」等指标。

## 2. `diet_test_dataset.csv` —— 同数据集的 CSV 版本

字段与 JSON 一致，便于用 Excel / pandas 直接查看与统计。

## 3. `diet_log_bulk.json` —— 批量饮食日志（40 天）

结构：`{ "profile": {...}, "days": { "YYYY-MM-DD": [ 餐项条目... ] } }`。
为 1000 条餐食按日期铺开（约 25 餐/天），供 `scripts/trend.py` 生成趋势图压测。

> 说明：单日汇总值（约 1.7 万 kcal）远高于真实日摄入，仅用于验证趋势图渲染，**不代表真实饮食数据**。

## 生成与校验

- 生成：`python tests/gen_test_data.py`（输出到本目录）
- 校验：`python tests/validate_skill.py`（输出 `tests/validate_report.json`，含未识别率、宏量分布、各人群互换命中率等）
