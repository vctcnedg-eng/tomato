# 📊 项目统计报告 — 报告分析-GitHub

**扫描时间**: 2026-08-20 18:35  |  **统计方式**: 规则精确计算

---

## 一、项目概况

| 指标 | 数值 |
|------|------|
| 文件总数 | 35 |
| 代码总行数 | 4645 |
| 代码行（非注释非空） | 3712 |
| 注释行 | 244（占比 5.3%） |
| 空行 | 689 |
| 函数定义（粗估） | 87 |
| 类定义（粗估） | 2 |
| TODO/FIXME 标记 | 9 |
| 占用空间 | 3.50 MB |
| 跳过统计的大文件（>1MB） | 1 |

## 二、语言分布

| 语言 | 文件数 | 行数 | 代码行 | 占比 |
|------|--------|------|--------|------|
| Python | 22 | 3964 | 3177 | 85.3% |
| Markdown | 8 | 530 | 403 | 11.4% |
| Batch | 1 | 89 | 83 | 1.9% |
| 其他 | 3 | 37 | 29 | 0.8% |
| 文本 | 1 | 25 | 20 | 0.5% |

## 三、目录结构

```
根目录  (5 个文件)
  data/
    raw/  (1 个文件)
      ├─ Sheet1.csv
  docs/  (2 个文件)
    ├─ 数据字典.md
    ├─ 设计文档.md
  src/  (1 个文件)
    core/  (7 个文件)
      ├─ __init__.py
      ├─ charts.py
      ├─ config.py
      ├─ data_loader.py
      ├─ llm.py
      ├─ report_writer.py
      ├─ utils.py
    programs/
      agent_analysis/  (4 个文件)
        └─ …
      file_report/  (3 个文件)
        └─ …
      interactive_analysis/  (4 个文件)
        └─ …
      project_stats/  (5 个文件)
        └─ …
      rule_analysis/  (3 个文件)
        └─ …
    ├─ main.py
  ├─ .env.example
  ├─ .gitignore
  ├─ README.md
  ├─ requirements.txt
  ├─ start.bat
```

## 四、代码量最大的目录（TOP10）

| 目录 | 文件数 | 行数 |
|------|--------|------|
| `src/programs/rule_analysis` | 3 | 1901 |
| `src/programs/project_stats` | 5 | 624 |
| `src/core` | 7 | 459 |
| `src/programs/file_report` | 3 | 352 |
| `src/programs/agent_analysis` | 4 | 340 |
| `.` | 5 | 321 |
| `src/programs/interactive_analysis` | 4 | 312 |
| `docs` | 2 | 256 |
| `src` | 1 | 80 |
| `data/raw` | 1 | 0 |

## 五、代码量最大的文件（TOP15）

| 文件 | 语言 | 行数 | 代码行 | 大小 |
|------|------|------|--------|------|
| `src/programs/rule_analysis/analysis.py` | Python | 1226 | 979 | 42 KB |
| `src/programs/rule_analysis/report_to_pdf.py` | Python | 655 | 515 | 24 KB |
| `src/programs/project_stats/stats.py` | Python | 277 | 233 | 10 KB |
| `src/programs/file_report/file_report.py` | Python | 240 | 201 | 9 KB |
| `docs/设计文档.md` | Markdown | 213 | 161 | 10 KB |
| `src/programs/agent_analysis/tools.py` | Python | 197 | 166 | 9 KB |
| `README.md` | Markdown | 170 | 128 | 8 KB |
| `src/programs/interactive_analysis/workflow.py` | Python | 167 | 125 | 7 KB |
| `src/programs/project_stats/report.py` | Python | 125 | 110 | 5 KB |
| `src/core/report_writer.py` | Python | 118 | 102 | 5 KB |
| `src/programs/project_stats/scanner.py` | Python | 114 | 92 | 4 KB |
| `src/core/charts.py` | Python | 98 | 83 | 4 KB |
| `src/programs/file_report/main.py` | Python | 90 | 71 | 4 KB |
| `start.bat` | Batch | 89 | 83 | 3 KB |
| `src/programs/project_stats/main.py` | Python | 87 | 67 | 3 KB |

## 六、依赖清单

### requirements

```
pandas
python-dotenv
langchain
langchain-openai
langgraph
plotly
kaleido
fpdf2
openpyxl
python-docx
pypdf
```

---

*本报告由规则统计自动生成，所有数字均为精确计算值。*
