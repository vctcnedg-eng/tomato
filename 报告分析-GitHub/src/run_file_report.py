#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
给任意一个文件生成专属报告
用法:
  python src/run_file_report.py <文件路径>
  python src/run_file_report.py <文件路径> --no-llm   # 不加 AI 解读
支持: CSV / Excel / 文本 / Word / PDF（其他类型给基本信息报告）
产出: output/file_reports/<文件名>_报告.md（或 .pdf，会询问格式）
"""
import sys
import os
import argparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

if sys.stdout.encoding != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

from file_report import build_file_report, detect_type
from report_utils import ask_format, md_file_to_pdf


def llm_comment(report_md, file_name):
    """可选：让 AI 基于统计报告写一段解读"""
    from dotenv import load_dotenv
    from langchain_openai import ChatOpenAI
    load_dotenv()
    key = os.getenv('DEEPSEEK_API_KEY')
    if not key:
        return None
    llm = ChatOpenAI(
        model=os.getenv('DEEPSEEK_MODEL', 'deepseek-chat'),
        api_key=key,
        base_url=os.getenv('DEEPSEEK_BASE_URL', 'https://api.deepseek.com/v1'),
        temperature=0.3,
    )
    prompt = (
        "你是数据分析师。下面是程序对文件「" + file_name + "」的统计报告摘录，"
        "请用不超过 200 字的中文写一段解读：这个文件是什么、数据/内容有什么特征、"
        "值得注意的点。只基于报告内容，不要编造：\n\n" + report_md[:3500])
    resp = llm.invoke(prompt)
    return str(resp.content).strip()


def main():
    parser = argparse.ArgumentParser(description='给任意文件生成专属报告')
    parser.add_argument('file', help='要分析的文件路径')
    parser.add_argument('--no-llm', action='store_true',
                        help='跳过 AI 解读（纯统计，不用 API）')
    parser.add_argument('-o', '--out', default=None,
                        help='报告输出路径（默认 output/file_reports/）')
    args = parser.parse_args()

    path = os.path.abspath(args.file)
    print(f"分析文件: {path}（类型: {detect_type(path)}）")

    # 1. 统计报告
    md = build_file_report(path)

    # 2. 可选 AI 解读
    if not args.no_llm:
        try:
            comment = llm_comment(md, os.path.basename(path))
            if comment:
                md = md.replace("## 一、文件信息",
                                f"## 💡 AI 解读\n\n{comment}\n\n---\n\n## 一、文件信息")
                print("AI 解读已生成")
            else:
                print("跳过 AI 解读（未配置 DEEPSEEK_API_KEY）")
        except Exception as e:
            print(f"AI 解读失败（已跳过）: {e}")

    # 3. 落盘
    out = args.out
    if not out:
        out_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                               'output', 'file_reports')
        os.makedirs(out_dir, exist_ok=True)
        stem = os.path.splitext(os.path.basename(path))[0]
        out = os.path.join(out_dir, f"{stem}_报告.md")
    os.makedirs(os.path.dirname(os.path.abspath(out)) or '.', exist_ok=True)
    with open(out, 'w', encoding='utf-8') as f:
        f.write(md)
    print(f"报告已生成: {out}（{os.path.getsize(out)/1024:.1f} KB）")

    # 4. 询问格式（默认 md）
    fmt = ask_format()
    if fmt == 'pdf':
        pdf_path = md_file_to_pdf(out)
        print(f"PDF 报告已生成: {pdf_path}")


if __name__ == '__main__':
    main()
