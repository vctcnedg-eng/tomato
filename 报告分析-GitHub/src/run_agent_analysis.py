#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
让 AI 自己分析行业数据，生成报告
运行方法: python src/run_agent_analysis.py
前提: 项目根目录的 .env 里配置好 DEEPSEEK_API_KEY
产出: output/agent/行业指数分析报告_Agent.md（或 .pdf，开始时会询问）
"""
import sys
import os

# 不加这一行会报找不到 agent 模块，别问我为什么
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

if sys.stdout.encoding != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

from agent.agent import build_agent
from report_utils import ask_format, md_file_to_pdf
from charts import generate_all_charts

# 给 AI 的任务说明，想让它多分析什么就改这里
TASK = (
    "对行业指数日度数据（2025-06-25 ~ 2026-07-24，90 个行业）做一次完整分析，"
    "生成中文 Markdown 报告，要求覆盖：市场总览与趋势、板块轮动、行业榜单（强势/弱势）、"
    "重点行业量价与估值分析、结论与风险提示。"
)

# 报告输出路径（跟 write_report 工具保持一致）
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MD_PATH = os.path.join(BASE_DIR, 'output', 'agent', '行业指数分析报告_Agent.md')


def main():
    # 先问用户要什么格式，没输入就默认 md
    fmt = ask_format()

    agent = build_agent()
    print("=" * 56)
    print("Agent 分析开始（DeepSeek + LangChain）")
    print("=" * 56)
    result = agent.invoke({"messages": [{"role": "user", "content": TASK}]})

    # 打印最后的结果（不同版本的返回值结构不太一样，都处理一下）
    if isinstance(result, dict):
        msgs = result.get('messages', [])
        if msgs:
            last = msgs[-1]
            content = getattr(last, 'content', None) or str(last)
            print(f"\n=== 最终输出（{len(msgs)} 条消息） ===\n{content}")
        else:
            print(result)
    else:
        print(f"\n=== 最终输出 ===\n{result}")

    # 自动生成配套图表并追加到报告（图表 + 分析文字）
    if os.path.exists(MD_PATH):
        try:
            chart_section = generate_all_charts()
            with open(MD_PATH, 'a', encoding='utf-8') as f:
                f.write(chart_section)
            print(f"📈 已附加图表到报告（output/agent/charts/）")
        except Exception as e:
            print(f"图表生成失败（不影响报告）: {e}")

    # 按用户选择的格式输出
    if fmt == 'pdf' and os.path.exists(MD_PATH):
        pdf_path = md_file_to_pdf(MD_PATH)
        print(f"\nPDF 报告已生成: {pdf_path}")
    else:
        print(f"\n分析完成。MD 报告文件在: {MD_PATH}")


if __name__ == '__main__':
    main()
