# -*- coding: utf-8 -*-
"""
LLM 工厂：统一创建 AI 模型实例，支持多模型选择。
所有需要调用 AI 的程序都从这里取模型，不自己 new ChatOpenAI。

支持的模型：
  deepseek  DeepSeek（默认，国内直连稳定）
  openai    OpenAI 官方
  ollama    本地 Ollama（无需 API Key）

新增模型：在 PROVIDERS 里加一项即可，全项目生效。
"""
import os
from langchain_openai import ChatOpenAI

from . import config


# 模型注册表：名称 → (环境变量 Key 名, 默认 base_url, 默认模型)
PROVIDERS = {
    'deepseek': {
        'key_env': 'DEEPSEEK_API_KEY',
        'base_url': 'https://api.deepseek.com/v1',
        'model': 'deepseek-chat',
        'desc': 'DeepSeek（国内直连，推荐）',
    },
    'openai': {
        'key_env': 'OPENAI_API_KEY',
        'base_url': 'https://api.openai.com/v1',
        'model': 'gpt-4o-mini',
        'desc': 'OpenAI（需科学上网）',
    },
    'ollama': {
        'key_env': None,  # 本地模型不需要 Key
        'base_url': 'http://localhost:11434/v1',
        'model': 'qwen2.5:7b',
        'desc': '本地 Ollama（免费，需先运行 ollama serve）',
    },
}


def create_llm(provider='deepseek', model=None, temperature=0.3):
    """
    创建模型实例。
    provider: deepseek / openai / ollama（或 .env 中 LLM_PROVIDER 指定的值）
    """
    if provider not in PROVIDERS:
        raise ValueError(f"未知模型 {provider}，可选: {', '.join(PROVIDERS)}")
    cfg = PROVIDERS[provider]
    config.load_env()

    if cfg['key_env'] is not None:
        key = os.getenv(cfg['key_env'])
        if not key:
            raise RuntimeError(
                f"模型 [{provider}] 未配置 Key：请在 .env 中设置 {cfg['key_env']}")
    else:
        key = 'ollama'  # 本地模型填任意占位

    return ChatOpenAI(
        model=model or os.getenv(f'{provider.upper()}_MODEL', cfg['model']),
        api_key=key,
        base_url=os.getenv(f'{provider.upper()}_BASE_URL', cfg['base_url']),
        temperature=temperature,
        max_retries=2,
    )


def ask_model(default='deepseek'):
    """运行前询问用户选择模型，回车用默认。返回 provider 名称。"""
    print("请选择 AI 模型：")
    for i, (name, cfg) in enumerate(PROVIDERS.items(), 1):
        mark = "（默认）" if name == default else ""
        print(f"  {i}. {cfg['desc']}{mark}")
    try:
        ans = input("输入序号或直接回车 > ").strip().lower()
    except EOFError:
        ans = ''
    if ans in ('1', 'deepseek'):
        return 'deepseek'
    if ans in ('2', 'openai'):
        return 'openai'
    if ans in ('3', 'ollama'):
        return 'ollama'
    return default
