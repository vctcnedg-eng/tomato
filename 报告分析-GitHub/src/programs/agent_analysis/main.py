#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
【AI 自动分析】程序入口
让 AI 自己分析行业数据并生成报告（含图表 + 分析文字）。

单独运行:  python src/programs/agent_analysis/main.py
总入口:    python src/main.py agent
前提:      项目根目录 .env 配置好所选模型的 API Key
产出:      output/agent/行业指数分析报告_Agent.md（或 .pdf）
"""
import os
import sys

_PROG_DIR = os.path.dirname(os.path.abspath(__file__))
_SRC_DIR = os.path.dirname(os.path.dirname(os.path.dirname(_PROG_DIR)))
for _p in (_PROG_DIR, _SRC_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)
from core import config as C
from core.llm import ask_model
from core.report_writer import ask_format, md_file_to_pdf, append_charts_to_md

from agent import build_agent

# 给 AI 的任务说明，想让它多分析什么就改这里
TASK = (
    "对行业指数日度数据（2025-06-25 ~ 2026-07-24，90 个行业）做一次完整分析，"
    "生成中文 Markdown 报告，要求覆盖：市场总览与趋势、板块轮动、行业榜单（强势/弱势）、"
    "重点行业量价与估值分析、结论与风险提示。"
)

MD_PATH = os.path.join(C.AGENT_OUTPUT_DIR, C.AGENT_REPORT_FILENAME)


def run(argv=None, provider=None):
    """执行完整流程。argv：命令行参数（总入口传入）；provider：模型（不传则询问）。"""
    argv = argv or []
    # 1. 选模型（也可由总入口指定）
    provider = provider or ask_model()
    # 2. 选报告格式（默认 md，--pdf 直接出 PDF；兼容总入口和单独运行两种调用）
    fmt = 'pdf' if ('--pdf' in argv or '--pdf' in sys.argv[1:]) else ask_format()

    # 3. AI 自主分析
    agent = build_agent(provider)
    print("=" * 56)
    print(f"Agent 分析开始（{provider} + LangChain）")
    print("=" * 56)
    result = agent.invoke({"messages": [{"role": "user", "content": TASK}]})

    # 4. 打印最终输出（不同版本返回结构不一样，都处理一下）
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

    # 5. 附加图表（图表 + 分析文字）
    if os.path.exists(MD_PATH):
        try:
            append_charts_to_md(MD_PATH)
            print("📈 已附加图表到报告")
        except Exception as e:
            print(f"图表生成失败（不影响报告）: {e}")

    # 6. 按格式输出
    if fmt == 'pdf' and os.path.exists(MD_PATH):
        print(f"\nPDF 报告已生成: {md_file_to_pdf(MD_PATH)}")
    else:
        print(f"\n分析完成。MD 报告文件在: {MD_PATH}")


if __name__ == '__main__':
    run()
