# -*- coding: utf-8 -*-
"""
自动生成报告配套图表（plotly → PNG）
AI 负责写分析文字，图表由代码精确计算生成，保证数据不出错。
生成的图会以图片形式插进 Markdown 报告，转 PDF 时也能带上。
"""
import os
import sys

# 保证能 import agent.data_loader（入口脚本已加，这里再保险一下）
SRC_DIR = os.path.dirname(os.path.abspath(__file__))
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

import plotly.graph_objects as go
from plotly.subplots import make_subplots

from agent.data_loader import load_df

# plotly 导出 PNG 时的中文字体（Windows 雅黑）
FONT_FAMILY = "Microsoft YaHei"
CHART_DIR = None  # 由 generate_all_charts 设置


def _style(fig, height=420):
    """统一图表样式：白色底、中文、紧凑边距"""
    fig.update_layout(
        font=dict(family=FONT_FAMILY, size=13),
        paper_bgcolor="white",
        plot_bgcolor="white",
        margin=dict(l=40, r=40, t=50, b=40),
        height=height,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
    )
    return fig


def market_trend_chart(days=20):
    """最近 N 日市场走势：行业平均涨跌柱状 + 等权累计涨跌线（双轴）"""
    df = load_df()
    dates = sorted(df['时间'].unique())[-days:]
    sub = df[df['时间'].isin(dates)]
    daily = sub.groupby('时间')['涨跌幅(%)'].mean()
    cum = ((1 + daily / 100).cumprod() - 1) * 100
    x = [str(d)[:10] for d in daily.index]

    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_bar(x=x, y=daily.values, name="行业平均涨跌(%)",
                marker_color="#d9534f" if False else "#5b8ff9", opacity=0.7)
    fig.add_scatter(x=x, y=cum.values, name="等权累计涨跌(%)",
                    line=dict(color="#e6a23c", width=2.5), secondary_y=True)
    fig.update_yaxes(title_text="单日平均涨跌 (%)", secondary_y=False)
    fig.update_yaxes(title_text="累计涨跌 (%)", secondary_y=True)
    fig.update_layout(title=f"近 {len(daily)} 个交易日市场走势（行业等权）")
    return _style(fig)


def industry_rank_chart(top_n=10):
    """全区间涨跌幅：涨幅前 N + 跌幅前 N 横向条形（红涨绿跌）"""
    df = load_df()
    g = df.groupby('简称')
    pct = (g['收盘价(元)'].last() - g['收盘价(元)'].first()) / g['收盘价(元)'].first() * 100
    pct = pct.sort_values(ascending=False)
    top = pct.head(top_n)
    bot = pct.tail(top_n).sort_values()  # 跌幅从最跌到次跌
    names = list(top.index) + list(bot.index)
    vals = list(top.values) + list(bot.values)
    colors = ['#e64545' if v > 0 else '#3aa35d' for v in vals]  # 红涨绿跌

    fig = go.Figure(go.Bar(x=vals, y=names, orientation='h',
                           marker_color=colors, text=[f"{v:+.1f}%" for v in vals],
                           textposition='outside'))
    fig.update_layout(title=f"全区间涨跌幅 TOP{top_n} / 跌幅 TOP{top_n}（{df['时间'].min().date()} ~ {df['时间'].max().date()}）",
                      xaxis_title="涨跌幅 (%)", height=560,
                      xaxis=dict(range=[vals[-1] - 15, vals[0] + 15]))
    return _style(fig)


def turnover_chart(top_n=10):
    """日均成交额 TOP N 横向条形"""
    df = load_df()
    amt = df.groupby('简称')['成交金额(万元)'].mean().sort_values(ascending=False).head(top_n)
    fig = go.Figure(go.Bar(x=[v / 10000 for v in amt.values], y=list(amt.index),
                           orientation='h', marker_color='#5b8ff9',
                           text=[f"{v/10000:.0f}亿" for v in amt.values], textposition='outside'))
    fig.update_layout(title=f"日均成交额 TOP{top_n}", xaxis_title="日均成交额 (亿元)",
                      height=460, xaxis=dict(range=[0, amt.iloc[0] / 10000 * 1.15]))
    return _style(fig)


def generate_all_charts(out_dir=None):
    """生成全部图表到 out_dir（默认 output/agent/charts/），返回 Markdown 图片章节"""
    global CHART_DIR
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    out_dir = out_dir or os.path.join(base_dir, 'output', 'agent', 'charts')
    os.makedirs(out_dir, exist_ok=True)
    CHART_DIR = out_dir

    charts = [
        ("市场走势", market_trend_chart()),
        ("行业涨跌榜", industry_rank_chart()),
        ("成交额Top10", turnover_chart()),
    ]
    lines = ["", "---", "", "## 📈 图表附录", "",
             "*以下图表由代码根据数据精确生成*", ""]
    for name, fig in charts:
        fname = f"{name}.png"
        fig.write_image(os.path.join(out_dir, fname), scale=2)
        lines.append(f"![{name}](charts/{fname})")
        lines.append("")
    return "\n".join(lines)
