# -*- coding: utf-8 -*-
"""
报告输出工具（所有程序共用）：
  ask_format()    询问用户要 md 还是 pdf（回车默认 md）
  md_to_pdf()     Markdown → PDF（支持中文、图片、表格）
  md_file_to_pdf() 读文件转换
"""
import os
import re
from fpdf import FPDF
from fpdf.enums import XPos, YPos

from . import config


def ask_format(default='md'):
    """询问报告格式。输入 pdf 用 PDF，其他（含回车/EOF）默认 md。"""
    try:
        ans = input("请选择报告格式：md 还是 pdf？（直接回车默认 md）> ").strip().lower()
    except EOFError:
        ans = ''
    return 'pdf' if ans in ('pdf', 'p') else 'md'


def _clean(s):
    """去掉 markdown 标记和 emoji（雅黑无字形，不删会渲染失败）"""
    s = re.sub(r"\*\*(.+?)\*\*", r"\1", s)
    s = re.sub(r"`(.+?)`", r"\1", s)
    s = re.sub(r"\[(.+?)\]\(.+?\)", r"\1", s)
    s = re.sub(r"^\|?\|", "", s)
    s = re.sub(r"[\U0001F000-\U0001FFFF☀-➿️⏩-⏺]", "", s)
    return s


def md_to_pdf(md_text, pdf_path, base_dir=None):
    """Markdown 文本 → PDF。支持标题/列表/段落/表格行/代码块/图片。"""
    if not config.PDF_FONT_PATH:
        raise RuntimeError(
            "未找到系统中文字体（微软雅黑/黑体/宋体），无法生成 PDF。\n"
            "请改用 md 格式，或安装中文字体后重试。")
    pdf = FPDF()
    pdf.add_page()
    pdf.add_font("YaHei", "", config.PDF_FONT_PATH)
    if config.PDF_FONT_BOLD_PATH:
        pdf.add_font("YaHei", "B", config.PDF_FONT_BOLD_PATH)
    pdf.set_auto_page_break(True, margin=15)
    _BOLD = "B" if config.PDF_FONT_BOLD_PATH else ""  # 无粗体字体时回退普通样式

    for line in md_text.split("\n"):
        s = line.rstrip()
        if not s.strip():
            pdf.ln(2)
        elif s.startswith("# "):
            pdf.set_font("YaHei", _BOLD, 18)
            pdf.multi_cell(0, 9, _clean(s[2:]), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            pdf.ln(2)
        elif s.startswith("## "):
            pdf.set_font("YaHei", _BOLD, 14)
            pdf.multi_cell(0, 8, _clean(s[3:]), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            pdf.ln(1)
        elif s.startswith("### "):
            pdf.set_font("YaHei", _BOLD, 12)
            pdf.multi_cell(0, 7, _clean(s[4:]), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            pdf.ln(1)
        elif s.startswith(("- ", "* ")):
            pdf.set_font("YaHei", "", 10)
            pdf.multi_cell(0, 6, "• " + _clean(s[2:]), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        elif s.strip() == "---":
            pdf.ln(2)
        elif s.startswith("```"):
            pdf.set_font("YaHei", "", 9)
            pdf.multi_cell(0, 6, s, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        elif s.startswith("|") and s.endswith("|"):
            pdf.set_font("YaHei", "", 9)
            pdf.multi_cell(0, 6, _clean(s.strip("|").replace("|", "  ")),
                           new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        else:
            m = re.match(r"!\[.*?\]\((.+?)\)\s*$", s)  # 图片
            if m:
                img = m.group(1)
                if not os.path.isabs(img):
                    img = os.path.join(base_dir or '', img)
                if os.path.exists(img):
                    try:
                        pdf.image(img, x=15, w=180)
                        pdf.ln(4)
                    except Exception:
                        pass
                continue
            pdf.set_font("YaHei", "", 10.5)
            pdf.multi_cell(0, 6, _clean(s), new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    pdf.output(pdf_path)


def md_file_to_pdf(md_path, pdf_path=None):
    """MD 文件 → PDF（图片按 md 所在目录解析）"""
    if pdf_path is None:
        pdf_path = md_path.rsplit('.', 1)[0] + '.pdf'
    with open(md_path, encoding='utf-8') as f:
        md_to_pdf(f.read(), pdf_path, base_dir=os.path.dirname(os.path.abspath(md_path)))
    return pdf_path


def append_charts_to_md(md_path):
    """给 MD 报告追加图表附录（懒加载 core.charts，避免无图表的程序被拖慢）"""
    from . import charts
    section = charts.generate_all_charts()
    with open(md_path, 'a', encoding='utf-8') as f:
        f.write(section)
    return section


def output_report(md_path, fmt='md', base_dir=None):
    """按格式输出：fmt='pdf' 时生成 PDF 并返回路径，否则返回 md 路径"""
    if fmt == 'pdf':
        return md_file_to_pdf(md_path)
    return md_path
