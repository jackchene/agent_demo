"""
State 模块测试
================

测试 State 定义和数据类

运行方式:
    cd backend
    python -m pytest tests/langgraph_graph/test_state.py -v
    或
    python tests/langgraph_graph/test_state.py
"""

import sys
sys.path.insert(0, 'c:/Users/ASUS/Desktop/代码_专利_学习文档/trip-planner/backend')

from app.langgraph_graph.state import (
    TripPlanState,
    create_initial_state,
    Location,
    Attraction,
    Hotel,
    WeatherInfo,
    GuideInfo,
    Budget
)


def test_location_dataclass():
    """测试 Location 数据类"""
    loc = Location(longitude=116.4074, latitude=39.9042)
    assert loc.longitude == 116.4074
    assert loc.latitude == 39.9042
    print("✅ Location 数据类测试通过")


def test_attraction_dataclass():
    """测试 Attraction 数据类"""
    loc = Location(longitude=116.4074, latitude=39.9042)
    attraction = Attraction(
        name="故宫",
        address="北京市东城区",
        location=loc,
        category="历史文化",
        rating="5A",
        ticket_price=60
    )
    assert attraction.name == "故宫"
    assert attraction.ticket_price == 60
    assert attraction.location.longitude == 116.4074
    print("✅ Attraction 数据类测试通过")


def test_guide_info_dataclass():
    """测试 GuideInfo 数据类"""
    guide = GuideInfo(
        hidden_gems=[{"title": "小众景点", "content": "描述"}],
        restaurants=[{"name": "餐厅", "desc": "美食"}],
        tips=["贴士1", "贴士2"]
    )
    assert len(guide.hidden_gems) == 1
    assert len(guide.tips) == 2
    print("✅ GuideInfo 数据类测试通过")


def test_budget_dataclass():
    """测试 Budget 数据类"""
    budget = Budget(
        total_attractions=300,
        total_hotels=1200,
        total_meals=500,
        total_transportation=300,
        total=2300
    )
    assert budget.total == 2300
    assert budget.total_attractions == 300
    print("✅ Budget 数据类测试通过")


def test_create_initial_state():
    """测试创建初始状态"""
    state = create_initial_state(
        city="北京",
        start_date="2024-06-01",
        end_date="2024-06-03",
        travel_days=3,
        preferences=["历史", "文化"],
        accommodation="舒适型",
        transportation="公共交通",
        free_text_input="希望多安排博物馆"
    )

    # 验证输入字段
    assert state["city"] == "北京"
    assert state["travel_days"] == 3
    assert state["preferences"] == ["历史", "文化"]
    assert state["accommodation"] == "舒适型"

    # 验证中间结果字段初始化为 None
    assert state["attractions"] is None
    assert state["hotels"] is None
    assert state["weather"] is None
    assert state["guide_info"] is None

    # 验证最终结果字段初始化为 None
    assert state["days"] is None
    assert state["budget"] is None
    assert state["overall_suggestions"] is None

    # 验证控制字段
    assert state["error_message"] is None
    assert state["retry_count"] == 0

    print("✅ create_initial_state 测试通过")


def test_state_with_default_values():
    """测试 State 使用默认值"""
    state = create_initial_state(
        city="上海",
        start_date="2024-07-01",
        end_date="2024-07-05",
        travel_days=5
    )

    # 验证默认值
    assert state["preferences"] == []
    assert state["accommodation"] == "舒适型"
    assert state["transportation"] == "公共交通"
    assert state["free_text_input"] == ""

    print("✅ State 默认值测试通过")


def run_all_tests():
    """运行所有测试"""
    print("\n" + "="*60)
    print("State 模块测试")
    print("="*60 + "\n")

    try:
        test_location_dataclass()
        test_attraction_dataclass()
        test_guide_info_dataclass()
        test_budget_dataclass()
        test_create_initial_state()
        test_state_with_default_values()

        print("\n" + "="*60)
        print("✅ 所有 State 测试通过！")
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
