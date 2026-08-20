# -*- coding: utf-8 -*-
"""
AI 分析用的"工具箱"
给 AI 准备的 8 个工具，让它自己决定什么时候用哪个。
注意：工具返回的文字越短越好，太长的话 AI 一次看不过来，还费钱
"""
import os
import sys
import pandas as pd
from langchain_core.tools import tool

# 数据与配置统一从 core 层取（解耦：本程序不关心数据从哪来）
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from core import data_loader as dl
from core import config as C

# 这几个列名老是打错，干脆先存到一个变量里
_NUM_COLS = ['收盘价(元)', '涨跌幅(%)', '成交量(万股)', '成交金额(万元)',
             '换手率(%)', 'PE市盈率(TTM)', '总市值(万元)', '流通市值(万元)',
             'PB市净率(MRQ)(元)']


def _parse_date(s):
    return pd.to_datetime(str(s)).date()


def _fmt(v, nd=2):
    if pd.isna(v):
        return '--'
    return f"{v:.{nd}f}"


def _slice(df, start, end):
    """按 [start, end] 日期区间过滤 DataFrame"""
    s, e = _parse_date(start), _parse_date(end)
    mask = (df['时间'].dt.date >= s) & (df['时间'].dt.date <= e)
    sub = df[mask]
    if sub.empty:
        raise ValueError(f"日期区间 {start} ~ {end} 内无数据（数据范围 2025-06-25 ~ 2026-07-24）")
    return sub


@tool
def data_overview() -> str:
    """数据总体概况：行业数量、日期范围、交易日数、最新一日全市场表现。开始分析前务必先调用。"""
    df = dl.load_df()
    dates = sorted(df['时间'].unique())
    latest = dates[-1]
    day = df[df['时间'] == latest]
    up = int((day['涨跌幅(%)'] > 0).sum())
    down = int((day['涨跌幅(%)'] < 0).sum())
    top = day.nlargest(5, '涨跌幅(%)')
    bot = day.nsmallest(5, '涨跌幅(%)')
    return (
        f"行业数量: {df['代码'].nunique()}；日期范围: {dates[0].date()} ~ {dates[-1].date()}，"
        f"共 {len(dates)} 个交易日\n"
        f"最新交易日 {latest.date()}: 行业平均涨跌 {day['涨跌幅(%)'].mean():+.2f}%，"
        f"上涨 {up} 家 / 下跌 {down} 家\n"
        f"领涨TOP5: " + ", ".join(f"{r['简称']}({r['涨跌幅(%)']:+.2f}%)" for _, r in top.iterrows()) + "\n"
        f"领跌TOP5: " + ", ".join(f"{r['简称']}({r['涨跌幅(%)']:+.2f}%)" for _, r in bot.iterrows())
    )


@tool
def list_industries() -> str:
    """返回全部 91 个行业简称列表（顿号分隔）。"""
    return "、".join(dl.industry_names())


@tool
def market_daily(date: str) -> str:
    """查询指定交易日（YYYY-MM-DD）的全市场表现：平均/中位数涨跌、上涨/下跌家数、领涨领跌TOP5。"""
    df = dl.load_df()
    day = df[df['时间'].dt.date == _parse_date(date)]
    if day.empty:
        raise ValueError(f"日期 {date} 无数据，请先调用 data_overview 确认有效日期")
    up = int((day['涨跌幅(%)'] > 0).sum())
    down = int((day['涨跌幅(%)'] < 0).sum())
    top = day.nlargest(5, '涨跌幅(%)')
    bot = day.nsmallest(5, '涨跌幅(%)')
    return (
        f"{date}: 平均 {day['涨跌幅(%)'].mean():+.2f}%，中位数 {day['涨跌幅(%)'].median():+.2f}%，"
        f"上涨 {up} / 下跌 {down} 家\n"
        f"领涨TOP5: " + ", ".join(f"{r['简称']}({r['涨跌幅(%)']:+.2f}%)" for _, r in top.iterrows()) + "\n"
        f"领跌TOP5: " + ", ".join(f"{r['简称']}({r['涨跌幅(%)']:+.2f}%)" for _, r in bot.iterrows())
    )


@tool
def industry_quotes(industry: str, start_date: str, end_date: str) -> str:
    """查询某行业在 [start_date, end_date] 区间的行情（YYYY-MM-DD 格式）。
    返回区间涨跌幅、首末收盘价、区间最高/最低收盘、日均成交额、区间内换手率与估值变化。"""
    df = dl.load_df()
    name = dl.resolve_industry(industry)
    sub = _slice(df[df['简称'] == name], start_date, end_date)
    sub = sub.sort_values('时间')
    first_close = sub.iloc[0]['收盘价(元)']
    last_close = sub.iloc[-1]['收盘价(元)']
    pct = (last_close - first_close) / first_close * 100
    rows = []
    for _, r in sub.iterrows():
        rows.append(
            f"{r['时间'].date()}: 收盘 {_fmt(r['收盘价(元)'], 1)} 涨跌 {r['涨跌幅(%)']:+.2f}% "
            f"成交额 {_fmt(r['成交金额(万元)']/10000, 0)}亿 换手 {_fmt(r['换手率(%)'])}% "
            f"PE {_fmt(r['PE市盈率(TTM)'])} PB {_fmt(r['PB市净率(MRQ)(元)'])}")
    head = (
        f"【{name}】{start_date} ~ {end_date}: 区间涨跌 {pct:+.2f}%，"
        f"首收 {first_close:.1f} → 末收 {last_close:.1f}，"
        f"区间最高 {sub['收盘价(元)'].max():.1f} / 最低 {sub['收盘价(元)'].min():.1f}，"
        f"日均成交额 {sub['成交金额(万元)'].mean()/10000:.0f}亿\n")
    return head + "\n".join(rows)


