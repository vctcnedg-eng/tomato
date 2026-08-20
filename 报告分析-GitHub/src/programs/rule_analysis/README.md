# 规则版分析

## 作用
不用 AI，纯数学计算分析行业指数数据，结果可精确复现。
生成浏览器可看的 HTML 交互报告 + Markdown 摘要。

## 运行
- 总入口：`python src/main.py rule`
- 单独：`python src/programs/rule_analysis/analysis.py`

## 产出
- `output/行业指数分析报告.html`（带图表）
- `output/行业指数分析摘要.md`

## 文件说明
- `analysis.py`：主分析（1227 行，20 日逐日分析 + 龙虎榜 + 板块轮动）
- `report_to_pdf.py`：把分析结果做成 PDF（`python src/programs/rule_analysis/report_to_pdf.py`）

## 依赖
纯标准库；plotly 可选（缺省时降级为无图表版本）
