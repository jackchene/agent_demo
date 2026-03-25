"""
State 定义 - 完整模板
====================

这个文件是 state.py 的完整实现参考。
你可以对照这个文件来完成 state.py 的骨架文件。

重要说明:
- 使用 @dataclass 定义数据模型（获得 IDE 提示）
- 使用 TypedDict 定义 State（满足 LangGraph 要求）
"""

from typing import TypedDict, List, Optional
from dataclasses import dataclass, field


@dataclass
class Location:
    """位置信息"""
    longitude: float
    latitude: float


@dataclass
class Attraction:
    """景点信息"""
    name: str
    address: str
    location: Location
    category: str = ""
    rating: str = ""
    visit_duration: int = 120  # 建议游览时长（分钟）
    ticket_price: int = 0
    description: str = ""


@dataclass
class Hotel:
    """酒店信息"""
    name: str
    address: str
    location: Optional[Location] = None
    rating: str = ""
    type: str = "舒适型"


@dataclass
class WeatherInfo:
    """天气信息"""
    date: str
    day_weather: str = ""
    night_weather: str = ""
    day_temp: int = 20
    night_temp: int = 15


@dataclass
class GuideInfo:
    """攻略信息（RAG检索结果）"""
    hidden_gems: List[dict] = field(default_factory=list)
    restaurants: List[dict] = field(default_factory=list)
    tips: List[str] = field(default_factory=list)


@dataclass
class Budget:
    """预算信息"""
    total_attractions: int = 0
    total_hotels: int = 0
    total_meals: int = 0
    total_transportation: int = 0
    total: int = 0


class TripPlanState(TypedDict):
    """
    旅行规划工作流的状态

    这是整个工作流的数据载体，每个节点都会读取和更新这个状态。
    """

    # === 用户输入（进入图时就已确定）===
    city: str
    start_date: str
    end_date: str
    travel_days: int
    preferences: List[str]
    accommodation: str
    transportation: str
    free_text_input: str

    # === 节点执行结果（逐个被填充）===
    attractions: Optional[List[Attraction]]
    guide_info: Optional[GuideInfo]
    hotels: Optional[List[Hotel]]
    weather: Optional[List[WeatherInfo]]

    # === 最终输出 ===
    days: Optional[List[dict]]
    overall_suggestions: Optional[str]
    budget: Optional[Budget]

    # === 控制字段 ===
    error_message: Optional[str]
    retry_count: int


def create_initial_state(
    city: str,
    start_date: str,
    end_date: str,
    travel_days: int,
    preferences: List[str] = None,
    accommodation: str = "舒适型",
    transportation: str = "公共交通",
    free_text_input: str = ""
) -> TripPlanState:
    """
    创建初始状态

    在启动工作流前调用，初始化所有字段。
    """
    return TripPlanState(
        city=city,
        start_date=start_date,
        end_date=end_date,
        travel_days=travel_days,
        preferences=preferences or [],
        accommodation=accommodation,
        transportation=transportation,
        free_text_input=free_text_input,

        # 初始化为 None，表示还没被填充
        attractions=None,
        guide_info=None,
        hotels=None,
        weather=None,
        days=None,
        overall_suggestions=None,
        budget=None,

        # 控制字段
        error_message=None,
        retry_count=0
    )
