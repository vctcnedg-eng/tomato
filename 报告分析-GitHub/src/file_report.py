# -*- coding: utf-8 -*-
"""
通用文件报告模块：随便给一个文件，生成一份专属报告。
按文件类型自动分流：
  - 表格（csv/xlsx/xls）  → 数据统计报告
  - 文本（txt/md）        → 文本统计报告
  - Word（docx）          → 提取文字 → 文本统计
  - PDF                  → 提取文字 → 文本统计
  - 其他/二进制           → 基本信息报告
"""
import os
import re
from datetime import datetime

import pandas as pd

# 表格扩展名
_EXCEL_EXTS = {'.csv', '.xlsx', '.xls'}


def detect_type(path):
    """判断文件类型"""
    ext = os.path.splitext(path)[1].lower()
    if ext in _EXCEL_EXTS:
        return 'table'
    if ext in ('.txt', '.md', '.rst', '.log', '.ini', '.cfg', '.json', '.yaml', '.yml'):
        return 'text'
    if ext == '.docx':
        return 'word'
    if ext == '.pdf':
        return 'pdf'
    return 'binary'


# ---------- 表格类 ----------

def _table_report(path):
    """CSV/Excel → pandas 统计"""
    ext = os.path.splitext(path)[1].lower()
    try:
        if ext == '.csv':
            df = pd.read_csv(path, encoding='gbk', na_values=['--', ''], thousands=',')
        else:
            df = pd.read_excel(path)
    except UnicodeDecodeError:
        df = pd.read_csv(path, encoding='utf-8', na_values=['--', ''], thousands=',')
    except Exception as e:
        return f"表格读取失败: {e}"

    lines = [f"- 数据规模：**{df.shape[0]} 行 × {df.shape[1]} 列**"]
    # 时间列识别（列名像时间的就尝试转日期）
    for col in df.columns:
        if pd.api.types.is_datetime64_any_dtype(df[col]):
            lines.append(f"- 时间列 `{col}`：{df[col].min()} ~ {df[col].max()}")
        elif str(col).strip() in ('时间', '日期', 'date', 'time', 'day'):
            t = pd.to_datetime(df[col], errors='coerce')
            if t.notna().any():
                lines.append(f"- 时间列 `{col}`：{t.min().date()} ~ {t.max().date()}")

    lines.append("")
    lines.append("### 列统计")
    lines.append("")
    lines.append("| 列名 | 类型 | 缺失数 | 非空数 | 说明 |")
    lines.append("|------|------|--------|--------|------|")
    for col in df.columns:
        n_null = int(df[col].isna().sum())
        dtype = str(df[col].dtype)
        desc = ""
        if pd.api.types.is_numeric_dtype(df[col]) and df[col].notna().any():
            desc = (f"min={df[col].min():.2f}, max={df[col].max():.2f}, "
                    f"均值={df[col].mean():.2f}")
        elif df[col].dtype == object and df[col].notna().any():
            top = df[col].value_counts().head(3)
            desc = "主要取值: " + ", ".join(f"{k}({v}次)" for k, v in top.items())
        lines.append(f"| `{col}` | {dtype} | {n_null} | {df.shape[0]-n_null} | {desc} |")

    # 数值列相关性概览（挑数值列）
    num_cols = df.select_dtypes(include='number').columns.tolist()
    if len(num_cols) >= 2:
        lines.append("")
        lines.append("### 数值列之间的相关性（粗略）")
        lines.append("")
        lines.append("| 列对 | 相关系数 |")
        lines.append("|------|---------|")
        corr = df[num_cols].corr()
        for i, a in enumerate(num_cols):
            for b in num_cols[i + 1:]:
                r = corr.loc[a, b]
                if abs(r) >= 0.5:  # 只报强相关
                    lines.append(f"| `{a}` ↔ `{b}` | {r:.2f} |")
        if len(lines) < 7:
            lines.append("| （无明显强相关） | |")

    lines.append("")
    lines.append("### 数据预览（前 3 行）")
    lines.append("")
    lines.append("```")
    lines.append(df.head(3).to_string(max_colwidth=16))
    lines.append("```")
    return "\n".join(lines)


# ---------- 文本类 ----------

def _text_stats(text):
    """文本通用统计：字数、行、段落、句子"""
    chars = len(text)
    hanzi = len(re.findall(r'[一-鿿]', text))
    lines = text.count('\n') + 1
    paras = len([p for p in re.split(r'\n\s*\n', text.strip()) if p.strip()])
    sentences = len(re.findall(r'[^。！？!?；;\n]+[。！？!?；;]?', text.strip()))
    # 英文单词数
    words = re.findall(r'[A-Za-z]+', text)
    return chars, hanzi, lines, paras, sentences, words


