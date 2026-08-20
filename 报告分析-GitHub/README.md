# 📊 报告分析

基于 **90 个中信行业指数** 的日度行情与估值数据（`Sheet1.csv`，2025-06-25 → 2026-07-24）进行的行业走势分析项目，产出 **HTML 交互报告、Markdown 摘要、PDF 报告** 三类成果。

## 🚀 三分钟上手（给第一次拿到项目的人）

**Windows 用户**：直接双击项目根目录的 **`start.bat`**，按菜单选数字即可。

**命令行方式**（三步）：

```bash
# ① 安装依赖（只需一次）
pip install -r requirements.txt

# ② 配置 API Key（只用 AI 功能时需要；纯规则版可跳过）
copy .env.example .env     # Windows
# cp .env.example .env     # Mac / Linux
# 然后用记事本打开 .env，填入 DEEPSEEK_API_KEY=你的key

# ③ 运行！例如规则版分析：
python src/main.py rule

# 其他程序：agent（AI自动）/ interactive（AI+人工）/ stats（项目统计）/ file（文件报告）
python src/main.py agent
```

> 💡 不需要 AI 的功能（规则版）无需任何 Key 和网络；AI 功能会询问你选哪个模型（DeepSeek/OpenAI/本地 Ollama）。

## 📁 项目结构

```
报告分析/
├── data/raw/Sheet1.csv         # 原始数据（90 个行业指数日线，GBK 编码）
├── src/
│   ├── main.py                 # 🎯 统一入口：python src/main.py <程序> [参数]
│   ├── core/                   # 🧩 共享核心层（规则/解耦/复用）
│   │   ├── config.py           #   参数集中管理（路径/模型/输出配置）
│   │   ├── llm.py              #   LLM 工厂（DeepSeek/OpenAI/Ollama 可选）
│   │   ├── data_loader.py      #   数据加载（全局唯一数据入口）
│   │   ├── charts.py           #   图表生成（AI 报告配套图）
│   │   ├── report_writer.py    #   报告输出（格式选择/MD→PDF/图表附录）
│   │   └── utils.py            #   通用小工具
│   └── programs/               # 📦 五个独立程序（各自带 README 说明）
│       ├── rule_analysis/      #   ① 规则版分析（HTML+MD，不用 AI）
│       ├── agent_analysis/     #   ② AI 自动分析（含图表）
│       ├── interactive_analysis/ # ③ AI+人工协作分析（含图表）
│       ├── project_stats/      #   ④ 代码项目统计报告
│       └── file_report/        #   ⑤ 任意文件专属报告
├── output/                     # 全部产出物（可重新生成）
│   ├── 行业指数分析报告.html / .md / .pdf   # 规则版
│   ├── agent/                  # AI 报告（.md/.pdf + charts/ 图表）
│   ├── project_reports/        # 项目统计报告
│   └── file_reports/           # 文件专属报告
├── docs/                       # 设计文档 + 数据字典
├── .env.example                # API Key 配置模板（复制为 .env 使用）
├── requirements.txt
└── .gitignore
```

## 🚀 快速开始

```bash
# 0. 安装依赖
pip install -r requirements.txt
# 首次使用：复制 .env.example 为 .env，填入所选模型的 API Key

# 🎯 全部用统一入口（不记得子程序路径也没关系）：
python src/main.py rule                  # ① 规则版（HTML+MD，不用 AI）
python src/main.py agent                 # ② AI 自动分析（含图表）
python src/main.py interactive           # ③ AI+人工协作（含图表）
python src/main.py stats <项目路径>       # ④ 代码项目统计报告
python src/main.py file <文件路径>        # ⑤ 任意文件专属报告

# 通用参数：
#   --model deepseek|openai|ollama  指定 AI 模型（不指定则运行时询问）
#   --no-llm                        跳过 AI（仅 stats/file 有效）
#   --pdf                           直接输出 PDF（不询问格式）

# 也可以单独运行某个程序：
python src/programs/agent_analysis/main.py
```

**模型选择**：运行 AI 相关程序时会询问：

```
请选择 AI 模型：
  1. DeepSeek（国内直连，推荐）（默认）
  2. OpenAI（需科学上网）
  3. 本地 Ollama（免费，需先运行 ollama serve）
输入序号或直接回车 >
```

回车默认 DeepSeek；每个模型在 `.env` 中配置对应 Key（`DEEPSEEK_API_KEY` / `OPENAI_API_KEY`），Ollama 无需 Key。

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
