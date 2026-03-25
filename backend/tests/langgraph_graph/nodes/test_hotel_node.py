"""
Hotel Node 测试
================

测试酒店搜索节点

运行方式:
    cd backend
    python -m pytest tests/langgraph_graph/nodes/test_hotel_node.py -v
    或
    python tests/langgraph_graph/nodes/test_hotel_node.py
"""

import sys
sys.path.insert(0, 'c:/Users/ASUS/Desktop/代码_专利_学习文档/trip-planner/backend')

from app.langgraph_graph.state import create_initial_state
from app.langgraph_graph.nodes.hotel_node import hotel_node


def test_hotel_node_returns_dict():
    """测试 hotel_node 返回字典类型"""
    state = create_initial_state(
        city="北京",
        start_date="2024-06-01",
        end_date="2024-06-03",
        travel_days=3,
        accommodation="舒适型"
    )

    result = hotel_node(state)

    assert isinstance(result, dict), f"期望返回 dict，实际返回 {type(result)}"
    assert "hotels" in result, "结果应包含 hotels 字段"

    print("✅ hotel_node 返回类型测试通过")


def test_hotel_node_structure():
    """测试 hotel_node 返回的数据结构"""
    state = create_initial_state(
        city="上海",
        start_date="2024-06-01",
        end_date="2024-06-03",
        travel_days=3,
        accommodation="豪华型"
    )

    result = hotel_node(state)
    hotels = result.get("hotels", [])

    # 验证返回的是 Hotel 对象列表
    if hotels:
        first = hotels[0]
        assert hasattr(first, 'name'), "酒店应有 name 属性"
        assert hasattr(first, 'address'), "酒店应有 address 属性"
        assert hasattr(first, 'type'), "酒店应有 type 属性"
        assert first.type == "豪华型", "酒店类型应匹配输入"
        print(f"✅ 找到 {len(hotels)} 家酒店，结构验证通过")
    else:
        print("⚠️ 酒店搜索返回空结果")


def test_hotel_node_error_handling():
    """测试 hotel_node 错误处理"""
    state = create_initial_state(
        city="",  # 空城市
        start_date="2024-06-01",
        end_date="2024-06-03",
        travel_days=3
    )

    result = hotel_node(state)

    # 即使出错也应该返回 dict
    assert isinstance(result, dict)
    assert "hotels" in result

    if result.get("error_message"):
        assert result["hotels"] == []
        print(f"✅ 错误处理测试通过: {result['error_message']}")
    else:
        print("✅ 错误处理测试通过 (无错误)")


def run_all_tests():
    """运行所有测试"""
    print("\n" + "="*60)
    print("Hotel Node 测试")
    print("="*60 + "\n")

    try:
        test_hotel_node_returns_dict()
        test_hotel_node_structure()
        test_hotel_node_error_handling()

        print("\n" + "="*60)
        print("✅ 所有 Hotel Node 测试通过！")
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
