"""
LangGraph 版本旅行规划 API - 完整模板
======================================

对照此文件完成 trip_langgraph.py 的实现
"""

from fastapi import APIRouter, HTTPException
from app.models.schemas import TripRequest, TripPlanResponse, TripPlan
from app.langgraph_graph.graph import get_trip_planning_graph
from app.langgraph_graph.state import create_initial_state

router = APIRouter(prefix="/trip", tags=["旅行规划-LangGraph"])


@router.post("/plan-v2", response_model=TripPlanResponse)
async def plan_trip_v2(request: TripRequest):
    """使用 LangGraph 生成旅行计划"""
    try:
        print(f"\n[LangGraph] 请求: {request.city} {request.travel_days}天")

        # 1. 创建初始状态
        initial_state = create_initial_state(
            city=request.city,
            start_date=request.start_date,
            end_date=request.end_date,
            travel_days=request.travel_days,
            preferences=request.preferences or [],
            accommodation=request.accommodation,
            transportation=request.transportation,
            free_text_input=request.free_text_input or ""
        )

        # 2. 获取图
        graph = get_trip_planning_graph()

        # 3. 执行
        final_state = await graph.ainvoke(initial_state)

        # 4. 构建响应
        # 转换 weather 为 dict 列表
        weather_data = final_state.get("weather", [])
        if weather_data and hasattr(weather_data[0], '__dataclass_fields__'):
            weather_info = [{k: getattr(w, k) for k in w.__dataclass_fields__} for w in weather_data]
        else:
            weather_info = weather_data

        # 转换 budget 为 dict
        budget_data = final_state.get("budget")
        if budget_data and hasattr(budget_data, '__dataclass_fields__'):
            budget = {k: getattr(budget_data, k) for k in budget_data.__dataclass_fields__}
        else:
            budget = budget_data

        trip_plan = TripPlan(
            city=final_state["city"],
            start_date=final_state["start_date"],
            end_date=final_state["end_date"],
            days=final_state.get("days", []),
            weather_info=weather_info,
            overall_suggestions=final_state.get("overall_suggestions", ""),
            budget=budget
        )

        return TripPlanResponse(
            success=True,
            message="生成成功(LangGraph)",
            data=trip_plan
        )

    except Exception as e:
        print(f"[LangGraph] 错误: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/health-v2")
async def health_check_v2():
    """健康检查"""
    try:
        graph = get_trip_planning_graph()
        return {
            "status": "healthy",
            "framework": "LangGraph",
            "version": "0.0.48"
        }
    except Exception as e:
        raise HTTPException(status_code=503, detail=str(e))
