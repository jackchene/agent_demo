"""LLM服务模块 - 【已废弃，使用 llm_service_langchain.py】

⚠️  警告: 此模块仅用于兼容旧版CrewAI代码，新项目请使用 llm_service_langchain.py
"""

import os
from typing import Optional
import warnings

# 尝试导入 CrewAI 的 LLM 类
try:
    from crewai.llm import LLM
except ImportError:
    LLM = None

# 全局LLM实例
_llm_instance = None


def get_llm():
    """
    【已废弃】获取LLM实例(单例模式) - 返回 CrewAI 的 LLM 对象

    ⚠️  请迁移到: from app.services.llm_service_langchain import get_llm

    Returns:
        CrewAI LLM 实例
    """
    warnings.warn(
        "llm_service.py 已废弃，请使用 llm_service_langchain.py",
        DeprecationWarning,
        stacklevel=2
    )
    global _llm_instance

    if _llm_instance is None:
        if LLM is None:
            raise ImportError("CrewAI 未安装，请运行: pip install crewai")

        # 读取环境变量
        api_key = os.getenv("OPENAI_API_KEY") or os.getenv("LLM_API_KEY", "")
        base_url = os.getenv("OPENAI_BASE_URL") or os.getenv("LLM_BASE_URL", "https://api.openai.com/v1")
        model = os.getenv("OPENAI_MODEL") or os.getenv("LLM_MODEL_ID", "gpt-4o-mini")

        if not api_key:
            print("⚠️ 警告: OPENAI_API_KEY 或 LLM_API_KEY 未配置")
            print("   将使用默认配置，但API调用可能会失败")

        print(f"🔄 初始化 LLM 服务...")
        print(f"   模型: {model}")
        print(f"   API地址: {base_url}")

        # 使用 CrewAI 的 LLM 类
        _llm_instance = LLM(
            model=model,
            api_key=api_key,
            base_url=base_url,
            temperature=0.7,
            max_tokens=4096,
            timeout=60,
        )

        print(f"✅ LLM服务初始化成功")

    return _llm_instance


def reset_llm():
    """重置LLM实例(用于测试或重新配置)"""
    global _llm_instance
    _llm_instance = None
    print("🔄 LLM实例已重置")


def get_llm_config():
    """获取 LLM 配置信息"""
    api_key = os.getenv("OPENAI_API_KEY") or os.getenv("LLM_API_KEY", "")
    base_url = os.getenv("OPENAI_BASE_URL") or os.getenv("LLM_BASE_URL", "")
    model = os.getenv("OPENAI_MODEL") or os.getenv("LLM_MODEL_ID", "")

    return {
        "model": model,
        "base_url": base_url,
        "api_key_configured": bool(api_key)
    }
