# 📊 报告分析

基于 **90 个中信行业指数** 的日度行情与估值数据（`Sheet1.csv`，2025-06-25 → 2026-07-24）进行的行业走势分析项目，产出 **HTML 交互报告、Markdown 摘要、PDF 报告** 三类成果。

## 📁 项目结构

```
行业指数分析/
├── data/
│   └── raw/
│       └── Sheet1.csv          # 原始数据（90 个行业指数日线，GBK 编码）
├── src/
│   ├── analysis.py             # 核心分析：20 日逐日分析 + 龙虎榜 + 板块轮动，
│   │                           #   生成 HTML 交互报告 和 Markdown 摘要
│   ├── report_to_pdf.py        # 生成 PDF 报告（含 plotly 图表）
│   ├── run_agent_analysis.py   # 🤖 Agent 分析入口（LangChain + DeepSeek）
│   ├── run_interactive_analysis.py  # 🤝 交互式人工分析入口（LangGraph HITL）
│   ├── run_project_report.py   # 📊 代码项目统计报告生成器
│   └── project_stats/          # 项目统计模块
│       ├── scanner.py          #   目录扫描、忽略规则、目录树
│       ├── stats.py            #   行数/语言/依赖/TODO 统计
│       └── report.py           #   报告组装 + 可选 LLM 点评
│   └── agent/                  # Agent 分析模块
│       ├── data_loader.py      #   数据加载（GBK/千分位/缺失值统一处理）
│       ├── tools.py            #   查询工具集（市场/行业/估值/报告写入）
│       └── agent.py            #   Agent 构建（DeepSeek + 系统提示词）
│   └── interactive/            # 人工协作模块（Human-in-the-loop）
│       ├── workflow.py         #   LangGraph 流程图（5 节点 + 2 个 interrupt）
│       └── cli.py              #   暂停/恢复主循环（Command(resume)）
├── output/                     # 全部产出物（脚本自动写入，可重新生成）
│   ├── 行业指数分析报告.html    # HTML 交互报告（带图表）
│   ├── 行业指数分析摘要.md      # Markdown 摘要
│   ├── 行业指数分析报告.pdf     # PDF 报告
│   └── agent/                  # Agent / 交互版生成的报告
│       ├── 行业指数分析报告_Agent.md
│       └── 行业指数分析报告_交互版.md
├── docs/
│   ├── 设计文档.md              # 📐 项目设计文档（架构/模块/接口/决策）
│   └── 数据字典.md              # 字段说明、数据质量说明
├── .env.example                # API Key 配置模板（复制为 .env 使用）
├── requirements.txt            # Python 依赖
└── .gitignore
```

## 🚀 快速开始

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 生成 HTML 报告 + Markdown 摘要（规则版）
python src/analysis.py

# 3. 生成 PDF 报告（需要 Windows 中文字体 msyh.ttc）
python src/report_to_pdf.py

# 4. 🤖 Agent 智能分析（LangChain + DeepSeek）
#    首次使用：复制 .env.example 为 .env，填入 DEEPSEEK_API_KEY
python src/run_agent_analysis.py

# 5. 🤝 交互式人工分析（LangGraph Human-in-the-loop）
#    流程中两处暂停等待人工输入：① 指定重点行业 ② 审阅报告草稿
python src/run_interactive_analysis.py

# 6. 📊 代码项目统计报告（给它一份代码项目，生成统计报告）
python src/run_project_report.py <项目路径>        # 如: python src/run_project_report.py .
python src/run_project_report.py <项目路径> --no-llm  # 纯统计，不调 LLM

