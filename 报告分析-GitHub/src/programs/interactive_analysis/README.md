# AI + 人工协作分析（交互版）

## 作用
AI 分析到一半停下来问你：① 重点分析哪些行业 ② 审阅报告草稿（可提修改意见）。
适合你心里有数、想把关分析方向的时候。

## 运行
- 总入口：`python src/main.py interactive`
- 单独：`python src/programs/interactive_analysis/main.py`

## 产出
- `output/agent/行业指数分析报告_交互版.md`（或 .pdf，含图表）

## 文件说明
- `workflow.py`：LangGraph 流程图（5 节点 + 2 个人工暂停点）
- `cli.py`：暂停/恢复的对话循环
- `main.py`：程序入口

## 技术要点
暂停机制 = `interrupt()` + `Command(resume=回答)` + MemorySaver checkpointer
