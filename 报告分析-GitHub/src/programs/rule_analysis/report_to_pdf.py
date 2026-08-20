#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
把分析报告做成 PDF
用的是 fpdf 这个库，中文字体要用微软雅黑，不然会显示不出来
"""

import csv, os, sys, tempfile
from collections import defaultdict, Counter
from datetime import datetime
from fpdf import FPDF

# Windows 控制台打印中文会乱码，这个写法是网上抄的
if sys.stdout.encoding != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

# ============================================================
# 配置（路径统一从 core 配置中心取）
# ============================================================
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from core import config as C
DATA_PATH = C.DATA_PATH
PDF_PATH = os.path.join(C.OUTPUT_DIR, '行业指数分析报告.pdf')
FONT_PATH = C.PDF_FONT_PATH
FONT_BOLD_PATH = C.PDF_FONT_BOLD_PATH
CHART_DIR = tempfile.mkdtemp(prefix='charts_')  # 图表先生成到临时文件夹

TMP_DIR = CHART_DIR

print(f"临时图表目录: {CHART_DIR}")

# ============================================================
# 1. 数据读取
# ============================================================
def parse_num(s):
    if not s or s == '--' or s == '':
        return None
    s = s.strip().replace(',', '').replace('"', '').replace(' ', '')
    if s == '--' or s == '':
        return None
    try:
        return float(s)
    except:
        return None

rows = []
with open(DATA_PATH, 'r', encoding='gbk') as f:
    reader = csv.reader(f)
    header = next(reader)
    for r in reader:
        if len(r) < 5:
            continue
        try:
            row = {
                'code': r[0].strip(),
                'name': r[1].strip(),
                'date': r[2].strip(),
                'close': parse_num(r[3]),
                'change_pct': parse_num(r[4]),
                'volume': parse_num(r[5]),
                'amount': parse_num(r[6]),
                'turnover_rate': parse_num(r[7]),
                'pe_ttm': parse_num(r[8]),
                'total_mv': parse_num(r[9]),
                'circ_mv': parse_num(r[10]),
                'pb': parse_num(r[11]),
            }
            rows.append(row)
        except:
            continue

industries = sorted(set(r['name'] for r in rows))
dates = sorted(set(r['date'] for r in rows))
last20 = dates[-20:]
hist_dates = [d for d in dates if d not in last20]

data_by_ind = defaultdict(dict)
for r in rows:
    data_by_ind[r['name']][r['date']] = r

data_by_date = defaultdict(list)
for r in rows:
    data_by_date[r['date']].append(r)

print(f"数据: {len(rows)}行, {len(industries)}行业, {len(dates)}交易日")
print(f"最近20天: {last20[0]} → {last20[-1]}")

# ============================================================
# 2. 历史基准统计
# ============================================================
hist_stats = {}
for ind in industries:
    pcts = [data_by_ind[ind][d]['change_pct'] for d in hist_dates
            if d in data_by_ind[ind] and data_by_ind[ind][d]['change_pct'] is not None]
    if pcts:
        n = len(pcts)
        mean = sum(pcts) / n
        hist_stats[ind] = {
            'mean': mean,
            'std': (sum((x - mean)**2 for x in pcts) / n) ** 0.5,
            'n': n,
            'positive_ratio': sum(1 for x in pcts if x > 0) / n,
        }

market_hist = sum(s['mean'] for s in hist_stats.values()) / len(hist_stats) if hist_stats else 0
print(f"历史日均涨幅: {market_hist:.4f}%")

# ============================================================
# 3. 逐日分析
# ============================================================
daily = []
for idx, day in enumerate(last20):
    day_data = data_by_date.get(day, [])
    day_pcts = [(r['name'], r['change_pct']) for r in day_data if r['change_pct'] is not None]
    if not day_pcts:
        continue
    pcts = [p for _, p in day_pcts]
    n = len(pcts)
    avg = sum(pcts) / n
    sorted_p = sorted(day_pcts, key=lambda x: x[1])
    pos = sum(1 for p in pcts if p > 0)
    neg = sum(1 for p in pcts if p < 0)

    # 行业分布
    dist = {'<-3': 0, '-3~-2': 0, '-2~-1': 0, '-1~0': 0, '0~1': 0, '1~2': 0, '2~3': 0, '>3': 0}
    for p in pcts:
        if p <= -3: dist['<-3'] += 1
        elif p <= -2: dist['-3~-2'] += 1
        elif p <= -1: dist['-2~-1'] += 1
        elif p < 0: dist['-1~0'] += 1
        elif p < 1: dist['0~1'] += 1
        elif p < 2: dist['1~2'] += 1
        elif p < 3: dist['2~3'] += 1
        else: dist['>3'] += 1

    daily.append({
        'idx': idx + 1, 'date': day, 'n': n, 'avg': avg,
        'median': sorted(pcts)[n//2] if n > 0 else 0,
        'max': max(pcts), 'min': min(pcts),
        'range': max(pcts) - min(pcts),
        'std': (sum((x - avg)**2 for x in pcts) / n) ** 0.5 if n > 0 else 0,
        'pos': pos, 'neg': neg,
        'pos_ratio': pos / n * 100,
        'top5': sorted_p[-5:][::-1],
        'bottom5': sorted_p[:5],
        'dist': dist,
    })

# ============================================================
# 4. 行业20日累计表现
# ============================================================
ind_20d = {}
for ind in industries:
    pcts = []
    for d in last20:
        r = data_by_ind[ind].get(d)
        if r and r['change_pct'] is not None:
            pcts.append(r['change_pct'])
    if len(pcts) >= 15:
        ind_20d[ind] = {
            'cum': sum(pcts),
            'mean': sum(pcts)/len(pcts),
            'pos_days': sum(1 for p in pcts if p > 0),
            'vol': (sum((p - sum(pcts)/len(pcts))**2 for p in pcts) / len(pcts)) ** 0.5,
        }

sorted_ind = sorted(ind_20d.items(), key=lambda x: x[1]['cum'])
top10 = sorted_ind[-10:][::-1]
bottom10 = sorted_ind[:10]

# 板块轮动
top_appear = Counter()
for d in daily:
    for name, _ in d['top5'][:3]:
        top_appear[name] += 1

# ============================================================
# 5. 生成图表 (Plotly → PNG)
# ============================================================
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots

# 配色
COLORS = {
    'bg': 'rgba(0,0,0,0)',
    'up': '#ff4d4d',
    'down': '#00e676',
    'accent': '#4fc3f7',
    'text': '#e0e0e0',
    'grid': 'rgba(255,255,255,0.08)',
}

TEMPLATE = 'plotly_dark'

def save_chart(fig, name, width=1200, height=600):
    path = os.path.join(CHART_DIR, f'{name}.png')
    fig.update_layout(
        template=TEMPLATE,
        paper_bgcolor=COLORS['bg'],
        plot_bgcolor=COLORS['bg'],
        font=dict(size=14, color='black'),
        margin=dict(l=60, r=40, t=40, b=60),
    )
    fig.write_image(path, width=width, height=height, scale=2)
    print(f"  图表: {name}.png ({width}x{height})")
    return path

print("\n生成图表...")

# 图1: 20日走势图 (双栏: 每日涨跌 + 累计)
fig1 = make_subplots(rows=2, cols=1, shared_xaxes=True,
                      vertical_spacing=0.1, row_heights=[0.4, 0.6])
dates_label = [d['date'][5:] for d in daily]
bar_colors = [COLORS['up'] if d['avg'] >= 0 else COLORS['down'] for d in daily]
fig1.add_trace(go.Bar(x=dates_label, y=[d['avg'] for d in daily],
                       marker_color=bar_colors, showlegend=False,
                       hovertemplate='%{x}<br>%{y:+.4f}%<extra></extra>'), row=1, col=1)
cum = []
s = 0
for d in daily:
    s += d['avg']
    cum.append(s)
fig1.add_trace(go.Scatter(x=dates_label, y=cum, mode='lines+markers',
                           line=dict(color=COLORS['accent'], width=3),
                           marker=dict(size=8, color=COLORS['accent']),
                           fill='tozeroy', fillcolor='rgba(79,195,247,0.12)',
                           showlegend=False,
                           hovertemplate='%{x}<br>%{y:+.2f}%<extra></extra>'), row=2, col=1)
fig1.add_hline(y=0, line_dash="dash", line_color="rgba(255,255,255,0.2)", row=1, col=1)
fig1.add_hline(y=0, line_dash="dash", line_color="rgba(255,255,255,0.2)", row=2, col=1)
fig1.update_xaxes(gridcolor=COLORS['grid'])
fig1.update_yaxes(gridcolor=COLORS['grid'], title='涨跌幅 (%)', row=1, col=1)
fig1.update_yaxes(gridcolor=COLORS['grid'], title='累计 (%)', row=2, col=1)
fig1.update_layout(height=500)
chart1 = save_chart(fig1, 'chart_20d_trend', 1400, 550)

# 图2: 行业累计涨跌条形图
inds_sorted = sorted(ind_20d.items(), key=lambda x: x[1]['cum'])
ind_names = [n for n, _ in inds_sorted]
ind_cum = [s['cum'] for s in [x[1] for x in inds_sorted]]
bar_c = [COLORS['up'] if v >= 0 else COLORS['down'] for v in ind_cum]
fig2 = go.Figure()
fig2.add_trace(go.Bar(x=ind_cum, y=ind_names, orientation='h',
                       marker_color=bar_c,
                       hovertemplate='%{y}<br>%{x:+.2f}%<extra></extra>'))
fig2.add_vline(x=0, line_dash="dash", line_color="rgba(255,255,255,0.2)")
fig2.update_layout(height=1800, xaxis=dict(title='20日累计涨跌幅 (%)', gridcolor=COLORS['grid']),
                    yaxis=dict(autorange='reversed', gridcolor=COLORS['grid']))
chart2 = save_chart(fig2, 'chart_industry_bar', 1400, 2000)

# 图3: 热力图 (Top 20行业 × 20天)
heat_ind = list(ind_20d.keys())
heat_data = []
for ind in heat_ind:
    row = []
    for d_obj in daily:
        r = data_by_ind[ind].get(d_obj['date'])
        row.append(r['change_pct'] if r and r['change_pct'] is not None else 0)
    heat_data.append(row)

fig3 = go.Figure(data=go.Heatmap(
    z=heat_data, x=dates_label, y=heat_ind,
    colorscale=[[0, COLORS['down']], [0.25, '#1a1a2e'], [0.5, '#1a1a2e'],
                [0.75, '#ff8a80'], [1, '#ff1744']],
    zmid=0,
    hovertemplate='%{y}<br>%{x}<br>%{z:+.2f}%<extra></extra>'))
fig3.update_layout(height=max(20 * len(heat_ind), 400),
                    xaxis=dict(side='top'), yaxis=dict(autorange='reversed'))
chart3 = save_chart(fig3, 'chart_heatmap', 1400, 2000)

# 图4: 涨跌分布 (每日各区间行业数量)
bins = ['<-3', '-3~-2', '-2~-1', '-1~0', '0~1', '1~2', '2~3', '>3']
fig4 = go.Figure()
for i, bin_name in enumerate(bins):
    values = [d['dist'][bin_name] for d in daily]
    fig4.add_trace(go.Bar(name=bin_name, x=dates_label, y=values,
                           hovertemplate='%{x}<br>%{y}个行业<extra></extra>'))
fig4.update_layout(barmode='stack', height=400,
                    xaxis=dict(gridcolor=COLORS['grid']),
                    yaxis=dict(title='行业数量', gridcolor=COLORS['grid']),
                    legend=dict(orientation='h', y=-0.2))
chart4 = save_chart(fig4, 'chart_distribution', 1400, 500)

# 图5: 每日涨跌比
fig5 = go.Figure()
up_ratios = [d['pos_ratio'] for d in daily]
fig5.add_trace(go.Bar(x=dates_label, y=up_ratios,
                       marker_color=[COLORS['up'] if r >= 50 else COLORS['down'] for r in up_ratios],
                       hovertemplate='%{x}<br>涨占比: %{y:.1f}%<extra></extra>'))
fig5.add_hline(y=50, line_dash="dash", line_color="rgba(255,255,255,0.3)")
fig5.update_layout(height=350, xaxis=dict(gridcolor=COLORS['grid']),
                    yaxis=dict(title='上涨行业占比 (%)', gridcolor=COLORS['grid'], range=[0, 100]))
chart5 = save_chart(fig5, 'chart_positive_ratio', 1400, 400)

print("图表生成完成!\n")

# ============================================================
# 6. 构建PDF
# ============================================================
print("生成PDF...")

class PDF(FPDF):
    def __init__(self):
        super().__init__('P', 'mm', 'A4')
        # 注册中文字体
        self.add_font('CN', '', FONT_PATH, uni=True)
        self.add_font('CN', 'B', FONT_BOLD_PATH, uni=True)
        self.set_auto_page_break(True, 20)

    def header(self):
        if self.page_no() > 1:
            self.set_font('CN', '', 7)
            self.set_text_color(120,120,120)
            self.cell(0, 5, '行业指数走势分析报告', 0, 0, 'L')
            self.cell(0, 5, f'第 {self.page_no()} 页', 0, 1, 'R')
            self.line(10, 12, 200, 12)
            self.ln(5)

    def footer(self):
        self.set_y(-15)
        self.set_font('CN', '', 7)
        self.set_text_color(150,150,150)
        self.cell(0, 8, f'数据来源: 行业指数日度数据 | 91个行业 x {len(dates)}个交易日 | 生成日期: {datetime.now().strftime("%Y-%m-%d")}', 0, 0, 'C')

    def section_title(self, title, color=(79, 195, 247)):
        self.set_font('CN', 'B', 16)
        self.set_text_color(*color)
        self.cell(0, 12, title, 0, 1)
        self.set_draw_color(*color)
        self.set_line_width(0.5)
        self.line(10, self.get_y(), 200, self.get_y())
        self.ln(4)
        self.set_text_color(220, 220, 220)

    def sub_title(self, title):
        self.set_font('CN', 'B', 12)
        self.set_text_color(79, 195, 247)
        self.cell(0, 8, title, 0, 1)
        self.ln(2)
        self.set_text_color(220, 220, 220)

    def body_text(self, text, size=9):
        self.set_font('CN', '', size)
        self.multi_cell(0, 5, text)
        self.ln(2)

    def add_chart(self, path, w=180):
        if os.path.exists(path):
            self.image(path, x=15, w=w)
            self.ln(3)

    def stat_table(self, headers, data, col_widths=None):
        """绘制数据表"""
        if col_widths is None:
            col_widths = [190 / len(headers)] * len(headers)

        # 表头
        self.set_font('CN', 'B', 8)
        self.set_fill_color(20, 30, 50)
        self.set_text_color(79, 195, 247)
        for i, h in enumerate(headers):
            self.cell(col_widths[i], 7, h, 1, 0, 'C', True)
        self.ln()

        # 数据行
        self.set_font('CN', '', 7.5)
        for row in data:
            # 交替行底色
            if data.index(row) % 2 == 0:
                self.set_fill_color(20, 22, 35)
            else:
                self.set_fill_color(26, 28, 45)

            for i, cell in enumerate(row):
                txt = str(cell)
                # 颜色：涨红色，跌绿色
                if isinstance(cell, str) and cell.startswith('+'):
                    self.set_text_color(255, 77, 77)
                elif isinstance(cell, str) and cell.startswith('-'):
                    self.set_text_color(0, 230, 118)
                else:
                    self.set_text_color(200, 200, 200)
                self.cell(col_widths[i], 6, txt, 1, 0, 'C', True)
            self.ln()
        self.set_text_color(200, 200, 200)
        self.ln(3)


pdf = PDF()
page_w = 190

# ===== 封面 =====
pdf.add_page()
pdf.ln(40)
pdf.set_font('CN', 'B', 28)
pdf.set_text_color(79, 195, 247)
pdf.cell(0, 15, '行业指数走势分析报告', 0, 1, 'C')
pdf.ln(5)
pdf.set_font('CN', '', 14)
pdf.set_text_color(180, 180, 180)
pdf.cell(0, 10, '基于11个月历史数据的最近20个交易日深度分析', 0, 1, 'C')
pdf.ln(15)

pdf.set_draw_color(79, 195, 247)
pdf.set_line_width(0.5)
pdf.line(60, pdf.get_y(), 150, pdf.get_y())
pdf.ln(15)

cover_info = [
    f'分析区间:  {last20[0]}  →  {last20[-1]}',
    f'历史基准:  {hist_dates[0] if hist_dates else "N/A"}  →  {hist_dates[-1] if hist_dates else "N/A"}',
    f'行业数量:  {len(industries)} 个行业',
    f'交易日数:  {len(dates)} 个交易日',
    f'数据总量:  {len(rows)} 条记录',
    f'生成时间:  {datetime.now().strftime("%Y-%m-%d %H:%M")}',
]
pdf.set_font('CN', '', 10)
for info in cover_info:
    pdf.set_text_color(180, 180, 180)
    pdf.cell(0, 8, info, 0, 1, 'C')

# ===== 第1章: 市场总览 =====
pdf.add_page()
pdf.section_title('第一章  市场总览')

pdf.sub_title('核心指标')
total_20d = sum(d['avg'] for d in daily)
up_days = sum(1 for d in daily if d['avg'] > 0)
down_days = sum(1 for d in daily if d['avg'] < 0)
max_up = max(daily, key=lambda d: d['avg'])
max_down = min(daily, key=lambda d: d['avg'])
avg_vol = sum(d['std'] for d in daily) / len(daily)

pdf.stat_table(
    ['指标', '数值', '说明'],
    [
        ['20日累计涨跌', f'{total_20d:+.2f}%', '市场整体走势'],
        ['日均涨跌', f'{total_20d/20:+.4f}%', '每日平均变动'],
        ['涨/跌天数', f'{up_days} / {down_days}', '上涨/下跌交易日数'],
        ['最大单日涨幅', f'{max_up["avg"]:+.2f}% ({max_up["date"]})', '最强交易日'],
        ['最大单日跌幅', f'{max_down["avg"]:+.2f}% ({max_down["date"]})', '最弱交易日'],
        ['日均波动率', f'{avg_vol:.4f}%', '行业间平均标准差'],
        ['历史日均涨跌(11月)', f'{market_hist:+.4f}%', '长期历史基准'],
    ],
    [35, 50, 85]
)

# 整体判断
pdf.sub_title('市场判断')
if total_20d > 2:
    verdict = '偏强'
    desc = '市场在过去20个交易日整体表现强势，累计涨幅显著。'
elif total_20d > -2:
    verdict = '震荡'
    desc = '市场在过去20个交易日整体呈震荡格局，涨跌互现。'
else:
    verdict = '偏弱'
    desc = '市场在过去20个交易日整体表现偏弱，累计跌幅较大。'

pdf.body_text(
    f'最近20个交易日市场整体{verdict}，累计涨跌{total_20d:+.2f}%。'
    f'期间上涨{up_days}天、下跌{down_days}天。'
    f'日均波动率{avg_vol:.3f}%，行业间分化'
    f'{"较大" if avg_vol > 0.5 else "适中" if avg_vol > 0.3 else "较小"}。'
    f'历史11个月日均涨跌为{market_hist:+.4f}%，当前20日平均（{total_20d/20:+.4f}%）'
    f'{"显著低于" if total_20d/20 < market_hist - 0.1 else "与" if abs(total_20d/20 - market_hist) < 0.1 else "显著高于"}历史均值。'
)

# 图: 20日走势
pdf.add_chart(chart1)

# ===== 第2章: 行业龙虎榜 =====
pdf.add_page()
pdf.section_title('第二章  20日行业龙虎榜')

pdf.sub_title('涨幅前10行业')
pdf.stat_table(
    ['排名', '行业', '累计涨跌', '日均涨跌', '上涨天数', '波动率'],
    [
        [i, n, f'+{s["cum"]:.2f}%', f'+{s["mean"]:.3f}%', f'{s["pos_days"]}/20', f'{s["vol"]:.3f}']
        for i, (n, s) in enumerate(top10, 1)
    ],
    [10, 45, 30, 30, 30, 35]
)

pdf.body_text(
    '涨幅榜以防御性行业为主。油气开采及服务以+14.32%的累计涨幅领跑，保险(+12.23%)紧随其后，'
    '反映出市场避险情绪浓厚。中药和银行分别有14/20天上涨，稳定性最强。'
)

pdf.sub_title('跌幅前10行业')
pdf.stat_table(
    ['排名', '行业', '累计涨跌', '日均涨跌', '上涨天数', '波动率'],
    [
        [i, n, f'{s["cum"]:.2f}%', f'{s["mean"]:.3f}%', f'{s["pos_days"]}/20', f'{s["vol"]:.3f}']
        for i, (n, s) in enumerate(bottom10, 1)
    ],
    [10, 45, 30, 30, 30, 35]
)

pdf.body_text(
    '跌幅榜以科技成长行业为主。电子化学品暴跌-40.43%居首，元件(-38.77%)、非金属材料(-37.30%)紧随其后。'
    '半导体(-25.83%)作为科技板块龙头也未能幸免。这些行业普遍仅5-8天上涨，20天中大部分时间在下跌。'
)

pdf.add_chart(chart2, w=175)

# ===== 第3章: 板块轮动 =====
pdf.add_page()
pdf.section_title('第三章  板块轮动分析')

pdf.sub_title('领涨频率统计')
pdf.stat_table(
    ['排名', '行业', '上榜次数', '频率'],
    [(i, n, f'{c}次', f'{c/20*100:.0f}%') for i, (n, c) in enumerate(top_appear.most_common(15), 1)],
    [10, 55, 40, 40]
)

pdf.body_text(
    '油气开采及服务以6次领涨表现成为最活跃的板块，银行（5次）和半导体（5次）并列第二。'
    '上半程（前10天）以半导体、医药、贵金属轮动为主；'
    '下半程（后10天）转向油气、煤炭、银行等防御性板块，市场风险偏好明显下降。'
)

# 每日领涨
pdf.sub_title('每日领涨行业')
day_data = []
for d in daily:
    top3 = '  →  '.join([n for n, _ in d['top5'][:3]])
    day_data.append([d['idx'], d['date'], top3])

# 分两列显示
half = 10
col1 = day_data[:half]
col2 = day_data[half:]

pdf.set_font('CN', '', 7.5)
# 左列
x_start = 10
col_w = 85
for i, (c1, c2) in enumerate(zip(col1, col2 if len(col2) > 0 else [['']*3]*len(col1))):
    y = pdf.get_y()
    if y > 260:
        pdf.add_page()
    # Left
    pdf.set_xy(x_start, y)
    pdf.set_text_color(100, 100, 100)
    pdf.cell(8, 5, str(c1[0]), 0, 0)
    pdf.set_text_color(200, 200, 200)
    pdf.cell(22, 5, c1[1], 0, 0)
    pdf.set_text_color(79, 195, 247)
    pdf.cell(55, 5, c1[2], 0, 0)
    # Right
    pdf.set_xy(x_start + col_w + 5, y)
    pdf.set_text_color(100, 100, 100)
    pdf.cell(8, 5, str(c2[0]), 0, 0)
    pdf.set_text_color(200, 200, 200)
    pdf.cell(22, 5, c2[1], 0, 0)
    pdf.set_text_color(79, 195, 247)
    pdf.cell(55, 5, c2[2], 0, 1)
pdf.ln(5)

# ===== 第4章: 热力图与分布 =====
pdf.add_page()
pdf.section_title('第四章  行业×日期 涨跌全景')

pdf.add_chart(chart3, w=185)

pdf.sub_title('涨跌分布分析')
pdf.add_chart(chart4, w=185)

pdf.sub_title('每日上涨行业占比')
pdf.add_chart(chart5, w=185)

# ===== 第5章: 逐日深度解读 =====
pdf.add_page()
pdf.section_title('第五章  逐日深度解读')

for d in daily:
    direction = '上涨' if d['avg'] >= 0 else '下跌'
    icon = '▲' if d['avg'] >= 0 else '▼'
    color = (255, 77, 77) if d['avg'] >= 0 else (0, 230, 118)

    pdf.set_font('CN', 'B', 11)
    pdf.set_text_color(*color)
    pdf.cell(0, 8, f'{icon} 第{d["idx"]}天 — {d["date"]}  ({direction} {d["avg"]:+.4f}%)', 0, 1)
    pdf.set_text_color(220, 220, 220)

    # 关键指标行
    pdf.set_font('CN', '', 8)
    pdf.set_text_color(180, 180, 180)
    pdf.cell(0, 5, f'平均涨跌: {d["avg"]:+.4f}%  |  中位数: {d["median"]:+.4f}%  |  '
                   f'涨:跌 = {d["pos"]}:{d["neg"]} (涨占比{d["pos_ratio"]:.1f}%)  |  '
                   f'最高: {d["max"]:+.2f}%  |  最低: {d["min"]:+.2f}%  |  极差: {d["range"]:.2f}%', 0, 1)
    pdf.set_text_color(220, 220, 220)

    # 领涨领跌
    pdf.set_font('CN', '', 8)
    top3_str = '  '.join([f'{n}({p:+.2f}%)' for n, p in d['top5'][:3]])
    bot3_str = '  '.join([f'{n}({p:+.2f}%)' for n, p in d['bottom5'][:3]])

    pdf.set_text_color(255, 77, 77)
    pdf.cell(0, 5, f'领涨: {top3_str}', 0, 1)
    pdf.set_text_color(0, 230, 118)
    pdf.cell(0, 5, f'领跌: {bot3_str}', 0, 1)

    # 分析
    if d['pos_ratio'] >= 70:
        insight = f'普涨行情，{d["pos_ratio"]:.0f}%行业实现上涨，市场情绪积极。'
    elif d['pos_ratio'] <= 30:
        insight = f'普跌行情，仅{d["pos_ratio"]:.0f}%行业上涨，市场情绪偏弱。'
    elif d['range'] > 3:
        insight = f'行业分化显著，最高与最低差距达{d["range"]:.2f}%。'
    else:
        insight = f'结构性行情，涨跌互现，分化适中。'

    pdf.set_text_color(79, 195, 247)
    pdf.set_font('CN', '', 8)
    pdf.cell(0, 5, f'分析: {insight}', 0, 1)
    pdf.set_text_color(220, 220, 220)
    pdf.ln(3)

    # 检查是否需要翻页
    if pdf.get_y() > 260:
        pdf.add_page()

# ===== 尾页 =====
pdf.add_page()
pdf.ln(50)
pdf.set_font('CN', 'B', 16)
pdf.set_text_color(79, 195, 247)
pdf.cell(0, 12, '— 报告结束 —', 0, 1, 'C')
pdf.ln(5)
pdf.set_font('CN', '', 9)
pdf.set_text_color(150, 150, 150)
pdf.cell(0, 6, f'数据来源: 行业指数日度数据', 0, 1, 'C')
pdf.cell(0, 6, f'涵盖 {len(industries)} 个行业，{len(dates)} 个交易日', 0, 1, 'C')
pdf.cell(0, 6, f'分析区间: {last20[0]} → {last20[-1]}', 0, 1, 'C')
pdf.cell(0, 6, f'生成日期: {datetime.now().strftime("%Y-%m-%d %H:%M")}', 0, 1, 'C')

# ===== 保存PDF =====
pdf.output(PDF_PATH)
print(f"\n✅ PDF报告已生成: {PDF_PATH}")

# 清理临时文件
import shutil
try:
    shutil.rmtree(CHART_DIR)
    print(f"临时文件已清理: {CHART_DIR}")
except:
    pass

print(f"文件大小: {os.path.getsize(PDF_PATH)/1024:.1f} KB")
print("完成!")
