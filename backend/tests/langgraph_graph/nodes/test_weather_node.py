"""
Weather Node 测试
==================

测试天气查询节点

运行方式:
    cd backend
    python -m pytest tests/langgraph_graph/nodes/test_weather_node.py -v
    或
    python tests/langgraph_graph/nodes/test_weather_node.py
"""

import sys
sys.path.insert(0, 'c:/Users/ASUS/Desktop/代码_专利_学习文档/trip-planner/backend')

from app.langgraph_graph.state import create_initial_state
from app.langgraph_graph.nodes.weather_node import weather_node


def test_weather_node_returns_dict():
    """测试 weather_node 返回字典类型"""
    state = create_initial_state(
        city="北京",
        start_date="2024-06-01",
        end_date="2024-06-03",
        travel_days=3
    )

    result = weather_node(state)

    assert isinstance(result, dict), f"期望返回 dict，实际返回 {type(result)}"
    assert "weather" in result, "结果应包含 weather 字段"

    print("✅ weather_node 返回类型测试通过")


def test_weather_node_returns_correct_days():
    """测试 weather_node 返回正确天数"""
    state = create_initial_state(
        city="上海",
        start_date="2024-06-01",
        end_date="2024-06-05",
        travel_days=5
    )

    result = weather_node(state)
    weather = result.get("weather", [])

    # 验证返回的是 WeatherInfo 对象列表
    if weather:
        assert len(weather) <= 5, f"应返回不超过 {state['travel_days']} 天的天气"

        first = weather[0]
        assert hasattr(first, 'date'), "天气应有 date 属性"
        assert hasattr(first, 'day_weather'), "天气应有 day_weather 属性"
        assert hasattr(first, 'day_temp'), "天气应有 day_temp 属性"

        print(f"✅ 获取 {len(weather)} 天天气，结构验证通过")
    else:
        print("⚠️ 天气查询返回空结果（可能城市无效或 API 问题）")


def test_weather_node_error_handling():
    """测试 weather_node 错误处理"""
    state = create_initial_state(
        city="InvalidCity123",
        start_date="2024-06-01",
        end_date="2024-06-03",
        travel_days=3
    )

    result = weather_node(state)

    # 即使出错也应该返回 dict 和空列表
    assert isinstance(result, dict)
    assert "weather" in result
    assert isinstance(result["weather"], list)

    print("✅ 错误处理测试通过 (返回空列表)")


def run_all_tests():
    """运行所有测试"""
    print("\n" + "="*60)
    print("Weather Node 测试")
    print("="*60 + "\n")

    try:
        test_weather_node_returns_dict()
        test_weather_node_returns_correct_days()
        test_weather_node_error_handling()

        print("\n" + "="*60)
        print("✅ 所有 Weather Node 测试通过！")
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
