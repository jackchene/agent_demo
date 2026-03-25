"""
Guide Node 测试
================

测试攻略检索节点（RAG）

运行方式:
    cd backend
    python -m pytest tests/langgraph_graph/nodes/test_guide_node.py -v
    或
    python tests/langgraph_graph/nodes/test_guide_node.py
"""

import sys
sys.path.insert(0, 'c:/Users/ASUS/Desktop/代码_专利_学习文档/trip-planner/backend')

from app.langgraph_graph.state import create_initial_state
from app.langgraph_graph.nodes.guide_node import guide_node, format_rag_results


def test_format_rag_results():
    """测试 RAG 结果格式化函数"""
    # 模拟 RAG 返回结果
    mock_results = [
        {"title": "小众景点1", "content": "这是内容1" * 100, "source": "攻略1"},
        {"title": "小众景点2", "content": "这是内容2" * 50, "source": "攻略2"},
    ]

    formatted = format_rag_results(mock_results)

    assert len(formatted) == 2
    assert formatted[0]["title"] == "小众景点1"
    assert len(formatted[0]["content"]) <= 300  # 内容应被截断到 300 字

    print("✅ format_rag_results 测试通过")


def test_guide_node_returns_dict():
    """测试 guide_node 返回字典类型"""
    state = create_initial_state(
        city="北京",
        start_date="2024-06-01",
        end_date="2024-06-03",
        travel_days=3
    )

    result = guide_node(state)

    assert isinstance(result, dict), f"期望返回 dict，实际返回 {type(result)}"
    assert "guide_info" in result, "结果应包含 guide_info 字段"

    print("✅ guide_node 返回类型测试通过")


def test_guide_node_structure():
    """测试 guide_node 返回的数据结构"""
    state = create_initial_state(
        city="杭州",
        start_date="2024-06-01",
        end_date="2024-06-03",
        travel_days=3
    )

    result = guide_node(state)
    guide_info = result.get("guide_info")

    assert guide_info is not None, "guide_info 不应为 None"
    assert hasattr(guide_info, 'hidden_gems'), "guide_info 应有 hidden_gems 属性"
    assert hasattr(guide_info, 'restaurants'), "guide_info 应有 restaurants 属性"
    assert hasattr(guide_info, 'tips'), "guide_info 应有 tips 属性"

    # 这些字段应该是列表
    assert isinstance(guide_info.hidden_gems, list)
    assert isinstance(guide_info.restaurants, list)
    assert isinstance(guide_info.tips, list)

    print(f"✅ GuideInfo 结构验证通过")
    print(f"   - 小众景点: {len(guide_info.hidden_gems)} 个")
    print(f"   - 餐厅推荐: {len(guide_info.restaurants)} 个")
    print(f"   - 贴士: {len(guide_info.tips)} 条")


def test_guide_node_error_handling():
    """测试 guide_node 错误处理（RAG 失败时）"""
    # RAG 失败时应返回空结果，不影响流程
    state = create_initial_state(
        city="InvalidCity123",  # 可能不存在的城市
        start_date="2024-06-01",
        end_date="2024-06-03",
        travel_days=3
    )

    result = guide_node(state)

    # 即使出错也应该返回 dict 和 guide_info
    assert isinstance(result, dict)
    assert "guide_info" in result

    guide_info = result["guide_info"]
    # 错误时应该返回空列表
    assert isinstance(guide_info.hidden_gems, list)
    assert isinstance(guide_info.restaurants, list)
    assert isinstance(guide_info.tips, list)

    print("✅ 错误处理测试通过 (RAG 失败时返回空结果)")


def run_all_tests():
    """运行所有测试"""
    print("\n" + "="*60)
    print("Guide Node 测试")
    print("="*60 + "\n")

    try:
        test_format_rag_results()
        test_guide_node_returns_dict()
        test_guide_node_structure()
        test_guide_node_error_handling()

        print("\n" + "="*60)
        print("✅ 所有 Guide Node 测试通过！")
        print("="*60 + "\n")
        return True

    except AssertionError as e:
        print(f"\n❌ 测试失败: {e}")
        return False
    except Exception as e:
        print(f"\n❌ 测试异常: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
