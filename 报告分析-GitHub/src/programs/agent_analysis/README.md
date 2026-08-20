# AI 自动分析（Agent）

## 作用
DeepSeek 等 AI 自主分析行业数据：自己决定查什么、写什么，输出深度报告（市场趋势、行业榜单、估值观点、风险提示），报告含自动图表 + AI 分析文字。

## 运行
- 总入口：`python src/main.py agent`
- 单独：`python src/programs/agent_analysis/main.py`
- 运行时会询问：选择模型（DeepSeek/OpenAI/Ollama）和报告格式（md/pdf）

## 产出
- `output/agent/行业指数分析报告_Agent.md`（或 .pdf）
- `output/agent/charts/`（3 张配套图表）

## 文件说明
- `tools.py`：AI 的工具箱（8 个查询工具）
- `agent.py`：组装 AI（模型 + 工具 + 提示词）
- `main.py`：程序入口

## 前提
项目根目录 `.env` 配置所选模型的 API Key
