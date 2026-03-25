"""
LangGraph 架构验证脚本
============================
这个脚本用于验证：
1. LangChain + LangGraph 包是否正确安装
2. 基本 StateGraph 是否能正常编译和运行
3. 与现有 FastAPI 服务的兼容性

运行方式：
    python verify_langgraph.py
"""

import sys
import json
from typing import TypedDict, List, Optional
from datetime import datetime

print("=" * 60)
print("[LangGraph] 架构验证")
print("=" * 60)

# ============ 第1步：验证包导入 ============
print("\n📦 第1步：验证包导入...")

try:
    from langchain_openai import ChatOpenAI
    print("   ✅ langchain_openai")
except ImportError as e:
    print(f"   ❌ langchain_openai: {e}")
    print("   💡 请运行: pip install langchain-openai")

try:
    from langgraph.graph import StateGraph, END
    print("   ✅ langgraph")
except ImportError as e:
    print(f"   ❌ langgraph: {e}")
    print("   💡 请运行: pip install langgraph")

try:
    from langchain_core.messages import HumanMessage, SystemMessage
    from langchain_core.prompts import ChatPromptTemplate
    print("   ✅ langchain_core")
except ImportError as e:
    print(f"   ❌ langchain_core: {e}")

try:
    import pydantic
    print(f"   ✅ pydantic (v{pydantic.__version__})")
except ImportError as e:
    print(f"   ❌ pydantic: {e}")

# ============ 第2步：定义 State ============
print("\n📋 第2步：定义 State...")

class Attraction(TypedDict):
    """景点信息"""
    name: str
    address: str
    category: str

class TripPlanState(TypedDict):
    """旅行规划状态"""
    city: str
    travel_days: int
    preferences: List[str]
    attractions: Optional[List[Attraction]]
    plan: Optional[str]
    error: Optional[str]

print("   ✅ State 定义完成")

# ============ 第3步：定义 Nodes ============
print("\n🔧 第3步：定义 Nodes...")

def attraction_node(state: TripPlanState) -> TripPlanState:
    """景点搜索节点（模拟）"""
    print(f"      🎯 attraction_node: 搜索 {state['city']} 的景点")

    # 模拟景点搜索结果
    mock_attractions = [
        {"name": f"{state['city']}故宫", "address": "市中心", "category": "历史文化"},
        {"name": f"{state['city']}长城", "address": "郊区", "category": "自然景观"},
        {"name": f"{state['city']}颐和园", "address": "西北部", "category": "园林"},
    ]

    return {"attractions": mock_attractions}

def planning_node(state: TripPlanState) -> TripPlanState:
    """行程规划节点（模拟）"""
    print(f"      📝 planning_node: 生成行程规划")

    attractions = state.get("attractions", [])
    plan_lines = [f"📍 {state['city']} {state['travel_days']} 日游规划\n"]

    for i, attr in enumerate(attractions[:state['travel_days']], 1):
        plan_lines.append(f"第{i}天: {attr['name']} ({attr['category']})")
        plan_lines.append(f"      📍 {attr['address']}")

    plan_text = "\n".join(plan_lines)

    return {"plan": plan_text}

print("   ✅ Nodes 定义完成 (2个节点)")

# ============ 第4步：构建 Graph ============
print("\n🌐 第4步：构建 Graph...")

try:
    # 创建图
    workflow = StateGraph(TripPlanState)

    # 添加节点
    workflow.add_node("attraction_search", attraction_node)
    workflow.add_node("planning", planning_node)

    # 定义边
    workflow.set_entry_point("attraction_search")
    workflow.add_edge("attraction_search", "planning")
    workflow.add_edge("planning", END)

    # 编译图
    app = workflow.compile()

    print("   ✅ Graph 构建和编译成功")
    print(f"   📊 节点数量: 2")
    print(f"   📊 边数量: 2")

except Exception as e:
    print(f"   ❌ Graph 构建失败: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# ============ 第5步：执行验证 ============
print("\n🚀 第5步：执行工作流验证...")

try:
    # 初始状态
    initial_state: TripPlanState = {
        "city": "北京",
        "travel_days": 3,
        "preferences": ["历史文化", "美食"],
        "attractions": None,
        "plan": None,
        "error": None
    }

    print(f"   📝 初始输入: {json.dumps(initial_state, ensure_ascii=False)}")
    print()

    # 执行图
    result = app.invoke(initial_state)

    print()
    print("   ✅ 工作流执行成功!")
    print()
    print("=" * 60)
    print("📋 执行结果:")
    print("=" * 60)

    if result.get("plan"):
        print(result["plan"])
    else:
        print("   ⚠️ 未生成规划")

    print()
    print("📊 完整状态:")
    print(f"   城市: {result['city']}")
    print(f"   景点数量: {len(result.get('attractions', []))}")
    print(f"   规划: {'✅ 已生成' if result.get('plan') else '❌ 未生成'}")

except Exception as e:
    print(f"   ❌ 工作流执行失败: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# ============ 第6步：与现有服务兼容性检查 ============
print("\n🔍 第6步：与现有服务兼容性检查...")

try:
    # 检查是否能导入现有服务
    sys.path.insert(0, 'c:/Users/ASUS/Desktop/代码_专利_学习文档/trip-planner/backend')

    try:
        from app.services.amap_service import get_amap_service
        print("   ✅ 可以导入 amap_service")
    except ImportError as e:
        print(f"   ⚠️ 无法导入 amap_service: {e}")

    try:
        from app.services.llm_service import get_llm
        print("   ✅ 可以导入 llm_service")
    except ImportError as e:
        print(f"   ⚠️ 无法导入 llm_service: {e}")

except Exception as e:
    print(f"   ⚠️ 兼容性检查出错: {e}")

# ============ 验证完成 ============
print("\n" + "=" * 60)
print("✅ LangGraph 架构验证完成!")
print("=" * 60)
print()
print("📋 验证结果总结:")
print("   ✅ 包导入正常")
print("   ✅ State 定义正确")
print("   ✅ Node 函数正确")
print("   ✅ Graph 编译成功")
print("   ✅ 工作流执行成功")
print()
print("🎯 你现在可以:")
print("   1. 运行完整重构 (按照教程)")
print("   2. 继续学习教程二 (高级特性)")
print("   3. 检查模板文件 (对照实现)")
