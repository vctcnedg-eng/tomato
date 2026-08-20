#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
行业指数数据分析 —— 看最近 20 天每个行业涨得怎么样
会把分析结果做成一个带图表的网页报告和一个摘要
"""
import csv, os, sys
from collections import defaultdict, Counter
from datetime import datetime

# Windows 上控制台打印中文会乱码，网上搜到的解决办法
if sys.stdout.encoding != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

# ============================================================
# 1. 读取数据
# ============================================================
# 路径统一从 core 配置中心取（参数集中管理）
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from core import config as C
DATA_PATH = C.DATA_PATH

def parse_num(s):
    """把字符串转成数字。数据里的数字带逗号，还有 "--" 表示没有数据，都要处理"""
    if not s or s == '--' or s == '':
        return None
    s = s.strip().replace(',', '').replace('"', '').replace(' ', '')
    if s == '--' or s == '':
        return None
    try:
        return float(s)
    except:
        return None

print("=" * 60)
print("行业指数日度数据分析")
print("=" * 60)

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
                'pe_index': r[12].strip() if len(r) > 12 else '',
            }
            rows.append(row)
        except:
            continue

print(f"\n读取数据行数: {len(rows)}")

# 行业列表（过滤空名称，避免把 CSV 尾部空行误计为行业）
industries = sorted(set(r['name'] for r in rows if r['name']))
print(f"行业数量: {len(industries)}")

# 日期列表
dates = sorted(set(r['date'] for r in rows))
print(f"交易日数量: {len(dates)}")
print(f"日期范围: {dates[0]} → {dates[-1]}")

# 最近20天
last20 = dates[-20:]
print(f"\n最近20个交易日:")
for i, d in enumerate(last20, 1):
    print(f"  {i:2d}. {d}")

# ============================================================
# 2. 构建数据结构
# ============================================================
# industry -> date -> data
data_by_ind = defaultdict(dict)
for r in rows:
    data_by_ind[r['name']][r['date']] = r

# date -> list of all industry data
data_by_date = defaultdict(list)
for r in rows:
    data_by_date[r['date']].append(r)

# ============================================================
# 3. 历史基准统计 (11个月)
# ============================================================
print("\n\n计算历史基准统计...")
hist_dates = [d for d in dates if d not in last20]  # 11个月 ≈ 245天

hist_stats = {}
for ind in industries:
    pcts = [data_by_ind[ind][d]['change_pct'] for d in hist_dates
            if d in data_by_ind[ind] and data_by_ind[ind][d]['change_pct'] is not None]
    closes = [data_by_ind[ind][d]['close'] for d in hist_dates
              if d in data_by_ind[ind] and data_by_ind[ind][d]['close'] is not None]

    if pcts:
        pcts_sorted = sorted(pcts)
        n = len(pcts_sorted)
        hist_stats[ind] = {
            'mean': sum(pcts) / n,
            'std': (sum((x - sum(pcts)/n)**2 for x in pcts) / n) ** 0.5,
            'min': pcts_sorted[0],
            'max': pcts_sorted[-1],
            'median': pcts_sorted[n//2],
            'p25': pcts_sorted[int(n*0.25)],
            'p75': pcts_sorted[int(n*0.75)],
            'p5': pcts_sorted[int(n*0.05)],
            'p95': pcts_sorted[int(n*0.95)],
            'positive_ratio': sum(1 for x in pcts if x > 0) / n,
            'avg_close': sum(closes) / len(closes) if closes else None,
            'n': n,
        }

# 市场整体历史统计 (所有行业平均)
all_hist_pcts = []
for ind in industries:
    if ind in hist_stats:
        all_hist_pcts.append(hist_stats[ind]['mean'])

market_hist_mean = sum(all_hist_pcts) / len(all_hist_pcts)
print(f"市场历史日均涨幅: {market_hist_mean:.4f}%")
print(f"行业数量: {len(industries)}")

# ============================================================
# 4. 逐日分析 — 最近20天
# ============================================================
print("\n\n" + "=" * 60)
print("最近20个交易日逐日分析")
print("=" * 60)

daily_analysis = []
for day_idx, day in enumerate(last20):
    day_data = data_by_date.get(day, [])
    if not day_data:
        continue

    # 当日所有行业的涨跌幅
    day_pcts = [(r['name'], r['change_pct']) for r in day_data
                if r['change_pct'] is not None]

    if not day_pcts:
        continue

    pcts_only = [p for _, p in day_pcts]
    n_inds = len(pcts_only)

    # 基础统计
    avg_pct = sum(pcts_only) / n_inds
    pos_count = sum(1 for p in pcts_only if p > 0)
    neg_count = sum(1 for p in pcts_only if p < 0)
    zero_count = sum(1 for p in pcts_only if p == 0)

    # 排序
    sorted_pcts = sorted(day_pcts, key=lambda x: x[1])
    top5 = sorted_pcts[-5:][::-1]  # 涨幅前5
    bottom5 = sorted_pcts[:5]      # 跌幅前5

    # 与历史比较
    above_hist = 0
    for name, pct in day_pcts:
        if name in hist_stats and hist_stats[name]['std'] > 0:
            z = (pct - hist_stats[name]['mean']) / hist_stats[name]['std']
            if abs(z) > 2:
                above_hist += 1

    # 行业涨跌分布
    buckets = [(-999, -3), (-3, -2), (-2, -1), (-1, 0), (0, 1), (1, 2), (2, 3), (3, 999)]
    dist = []
    for lo, hi in buckets:
        cnt = sum(1 for p in pcts_only if lo < p <= hi)
        dist.append({'range': f'{lo}%~{hi}%', 'count': cnt, 'pct': cnt/n_inds*100})

    # 成交额统计
    amounts = [r['amount'] for r in day_data if r['amount'] is not None]
    avg_amount = sum(amounts) / len(amounts) if amounts else 0
    total_amount = sum(amounts) if amounts else 0

    # 成交量统计
    volumes = [r['volume'] for r in day_data if r['volume'] is not None]
    avg_volume = sum(volumes) / len(volumes) if volumes else 0

    analysis = {
        'date': day,
        'day_index': day_idx + 1,
        'n_industries': n_inds,
        'avg_change': avg_pct,
        'median_change': sorted(pcts_only)[n_inds//2] if n_inds > 0 else 0,
        'max_change': max(pcts_only),
        'min_change': min(pcts_only),
        'range': max(pcts_only) - min(pcts_only),
        'std': (sum((x - avg_pct)**2 for x in pcts_only) / n_inds) ** 0.5,
        'positive_count': pos_count,
        'negative_count': neg_count,
        'zero_count': zero_count,
        'positive_ratio': pos_count / n_inds * 100,
        'anomaly_count': above_hist,
        'top5': top5,
        'bottom5': bottom5,
        'distribution': dist,
        'avg_amount': avg_amount,
        'total_amount': total_amount,
        'avg_volume': avg_volume,
        'total_volume': sum(volumes) if volumes else 0,
        'hist_comparison': avg_pct - market_hist_mean,
    }
    daily_analysis.append(analysis)

    # 打印摘要
    print(f"\n--- {day} (第{day_idx+1}天) ---")
    print(f"  行业数量: {n_inds}")
    print(f"  平均涨跌: {avg_pct:+.4f}%")
    print(f"  中位数:   {analysis['median_change']:+.4f}%")
    print(f"  涨:跌:平 = {pos_count}:{neg_count}:{zero_count}  (涨占比{analysis['positive_ratio']:.1f}%)")
    print(f"  最高: {analysis['max_change']:+.4f}% | 最低: {analysis['min_change']:+.4f}%")
    print(f"  异常波动行业: {above_hist}")
    print(f"  涨幅前5: {[f'{n}({p:+.2f}%)' for n,p in top5]}")
    print(f"  跌幅前5: {[f'{n}({p:+.2f}%)' for n,p in bottom5]}")

# ============================================================
# 5. 20天整体趋势分析
# ============================================================
print("\n\n" + "=" * 60)
print("20天整体趋势分析")
print("=" * 60)

# 20天市场走势
market_trend = [d['avg_change'] for d in daily_analysis]
cumulative = []
s = 0
for v in market_trend:
    s += v
    cumulative.append(s)

print(f"20天累计涨跌幅: {sum(market_trend):+.4f}%")
print(f"20天日均涨跌:   {sum(market_trend)/len(market_trend):+.4f}%")
print(f"上涨天数: {sum(1 for v in market_trend if v > 0)}/{len(market_trend)}")
print(f"最大单日涨幅: {max(market_trend):+.4f}%")
print(f"最大单日跌幅: {min(market_trend):+.4f}%")

# 各行业20天累计表现
ind_20d_perf = {}
for ind in industries:
    pcts_20d = []
    for d in last20:
        r = data_by_ind[ind].get(d)
        if r and r['change_pct'] is not None:
            pcts_20d.append(r['change_pct'])
    if len(pcts_20d) >= 15:  # 至少有15天数据
        ind_20d_perf[ind] = {
            'cumulative': sum(pcts_20d),
            'mean': sum(pcts_20d)/len(pcts_20d),
            'positive_days': sum(1 for p in pcts_20d if p > 0),
            'volatility': (sum((p - sum(pcts_20d)/len(pcts_20d))**2 for p in pcts_20d) / len(pcts_20d)) ** 0.5,
            'max_daily': max(pcts_20d),
            'min_daily': min(pcts_20d),
        }

# 20天最强/最弱行业
sorted_20d = sorted(ind_20d_perf.items(), key=lambda x: x[1]['cumulative'])
print(f"\n20天累计涨幅前10行业:")
for name, stats in sorted_20d[-10:][::-1]:
    print(f"  {name}: {stats['cumulative']:+.2f}% (上涨{stats['positive_days']}/{len(last20)}天)")

print(f"\n20天累计跌幅前10行业:")
for name, stats in sorted_20d[:10]:
    print(f"  {name}: {stats['cumulative']:+.2f}% (上涨{stats['positive_days']}/{len(last20)}天)")

# ============================================================
# 6. 行业板块轮动分析
# ============================================================
print("\n\n板块轮动分析:")
# 每天涨幅前三的行业
top3_each_day = {}
for d in daily_analysis:
    top3_each_day[d['date']] = [n for n, _ in d['top5'][:3]]

# 统计哪些行业频繁出现在涨幅榜
top_appearances = Counter()
for date, tops in top3_each_day.items():
    for ind in tops:
        top_appearances[ind] += 1

print("最常出现在涨幅榜前3的行业:")
for ind, cnt in top_appearances.most_common(10):
    print(f"  {ind}: {cnt}次")

# ============================================================
# 7. 生成可视化HTML报告
# ============================================================
print("\n\n生成HTML报告...")

HTML_REPORT_PATH = os.path.join(C.OUTPUT_DIR, '行业指数分析报告.html')

# Try to import plotly
try:
    import plotly.graph_objects as go
    import plotly.express as px
    from plotly.subplots import make_subplots
    HAS_PLOTLY = True
except ImportError:
    print("WARNING: plotly not installed. Charts will be embedded as data tables.")
    HAS_PLOTLY = False

# If plotly not available, try pip install
if not HAS_PLOTLY:
    try:
        import subprocess
        subprocess.run([sys.executable, '-m', 'pip', 'install', 'plotly', '-q'],
                      timeout=60, capture_output=True)
        import plotly.graph_objects as go
        import plotly.express as px
        from plotly.subplots import make_subplots
        HAS_PLOTLY = True
        print("Plotly installed successfully!")
    except:
        print("Could not install plotly. Proceeding without interactive charts.")

def fig_to_div(fig):
    """Convert plotly figure to HTML div."""
    if HAS_PLOTLY:
        return fig.to_html(full_html=False, include_plotlyjs=False)
    return '<p>Chart unavailable</p>'

# Build HTML
html_parts = []

html_parts.append(f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>行业指数走势分析报告</title>
<script src="https://cdn.plot.ly/plotly-2.27.0.min.js"></script>
<style>
  @import url('https://fonts.googleapis.com/css2?family=Noto+Sans+SC:wght@300;400;500;700&display=swap');

  * {{ margin: 0; padding: 0; box-sizing: border-box; }}

  body {{
    font-family: 'Noto Sans SC', -apple-system, BlinkMacSystemFont, sans-serif;
    background: #0f0f1a;
    color: #e0e0e0;
    line-height: 1.8;
    padding: 0;
  }}

  .container {{
    max-width: 1400px;
    margin: 0 auto;
    padding: 20px;
  }}

  /* Header */
  .report-header {{
    background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%);
    padding: 60px 40px;
    border-radius: 16px;
    margin-bottom: 40px;
    position: relative;
    overflow: hidden;
    border: 1px solid rgba(255,255,255,0.05);
  }}

  .report-header::before {{
    content: '';
    position: absolute;
    top: -50%;
    left: -50%;
    width: 200%;
    height: 200%;
    background: radial-gradient(circle at 30% 50%, rgba(79, 172, 254, 0.08) 0%, transparent 50%),
                radial-gradient(circle at 70% 50%, rgba(0, 242, 195, 0.06) 0%, transparent 50%);
    pointer-events: none;
  }}

  .report-header h1 {{
    font-size: 2.4em;
    font-weight: 700;
    color: #fff;
    margin-bottom: 10px;
    position: relative;
  }}

  .report-header .subtitle {{
    font-size: 1.1em;
    color: rgba(255,255,255,0.6);
    font-weight: 300;
    position: relative;
  }}

  .report-header .meta {{
    margin-top: 20px;
    display: flex;
    gap: 30px;
    flex-wrap: wrap;
    position: relative;
  }}

  .report-header .meta-item {{
    background: rgba(255,255,255,0.06);
    padding: 12px 20px;
    border-radius: 8px;
    font-size: 0.9em;
  }}

  .report-header .meta-item .label {{
    color: rgba(255,255,255,0.4);
    font-size: 0.8em;
    text-transform: uppercase;
    letter-spacing: 1px;
  }}

  .report-header .meta-item .value {{
    color: #4fc3f7;
    font-weight: 500;
    font-size: 1.2em;
  }}

  /* Section */
  .section {{
    background: #1a1a2e;
    border-radius: 12px;
    padding: 30px;
    margin-bottom: 30px;
    border: 1px solid rgba(255,255,255,0.06);
  }}

  .section h2 {{
    font-size: 1.6em;
    font-weight: 600;
    color: #fff;
    margin-bottom: 20px;
    padding-bottom: 12px;
    border-bottom: 2px solid rgba(79, 172, 254, 0.3);
    display: flex;
    align-items: center;
    gap: 10px;
  }}

  .section h2 .badge {{
    background: #4fc3f7;
    color: #0f0f1a;
    font-size: 0.5em;
    padding: 2px 10px;
    border-radius: 12px;
    font-weight: 500;
  }}

  .section h3 {{
    font-size: 1.2em;
    font-weight: 500;
    color: #4fc3f7;
    margin: 20px 0 12px 0;
  }}

  /* Charts */
  .chart-container {{
    width: 100%;
    margin: 20px 0;
    border-radius: 8px;
    overflow: hidden;
  }}

  /* Tables */
  table {{
    width: 100%;
    border-collapse: collapse;
    margin: 15px 0;
    font-size: 0.9em;
  }}

  th {{
    background: rgba(79, 172, 254, 0.15);
    color: #4fc3f7;
    padding: 10px 14px;
    text-align: left;
    font-weight: 500;
    border-bottom: 2px solid rgba(79, 172, 254, 0.2);
  }}

  td {{
    padding: 8px 14px;
    border-bottom: 1px solid rgba(255,255,255,0.05);
  }}

  tr:hover td {{
    background: rgba(255,255,255,0.03);
  }}

  .up {{ color: #ff4d4d !important; }}
  .down {{ color: #00e676 !important; }}
  .flat {{ color: #ffd54f !important; }}

  /* Stats cards */
  .stats-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
    gap: 16px;
    margin: 20px 0;
  }}

  .stat-card {{
    background: rgba(255,255,255,0.04);
    padding: 20px;
    border-radius: 10px;
    text-align: center;
    border: 1px solid rgba(255,255,255,0.06);
  }}

  .stat-card .value {{
    font-size: 2em;
    font-weight: 700;
    margin: 5px 0;
  }}

  .stat-card .label {{
    font-size: 0.85em;
    color: rgba(255,255,255,0.5);
  }}

  /* Insights */
  .insight {{
    background: rgba(79, 172, 254, 0.08);
    border-left: 4px solid #4fc3f7;
    padding: 16px 20px;
    margin: 15px 0;
    border-radius: 0 8px 8px 0;
  }}

  .insight.warning {{
    background: rgba(255, 152, 0, 0.08);
    border-left-color: #ff9800;
  }}

  .insight.danger {{
    background: rgba(244, 67, 54, 0.08);
    border-left-color: #f44336;
  }}

  .insight.success {{
    background: rgba(0, 230, 118, 0.08);
    border-left-color: #00e676;
  }}

  /* Daily analysis tabs */
  .daily-nav {{
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    margin-bottom: 20px;
    padding: 10px;
    background: rgba(255,255,255,0.03);
    border-radius: 8px;
  }}

  .daily-nav a {{
    display: inline-block;
    padding: 6px 14px;
    border-radius: 6px;
    font-size: 0.85em;
    color: rgba(255,255,255,0.6);
    text-decoration: none;
    transition: all 0.2s;
  }}

  .daily-nav a:hover {{
    background: rgba(79, 172, 254, 0.15);
    color: #4fc3f7;
  }}

  .daily-nav a.up-day {{ color: #ff4d4d; }}
  .daily-nav a.down-day {{ color: #00e676; }}

  /* Heatmap legend */
  .legend {{
    display: flex;
    align-items: center;
    gap: 8px;
    margin: 10px 0;
    font-size: 0.85em;
    color: rgba(255,255,255,0.6);
  }}

  .legend-bar {{
    height: 14px;
    width: 200px;
    border-radius: 3px;
    background: linear-gradient(to right, #00e676, #ffd54f, #ff4d4d);
  }}

  /* Responsive */
  @media (max-width: 768px) {{
    .container {{ padding: 10px; }}
    .report-header {{ padding: 30px 20px; }}
    .report-header h1 {{ font-size: 1.6em; }}
    .stats-grid {{ grid-template-columns: repeat(2, 1fr); }}
  }}

  .scroll-x {{ overflow-x: auto; }}

  .footer {{
    text-align: center;
    padding: 30px;
    color: rgba(255,255,255,0.3);
    font-size: 0.85em;
  }}
</style>
</head>
<body>
<div class="container">
''')

# ============================================================
# Header
# ============================================================
hist_start = hist_dates[0] if hist_dates else "N/A"
hist_end = hist_dates[-1] if hist_dates else "N/A"
last20_start = last20[0]
last20_end = last20[-1]

html_parts.append(f'''
<div class="report-header">
  <h1>📊 行业指数走势分析报告</h1>
  <div class="subtitle">基于11个月历史数据的最近20个交易日深度分析</div>
  <div class="meta">
    <div class="meta-item">
      <div class="label">历史数据区间</div>
      <div class="value">{hist_start} → {hist_end}</div>
    </div>
    <div class="meta-item">
      <div class="label">分析区间</div>
      <div class="value">{last20_start} → {last20_end}</div>
    </div>
    <div class="meta-item">
      <div class="label">行业数量</div>
      <div class="value">{len(industries)}</div>
    </div>
    <div class="meta-item">
      <div class="label">交易日</div>
      <div class="value">{len(dates)}天</div>
    </div>
    <div class="meta-item">
      <div class="label">生成时间</div>
      <div class="value">{datetime.now().strftime('%Y-%m-%d %H:%M')}</div>
    </div>
  </div>
</div>
''')

# ============================================================
# 1. 市场总览
# ============================================================
# 20天累计涨跌
total_20d = sum(market_trend)
total_20d_str = f'<span class="up">+{total_20d:.2f}%</span>' if total_20d >= 0 else f'<span class="down">{total_20d:.2f}%</span>'
up_days = sum(1 for v in market_trend if v > 0)
down_days = sum(1 for v in market_trend if v < 0)
max_up_day = max(market_trend)
max_down_day = min(market_trend)
max_up_date = daily_analysis[market_trend.index(max_up_day)]['date'] if market_trend else ""
max_down_date = daily_analysis[market_trend.index(max_down_day)]['date'] if market_trend else ""

html_parts.append(f'''
<div class="section">
  <h2>📈 市场总览 — 20日全景</h2>

  <div class="stats-grid">
    <div class="stat-card">
      <div class="label">20日累计涨跌</div>
      <div class="value">{total_20d_str}</div>
    </div>
    <div class="stat-card">
      <div class="label">日均涨跌</div>
      <div class="value">{'<span class="up">' if total_20d/20 >= 0 else '<span class="down">'}{total_20d/20:+.2f}%</span></div>
    </div>
    <div class="stat-card">
      <div class="label">涨/跌天数</div>
      <div class="value">{up_days} / {down_days}</div>
    </div>
    <div class="stat-card">
      <div class="label">最大单日涨幅</div>
      <div class="value"><span class="up">{max_up_day:+.2f}%</span></div>
      <div class="label">{max_up_date}</div>
    </div>
    <div class="stat-card">
      <div class="label">最大单日跌幅</div>
      <div class="value"><span class="down">{max_down_day:+.2f}%</span></div>
      <div class="label">{max_down_date}</div>
    </div>
    <div class="stat-card">
      <div class="label">市场波动率(σ)</div>
      <div class="value">{'<span class="flat">'}{sum((v - sum(market_trend)/len(market_trend))**2 for v in market_trend) / len(market_trend) ** 0.5:.4f}%</span></div>
    </div>
  </div>
</div>
''')

# ============================================================
# 2. 20天走势图
# ============================================================
if HAS_PLOTLY:
    fig = make_subplots(
        rows=2, cols=1,
        shared_xaxes=True,
        vertical_spacing=0.08,
        subplot_titles=('每日平均涨跌幅 (%)', '累计涨跌幅 (%)'),
        row_heights=[0.45, 0.55]
    )

    dates_display = [d['date'][5:] for d in daily_analysis]  # MM-DD

    colors_bar = ['#ff4d4d' if d['avg_change'] >= 0 else '#00e676' for d in daily_analysis]

    fig.add_trace(
        go.Bar(
            x=dates_display,
            y=[d['avg_change'] for d in daily_analysis],
            marker_color=colors_bar,
            name='日均涨跌',
            hovertemplate='%{x}<br>涨跌: %{y:+.4f}%<br>涨占比: %{text:.1f}%<extra></extra>',
            text=[d['positive_ratio'] for d in daily_analysis],
        ),
        row=1, col=1
    )

    fig.add_trace(
        go.Scatter(
            x=dates_display,
            y=cumulative,
            mode='lines+markers',
            name='累计涨跌',
            line=dict(color='#4fc3f7', width=3),
            marker=dict(size=8, color='#4fc3f7'),
            fill='tozeroy',
            fillcolor='rgba(79, 195, 247, 0.1)',
            hovertemplate='%{x}<br>累计: %{y:+.2f}%<extra></extra>',
        ),
        row=2, col=1
    )

    # Add zero line
    fig.add_hline(y=0, line_dash="dash", line_color="rgba(255,255,255,0.2)", row=1, col=1)
    fig.add_hline(y=0, line_dash="dash", line_color="rgba(255,255,255,0.2)", row=2, col=1)

    fig.update_layout(
        template='plotly_dark',
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        height=500,
        margin=dict(l=40, r=20, t=40, b=40),
        showlegend=False,
        font=dict(family='Noto Sans SC', size=12),
        hovermode='x unified',
    )

    fig.update_xaxes(gridcolor='rgba(255,255,255,0.05)', row=1, col=1)
    fig.update_yaxes(gridcolor='rgba(255,255,255,0.05)', title='涨跌幅 (%)', row=1, col=1)
    fig.update_xaxes(gridcolor='rgba(255,255,255,0.05)', row=2, col=1)
    fig.update_yaxes(gridcolor='rgba(255,255,255,0.05)', title='累计 (%)', row=2, col=1)

    html_parts.append(f'''
    <div class="section">
      <h2>📉 20日走势总览</h2>
      <div class="chart-container">
        {fig.to_html(full_html=False, include_plotlyjs=False)}
      </div>
    </div>
    ''')

# ============================================================
# 3. 行业涨跌热力图 (20天累计)
# ============================================================
if HAS_PLOTLY and ind_20d_perf:
    sorted_inds = sorted(ind_20d_perf.items(), key=lambda x: x[1]['cumulative'])
    ind_names = [n for n, _ in sorted_inds]
    ind_cum = [s['cumulative'] for s in [x[1] for x in sorted_inds]]

    # Color based on value
    colors_ind = ['#ff4d4d' if v >= 0 else '#00e676' for v in ind_cum]

    fig2 = go.Figure()
    fig2.add_trace(go.Bar(
        x=ind_cum,
        y=ind_names,
        orientation='h',
        marker_color=colors_ind,
        hovertemplate='%{y}<br>累计涨跌: %{x:+.2f}%<extra></extra>',
    ))

    fig2.add_vline(x=0, line_dash="dash", line_color="rgba(255,255,255,0.3)")

    fig2.update_layout(
        template='plotly_dark',
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        height=max(40 * len(ind_names), 400),
        margin=dict(l=10, r=20, t=10, b=20),
        xaxis=dict(title='20日累计涨跌幅 (%)', gridcolor='rgba(255,255,255,0.05)'),
        yaxis=dict(autorange='reversed', gridcolor='rgba(255,255,255,0.05)'),
        font=dict(family='Noto Sans SC', size=11),
    )

    html_parts.append(f'''
    <div class="section">
      <h2>🏭 行业20日累计涨跌全景</h2>
      <div class="scroll-x">
        <div class="chart-container" style="min-width:600px;">
          {fig2.to_html(full_html=False, include_plotlyjs=False)}
        </div>
      </div>
    </div>
    ''')

# ============================================================
# 4. 涨跌分布热力图 (20天各行业每日涨跌)
# ============================================================
if HAS_PLOTLY:
    # Build heatmap data: industries x days
    heat_ind_names = []
    heat_data = []
    heat_text = []

    for ind_name, stats in sorted_inds[-30:]:  # Top 30 by cum performance
        row_data = []
        row_text = []
        for d_obj in daily_analysis:
            r = data_by_ind[ind_name].get(d_obj['date'])
            if r and r['change_pct'] is not None:
                row_data.append(r['change_pct'])
                row_text.append(f"{r['change_pct']:+.2f}%")
            else:
                row_data.append(None)
                row_text.append('')
        heat_ind_names.append(ind_name)
        heat_data.append(row_data)
        heat_text.append(row_text)

    heat_dates = [d['date'][5:] for d in daily_analysis]

    fig3 = go.Figure(data=go.Heatmap(
        z=heat_data,
        x=heat_dates,
        y=heat_ind_names,
        text=heat_text,
        texttemplate='%{text}',
        textfont=dict(size=8),
        colorscale=[
            [0, '#00e676'],
            [0.25, '#ffd54f'],
            [0.5, '#1a1a2e'],
            [0.75, '#ff8a80'],
            [1, '#ff1744'],
        ],
        zmid=0,
        hovertemplate='%{y}<br>%{x}<br>涨跌: %{z:+.2f}%<extra></extra>',
    ))

    fig3.update_layout(
        template='plotly_dark',
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        height=max(30 * len(heat_ind_names), 400),
        margin=dict(l=10, r=20, t=10, b=40),
        xaxis=dict(side='top', gridcolor='rgba(255,255,255,0.05)'),
        yaxis=dict(autorange='reversed', gridcolor='rgba(255,255,255,0.05)'),
        font=dict(family='Noto Sans SC', size=10),
    )

    html_parts.append(f'''
    <div class="section">
      <h2>🗺️ 行业×日期 涨跌热力图</h2>
      <p style="color:rgba(255,255,255,0.5);margin-bottom:10px;">红色=上涨 绿色=下跌 颜色越深幅度越大 | 展示30个代表性行业</p>
      <div class="scroll-x">
        <div class="chart-container" style="min-width:800px;">
          {fig3.to_html(full_html=False, include_plotlyjs=False)}
        </div>
      </div>
    </div>
    ''')

# ============================================================
# 5. 最强/最弱行业榜单
# ============================================================
if ind_20d_perf:
    top10 = sorted_inds[-10:][::-1]
    bottom10 = sorted_inds[:10]

    html_parts.append(f'''
    <div class="section">
      <h2>🏆 20日行业龙虎榜</h2>

      <div style="display:grid;grid-template-columns:1fr 1fr;gap:20px;">
        <div>
          <h3>🔥 涨幅前10行业</h3>
          <table>
            <tr><th>排名</th><th>行业</th><th>累计涨跌</th><th>日均涨跌</th><th>上涨天数</th><th>波动率</th></tr>
    ''')

    for i, (name, stats) in enumerate(top10, 1):
        cum_str = f'<span class="up">+{stats["cumulative"]:.2f}%</span>'
        mean_str = f'<span class="up">+{stats["mean"]:.3f}%</span>'
        html_parts.append(f'<tr><td>{i}</td><td>{name}</td><td>{cum_str}</td><td>{mean_str}</td><td>{stats["positive_days"]}/{len(last20)}</td><td>{stats["volatility"]:.3f}</td></tr>')

    html_parts.append('''
          </table>
        </div>
        <div>
          <h3>🧊 跌幅前10行业</h3>
          <table>
            <tr><th>排名</th><th>行业</th><th>累计涨跌</th><th>日均涨跌</th><th>上涨天数</th><th>波动率</th></tr>
    ''')

    for i, (name, stats) in enumerate(bottom10, 1):
        cum_str = f'<span class="down">{stats["cumulative"]:.2f}%</span>'
        mean_str = f'<span class="down">{stats["mean"]:.3f}%</span>'
        html_parts.append(f'<tr><td>{i}</td><td>{name}</td><td>{cum_str}</td><td>{mean_str}</td><td>{stats["positive_days"]}/{len(last20)}</td><td>{stats["volatility"]:.3f}</td></tr>')

    html_parts.append('''
          </table>
        </div>
      </div>
    </div>
    ''')

# ============================================================
# 6. 板块轮动分析
# ============================================================
html_parts.append(f'''
<div class="section">
  <h2>🔄 板块轮动分析</h2>

  <h3>涨幅榜常客</h3>
  <p>以下行业在20天中最常出现在每日涨幅前5名：</p>
  <table>
    <tr><th>行业</th><th>上榜次数</th><th>占比</th></tr>
''')

for ind, cnt in top_appearances.most_common(15):
    html_parts.append(f'<tr><td>{ind}</td><td>{cnt}次</td><td>{cnt/20*100:.0f}%</td></tr>')

html_parts.append('''
  </table>

  <h3>每日领涨行业</h3>
  <table>
    <tr><th>日期</th><th>涨幅前3行业</th></tr>
''')

for d in daily_analysis:
    tops = [n for n, _ in d['top5'][:3]]
    html_parts.append(f'<tr><td>{d["date"]}</td><td>{" → ".join(tops)}</td></tr>')

html_parts.append('''
  </table>
</div>
''')

# ============================================================
# 7. 逐日分析
# ============================================================
html_parts.append(f'''
<div class="section">
  <h2>📅 逐日深度分析</h2>

  <div class="daily-nav">
''')

for d in daily_analysis:
    cls = 'up-day' if d['avg_change'] >= 0 else 'down-day'
    html_parts.append(f'<a href="#day-{d["day_index"]}" class="{cls}">第{d["day_index"]}天<br><small>{d["date"][5:]}</small></a>')

html_parts.append('''
  </div>
''')

for d in daily_analysis:
    direction = '上涨' if d['avg_change'] >= 0 else '下跌'
    color_class = 'up' if d['avg_change'] >= 0 else 'down'
    direction_icon = '📈' if d['avg_change'] >= 0 else '📉'

    # Determine insight
    if d['positive_ratio'] >= 70:
        insight_type = 'success'
        insight_text = f'普涨行情，{d["positive_ratio"]:.0f}%的行业实现上涨，市场情绪积极。'
    elif d['positive_ratio'] <= 30:
        insight_type = 'danger'
        insight_text = f'普跌行情，仅{d["positive_ratio"]:.0f}%的行业上涨，市场情绪偏弱。'
    elif d['range'] > 3:
        insight_type = 'warning'
        insight_text = f'行业分化显著，最高涨幅{d["max_change"]:+.2f}%与最低{d["min_change"]:+.2f}%差距达{d["range"]:.2f}%。'
    else:
        insight_type = 'insight'
        insight_text = f'结构性行情，涨跌互现，行业间分化程度适中。'

    hist_comp = d['avg_change'] - market_hist_mean
    if hist_comp > 0.2:
        insight_text += f' 当日表现显著强于历史均值(强{hist_comp:+.2f}%)。'
    elif hist_comp < -0.2:
        insight_text += f' 当日表现显著弱于历史均值(弱{hist_comp:+.2f}%)。'

    # Top/bottom industries table
    top_rows = ''.join(f'<tr><td>{n}</td><td class="up">{p:+.2f}%</td></tr>' for n, p in d['top5'])
    bottom_rows = ''.join(f'<tr><td>{n}</td><td class="down">{p:+.2f}%</td></tr>' for n, p in d['bottom5'])

    # Distribution
    dist_rows = ''.join(f'<tr><td>{b["range"]}</td><td>{b["count"]}</td><td>{b["pct"]:.1f}%</td></tr>' for b in d['distribution'] if b['count'] > 0)

    html_parts.append(f'''
  <div id="day-{d["day_index"]}" style="scroll-margin-top:20px;">
    <h3>{direction_icon} 第{d["day_index"]}天 — {d["date"]} <span class="{color_class}">{direction} {d["avg_change"]:+.4f}%</span></h3>

    <div class="stats-grid" style="grid-template-columns:repeat(auto-fit,minmax(150px,1fr));">
      <div class="stat-card">
        <div class="label">平均涨跌</div>
        <div class="value" style="font-size:1.4em;"><span class="{color_class}">{d["avg_change"]:+.4f}%</span></div>
      </div>
      <div class="stat-card">
        <div class="label">中位数</div>
        <div class="value" style="font-size:1.4em;"><span class="{'up' if d['median_change']>=0 else 'down'}">{d["median_change"]:+.4f}%</span></div>
      </div>
      <div class="stat-card">
        <div class="label">涨:跌:平</div>
        <div class="value" style="font-size:1.2em;">{d["positive_count"]}:{d["negative_count"]}:{d["zero_count"]}</div>
      </div>
      <div class="stat-card">
        <div class="label">涨占比</div>
        <div class="value" style="font-size:1.4em;">{'<span class="up">' if d['positive_ratio']>=50 else '<span class="down">'}{d["positive_ratio"]:.1f}%</span></div>
      </div>
      <div class="stat-card">
        <div class="label">最高/最低</div>
        <div class="value" style="font-size:1.1em;"><span class="up">{d["max_change"]:+.2f}%</span> / <span class="down">{d["min_change"]:+.2f}%</span></div>
      </div>
      <div class="stat-card">
        <div class="label">行业分化度</div>
        <div class="value" style="font-size:1.3em;">{d["range"]:.2f}%</div>
      </div>
    </div>

    <div class="insight {insight_type}">
      <strong>📌 分析：</strong> {insight_text}
    </div>

    <div style="display:grid;grid-template-columns:1fr 1fr;gap:20px;">
      <div>
        <h4>🔥 涨幅前5</h4>
        <table>
          <tr><th>行业</th><th>涨幅</th></tr>
          {top_rows}
        </table>
      </div>
      <div>
        <h4>🧊 跌幅前5</h4>
        <table>
          <tr><th>行业</th><th>跌幅</th></tr>
          {bottom_rows}
        </table>
      </div>
    </div>

    <details>
      <summary style="cursor:pointer;color:#4fc3f7;margin:10px 0;">📊 涨跌分布详情</summary>
      <table>
        <tr><th>区间</th><th>行业数量</th><th>占比</th></tr>
        {dist_rows}
      </table>
    </details>
  </div>
  <hr style="border-color:rgba(255,255,255,0.05);margin:20px 0;">
  ''')

# ============================================================
# 8. 市场情绪与波动分析
# ============================================================
avg_volatility = sum(d['std'] for d in daily_analysis) / len(daily_analysis)
html_parts.append(f'''
<div class="section">
  <h2>🌊 市场情绪与波动分析</h2>

  <div class="stats-grid" style="grid-template-columns:repeat(auto-fit,minmax(180px,1fr));">
    <div class="stat-card">
      <div class="label">20日平均波动率</div>
      <div class="value" style="font-size:1.3em;">{avg_volatility:.4f}%</div>
    </div>
    <div class="stat-card">
      <div class="label">日均成交额(万元)</div>
      <div class="value" style="font-size:1.1em;">{sum(d['avg_amount'] for d in daily_analysis)/len(daily_analysis)/10000:.0f}亿</div>
    </div>
    <div class="stat-card">
      <div class="label">日均成交量(万股)</div>
      <div class="value" style="font-size:1.1em;">{sum(d['avg_volume'] for d in daily_analysis)/len(daily_analysis)/10000:.0f}亿</div>
    </div>
    <div class="stat-card">
      <div class="label">历史(11月)日均涨跌</div>
      <div class="value">{market_hist_mean:+.4f}%</div>
    </div>
  </div>

  <div class="insight">
    <strong>💡 整体判断：</strong> 最近20天市场整体
    {'<span class="up">偏强</span>' if total_20d > 2 else '<span class="flat">震荡</span>' if total_20d > -2 else '<span class="down">偏弱</span>'}
    ，累计涨跌{total_20d:+.2f}%。日均波动率{avg_volatility:.3f}%，行业间分化
    {'较大' if avg_volatility > 0.5 else '适中' if avg_volatility > 0.3 else '较小'}
    。上涨天数{up_days}/{len(daily_analysis)}，下跌天数{down_days}/{len(daily_analysis)}。
  </div>
</div>
''')

# ============================================================
# Footer
# ============================================================
html_parts.append(f'''
<div class="footer">
  <p>报告自动生成 | 数据来源: 行业指数日度数据 | 分析区间: {last20_start} → {last20_end}</p>
  <p>报告中包含 {len(industries)} 个行业，基于 {len(dates)} 个交易日数据</p>
</div>
</div>
</body>
</html>
''')

# Write HTML
with open(HTML_REPORT_PATH, 'w', encoding='utf-8') as f:
    f.write(''.join(html_parts))

print(f"\n✅ HTML报告已生成: {HTML_REPORT_PATH}")
print(f"   文件大小: {os.path.getsize(HTML_REPORT_PATH)/1024:.0f} KB")

# ============================================================
# 9. 同时生成Markdown摘要
# ============================================================
MD_PATH = os.path.join(C.OUTPUT_DIR, '行业指数分析摘要.md')

md_lines = []
md_lines.append("# 📊 行业指数走势分析报告\n")
md_lines.append(f"**分析区间**: {last20_start} → {last20_end}  |  **历史基准**: {hist_start} → {hist_end}  |  **行业数量**: {len(industries)}  |  **生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n")

md_lines.append("---\n")
md_lines.append("## 📈 20日市场总览\n")
md_lines.append(f"| 指标 | 数值 |")
md_lines.append(f"|------|------|")
md_lines.append(f"| 20日累计涨跌 | {total_20d:+.2f}% |")
md_lines.append(f"| 日均涨跌 | {total_20d/20:+.4f}% |")
md_lines.append(f"| 上涨天数/下跌天数 | {up_days}/{down_days} |")
md_lines.append(f"| 最大单日涨幅 | {max_up_day:+.2f}% ({max_up_date}) |")
md_lines.append(f"| 最大单日跌幅 | {max_down_day:+.2f}% ({max_down_date}) |")
md_lines.append(f"| 日均波动率(σ) | {avg_volatility:.4f}% |")
md_lines.append(f"| 历史日均涨跌(11月) | {market_hist_mean:+.4f}% |\n")

md_lines.append("### 每日市场表现\n")
md_lines.append("| 日期 | 第N天 | 平均涨跌 | 涨:跌:平 | 涨占比 | 最高 | 最低 | 领涨行业 |")
md_lines.append("|------|-------|----------|----------|--------|------|------|----------|")

for d in daily_analysis:
    top3_names = " ".join([f"**{n}**({p:+.2f}%)" for n, p in d['top5'][:3]])
    md_lines.append(f"| {d['date']} | {d['day_index']} | {d['avg_change']:+.4f}% | {d['positive_count']}:{d['negative_count']}:{d['zero_count']} | {d['positive_ratio']:.1f}% | {d['max_change']:+.2f}% | {d['min_change']:+.2f}% | {top3_names} |")

md_lines.append("\n## 🏆 20日行业龙虎榜\n")

md_lines.append("### 🔥 涨幅前10行业\n")
md_lines.append("| 排名 | 行业 | 累计涨跌 | 日均涨跌 | 上涨天数 | 波动率 |")
md_lines.append("|------|------|----------|----------|----------|--------|")
for i, (name, stats) in enumerate(top10, 1):
    md_lines.append(f"| {i} | {name} | +{stats['cumulative']:.2f}% | +{stats['mean']:.3f}% | {stats['positive_days']}/{len(last20)} | {stats['volatility']:.3f} |")

md_lines.append("\n### 🧊 跌幅前10行业\n")
md_lines.append("| 排名 | 行业 | 累计涨跌 | 日均涨跌 | 上涨天数 | 波动率 |")
md_lines.append("|------|------|----------|----------|----------|--------|")
for i, (name, stats) in enumerate(bottom10, 1):
    md_lines.append(f"| {i} | {name} | {stats['cumulative']:.2f}% | {stats['mean']:.3f}% | {stats['positive_days']}/{len(last20)} | {stats['volatility']:.3f} |")

md_lines.append("\n## 🔄 板块轮动\n")
md_lines.append("### 每日领涨行业\n")
md_lines.append("| 日期 | 涨幅前3行业 |")
md_lines.append("|------|------------|")
for d in daily_analysis:
    tops = [n for n, _ in d['top5'][:3]]
    md_lines.append(f"| {d['date']} | {' → '.join(tops)} |")

md_lines.append("\n### 领涨频率\n")
md_lines.append("| 行业 | 上榜次数 | 频率 |")
md_lines.append("|------|----------|------|")
for ind, cnt in top_appearances.most_common(10):
    md_lines.append(f"| {ind} | {cnt}次 | {cnt/20*100:.0f}% |")

md_lines.append("\n## 📅 逐日深度分析\n")
for d in daily_analysis:
    direction = '📈 上涨' if d['avg_change'] >= 0 else '📉 下跌'
    md_lines.append(f"\n### {direction} 第{d['day_index']}天 — {d['date']} ({d['avg_change']:+.4f}%)\n")
    md_lines.append(f"- **市场概况**: 平均涨跌 {d['avg_change']:+.4f}%，中位数 {d['median_change']:+.4f}%，涨跌比 {d['positive_count']}:{d['negative_count']}:{d['zero_count']}（涨占比 {d['positive_ratio']:.1f}%）")
    md_lines.append(f"- **波动范围**: 最高 {d['max_change']:+.2f}% ～ 最低 {d['min_change']:+.2f}%，极差 {d['range']:.2f}%")
    md_lines.append(f"- **领涨**: {' | '.join([f'{n}({p:+.2f}%)' for n,p in d['top5'][:3]])}")
    md_lines.append(f"- **领跌**: {' | '.join([f'{n}({p:+.2f}%)' for n,p in d['bottom5'][:3]])}")

    # Insight
    if d['positive_ratio'] >= 70:
        insight_text = f"普涨行情，{d['positive_ratio']:.0f}%行业上涨，市场情绪积极。"
    elif d['positive_ratio'] <= 30:
        insight_text = f"普跌行情，仅{d['positive_ratio']:.0f}%行业上涨，市场情绪偏弱。"
    elif d['range'] > 3:
        insight_text = f"行业分化显著，最高与最低差距达{d['range']:.2f}%。"
    else:
        insight_text = f"结构性行情，涨跌互现，分化适中。"
    md_lines.append(f"- **分析**: {insight_text}")

md_lines.append(f"\n---\n")
md_lines.append(f"*报告自动生成 | {len(industries)}个行业 × {len(dates)}个交易日 | {last20_start} → {last20_end}*\n")

with open(MD_PATH, 'w', encoding='utf-8') as f:
    f.write('\n'.join(md_lines))

print(f"✅ Markdown摘要已生成: {MD_PATH}")
print(f"   文件大小: {os.path.getsize(MD_PATH)/1024:.0f} KB")
print("\n分析完成！")
