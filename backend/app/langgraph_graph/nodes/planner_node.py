"""
行程规划师节点 - 完整模板
==========================

对照此文件完成 planner_node.py 的实现
"""

import json
from datetime import datetime, timedelta
from app.langgraph_graph.state import TripPlanState, Budget
from app.services.llm_service_langchain import get_llm


def planner_node(state: TripPlanState) -> dict:
    """
    行程规划师节点

    职责：
    1. 整合所有信息（景点、酒店、天气、攻略）
    2. 使用 LLM 生成完整行程规划
    """
    print(f"[planner_node] 生成行程规划")

    try:
        llm = get_llm()

        # 构建提示词
        prompt = build_planning_prompt(state)

        # 调用 LLM
        response = llm.invoke(prompt)
        content = response.content

        # 解析 JSON（处理可能的 markdown 格式）
        plan_data = parse_json_response(content)

        # 标准化数据，确保字段完整
        normalized_data = normalize_plan_data(plan_data, state)

        return {
            "days": normalized_data["days"],
            "budget": normalized_data["budget"],
            "overall_suggestions": normalized_data["suggestions"]
        }

    except Exception as e:
        print(f"[planner_node] 错误: {e}")
        return create_fallback_plan(state)


def build_planning_prompt(state: TripPlanState) -> str:
    """构建规划提示词"""

    attractions = state.get("attractions", [])
    hotels = state.get("hotels", [])
    weather = state.get("weather", [])
    guide = state.get("guide_info", None)

    # 处理 guide_info 可能是 dict 或 GuideInfo 对象
    tips = []
    if guide:
        if isinstance(guide, dict):
            tips = guide.get('tips', [])[:3]
        else:
            tips = getattr(guide, 'tips', [])[:3]

    prompt = f"""你是一个专业的旅行规划师。请根据以下信息生成旅行计划。

目的地: {state['city']}
天数: {state['travel_days']}
偏好: {', '.join(state.get('preferences', []))}
住宿要求: {state['accommodation']}
交通方式: {state['transportation']}

景点信息:
{json.dumps([{'name': a.name, 'address': a.address} for a in attractions[:8]], ensure_ascii=False)}

酒店信息:
{json.dumps([{'name': h.name, 'address': h.address} for h in hotels[:5]], ensure_ascii=False)}

天气信息:
{json.dumps([{'date': w.date, 'weather': w.day_weather} for w in weather], ensure_ascii=False)}

攻略贴士:
{json.dumps(tips, ensure_ascii=False)}

请输出 JSON 格式:
{{
    "days": [
        {{
            "date": "2024-01-01",
            "day_index": 0,
            "description": "行程描述",
            "transportation": "{state['transportation']}",
            "accommodation": "{state['accommodation']}",
            "attractions": [{{
                "name": "景点名",
                "address": "景点地址",
                "location": {{"longitude": 120.0, "latitude": 30.0}},
                "visit_duration": 120,
                "description": "景点描述",
                "category": "景点类别",
                "ticket_price": 60
            }}],
            "meals": [{{"type": "lunch", "name": "餐厅名", "description": "餐厅描述", "estimated_cost": 50}}],
            "hotel": {{"name": "酒店名", "address": "酒店地址", "location": {{"longitude": 120.0, "latitude": 30.0}}, "type": "舒适型", "estimated_cost": 400}}
        }}
    ],
    "budget": {{
        "total_attractions": 300,
        "total_hotels": 1200,
        "total_meals": 500,
        "total_transportation": 300,
        "total": 2300
    }},
    "suggestions": "总体建议..."
}}

重要：attractions 必须包含以下所有字段：name, address, location, visit_duration, description, category, ticket_price
只输出 JSON，不要其他内容。"""

    return prompt


def parse_json_response(content: str) -> dict:
    """解析 LLM 返回的 JSON，处理各种格式"""
    content = content.strip()
    errors = []

    # 尝试直接解析
    try:
        return json.loads(content)
    except json.JSONDecodeError as e:
        errors.append(f"直接解析失败: {e}")

    # 尝试从 markdown 代码块提取
    if "```json" in content:
        try:
            start = content.find("```json") + 7
            # 如果没有找到结束标记，尝试取到字符串末尾
            end = content.find("```", start)
            if end == -1:
                json_str = content[start:].strip()
            else:
                json_str = content[start:end].strip()
            return json.loads(json_str)
        except Exception as e:
            errors.append(f"```json 解析失败: {e}")

    if "```" in content:
        try:
            start = content.find("```") + 3
            end = content.find("```", start)
            if end == -1:
                json_str = content[start:].strip()
            else:
                json_str = content[start:end].strip()
            return json.loads(json_str)
        except Exception as e:
            errors.append(f"``` 解析失败: {e}")

    # 尝试查找 JSON 对象（匹配最外层的大括号）
    try:
        start = content.find("{")
        if start >= 0:
            # 找到匹配的右大括号
            brace_count = 0
            end = start
            for i, char in enumerate(content[start:]):
                if char == "{":
                    brace_count += 1
                elif char == "}":
                    brace_count -= 1
                    if brace_count == 0:
                        end = start + i + 1
                        break
            if end > start:
                json_str = content[start:end]
                return json.loads(json_str)
    except Exception as e:
        errors.append(f"大括号匹配失败: {e}")

    # 所有尝试失败，打印详细错误
    print(f"[planner_node] JSON 解析错误详情:")
    for err in errors:
        print(f"  - {err}")
    print(f"  原始内容: {content[:500]}...")
    raise ValueError(f"无法解析 JSON 响应")