# 7. 📄 任意文件专属报告（给它随便一个文件，生成专属报告）
python src/run_file_report.py <文件路径>           # 如: python src/run_file_report.py 某数据.csv
python src/run_file_report.py <文件路径> --no-llm  # 纯统计，不调 LLM
# 支持: CSV / Excel / 文本 / Word(docx) / PDF，其他类型给基本信息报告
```

> 💡 **报告格式选择**：第 3~6 个入口在生成报告时会询问"要 md 还是 pdf？"，直接回车默认生成 md 文件，输入 `pdf` 则额外生成 PDF 版（`src/report_utils.py` 负责转换，支持中文）。

> 📈 **图表 + 分析**：AI 报告（Agent 版/交互版）生成后会自动附加 3 张配套图表——市场走势图、行业涨跌榜、成交额 Top10（`src/charts.py` 按数据精确生成，中文字体适配），MD 和 PDF 都包含图表。

运行后结果写入 `output/` 目录（Agent 报告在 `output/agent/`）。

## 🤖 Agent 分析（LangChain）

Agent 以 DeepSeek 为推理引擎，自主调用数据查询工具完成分析：

| 工具 | 作用 |
|------|------|
| `data_overview` | 数据概况与最新交易日市场表现 |
| `list_industries` | 全部行业列表 |
| `market_daily` | 指定交易日涨跌结构与领涨领跌 |
| `market_trend` | 近 N 日等权累计涨跌趋势 |
| `industry_rank` | 区间涨跌幅/成交额/换手率/估值排名 |
| `industry_quotes` | 行业区间量价行情 |
| `valuation_lookup` | 行业 PE/PB/市值查询 |
| `write_report` | 最终报告落盘（output/agent/） |

**设计要点**：Agent 无法直接读取 3.5MB 原始 CSV，所有数据经工具以紧凑文本返回，从源头控制 token 消耗；提示词强制要求数字必须来自工具返回，严禁编造。

## 🤝 交互式人工分析（Human-in-the-loop）

基于 LangGraph 的"人在回路"流程，自动化与人工确认交替进行：

```
自动(市场速览) → ⏸️ 人工定重点行业 → 自动(深挖分析) → ⏸️ 人工审阅草稿 → 自动(修改+落盘)
```

**核心机制**：
- `interrupt()`：节点内暂停流程，把问题抛给外部（人），返回人工回答
- `Command(resume=回答)`：把回答喂回流程继续运行
- `checkpointer`（MemorySaver）：保存线程状态，暂停/恢复的基础
- CLI 主循环：`stream()` 事件流里捕获 `__interrupt__` → 打印问题 → `input()` 读回答 → resume

**扩展点（半成品骨架）**：加更多暂停点、把深挖节点换成完整 Agent、加条件分支、把 MemorySaver 换成 SqliteSaver 实现跨进程持久化。

## 📊 代码项目统计报告

**给它一份代码项目，生成一份数据统计报告**：

```
python src/run_project_report.py <项目路径>
```

报告内容（`output/project_reports/<项目名>_统计报告.md`）：
- **项目概况**：文件数、总行数、代码行、注释率、函数/类粗估、TODO 密度
- **语言分布**：按扩展名识别各语言的文件数/行数/占比
- **目录结构**：目录树（自动忽略 `.git`、`node_modules`、`output` 等生成目录）
- **代码集中度**：最大目录 TOP10、最大文件 TOP15
- **依赖清单**：自动解析 requirements.txt / pyproject.toml / package.json / go.mod / Cargo.toml
- **💡 概览点评（可选）**：DeepSeek 基于统计指标生成一段技术栈点评（`--no-llm` 跳过）

所有统计为规则精确计算（可复现、不依赖 LLM）；超过 1MB 的文件跳过逐行统计并单独标注。

## 📋 分析内容

- **20 日市场总览**：累计涨跌、日均涨跌、波动率、每日涨跌分布与领涨行业
- **行业龙虎榜**：区间涨幅/跌幅前 10 行业（累计涨跌、日均涨跌、波动率）
- **板块轮动**：每日领涨行业追踪与上榜频率统计
- **逐日深度分析**：每个交易日市场概况、领涨领跌、行业分化程度
- **历史基准对比**：11 个月历史数据的日均表现对照

## ⚠️ 注意事项

- 原始数据为 **GBK 编码**，替换数据时需保持编码与字段顺序（详见 [docs/数据字典.md](docs/数据字典.md)）
- 数值缺失以 `--` 表示；`PE市盈率(指数发布方)` 列全部为空，分析中已排除
- `analysis.py` 中 plotly 为可选依赖：未安装时自动降级为无图表版本，报告仍可生成

## 🛠 技术要点

- 仅依赖标准库 + `plotly` + `fpdf2`，无需 pandas
- 所有路径基于项目根目录计算（`src/` 的上级目录），**项目可整体移动/拷贝**，无需修改代码
- 数据解析使用 `parse_num()` 统一处理千分位逗号与 `--` 缺失值
