# 任意文件专属报告

## 作用
随便给一个文件，生成专属报告：自动识别类型，按类型统计，可选 AI 解读。
支持 CSV/Excel/文本/Word(docx)/PDF，其他类型给基本信息报告。

## 运行
- 总入口：`python src/main.py file <文件路径>`
- 单独：`python src/programs/file_report/main.py <文件路径>`
- `--no-llm`：跳过 AI 解读

## 产出
- `output/file_reports/<文件名>_报告.md`（或 .pdf）

## 文件说明
- `file_report.py`：类型识别 + 各类型统计
- `main.py`：程序入口

## 报告内容（按类型）
- 表格：行列规模、每列类型/缺失/极值/均值、相关性、时间范围、预览
- 文本：字数、行数、段落、句子、英文高频词、预览
- Word/PDF：提取正文后按文本统计
