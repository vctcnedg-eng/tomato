# -*- coding: utf-8 -*-
"""
报告格式公共工具：
  ask_format() - 生成报告前询问用户要 md 还是 pdf，没输入默认 md
  md_to_pdf()  - 把 Markdown 报告转成 PDF（支持中文，简单的排版）
"""
import os
import re
from fpdf import FPDF
from fpdf.enums import XPos, YPos

# Windows 微软雅黑字体
FONT_PATH = r"C:\Windows\Fonts\msyh.ttc"
FONT_BOLD_PATH = r"C:\Windows\Fonts\msyhbd.ttc"


def ask_format(default="md"):
    """询问用户报告格式。输入 pdf 用 PDF，其他（含直接回车）都用 md。
    管道/无交互环境输入 EOF 时也默认 md，不会卡住。"""
    try:
        ans = input("请选择报告格式：md 还是 pdf？（直接回车默认 md）> ").strip().lower()
    except EOFError:
        ans = ""
    return "pdf" if ans in ("pdf", "p") else "md"


def _clean(s):
    """去掉 markdown 标记（**加粗**、`代码`、[链接]）和 emoji，让 PDF 能正常显示。
    微软雅黑没有 emoji 字形，不删掉的话 fpdf 会直接报错。"""
    s = re.sub(r"\*\*(.+?)\*\*", r"\1", s)
    s = re.sub(r"`(.+?)`", r"\1", s)
    s = re.sub(r"\[(.+?)\]\(.+?\)", r"\1", s)
    s = re.sub(r"^\|?\|", "", s)  # 表格边界符
    # 删掉 emoji 和杂项符号（✅⚠️🚀📊 等）
    s = re.sub(r"[\U0001F000-\U0001FFFF☀-➿️⏩-⏺]", "", s)
    return s


def md_to_pdf(md_text, pdf_path, base_dir=None):
    """把 Markdown 文本渲染成 PDF。支持标题、列表、段落、表格行（简化）、代码块、图片。
    base_dir：md 文本所在目录，用于解析相对路径的图片（![图](charts/xx.png)）。"""
    pdf = FPDF()
    pdf.add_page()
    pdf.add_font("YaHei", "", FONT_PATH)
    pdf.add_font("YaHei", "B", FONT_BOLD_PATH)
    pdf.set_auto_page_break(True, margin=15)

    for line in md_text.split("\n"):
        s = line.rstrip()
        if not s.strip():
            pdf.ln(2)
        elif s.startswith("# "):        # 大标题
            pdf.set_font("YaHei", "B", 18)
            pdf.multi_cell(0, 9, _clean(s[2:]), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            pdf.ln(2)
        elif s.startswith("## "):       # 二级标题
            pdf.set_font("YaHei", "B", 14)
            pdf.multi_cell(0, 8, _clean(s[3:]), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            pdf.ln(1)
        elif s.startswith("### "):      # 三级标题
            pdf.set_font("YaHei", "B", 12)
            pdf.multi_cell(0, 7, _clean(s[4:]), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            pdf.ln(1)
        elif s.startswith(("- ", "* ")):  # 列表项
            pdf.set_font("YaHei", "", 10)
            pdf.multi_cell(0, 6, "• " + _clean(s[2:]), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        elif s.strip() == "---":        # 分隔线
            pdf.ln(2)
        elif s.startswith("```"):       # 代码块标记行
            pdf.set_font("YaHei", "", 9)
            pdf.multi_cell(0, 6, s, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        elif s.startswith("|") and s.endswith("|"):  # 表格行，简化显示
            pdf.set_font("YaHei", "", 9)
            pdf.multi_cell(0, 6, _clean(s.strip("|").replace("|", "  ")),
                           new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        else:
            # 图片 ![说明](路径)
            m = re.match(r"!\[.*?\]\((.+?)\)\s*$", s)
            if m:
                img = m.group(1)
                if not os.path.isabs(img):
                    img = os.path.join(base_dir or "", img)
                if os.path.exists(img):
                    try:
                        pdf.image(img, x=15, w=180)
                        pdf.ln(4)
                    except Exception:
                        pass  # 图片损坏就跳过，不影响报告
                continue
            # 正文
            pdf.set_font("YaHei", "", 10.5)
            pdf.multi_cell(0, 6, _clean(s), new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    pdf.output(pdf_path)


def md_file_to_pdf(md_path, pdf_path=None):
    """读取 md 文件并转 PDF，返回 PDF 路径（图片按 md 所在目录解析）"""
    if pdf_path is None:
        pdf_path = md_path.rsplit(".", 1)[0] + ".pdf"
    with open(md_path, encoding="utf-8") as f:
        md_to_pdf(f.read(), pdf_path, base_dir=os.path.dirname(os.path.abspath(md_path)))
    return pdf_path
