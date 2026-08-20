# -*- coding: utf-8 -*-
"""
参数管理中心：所有路径、模型、输出配置集中在这里。
其他模块一律从这里取配置，不要自己算路径、不要散落硬编码。

新增参数时改这里即可，全项目生效。
"""
import os
from dotenv import load_dotenv

# ---------- 项目根目录（本文件在 src/core/ 下） ----------
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# ---------- 路径配置 ----------
DATA_PATH = os.path.join(BASE_DIR, 'data', 'raw', 'Sheet1.csv')
OUTPUT_DIR = os.path.join(BASE_DIR, 'output')
AGENT_OUTPUT_DIR = os.path.join(OUTPUT_DIR, 'agent')        # AI 报告输出
STATS_OUTPUT_DIR = os.path.join(OUTPUT_DIR, 'project_reports')  # 统计报告输出
FILE_OUTPUT_DIR = os.path.join(OUTPUT_DIR, 'file_reports')  # 文件报告输出
CHARTS_DIR = os.path.join(AGENT_OUTPUT_DIR, 'charts')       # 图表输出

# ---------- 数据参数 ----------
DATA_ENCODING = 'gbk'        # 原始 CSV 编码
DATE_COLUMN = '时间'          # 日期列名
START_DATE = '2025-06-25'    # 分析起始日期
END_DATE = '2026-07-24'      # 分析结束日期

# ---------- 报告默认文件名 ----------
AGENT_REPORT_FILENAME = '行业指数分析报告_Agent.md'
INTERACTIVE_REPORT_FILENAME = '行业指数分析报告_交互版.md'

# ---------- 图表样式 ----------
CHART_FONT = 'Microsoft YaHei'
CHART_WIDTH = 1400           # 导出 PNG 宽度（scale=2 后）
CHART_HEIGHT = 840

# ---------- PDF 中文字体（跨平台自动探测） ----------
# 优先级: 微软雅黑 → 黑体 → 宋体 → 无（PDF 转换会提示跳过）
_CANDIDATE_FONTS = [
    ('C:/Windows/Fonts/msyh.ttc', 'C:/Windows/Fonts/msyhbd.ttc'),      # Windows 雅黑
    ('C:/Windows/Fonts/simhei.ttf', None),                              # Windows 黑体
    ('C:/Windows/Fonts/simsun.ttc', None),                              # Windows 宋体
    ('/System/Library/Fonts/PingFang.ttc', None),                       # macOS 苹方
    ('/usr/share/fonts/truetype/wqy/wqy-microhei.ttc', None),           # Linux 文泉驿
    ('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc', None),   # Linux Noto
]


def find_cn_font():
    """探测系统中可用的中文字体，返回 (普通路径, 粗体路径)；都没有返回 (None, None)"""
    for path, bold in _CANDIDATE_FONTS:
        if os.path.exists(path):
            if bold is None or os.path.exists(bold):
                return path, bold
    return None, None


PDF_FONT_PATH, PDF_FONT_BOLD_PATH = find_cn_font()


def load_env():
    """读取根目录 .env（幂等，可多次调用）"""
    load_dotenv(os.path.join(BASE_DIR, '.env'))


def ensure_dirs():
    """确保所有输出目录存在"""
    for d in (OUTPUT_DIR, AGENT_OUTPUT_DIR, STATS_OUTPUT_DIR,
              FILE_OUTPUT_DIR, CHARTS_DIR):
        os.makedirs(d, exist_ok=True)
