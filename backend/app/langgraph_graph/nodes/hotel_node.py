"""
酒店顾问节点 - 完整模板
========================

对照此文件完成 hotel_node.py 的实现
"""

from app.langgraph_graph.state import TripPlanState, Hotel, Location
from app.services.amap_service import get_amap_service


def hotel_node(state: TripPlanState) -> dict:
    """
    酒店顾问节点

    职责：
    1. 根据城市和住宿类型搜索酒店
    2. 整理酒店信息
    """
    print(f"[hotel_node] 搜索酒店: {state['city']}")

    try:
        amap = get_amap_service()
        city = state["city"]
        hotel_type = state.get("accommodation", "酒店")

        # 搜索酒店
        poi_list = amap.search_poi(
            f"{hotel_type} 酒店", city, offset=10
        )

        # 转换为 Hotel 对象
        hotels = []
        for poi in poi_list[:8]:
            loc_str = poi.get("location", "0,0")
            try:
                lng, lat = map(float, loc_str.split(","))
            except:
                lng, lat = 0.0, 0.0

            hotels.append(Hotel(
                name=poi.get("name", ""),
                address=poi.get("address", ""),
                location=Location(longitude=lng, latitude=lat),
                rating=poi.get("rating", ""),
                type=hotel_type
            ))

        print(f"  找到 {len(hotels)} 家酒店")
        return {"hotels": hotels}

    except Exception as e:
        print(f"  错误: {str(e)}")
        return {"hotels": [], "error_message": f"酒店搜索失败: {str(e)}"}
