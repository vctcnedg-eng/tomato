#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
【AI + 人工协作分析】程序入口
流程会停下来问你两次：① 重点分析哪些行业 ② 审阅报告草稿。
产出报告含 AI 分析文字 + 自动图表。

单独运行:  python src/programs/interactive_analysis/main.py
总入口:    python src/main.py interactive
前提:      项目根目录 .env 配置好所选模型的 API Key
产出:      output/agent/行业指数分析报告_交互版.md（或 .pdf）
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

from cli import run as run_interactive
from workflow import set_provider

MD_PATH = os.path.join(C.AGENT_OUTPUT_DIR, C.INTERACTIVE_REPORT_FILENAME)


def run(argv=None, provider=None):
    """执行完整流程。argv：命令行参数（总入口传入）；provider：模型（不传则询问）。"""
    argv = argv or []
    # 1. 选模型 + 格式（兼容总入口和单独运行两种调用）
    provider = provider or ask_model()
    set_provider(provider)
    fmt = 'pdf' if ('--pdf' in argv or '--pdf' in sys.argv[1:]) else ask_format()

    # 2. 交互式分析（内部会暂停等用户输入）
    run_interactive()

    # 3. 附加图表
    if os.path.exists(MD_PATH):
        try:
            append_charts_to_md(MD_PATH)
            print("📈 已附加图表到报告")
        except Exception as e:
            print(f"图表生成失败（不影响报告）: {e}")

    # 4. 按格式输出
    if fmt == 'pdf' and os.path.exists(MD_PATH):
        print(f"\nPDF 报告已生成: {md_file_to_pdf(MD_PATH)}")
    else:
        print(f"\nMD 报告文件在: {MD_PATH}")


if __name__ == '__main__':
    run()
