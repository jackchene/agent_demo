"""
LangGraph 工作流定义 - 完整模板
=================================

对照此文件完成 graph.py 的实现
"""

from langgraph.graph import StateGraph, END
from app.langgraph_graph.state import TripPlanState

# 导入所有节点
from app.langgraph_graph.nodes.attraction_node import attraction_node
from app.langgraph_graph.nodes.guide_node import guide_node
from app.langgraph_graph.nodes.hotel_node import hotel_node
from app.langgraph_graph.nodes.weather_node import weather_node
from app.langgraph_graph.nodes.planner_node import planner_node


def create_trip_planning_graph():
    """
    创建旅行规划工作流图

    流程:
        START -> attraction -> guide -> hotel -> weather -> planner -> END
    """

    # 1. 创建工作流
    workflow = StateGraph(TripPlanState)

    # 2. 添加节点
    workflow.add_node("attraction_researcher", attraction_node)
    workflow.add_node("guide_researcher", guide_node)
    workflow.add_node("hotel_advisor", hotel_node)
    workflow.add_node("weather_analyst", weather_node)
    workflow.add_node("itinerary_planner", planner_node)

    # 3. 设置入口
    workflow.set_entry_point("attraction_researcher")

    # 4. 添加边（顺序执行）
    workflow.add_edge("attraction_researcher", "guide_researcher")
    workflow.add_edge("guide_researcher", "hotel_advisor")
    workflow.add_edge("hotel_advisor", "weather_analyst")
    workflow.add_edge("weather_analyst", "itinerary_planner")
    workflow.add_edge("itinerary_planner", END)

    # 5. 编译
    return workflow.compile()


# 单例模式
_trip_graph = None


def get_trip_planning_graph():
    """获取图实例（单例）"""
    global _trip_graph
    if _trip_graph is None:
        _trip_graph = create_trip_planning_graph()
    return _trip_graph
