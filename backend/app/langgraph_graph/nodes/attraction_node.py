"""
景点研究员节点 - 完整模板
==========================

对照此文件完成 attraction_node.py 的实现
"""

from app.langgraph_graph.state import TripPlanState, Attraction, Location
from app.services.amap_service import get_amap_service


def attraction_node(state: TripPlanState) -> dict:
    """
    景点研究员节点

    职责：
    1. 根据用户输入的城市和偏好，搜索景点
    2. 整理景点信息，填充到 state.attractions
    """
    print(f"[attraction_node] 搜索: {state['city']}")

    try:
        # 1. 获取高德地图服务
        amap = get_amap_service()

        # 2. 构建搜索关键词
        city = state["city"]
        preferences = state.get("preferences", [])
        keyword = preferences[0] if preferences else "景点"

        print(f"  搜索关键词: {keyword}")

        # 3. 调用高德API搜索景点
        poi_list = amap.search_poi(keyword, city, offset=15)

        if not poi_list:
            # 如果搜索失败，使用默认关键词重试
            poi_list = amap.search_poi("景点", city, offset=15)

        # 4. 转换为 Attraction 对象
        attractions = []
        for poi in poi_list[:10]:  # 取前10个
            # 解析经纬度
            location_val = poi.get("location", "0,0")
            # 处理 location 可能是 dict 或字符串的情况
            if isinstance(location_val, dict):
                lng = location_val.get("longitude", 0.0)
                lat = location_val.get("latitude", 0.0)
            elif isinstance(location_val, str):
                try:
                    lng, lat = map(float, location_val.split(","))
                except ValueError:
                    lng, lat = 0.0, 0.0
            else:
                lng, lat = 0.0, 0.0

            attraction = Attraction(
                name=poi.get("name", "未知景点"),
                address=poi.get("address", ""),
                location=Location(longitude=lng, latitude=lat),
                category=poi.get("type", ""),
                rating=poi.get("rating", ""),
                ticket_price=estimate_ticket_price(poi.get("type", ""))
            )
            attractions.append(attraction)

        print(f"  找到 {len(attractions)} 个景点")

        return {"attractions": attractions}

    except Exception as e:
        print(f"  错误: {str(e)}")
        # 返回空列表，让工作流继续
        return {
            "attractions": [],
            "error_message": f"景点搜索失败: {str(e)}"
        }


def estimate_ticket_price(poi_type: str) -> int:
    """根据景点类型估算门票价格"""
    type_lower = poi_type.lower()

    if "5a" in type_lower or "风景名胜" in type_lower:
        return 120
    elif "4a" in type_lower or "公园" in type_lower:
        return 60
    elif "博物馆" in type_lower or "纪念馆" in type_lower:
        return 30
    else:
        return 50
