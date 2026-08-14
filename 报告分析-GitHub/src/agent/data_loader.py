# -*- coding: utf-8 -*-
"""
读取数据的地方
一开始想直接把 csv 文件给 AI 看，结果它根本读不动，文件太大了
后来才想到先把数据加载成表格，要查什么再给它
"""

import os
import pandas as pd

# 不管这个文件夹放到哪里，都能找到数据文件
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA_PATH = os.path.join(BASE_DIR, "data", "raw", "Sheet1.csv")


def load_df():
    """加载数据。每次调用都会重新读一遍，数据量不大无所谓"""
    if not os.path.exists(DATA_PATH):
        # 数据文件丢了就直接报错，别让后面报错让人看不懂
        raise FileNotFoundError(f"数据文件不存在: {DATA_PATH}\n请确认 data/raw/Sheet1.csv 在不在")
    df = pd.read_csv(
        DATA_PATH,
        encoding="gbk",       # 这个文件是 gbk 编码的，不加的话全是乱码
        thousands=",",        # 数字里面有逗号，比如 3,945.7490，要处理一下
        na_values=["--", ""], # 没有数据的格子是 --，转成空值
    )
    # 文件最后面有 3 列全是空的，去掉
    df = df.dropna(axis=1, how="all")
    # 最后还有一行空行，也去掉
    df = df.dropna(subset=["代码", "时间"])
    df["时间"] = pd.to_datetime(df["时间"])
    df = df.sort_values(["时间"])
    print("debug: 数据加载完成，一共", len(df), "行")  # 调试用的，先留着别删
    return df


def industry_names():
    """返回所有行业的名字"""
    df = load_df()
    names = df["简称"].dropna().unique()
    return sorted(names)


def resolve_industry(name):
    """把输入的行业名对上号，比如输入“半导体”就能找到“半导体”"""
    df = load_df()
    names = set(df["简称"].dropna().unique())
    if name in names:
        return name
    # 输入的没完全对上，试着模糊匹配一下，比如“油气”能匹配到“油气开采及服务”
    cands = sorted(n for n in names if name in n or n in name)
    if len(cands) == 1:
        return cands[0]
    if len(cands) > 1:
        raise ValueError(f"行业「{name}」匹配到好几个（{'、'.join(cands)}），要用完整名称")
    raise ValueError(f"没找到行业「{name}」，可以用 list_industries 工具看看有哪些行业")
