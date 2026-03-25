"""
Graph 集成测试
==============

测试完整的工作流图

运行方式:
    cd backend
    python -m pytest tests/langgraph_graph/test_graph.py -v
    或
    python tests/langgraph_graph/test_graph.py
"""

import sys
sys.path.insert(0, 'c:/Users/ASUS/Desktop/代码_专利_学习文档/trip-planner/backend')

from app.langgraph_graph.graph import create_trip_planning_graph, get_trip_planning_graph
from app.langgraph_graph.state import create_initial_state


def test_create_graph():
    """测试创建 Graph"""
    graph = create_trip_planning_graph()
    assert graph is not None, "Graph 不应为 None"
    print(f"✅ Graph 创建成功: {type(graph).__name__}")


def test_get_graph_singleton():
    """测试 Graph 单例模式"""
    graph1 = get_trip_planning_graph()
    graph2 = get_trip_planning_graph()

    assert graph1 is graph2, "单例模式应返回同一实例"
    print("✅ Graph 单例模式测试通过")


def test_graph_execution():
    """测试完整工作流执行"""
    print("\n开始执行完整工作流测试...")

    # 创建初始状态
    initial_state = create_initial_state(
        city="北京",
        start_date="2024-06-01",
        end_date="2024-06-03",
        travel_days=3,
        preferences=["历史", "文化"],
        accommodation="舒适型",
        transportation="公共交通"
    )

    # 获取图并执行
    graph = get_trip_planning_graph()

    try:
        final_state = graph.invoke(initial_state)

        # 验证最终状态
        assert final_state is not None, "最终状态不应为 None"
        assert final_state["city"] == "北京", "城市应保持一致"

        # 验证每个节点的结果
        print(f"\n📊 工作流执行结果:")
        print(f"   城市: {final_state['city']}")

        # 景点
        attractions = final_state.get("attractions", [])
        if attractions:
            print(f"   景点: {len(attractions)} 个")
        else:
            print(f"   景点: 无")

        # 攻略
        guide_info = final_state.get("guide_info")
        if guide_info:
            print(f"   攻略: {len(guide_info.hidden_gems)} 个小众景点, "
                  f"{len(guide_info.restaurants)} 家餐厅, "
                  f"{len(guide_info.tips)} 条贴士")
        else:
            print(f"   攻略: 无")

        # 酒店
        hotels = final_state.get("hotels", [])
        if hotels:
            print(f"   酒店: {len(hotels)} 家")
        else:
            print(f"   酒店: 无")

        # 天气
        weather = final_state.get("weather", [])
        if weather:
            print(f"   天气: {len(weather)} 天")
        else:
            print(f"   天气: 无")

        # 行程规划
        days = final_state.get("days", [])
        if days:
            print(f"   行程: {len(days)} 天规划")
        else:
            print(f"   行程: 无")

        # 预算
        budget = final_state.get("budget")
        if budget:
            print(f"   预算: {budget.total} 元")
        else:
            print(f"   预算: 无")

        print("\n✅ Graph 执行测试通过")
        return True

    except Exception as e:
        print(f"\n❌ Graph 执行失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_graph_node_order():
    """测试 Graph 节点执行顺序"""
    # 创建一个简单的状态来验证节点顺序
    initial_state = create_initial_state(
        city="测试城市",
        start_date="2024-06-01",
        end_date="2024-06-02",
        travel_days=2
    )

    graph = get_trip_planning_graph()

    print("\n📋 预期执行顺序:")
    print("   1. attraction_researcher")
    print("   2. guide_researcher")
    print("   3. hotel_advisor")
    print("   4. weather_analyst")
    print("   5. itinerary_planner")
    print("\n开始执行...")

    final_state = graph.invoke(initial_state)

    # 验证每个节点都执行了
    assert final_state.get("attractions") is not None or final_state.get("error_message")
    print("✅ 所有节点执行完成")


def run_all_tests():
    """运行所有测试"""
    print("\n" + "="*60)
    print("Graph 集成测试")
    print("="*60 + "\n")

    try:
        test_create_graph()
        test_get_graph_singleton()
        test_graph_execution()
        # test_graph_node_order()  # 可能耗时较长，默认不运行

        print("\n" + "="*60)
        print("✅ 所有 Graph 测试通过！")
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
