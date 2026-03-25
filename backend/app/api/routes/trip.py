"""旅行规划API路由 - 【已废弃，使用 trip_langgraph.py】

⚠️  警告: 此模块使用旧版CrewAI实现，已移动到 agents_deprecated/
    请使用 /api/trip/plan-v2 (LangGraph版本)
"""

import warnings
from fastapi import APIRouter, HTTPException
from ...models.schemas import (
    TripRequest,
    TripPlanResponse,
    ErrorResponse
)

router = APIRouter(prefix="/trip", tags=["旅行规划-已废弃"])


@router.post(
    "/plan",
    response_model=TripPlanResponse,
    summary="生成旅行计划",
    description="根据用户输入的旅行需求,生成详细的旅行计划"
)
async def plan_trip(request: TripRequest):
    """
    生成旅行计划

    Args:
        request: 旅行请求参数

    Returns:
        旅行计划响应
    """
    warnings.warn(
        "/api/trip/plan 已废弃，请使用 /api/trip/plan-v2 (LangGraph版本)",
        DeprecationWarning,
        stacklevel=2
    )

    raise HTTPException(
        status_code=410,  # Gone
        detail={
            "error": "此API已废弃",
            "message": "CrewAI版本已移除，请使用 /api/trip/plan-v2 (LangGraph版本)",
            "new_endpoint": "/api/trip/plan-v2",
            "migration_guide": "https://github.com/your-repo/docs/langgraph_tutorial/README.md"
        }
    )


@router.get(
    "/health",
    summary="健康检查",
    description="检查旅行规划服务是否正常"
)
async def health_check():
    """健康检查 - 已废弃"""
    return {
        "status": "deprecated",
        "service": "trip-planner",
        "framework": "CrewAI (已移除)",
        "message": "此端点已废弃，请使用 /api/trip/health-v2 (LangGraph版本)"
    }
