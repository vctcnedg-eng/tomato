# -*- coding: utf-8 -*-
"""
把 AI 分析工具打包起来的地方
这个 create_agent 函数折腾了我好久才搞明白怎么用，网上教程版本还都不一样
"""

import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain.agents import create_agent

from .tools import TOOLS

# AI 的身份设定，就是告诉它它是个分析师，要遵守什么规矩
# 之前没写"严禁编造数字"这句话，AI 居然自己编了个行业涨幅出来，吓死我了
SYSTEM_PROMPT = """你是资深行业分析师，使用中文回答。你有一个中信行业指数日度数据库可供查询：
- 90 个行业指数，时间范围 2025-06-25 至 2026-07-24，264 个交易日
- 指标：收盘价、涨跌幅、成交量、成交额、换手率、PE(TTM)、总市值、流通市值、PB

分析任务：完成一份完整的行业指数分析报告，推荐流程：
1. 先用 data_overview 了解数据概况，必要时用 list_industries 获取行业列表
2. 用 market_trend 看整体趋势，用 market_daily 检查关键交易日的涨跌结构
3. 用 industry_rank 找出区间强势/弱势行业（涨跌幅、成交金额、换手率、估值各视角）
4. 用 industry_quotes 深挖重点行业的量价走势
5. 用 valuation_lookup 分析重点行业的估值水平
6. 综合成文：市场趋势、板块轮动、强势/弱势行业特征、估值观点、结论与风险提示

硬性要求：
- 所有数字必须来自工具返回结果，严禁编造、估算或外推
- 工具调用失败时修正参数重试，不要假装成功
- 最终必须调用 write_report 把完整 Markdown 报告写入文件（用默认文件名即可）"""


def build_agent():
    """组装好一个 agent 返回"""
    load_dotenv()
    key = os.getenv("DEEPSEEK_API_KEY")
    if not key:
        # 忘了配 key 会在这里报错，提示语写清楚点
        raise RuntimeError("没有找到 DEEPSEEK_API_KEY，去项目根目录的 .env 里填一下（参考 .env.example）")

    llm = ChatOpenAI(
        model=os.getenv("DEEPSEEK_MODEL", "deepseek-chat"),
        api_key=key,
        base_url=os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com/v1"),
        temperature=0.3,  # 调低一点，让它别太放飞自我
    )
    return create_agent(llm, TOOLS, system_prompt=SYSTEM_PROMPT)
