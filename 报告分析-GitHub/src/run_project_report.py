#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
给一个代码项目生成统计报告
用法:
  python src/run_project_report.py <项目路径>
  python src/run_project_report.py <项目路径> --no-llm   # 不加 AI 点评，纯统计
产出:
  output/project_reports/<项目名>_统计报告.md
"""
import sys
import os
import argparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

if sys.stdout.encoding != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

from project_stats.scanner import scan
from project_stats.stats import compute_stats
from project_stats.report import build_markdown, llm_commentary


def main():
    parser = argparse.ArgumentParser(description='代码项目统计报告生成器')
    parser.add_argument('project', nargs='?', default='.',
                        help='要扫描的项目目录路径（不填就是当前目录）')
    parser.add_argument('-o', '--out', default=None,
                        help='报告输出路径（默认 output/project_reports/）')
    parser.add_argument('--no-llm', action='store_true',
                        help='跳过 AI 点评（纯统计，不用 API）')
    args = parser.parse_args()

    root = os.path.abspath(args.project)
    print(f"扫描项目: {root}")

    # 1. 扫描
    files, tree = scan(root)
    print(f"发现 {len(files)} 个文件")

    # 2. 统计
    st = compute_stats(root, files)
    print(f"总行数 {st['total_lines']}，代码行 {st['code_lines']}，"
          f"语言 {len(st['languages'])} 种")

    # 3. 组装报告
    project_name = os.path.basename(root.rstrip('/\\')) or '项目'
    md = build_markdown(project_name, tree, st)

    # 4. 可选 LLM 点评
    if not args.no_llm:
        try:
            comment = llm_commentary(st)
            if comment:
                md = md.replace("## 一、项目概况",
                                f"## 💡 概览点评（LLM）\n\n{comment}\n\n---\n\n## 一、项目概况")
                print("LLM 点评已生成")
            else:
                print("跳过 LLM 点评（未配置 DEEPSEEK_API_KEY）")
        except Exception as e:
            print(f"LLM 点评失败（已跳过）: {e}")

    # 5. 落盘
    out = args.out
    if not out:
        out_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                               'output', 'project_reports')
        os.makedirs(out_dir, exist_ok=True)
        out = os.path.join(out_dir, f"{project_name}_统计报告.md")
    else:
        os.makedirs(os.path.dirname(os.path.abspath(out)) or '.', exist_ok=True)
    with open(out, 'w', encoding='utf-8') as f:
        f.write(md)
    print(f"报告已生成: {out}（{os.path.getsize(out)/1024:.1f} KB）")

    # 6. 询问格式：选 pdf 就转换，没输入默认 md
    from report_utils import ask_format, md_file_to_pdf
    fmt = ask_format()
    if fmt == 'pdf':
        pdf_path = md_file_to_pdf(out)
        print(f"PDF 报告已生成: {pdf_path}")


if __name__ == '__main__':
    main()
