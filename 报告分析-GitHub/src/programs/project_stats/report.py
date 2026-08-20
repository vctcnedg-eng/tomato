# -*- coding: utf-8 -*-
"""
把统计结果拼成 Markdown 报告
数字部分是老老实实算出来的，AI 只负责最后写一段点评（可有可无）
"""
import os
import sys

_PROG_DIR = os.path.dirname(os.path.abspath(__file__))
_SRC_DIR = os.path.dirname(os.path.dirname(os.path.dirname(_PROG_DIR)))
for _p in (_PROG_DIR, _SRC_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)
from core.llm import create_llm



def build_markdown(project_name, tree, st):
    """组装统计报告 Markdown 文本"""
    lines = [
        f"# 📊 项目统计报告 — {project_name}",
        "",
        f"**扫描时间**: {__import__('datetime').datetime.now().strftime('%Y-%m-%d %H:%M')}  |  "
        f"**统计方式**: 规则精确计算",
        "",
        "---",
        "",
        "## 一、项目概况",
        "",
        "| 指标 | 数值 |",
        "|------|------|",
        f"| 文件总数 | {st['files']} |",
        f"| 代码总行数 | {st['total_lines']} |",
        f"| 代码行（非注释非空） | {st['code_lines']} |",
        f"| 注释行 | {st['comment_lines']}（占比 {st['comment_rate']:.1f}%） |",
        f"| 空行 | {st['blank_lines']} |",
        f"| 函数定义（粗估） | {st['funcs']} |",
        f"| 类定义（粗估） | {st['classes']} |",
        f"| TODO/FIXME 标记 | {st['todos']} |",
        f"| 占用空间 | {st['size_mb']:.2f} MB |",
        f"| 跳过统计的大文件（>1MB） | {st['skipped_large']} |",
        "",
        "## 二、语言分布",
        "",
        "| 语言 | 文件数 | 行数 | 代码行 | 占比 |",
        "|------|--------|------|--------|------|",
    ]
    for lang in st['languages']:
        lines.append(
            f"| {lang['name']} | {lang['files']} | {lang['lines']} | "
            f"{lang['code']} | {lang['pct']:.1f}% |")

    lines += [
        "",
        "## 三、目录结构",
        "",
        "```",
        tree,
        "```",
        "",
        "## 四、代码量最大的目录（TOP10）",
        "",
        "| 目录 | 文件数 | 行数 |",
        "|------|--------|------|",
    ]
    for d in st['top_dirs']:
        lines.append(f"| `{d['dir']}` | {d['files']} | {d['lines']} |")

    lines += [
        "",
        "## 五、代码量最大的文件（TOP15）",
        "",
        "| 文件 | 语言 | 行数 | 代码行 | 大小 |",
        "|------|------|------|--------|------|",
    ]
    for f in st['top_files']:
        lines.append(
            f"| `{f['path']}` | {f['lang']} | {f['lines']} | {f['code']} | {f['size']/1024:.0f} KB |")

    lines += ["", "## 六、依赖清单", ""]
    if st['deps']:
        for dep in st['deps']:
            lines.append(f"### {dep['file']}")
            lines.append("")
            lines.append("```")
            lines.extend(dep['items'][:50])
            if len(dep['items']) > 50:
                lines.append(f"… 共 {len(dep['items'])} 项")
            lines.append("```")
            lines.append("")
    else:
        lines.append("未检测到依赖清单文件（requirements.txt / package.json / go.mod 等）。")
        lines.append("")

    lines += ["---", "", "*本报告由规则统计自动生成，所有数字均为精确计算值。*", ""]
    return "\n".join(lines)


_PROVIDER = 'deepseek'


def set_provider(provider):
    """设置点评使用的模型"""
    global _PROVIDER
    _PROVIDER = provider


def llm_commentary(st):
    """可选：让 LLM 基于统计指标生成一段项目概览点评"""
    try:
        llm = create_llm(_PROVIDER, temperature=0.3)
    except RuntimeError:
        return None  # 未配置 Key 就跳过点评
    lang_desc = "、".join(f"{l['name']}({l['pct']:.0f}%)" for l in st['languages'][:5])
    top_desc = "、".join(f"`{f['path']}`({f['lines']}行)" for f in st['top_files'][:5])
    prompt = (
        "你是软件工程顾问。基于以下项目统计指标，用不超过 150 字的中文点评这个项目的"
        "技术栈构成与代码结构特征（例如：主语言占比、代码规模、大文件集中度、注释习惯、"
        "待办密度），只做客观观察，不下价值判断：\n\n"
        f"- 文件数: {st['files']}，总行数: {st['total_lines']}，代码行: {st['code_lines']}\n"
        f"- 注释率: {st['comment_rate']:.1f}%，TODO 标记: {st['todos']}\n"
        f"- 语言分布: {lang_desc}\n"
        f"- 最大文件: {top_desc}")
    resp = llm.invoke(prompt)
    return str(resp.content).strip()
