# -*- coding: utf-8 -*-
"""
人工参与的分析流程（画流程图的方式）
跟全自动的 agent 不一样，这个流程里有两个地方会停下来等用户输入：
  1. 问用户重点分析哪些行业
  2. 把草稿给用户看，让用户确认或提意见

流程：自动速览 → 停！问你 → 自动深挖 → 停！给你看 → 自动改+保存

（还能继续加暂停点，比如加个"要不要分析估值"的提问）
"""
import os
import sys
from typing import TypedDict

from langgraph.graph import StateGraph, START, END
from langgraph.types import interrupt
from langgraph.checkpoint.memory import MemorySaver

# 工具与配置统一从 core 层取（解耦）
_PROG_DIR = os.path.dirname(os.path.abspath(__file__))
_SRC_DIR = os.path.dirname(os.path.dirname(os.path.dirname(_PROG_DIR)))
for _p in (_PROG_DIR, _SRC_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)
from core import config as C
from core.llm import create_llm
from programs.agent_analysis import tools as T

START_DATE, END_DATE = C.START_DATE, C.END_DATE
REPORT_FILENAME = C.INTERACTIVE_REPORT_FILENAME


# ---------- 状态定义 ----------

class AnalysisState(TypedDict):
    task: str          # 任务描述（初始输入）
    overview: str      # 市场速览（工具数据 + LLM 总结）
    focus: list        # 人工指定的重点行业
    deep_dive: str     # 重点行业分析段落
    draft: str         # 草稿报告（review 时展示摘要）
    feedback: str      # 人工审阅意见（空 = 确认）
    final: str         # 最终报告内容


# ---------- 工具函数 ----------

_LLM_PROVIDER = 'deepseek'  # 默认模型，可由 main.py 设置


def set_provider(provider):
    """设置本流程使用的模型（deepseek / openai / ollama）"""
    global _LLM_PROVIDER
    _LLM_PROVIDER = provider


def _llm():
    """构建模型（统一走 core.llm 工厂，支持多模型）"""
    return create_llm(_LLM_PROVIDER, temperature=0.3)


def _summarize(prompt: str, max_len: int = 120) -> str:
    """单次 LLM 调用生成文字总结（Chain 的简单形态：prompt → model）"""
    resp = _llm().invoke(
        f"你是资深行业分析师。用不超过 {max_len} 字的中文总结要点，只基于给定数据，不要补充数据之外的信息。\n\n{prompt}")
    return str(resp.content).strip()


def _parse_names(answer) -> list:
    """解析用户输入：支持中文逗号/顿号/空格分隔，空输入返回空列表"""
    if not answer:
        return []
    return [n.strip() for n in str(answer).replace('，', ',').replace('、', ',').split(',') if n.strip()]


# ---------- 节点定义 ----------

def overview_node(state):
    """自动节点: 市场速览（工具取数 → LLM 总结）"""
    ov = T.data_overview.invoke({})
    trend = T.market_trend.invoke({'days': 20})
    summary = _summarize(
        f"[数据概况]\n{ov}\n\n[近20日趋势]\n{trend}", max_len=150)
    return {"overview": f"{ov}\n\n**速览**: {summary}"}


def focus_node(state):
    """⏸️ 人工节点: 让用户指定重点分析行业"""
    default = "半导体、白酒、银行"
    answer = interrupt({
        "question": "市场速览已完成。请指定重点分析的行业（多个用逗号/顿号分隔，如：半导体, 白酒）\n"
                    f"直接回车则分析默认行业：{default}",
        "hint": "示例: 半导体, 白酒, 电子化学品",
    })
    names = _parse_names(answer)
    if not names:
        names = [n.strip() for n in default.split('、')]
    return {"focus": names}


def deepdive_node(state):
    """自动节点: 对每个重点行业深挖（区间行情 + 估值 → LLM 点评）"""
    parts = []
    for name in state['focus']:
        try:
            q = T.industry_quotes.invoke(
                {'industry': name, 'start_date': START_DATE, 'end_date': END_DATE})
            v = T.valuation_lookup.invoke({'industry': name})
        except ValueError as e:
            parts.append(f"### {name}\n⚠️ {e}")
            continue
        # 全区间行情 260+ 行太长，只取概要行 + 尾部最近几天喂给 LLM
        lines = q.split('\n')
        q_compact = lines[0] + "\n…（中间省略）…\n" + "\n".join(lines[-4:])
        comment = _summarize(
            f"[区间行情]\n{q_compact}\n\n[最新估值]\n{v}", max_len=130)
        parts.append(f"### {name}\n{q_compact}\n\n**点评**: {comment}")
    return {"deep_dive": "\n\n".join(parts)}


def review_node(state):
    """⏸️ 人工节点: 展示草稿，让用户确认或提出修改意见"""
    draft = (
        f"# 交互式行业指数分析报告（草稿）\n\n"
        f"**分析区间**: {START_DATE} ~ {END_DATE}  |  生成方式: LangGraph 人工协作流程\n\n"
        f"## 一、市场速览\n\n{state['overview']}\n\n"
        f"## 二、重点行业分析\n\n{state['deep_dive']}")
    answer = interrupt({
        "question": "报告草稿已生成（约 " + str(len(draft)) + " 字），开头预览如下：\n\n"
                    + draft[:500] + "\n…（其余略）…\n\n"
                    "请审阅：直接回车表示确认；或输入修改意见（如：半导体部分补充自高点回撤幅度）",
        "hint": "回车 = 确认并落盘",
    })
    return {"draft": draft, "feedback": (answer or "").strip()}


def finalize_node(state):
    """自动节点: 按人工意见修改（如有）并落盘"""
    feedback = state.get('feedback', '')
    if feedback and feedback.lower() not in ('ok', '确认', '确认无误'):
        final = _summarize(
            f"[草稿]\n{state['draft']}\n\n[用户修改意见]\n{feedback}\n\n"
            "请按意见修改，输出修改后的完整 Markdown 报告（保留原有结构）", max_len=5000)
    else:
        final = state['draft']
    T.write_report.invoke({'content': final, 'filename': REPORT_FILENAME})
    return {"final": final}


# ---------- 图构建 ----------

def build_graph():
    g = StateGraph(AnalysisState)
    g.add_node('overview', overview_node)
    g.add_node('focus', focus_node)
    g.add_node('deepdive', deepdive_node)
    g.add_node('review', review_node)
    g.add_node('finalize', finalize_node)
    g.add_edge(START, 'overview')
    g.add_edge('overview', 'focus')
    g.add_edge('focus', 'deepdive')
    g.add_edge('deepdive', 'review')
    g.add_edge('review', 'finalize')
    g.add_edge('finalize', END)
    # interrupt()/Command(resume) 依赖 checkpointer 保存线程状态。
    # MemorySaver 为内存版（进程退出即丢失）；如需跨进程持久化可换 SqliteSaver
    return g.compile(checkpointer=MemorySaver())
