#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
人和 AI 一起分析的入口（会问你问题）
运行方法: python src/run_interactive_analysis.py
前提: 项目根目录的 .env 里配置好 DEEPSEEK_API_KEY
流程: 自动看行情 → 问你重点行业 → 自动分析 → 给你看草稿 → 保存
产出: output/agent/行业指数分析报告_交互版.md（或 .pdf，开始时会询问）
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

if sys.stdout.encoding != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

from interactive.cli import run
from report_utils import ask_format, md_file_to_pdf
from charts import generate_all_charts

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MD_PATH = os.path.join(BASE_DIR, 'output', 'agent', '行业指数分析报告_交互版.md')


def main():
    # 先问用户要什么格式，没输入就默认 md
    fmt = ask_format()

    run()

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
        print(f"\nMD 报告文件在: {MD_PATH}")


if __name__ == '__main__':
    main()