def normalize_plan_data(plan_data: dict, state: TripPlanState) -> dict:
    """标准化 LLM 返回的数据，确保字段完整"""
    city = state.get("city", "")
    transportation = state.get("transportation", "公共交通")
    accommodation = state.get("accommodation", "舒适型")

    days = plan_data.get("days", [])
    normalized_days = []

    for day in days:
        # 标准化景点数据
        attractions = day.get("attractions", [])
        normalized_attractions = []
        for attr in attractions:
            # 处理 duration 和 visit_duration 的字段映射
            duration = attr.get("visit_duration", attr.get("duration", 120))

            normalized_attr = {
                "name": attr.get("name", "未知景点"),
                "address": attr.get("address", f"{city}"),
                "location": attr.get("location", {"longitude": 120.0, "latitude": 30.0}),
                "visit_duration": duration,
                "description": attr.get("description", ""),
                "category": attr.get("category", "景点"),
                "ticket_price": attr.get("ticket_price", 50)
            }
            normalized_attractions.append(normalized_attr)

        # 标准化酒店数据
        hotel = day.get("hotel", {})
        if not hotel or not isinstance(hotel, dict):
            hotel = {}
        normalized_hotel = {
            "name": hotel.get("name", "推荐酒店"),
            "address": hotel.get("address", f"{city}市中心"),
            "location": hotel.get("location", {"longitude": 120.0, "latitude": 30.0}),
            "type": hotel.get("type", accommodation),
            "estimated_cost": hotel.get("estimated_cost", 400)
        }

        # 标准化餐饮数据
        meals = day.get("meals", [])
        normalized_meals = []
        for meal in meals:
            normalized_meal = {
                "type": meal.get("type", "lunch"),
                "name": meal.get("name", "餐厅推荐"),
                "description": meal.get("description", ""),
                "estimated_cost": meal.get("estimated_cost", 50)
            }
            normalized_meals.append(normalized_meal)

        normalized_day = {
            "date": day.get("date", ""),
            "day_index": day.get("day_index", 0),
            "description": day.get("description", ""),
            "transportation": day.get("transportation", transportation),
            "accommodation": day.get("accommodation", accommodation),
            "attractions": normalized_attractions,
            "hotel": normalized_hotel,
            "meals": normalized_meals
        }
        normalized_days.append(normalized_day)

    # 标准化预算数据
    budget = plan_data.get("budget", {})
    if not isinstance(budget, dict):
        budget = {}
    normalized_budget = {
        "total_attractions": budget.get("total_attractions", 0),
        "total_hotels": budget.get("total_hotels", 0),
        "total_meals": budget.get("total_meals", 0),
        "total_transportation": budget.get("total_transportation", 0),
        "total": budget.get("total", 0)
    }

    return {
        "days": normalized_days,
        "budget": normalized_budget,
        "suggestions": plan_data.get("suggestions", plan_data.get("overall_suggestions", ""))
    }


def create_fallback_plan(state: TripPlanState) -> dict:
    """创建备用方案"""

    start = datetime.strptime(state["start_date"], "%Y-%m-%d")
    days = []
    transportation = state.get("transportation", "高铁")
    accommodation = state.get("accommodation", "舒适型")
    city = state.get("city", "")

    for i in range(state["travel_days"]):
        current = start + timedelta(days=i)
        days.append({
            "date": current.strftime("%Y-%m-%d"),
            "day_index": i,
            "description": f"第{i+1}天行程",
            "transportation": transportation,
            "accommodation": accommodation,
            "attractions": [],
            "meals": [
                {"type": "breakfast", "name": "早餐推荐", "description": "", "estimated_cost": 30},
                {"type": "lunch", "name": "午餐推荐", "description": "", "estimated_cost": 60},
                {"type": "dinner", "name": "晚餐推荐", "description": "", "estimated_cost": 80}
            ],
            "hotel": {"name": "推荐酒店", "address": f"{city}市中心", "location": {"longitude": 120.0, "latitude": 30.0}, "type": accommodation, "estimated_cost": 400}
        })

    return {
        "days": days,
        "budget": {"total": 0, "total_attractions": 0, "total_hotels": 0, "total_meals": 0, "total_transportation": 0},
        "overall_suggestions": "规划生成失败，请重试"
    }
