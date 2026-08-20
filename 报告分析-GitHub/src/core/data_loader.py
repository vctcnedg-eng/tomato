# -*- coding: utf-8 -*-
"""
数据加载：把 Sheet1.csv 读成表格，统一处理编码、千分位、缺失值。
所有程序共用的唯一数据入口。
"""
import pandas as pd

from . import config


def load_df():
    """加载行业指数数据为 DataFrame。每次调用重新读取（数据量不大）。"""
    if not __import__('os').path.exists(config.DATA_PATH):
        raise FileNotFoundError(
            f"数据文件不存在: {config.DATA_PATH}\n请确认 data/raw/Sheet1.csv 在不在")
    df = pd.read_csv(
        config.DATA_PATH,
        encoding=config.DATA_ENCODING,   # gbk 编码
        thousands=',',                   # 数字里有千分位逗号
        na_values=['--', ''],            # 缺失值标记
    )
    # 去掉全空列（文件尾部有 3 个空列）和空行
    df = df.dropna(axis=1, how='all')
    df = df.dropna(subset=['代码', config.DATE_COLUMN])
    df[config.DATE_COLUMN] = pd.to_datetime(df[config.DATE_COLUMN])
    df = df.sort_values([config.DATE_COLUMN])
    return df


def industry_names():
    """所有行业简称（去重排序）"""
    return sorted(load_df()['简称'].dropna().unique().tolist())


def resolve_industry(name):
    """行业名匹配：精确优先，失败则包含匹配，多候选时报错。"""
    df = load_df()
    names = set(df['简称'].dropna().unique())
    if name in names:
        return name
    cands = sorted(n for n in names if name in n or n in name)
    if len(cands) == 1:
        return cands[0]
    if len(cands) > 1:
        raise ValueError(f"行业「{name}」匹配到多个（{'、'.join(cands)}），请用完整名称")
    raise ValueError(f"未找到行业「{name}」，可用 list_industries 查看全部行业")
