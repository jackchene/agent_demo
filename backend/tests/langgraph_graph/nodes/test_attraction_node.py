"""
Attraction Node 测试
=====================

测试景点搜索节点

运行方式:
    cd backend
    python -m pytest tests/langgraph_graph/nodes/test_attraction_node.py -v
    或
    python tests/langgraph_graph/nodes/test_attraction_node.py
"""

import sys
sys.path.insert(0, 'c:/Users/ASUS/Desktop/代码_专利_学习文档/trip-planner/backend')

from app.langgraph_graph.state import create_initial_state
from app.langgraph_graph.nodes.attraction_node import attraction_node, estimate_ticket_price


def test_estimate_ticket_price():
    """测试门票价格估算函数"""
    # 5A 景区
    assert estimate_ticket_price("5A 风景名胜") == 120
    assert estimate_ticket_price("国家5A级景区") == 120

    # 4A 景区/公园
    assert estimate_ticket_price("4A 公园") == 60
    assert estimate_ticket_price("城市公园") == 60

    # 博物馆
    assert estimate_ticket_price("博物馆") == 30
    assert estimate_ticket_price("纪念馆") == 30

    # 默认
    assert estimate_ticket_price("其他") == 50
    assert estimate_ticket_price("") == 50

    print("✅ estimate_ticket_price 测试通过")


def test_attraction_node_returns_dict():
    """测试 attraction_node 返回字典类型"""
    state = create_initial_state(
        city="北京",
        start_date="2024-06-01",
        end_date="2024-06-03",
        travel_days=3,
        preferences=["历史"]
    )

    result = attraction_node(state)

    # 验证返回类型
    assert isinstance(result, dict), f"期望返回 dict，实际返回 {type(result)}"
    assert "attractions" in result, "结果应包含 attractions 字段"

    print("✅ attraction_node 返回类型测试通过")


def test_attraction_node_structure():
    """测试 attraction_node 返回的数据结构"""
    state = create_initial_state(
        city="上海",
        start_date="2024-06-01",
        end_date="2024-06-03",
        travel_days=3
    )

    result = attraction_node(state)
    attractions = result.get("attractions", [])

    # 如果搜索成功，验证返回的景点结构
    if attractions:
        first = attractions[0]
        # 验证 Attraction 对象有必要的字段
        assert hasattr(first, 'name'), "景点应有 name 属性"
        assert hasattr(first, 'address'), "景点应有 address 属性"
        assert hasattr(first, 'location'), "景点应有 location 属性"
        print(f"✅ 找到 {len(attractions)} 个景点，结构验证通过")
    else:
        # 如果没有结果，应该有错误信息
        assert "error_message" in result, "搜索失败时应返回 error_message"
        print(f"⚠️ 景点搜索返回空结果，错误: {result.get('error_message', '未知')}")


def test_attraction_node_error_handling():
    """测试 attraction_node 错误处理"""
    # 使用无效城市测试错误处理
    state = create_initial_state(
        city="",  # 空城市
        start_date="2024-06-01",
        end_date="2024-06-03",
        travel_days=3
    )

    result = attraction_node(state)

    # 即使出错也应该返回 dict
    assert isinstance(result, dict)
    assert "attractions" in result

    # 如果出错，attractions 应该是空列表
    if result.get("error_message"):
        assert result["attractions"] == []
        print(f"✅ 错误处理测试通过: {result['error_message']}")
    else:
        print("✅ 错误处理测试通过 (无错误)")


def run_all_tests():
    """运行所有测试"""
    print("\n" + "="*60)
    print("Attraction Node 测试")
    print("="*60 + "\n")

    try:
        test_estimate_ticket_price()
        test_attraction_node_returns_dict()
        test_attraction_node_structure()
        test_attraction_node_error_handling()

        print("\n" + "="*60)
        print("✅ 所有 Attraction Node 测试通过！")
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
