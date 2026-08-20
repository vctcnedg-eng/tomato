#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
【任意文件报告】程序入口
随便给一个文件（CSV/Excel/文本/Word/PDF），生成专属报告（统计 + AI 解读）。

单独运行:  python src/programs/file_report/main.py <文件路径> [--no-llm]
总入口:    python src/main.py file <文件路径> [--no-llm]
产出:      output/file_reports/<文件名>_报告.md（或 .pdf）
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
from core.llm import ask_model, create_llm
from core.report_writer import ask_format, md_file_to_pdf

from file_report import build_file_report, detect_type


def llm_comment(report_md, file_name, provider):
    """可选：让 AI 基于统计报告写一段解读"""
    try:
        llm = create_llm(provider, temperature=0.3)
    except RuntimeError:
        return None  # 未配置 Key 就跳过
    prompt = (
        "你是数据分析师。下面是程序对文件「" + file_name + "」的统计报告摘录，"
        "请用不超过 200 字的中文写一段解读：这个文件是什么、数据/内容有什么特征、"
        "值得注意的点。只基于报告内容，不要编造：\n\n" + report_md[:3500])
    resp = llm.invoke(prompt)
    return str(resp.content).strip()


def run(argv=None, provider=None):
    """执行完整流程。argv 为 None 时用 sys.argv。"""
    parser = argparse.ArgumentParser(description='给任意文件生成专属报告')
    parser.add_argument('file', help='要分析的文件路径')
    parser.add_argument('--no-llm', action='store_true',
                        help='跳过 AI 解读（纯统计，不用 API）')
    parser.add_argument('--pdf', action='store_true',
                        help='直接输出 PDF（不询问格式）')
    parser.add_argument('-o', '--out', default=None,
                        help='报告输出路径（默认 output/file_reports/）')
    args = parser.parse_args(argv)

    path = os.path.abspath(args.file)
    print(f"分析文件: {path}（类型: {detect_type(path)}）")

    # 1. 统计报告
    md = build_file_report(path)

    # 2. 可选 AI 解读
    if not args.no_llm:
        provider = provider or ask_model()
        try:
            comment = llm_comment(md, os.path.basename(path), provider)
            if comment:
                md = md.replace("## 一、文件信息",
                                f"## 💡 AI 解读\n\n{comment}\n\n---\n\n## 一、文件信息")
                print("AI 解读已生成")
            else:
                print("跳过 AI 解读（未配置 API Key）")
        except Exception as e:
            print(f"AI 解读失败（已跳过）: {e}")

    # 3. 落盘 + 格式选择
    out = args.out
    if not out:
        os.makedirs(C.FILE_OUTPUT_DIR, exist_ok=True)
        stem = os.path.splitext(os.path.basename(path))[0]
        out = os.path.join(C.FILE_OUTPUT_DIR, f"{stem}_报告.md")
    os.makedirs(os.path.dirname(os.path.abspath(out)) or '.', exist_ok=True)
    with open(out, 'w', encoding='utf-8') as f:
        f.write(md)
    print(f"报告已生成: {out}（{os.path.getsize(out)/1024:.1f} KB）")

    fmt = 'pdf' if args.pdf else ask_format()
    if fmt == 'pdf':
        print(f"PDF 报告已生成: {md_file_to_pdf(out)}")


if __name__ == '__main__':
    run()
