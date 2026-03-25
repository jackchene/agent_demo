"""
天气分析师节点 - 完整模板
==========================

对照此文件完成 weather_node.py 的实现
"""

from app.langgraph_graph.state import TripPlanState, WeatherInfo
from app.services.amap_service import get_amap_service


def weather_node(state: TripPlanState) -> dict:
    """
    天气分析师节点

    职责：
    1. 查询旅行期间的天气预报
    2. 整理天气信息
    """
    print(f"[weather_node] 查询天气: {state['city']}")

    try:
        amap = get_amap_service()
        weather_list = amap.get_weather(state["city"])

        # 截取所需天数
        days = state.get("travel_days", 3)
        weather = []

        for w in weather_list[:days]:
            weather.append(WeatherInfo(
                date=w.get("date", ""),
                day_weather=w.get("day_weather", ""),
                night_weather=w.get("night_weather", ""),
                day_temp=int(w.get("day_temp", 20)),
                night_temp=int(w.get("night_temp", 15))
            ))

        print(f"  获取 {len(weather)} 天天气")
        return {"weather": weather}

    except Exception as e:
        print(f"  错误: {str(e)}")
        return {"weather": []}
