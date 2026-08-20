# -*- coding: utf-8 -*-
"""
通用小工具（所有程序可复用）
"""
import sys


def setup_stdout():
    """修复 Windows 控制台中文乱码（幂等）"""
    if sys.stdout.encoding != 'utf-8':
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')


def parse_num(s):
    """把字符串转数字：处理千分位逗号、引号、空格，"--"缺失返回 None"""
    if not s or s == '--' or s == '':
        return None
    s = s.strip().replace(',', '').replace('"', '').replace(' ', '')
    if s == '--' or s == '':
        return None
    try:
        return float(s)
    except ValueError:
        return None


def safe_ask(prompt, default=''):
    """安全提问：EOF（管道/无交互）时返回默认值"""
    try:
        return input(prompt).strip()
    except EOFError:
        return default
