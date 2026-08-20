#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
📊 报告分析 — 项目统一入口

用法:
  python src/main.py rule                    规则版分析（HTML + MD，不用 AI）
  python src/main.py agent                   AI 自动分析（含图表）
  python src/main.py interactive             AI + 人工协作分析（含图表）
  python src/main.py stats <项目路径>         代码项目统计报告
  python src/main.py file <文件路径>          任意文件专属报告

通用参数:
  --model deepseek|openai|ollama   指定 AI 模型（不指定则运行时询问）
  --no-llm                         跳过 AI（仅 stats / file 有效）
  --pdf                            直接输出 PDF 格式（不询问）
"""
import os
import sys
import argparse
import runpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from core.utils import setup_stdout

# 程序名 → 文件夹
PROGRAMS = {
    'rule': 'rule_analysis',
    'agent': 'agent_analysis',
    'interactive': 'interactive_analysis',
    'stats': 'project_stats',
    'file': 'file_report',
}


def main():
    setup_stdout()
    parser = argparse.ArgumentParser(description='报告分析项目统一入口', add_help=True)
    parser.add_argument('program', choices=list(PROGRAMS),
                        help='要运行的程序: rule/agent/interactive/stats/file')
    parser.add_argument('target', nargs='?', default=None,
                        help='目标：stats 填项目路径，file 填文件路径')
    parser.add_argument('--model', default=None,
                        choices=['deepseek', 'openai', 'ollama'],
                        help='指定 AI 模型（不指定则运行时询问）')
    parser.add_argument('--no-llm', action='store_true',
                        help='跳过 AI（仅 stats / file 有效）')
    parser.add_argument('--pdf', action='store_true',
                        help='直接输出 PDF 格式（不询问）')
    args = parser.parse_args()

    prog_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            'programs', PROGRAMS[args.program])

    # ---------- 规则版：直接跑脚本 ----------
    if args.program == 'rule':
        print("=" * 56)
        print("规则版分析（纯计算，不用 AI）")
        print("=" * 56)
        runpy.run_path(os.path.join(prog_dir, 'analysis.py'), run_name='__main__')
        return

    # ---------- 其他程序：导入各自 main 的 run() ----------
    from importlib import import_module
    mod = import_module(f'programs.{PROGRAMS[args.program]}.main')

    # 组装传给子程序的参数（去掉入口参数，只留子程序自己的）
    sub_argv = []
    if args.target:
        sub_argv.append(args.target)
    if args.no_llm:
        sub_argv.append('--no-llm')
    if args.pdf:
        sub_argv.append('--pdf')

    mod.run(argv=sub_argv or None, provider=args.model)


if __name__ == '__main__':
    main()
