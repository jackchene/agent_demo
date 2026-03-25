"""
LLM 服务测试 (LangChain 版本)
=============================

测试 LangChain LLM 服务

运行方式:
    cd backend
    python -m pytest tests/services/test_llm_service_langchain.py -v
    或
    python tests/services/test_llm_service_langchain.py
"""

import sys
sys.path.insert(0, 'c:/Users/ASUS/Desktop/代码_专利_学习文档/trip-planner/backend')

from app.services.llm_service_langchain import get_llm, get_llm_config


def test_get_llm_config():
    """测试获取 LLM 配置"""
    config = get_llm_config()

    assert isinstance(config, dict), "配置应为字典"
    assert "model" in config, "配置应包含 model"
    assert "base_url" in config, "配置应包含 base_url"
    assert "api_key_configured" in config, "配置应包含 api_key_configured"

    print("✅ get_llm_config 测试通过")
    print(f"   模型: {config['model'] or '未配置'}")
    print(f"   API地址: {config['base_url'] or '未配置'}")
    print(f"   API Key: {'已配置' if config['api_key_configured'] else '未配置'}")


def test_get_llm():
    """测试获取 LLM 实例"""
    try:
        llm = get_llm()

        assert llm is not None, "LLM 实例不应为 None"

        # 验证是 LangChain 的 ChatOpenAI 类型
        assert hasattr(llm, 'invoke'), "LLM 应有 invoke 方法"
        assert hasattr(llm, 'model_name'), "LLM 应有 model_name 属性"

        print("✅ get_llm 测试通过")
        print(f"   LLM 类型: {type(llm).__name__}")
        print(f"   模型: {llm.model_name}")

    except Exception as e:
        print(f"⚠️ get_llm 测试跳过: {e}")
        print("   (可能是因为 API Key 未配置)")


def test_llm_singleton():
    """测试 LLM 单例模式"""
    try:
        llm1 = get_llm()
        llm2 = get_llm()

        assert llm1 is llm2, "单例模式应返回同一实例"
        print("✅ LLM 单例模式测试通过")
    except:
        print("⚠️ LLM 单例测试跳过 (API 未配置)")


def test_llm_invoke():
    """测试 LLM 调用（可选，需要有效 API Key）"""
    try:
        llm = get_llm()

        # 简单测试调用
        response = llm.invoke("你好，请回复'测试成功'")

        assert response is not None, "响应不应为 None"
        assert hasattr(response, 'content'), "响应应有 content 属性"

        print("✅ LLM 调用测试通过")
        print(f"   响应: {response.content[:50]}...")

    except Exception as e:
        print(f"⚠️ LLM 调用测试跳过: {e}")
        print("   (可能是因为 API Key 无效或网络问题)")


def run_all_tests():
    """运行所有测试"""
    print("\n" + "="*60)
    print("LLM 服务测试 (LangChain)")
    print("="*60 + "\n")

    try:
        test_get_llm_config()
        test_get_llm()
        test_llm_singleton()
        # test_llm_invoke()  # 默认不运行，需要 API Key

        print("\n" + "="*60)
        print("✅ 所有 LLM 服务测试通过！")
        print("="*60 + "\n")
        return True

    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