def _text_report(text):
    chars, hanzi, lines, paras, sentences, words = _text_stats(text)
    lines_out = [
        f"- 总字符数：**{chars}**（其中汉字 {hanzi} 个）",
        f"- 总行数：**{lines}**，段落数：**{paras}**",
        f"- 句子数（按句号/感叹号/问号粗估）：**{sentences}**",
        f"- 英文单词数：**{len(words)}**",
    ]
    # 英文高频词（中文不做分词，交给 AI 解读）
    if len(words) >= 20:
        from collections import Counter
        stop = {'the', 'a', 'an', 'of', 'to', 'in', 'and', 'is', 'are', 'for',
                'on', 'with', 'as', 'at', 'by', 'it', 'this', 'that', 'from', 'or'}
        top = Counter(w.lower() for w in words if w.lower() not in stop).most_common(10)
        if top:
            lines_out.append("")
            lines_out.append("### 英文高频词 TOP10")
            lines_out.append("")
            lines_out.append("| 单词 | 次数 |")
            lines_out.append("|------|------|")
            for w, c in top:
                lines_out.append(f"| {w} | {c} |")

    lines_out.append("")
    lines_out.append("### 内容预览（前 300 字）")
    lines_out.append("")
    lines_out.append("```")
    lines_out.append(text[:300])
    lines_out.append("```")
    return "\n".join(lines_out)


def _word_report(path):
    """Word → 提取文字"""
    import docx
    d = docx.Document(path)
    paras = [p.text.strip() for p in d.paragraphs if p.text.strip()]
    tables = len(d.tables)
    total_chars = sum(len(p) for p in paras)
    body = "\n\n".join(paras)
    return (f"- Word 文档：**{len(paras)} 个段落**，**{tables} 个表格**，正文约 **{total_chars}** 字\n\n"
            + _text_report(body if body else "(文档无正文文字)"))


def _pdf_report(path):
    """PDF → 提取文字"""
    from pypdf import PdfReader
    reader = PdfReader(path)
    pages = len(reader.pages)
    texts = []
    for pg in reader.pages[:50]:  # 最多读 50 页
        texts.append(pg.extract_text() or "")
    body = "\n".join(texts)
    if not body.strip():
        return (f"- PDF 文档：**{pages} 页**\n\n"
                "> ⚠️ 该 PDF 是扫描件/图片型，无法提取文字（需要 OCR 工具，暂不支持）")
    return (f"- PDF 文档：**{pages} 页**，提取到文字约 **{len(body)}** 字符\n\n"
            + _text_report(body))


def _binary_report(path):
    """其他文件 → 基本信息"""
    size = os.path.getsize(path)
    with open(path, 'rb') as f:
        head = f.read(16)
    ext = os.path.splitext(path)[1].lower() or "（无扩展名）"
    hex_head = head.hex(' ').upper()
    return (
        f"- 文件类型：`{ext}`（未识别的格式，按二进制文件处理）\n"
        f"- 文件大小：{size/1024:.1f} KB\n"
        f"- 文件头（前 16 字节）：`{hex_head}`\n"
        f"- 说明：该格式暂不支持内容解析，如需分析请转换为 CSV / Excel / 文本格式"
    )


# ---------- 组装 ----------

def build_file_report(path):
    """生成单个文件的专属报告 Markdown"""
    path = os.path.abspath(path)
    if not os.path.isfile(path):
        raise FileNotFoundError(f"文件不存在: {path}")

    ftype = detect_type(path)
    size_kb = os.path.getsize(path) / 1024
    mtime = datetime.fromtimestamp(os.path.getmtime(path)).strftime('%Y-%m-%d %H:%M')

    type_names = {'table': '表格数据', 'text': '文本', 'word': 'Word 文档',
                  'pdf': 'PDF 文档', 'binary': '二进制/未知'}
    lines = [
        f"# 📄 文件分析报告 — {os.path.basename(path)}",
        "",
        f"**文件路径**: `{path}`  |  **大小**: {size_kb:.1f} KB  |  **修改时间**: {mtime}",
        "",
        "---",
        "",
        "## 一、文件信息",
        "",
        f"- 文件类型：**{type_names[ftype]}**",
        f"- 大小：{size_kb:.1f} KB",
        f"- 修改时间：{mtime}",
        "",
        "## 二、内容分析",
        "",
    ]

    if ftype == 'table':
        content = _table_report(path)
    elif ftype == 'text':
        with open(path, encoding='utf-8', errors='replace') as f:
            content = _text_report(f.read())
    elif ftype == 'word':
        content = _word_report(path)
    elif ftype == 'pdf':
        content = _pdf_report(path)
    else:
        content = _binary_report(path)

    lines.append(content)
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("*本报告由代码精确统计生成，供研究参考*")
    return "\n".join(lines)
