#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
【代码项目统计】程序入口
给任意代码项目生成统计报告（文件数、行数、语言分布、依赖、TODO）。

单独运行:  python src/programs/project_stats/main.py <项目路径> [--no-llm]
总入口:    python src/main.py stats <项目路径> [--no-llm]
产出:      output/project_reports/<项目名>_统计报告.md（或 .pdf）
"""
import os
import sys
import argparse

_PROG_DIR = os.path.dirname(os.path.abspath(__file__))
_SRC_DIR = os.path.dirname(os.path.dirname(os.path.dirname(_PROG_DIR)))
for _p in (_PROG_DIR, _SRC_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)
from core import config as C
from core.llm import ask_model
from core.report_writer import ask_format, md_file_to_pdf

from scanner import scan
from stats import compute_stats
from report import build_markdown, llm_commentary, set_provider


def run(argv=None, provider=None):
    """执行完整流程。argv 为 None 时用 sys.argv。"""
    parser = argparse.ArgumentParser(description='代码项目统计报告生成器')
    parser.add_argument('project', nargs='?', default='.',
                        help='要扫描的项目目录路径（不填就是当前目录）')
    parser.add_argument('-o', '--out', default=None,
                        help='报告输出路径（默认 output/project_reports/）')
    parser.add_argument('--no-llm', action='store_true',
                        help='跳过 AI 点评（纯统计，不用 API）')
    parser.add_argument('--pdf', action='store_true',
                        help='直接输出 PDF（不询问格式）')
    args = parser.parse_args(argv)

    # 1. 扫描
    root = os.path.abspath(args.project)
    print(f"扫描项目: {root}")
    files, tree = scan(root)
    print(f"发现 {len(files)} 个文件")

    # 2. 统计
    st = compute_stats(root, files)
    print(f"总行数 {st['total_lines']}，代码行 {st['code_lines']}，语言 {len(st['languages'])} 种")

    # 3. 组装报告
    project_name = os.path.basename(root.rstrip('/\\')) or '项目'
    md = build_markdown(project_name, tree, st)

    # 4. 可选 AI 点评（模型由用户选择或总入口指定）
    if not args.no_llm:
        provider = provider or ask_model()
        set_provider(provider)
        try:
            comment = llm_commentary(st)
            if comment:
                md = md.replace("## 一、项目概况",
                                f"## 💡 概览点评（LLM）\n\n{comment}\n\n---\n\n## 一、项目概况")
                print("AI 点评已生成")
            else:
                print("跳过 AI 点评（未配置 API Key）")
        except Exception as e:
            print(f"AI 点评失败（已跳过）: {e}")

    # 5. 落盘 + 格式选择
    out = args.out
    if not out:
        os.makedirs(C.STATS_OUTPUT_DIR, exist_ok=True)
        out = os.path.join(C.STATS_OUTPUT_DIR, f"{project_name}_统计报告.md")
    os.makedirs(os.path.dirname(os.path.abspath(out)) or '.', exist_ok=True)
    with open(out, 'w', encoding='utf-8') as f:
        f.write(md)
    print(f"报告已生成: {out}（{os.path.getsize(out)/1024:.1f} KB）")

    fmt = 'pdf' if args.pdf else ask_format()
    if fmt == 'pdf':
        print(f"PDF 报告已生成: {md_file_to_pdf(out)}")


if __name__ == '__main__':
    run()