@tool
def industry_rank(metric: str, start_date: str, end_date: str, top_n: int = 10) -> str:
    """按指标对全行业排名。metric 取: 涨跌幅(区间首末收盘价变动%) / 成交金额(日均) / 换手率(日均) / PE(最新) / PB(最新)。
    返回涨幅榜与跌幅榜各 top_n 名。"""
    df = dl.load_df()
    s, e = _parse_date(start_date), _parse_date(end_date)
    sub = df[(df['时间'].dt.date >= s) & (df['时间'].dt.date <= e)]
    if sub.empty:
        raise ValueError(f"日期区间 {start_date} ~ {end_date} 内无数据")
    groups = sub.groupby('简称')

    if metric == '涨跌幅':
        series = (groups['收盘价(元)'].last() - groups['收盘价(元)'].first()) / groups['收盘价(元)'].first() * 100
        series = series.rename('涨跌幅(%)')
    elif metric == '成交金额':
        series = groups['成交金额(万元)'].mean().rename('日均成交额(万元)')
    elif metric == '换手率':
        series = groups['换手率(%)'].mean().rename('日均换手率(%)')
    elif metric in ('PE', 'PB'):
        col = 'PE市盈率(TTM)' if metric == 'PE' else 'PB市净率(MRQ)(元)'
        series = groups[col].last().rename(metric)
    else:
        raise ValueError("metric 仅支持: 涨跌幅 / 成交金额 / 换手率 / PE / PB")

    series = series.sort_values(ascending=False)
    top = series.head(top_n)
    bot = series.tail(top_n).iloc[::-1]
    lines = [f"指标: {metric} | 区间: {start_date} ~ {end_date}",
             f"涨幅榜TOP{top_n}:"]
    lines += [f"  {i}. {k}: {v:.2f}{'%' if metric in ('涨跌幅', '换手率') else ''}" for i, (k, v) in enumerate(top.items(), 1)]
    lines.append(f"跌幅榜(末位)TOP{top_n}:")
    lines += [f"  {i}. {k}: {v:.2f}{'%' if metric in ('涨跌幅', '换手率') else ''}" for i, (k, v) in enumerate(bot.items(), 1)]
    return "\n".join(lines)


@tool
def valuation_lookup(industry: str, date: str = "") -> str:
    """查询某行业在指定日期（YYYY-MM-DD，缺省为最新交易日）的估值：PE(TTM)、PB、总市值、流通市值、换手率。"""
    df = dl.load_df()
    name = dl.resolve_industry(industry)
    d = df[df['简称'] == name]
    if date:
        d = d[d['时间'].dt.date == _parse_date(date)]
        if d.empty:
            raise ValueError(f"{name} 在 {date} 无数据")
    r = d.sort_values('时间').iloc[-1]
    return (
        f"【{name}】{r['时间'].date()}: PE(TTM) {_fmt(r['PE市盈率(TTM)'])}，"
        f"PB {_fmt(r['PB市净率(MRQ)(元)'])}，换手率 {_fmt(r['换手率(%)'])}%，"
        f"总市值 {_fmt(r['总市值(万元)']/10000, 0)}亿，流通市值 {_fmt(r['流通市值(万元)']/10000, 0)}亿"
    )


@tool
def market_trend(days: int = 20) -> str:
    """最近 N 个交易日（截止最新）的市场趋势：等权累计涨跌（几何连乘近似）、上涨/下跌天数、最大单日涨跌。"""
    df = dl.load_df()
    latest = df['时间'].max()
    start = df['时间'].unique()[-min(days, len(df['时间'].unique()))]
    sub = df[df['时间'] >= start]
    daily = sub.groupby('时间')['涨跌幅(%)'].mean()
    cum = (1 + daily / 100).prod() - 1
    return (
        f"最近 {len(daily)} 个交易日（{daily.index[0].date()} ~ {latest.date()}）:\n"
        f"等权累计涨跌 {cum*100:+.2f}%，上涨 {int((daily > 0).sum())} 天 / 下跌 {int((daily < 0).sum())} 天\n"
        f"最大单日涨 {daily.max():+.2f}%（{daily.idxmax().date()}），最大单日跌 {daily.min():+.2f}%（{daily.idxmin().date()}）"
    )


@tool
def write_report(content: str, filename: str = "行业指数分析报告_Agent.md") -> str:
    """将最终分析报告（完整 Markdown）写入 output/agent/ 目录。分析完成后必须调用本工具落盘。"""
    out_dir = C.AGENT_OUTPUT_DIR
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, filename)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(content)
    return f"报告已写入: {path}（{os.path.getsize(path)/1024:.1f} KB）"


TOOLS = [
    data_overview, list_industries, market_daily, industry_quotes,
    industry_rank, valuation_lookup, market_trend, write_report,
]
