# 代码项目统计报告

## 作用
给任意代码项目生成统计报告：文件数、代码行、语言分布、目录结构、依赖清单、TODO 统计，可选 AI 点评。

## 运行
- 总入口：`python src/main.py stats <项目路径>`
- 单独：`python src/programs/project_stats/main.py <项目路径>`
- `--no-llm`：跳过 AI 点评

## 产出
- `output/project_reports/<项目名>_统计报告.md`（或 .pdf）

## 文件说明
- `scanner.py`：目录扫描、忽略规则、目录树
- `stats.py`：行数/语言/依赖/TODO 统计
- `report.py`：报告组装 + AI 点评
- `main.py`：程序入口

## 支持的语言
Python/JS/TS/Java/C/C++/Go/Rust 等 30+ 种；依赖解析支持 requirements.txt / package.json / go.mod / Cargo.toml / pyproject.toml
