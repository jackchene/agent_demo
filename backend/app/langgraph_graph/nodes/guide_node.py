"""
攻略研究员节点 - 完整模板
==========================

对照此文件完成 guide_node.py 的实现
"""

from app.langgraph_graph.state import TripPlanState, GuideInfo


def guide_node(state: TripPlanState) -> dict:
    """
    攻略研究员节点（RAG 增强）

    职责：
    1. 从向量数据库检索真实旅行攻略
    2. 提取小众景点、美食推荐、实用贴士
    """
    print(f"[guide_node] 检索攻略: {state['city']}")

    try:
        # 1. 获取混合检索器
        from app.services.rag.hybrid_retriever import get_hybrid_retriever

        retriever = get_hybrid_retriever()
        city = state["city"]

        # 2. 执行多个检索查询
        # 检索小众景点
        gems = retriever.retrieve(
            f"{city} 小众景点", city=city, top_k=5
        )

        # 检索美食
        food = retriever.retrieve(
            f"{city} 美食推荐", city=city, top_k=3
        )

        # 检索贴士
        tips = retriever.retrieve(
            f"{city} 旅游攻略", city=city, top_k=3
        )

        # 3. 整理结果
        guide_info = GuideInfo(
            hidden_gems=format_rag_results(gems),
            restaurants=format_rag_results(food),
            tips=[r.get("content", "")[:150] for r in tips]
        )

        print(f"  检索完成: {len(guide_info.hidden_gems)}个小众景点, "
              f"{len(guide_info.restaurants)}家餐厅")

        return {"guide_info": guide_info}

    except Exception as e:
        print(f"  警告: RAG检索失败 {e}")
        # RAG 失败时返回空结果，不影响整体流程
        return {
            "guide_info": GuideInfo(hidden_gems=[], restaurants=[], tips=[])
        }


def format_rag_results(results: list) -> list:
    """格式化 RAG 检索结果"""
    formatted = []
    for r in results:
        formatted.append({
            "title": r.get("title", "未知"),
            "content": r.get("content", "")[:300]  # 截取前300字
        })
    return formatted
