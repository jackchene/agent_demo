"""
LLM 服务 - LangChain 版本 - 完整模板
=====================================

对照此文件完成 llm_service_langchain.py 的实现
"""

import os
from langchain_openai import ChatOpenAI

# 全局实例
_llm_instance = None


def get_llm():
    """
    获取 LangChain LLM 实例

    使用 OpenAI 兼容接口调用 GLM-4
    """
    global _llm_instance

    if _llm_instance is None:
        # 读取环境变量
        api_key = os.getenv("OPENAI_API_KEY") or os.getenv("LLM_API_KEY", "")
        base_url = os.getenv("OPENAI_BASE_URL") or os.getenv("LLM_BASE_URL", "https://api.openai.com/v1")
        model = os.getenv("OPENAI_MODEL") or os.getenv("LLM_MODEL_ID", "gpt-4o-mini")

        if not api_key:
            print("警告: API Key 未配置")

        print(f"初始化 LLM: {model}")

        _llm_instance = ChatOpenAI(
            model=model,
            api_key=api_key,
            base_url=base_url,
            temperature=0.7,
            max_tokens=4096,
            timeout=60,
        )

    return _llm_instance


def get_llm_config():
    """获取 LLM 配置信息"""
    return {
        "model": os.getenv("LLM_MODEL_ID") or os.getenv("OPENAI_MODEL", ""),
        "base_url": os.getenv("LLM_BASE_URL") or os.getenv("OPENAI_BASE_URL", ""),
        "api_key_configured": bool(os.getenv("LLM_API_KEY") or os.getenv("OPENAI_API_KEY"))
    }
