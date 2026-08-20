# -*- coding: utf-8 -*-
"""
图表生成（核心层）：AI 报告生成后自动附加 3 张配套图表。
图表由代码按数据精确计算，AI 只写文字，两者互补。
"""
import os
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from . import config
from .data_loader import load_df


def _style(fig, height=420):
    """统一图表样式：白底、中文字体、紧凑边距"""
    fig.update_layout(
        font=dict(family=config.CHART_FONT, size=13),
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
    dates = sorted(df[config.DATE_COLUMN].unique())[-days:]
    sub = df[df[config.DATE_COLUMN].isin(dates)]
    daily = sub.groupby(config.DATE_COLUMN)['涨跌幅(%)'].mean()
    cum = ((1 + daily / 100).cumprod() - 1) * 100
    x = [str(d)[:10] for d in daily.index]

    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_bar(x=x, y=daily.values, name="行业平均涨跌(%)",
                marker_color="#5b8ff9", opacity=0.7)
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
    bot = pct.tail(top_n).sort_values()
    names = list(top.index) + list(bot.index)
    vals = list(top.values) + list(bot.values)
    colors = ['#e64545' if v > 0 else '#3aa35d' for v in vals]

    fig = go.Figure(go.Bar(x=vals, y=names, orientation='h',
                           marker_color=colors, text=[f"{v:+.1f}%" for v in vals],
                           textposition='outside'))
    fig.update_layout(
        title=f"全区间涨跌幅 TOP{top_n} / 跌幅 TOP{top_n}"
              f"（{df[config.DATE_COLUMN].min().date()} ~ {df[config.DATE_COLUMN].max().date()}）",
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
    """生成全部图表，返回 Markdown 图片章节（图片路径为相对 MD 的 charts/xxx.png）"""
    out_dir = out_dir or config.CHARTS_DIR
    os.makedirs(out_dir, exist_ok=True)

    charts = [
        ("市场走势", market_trend_chart()),
        ("行业涨跌榜", industry_rank_chart()),
        ("成交额Top10", turnover_chart()),
    ]
    lines = ["", "---", "", "## 📈 图表附录", "", "*以下图表由代码根据数据精确生成*", ""]
    for name, fig in charts:
        fig.write_image(os.path.join(out_dir, f"{name}.png"),
                        width=config.CHART_WIDTH, height=config.CHART_HEIGHT, scale=1)
        lines.append(f"![{name}](charts/{name}.png)")
        lines.append("")
    return "\n".join(lines)
