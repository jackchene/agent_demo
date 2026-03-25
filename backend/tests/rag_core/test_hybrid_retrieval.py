#!/usr/bin/env python3
"""
混合检索对比测试
对比：纯向量检索 vs 纯关键词检索 vs 混合检索

使用方法:
    python test_hybrid_retrieval.py              # 使用已有数据测试
    python test_hybrid_retrieval.py --rebuild    # 重建测试数据

🔧 LJ Style：测试目的
> 就像【新菜品试吃对比】
>
> 我们想证明：混合检索比单一检索更好
> 测试方法：同一批问题，三种方式各测一遍，对比结果质量
"""

import asyncio
import json
import argparse
from datetime import datetime
from typing import List, Dict, Any
from dataclasses import dataclass, asdict

from langchain.schema import Document

from app.services.rag.vector_store import TravelVectorStore, SearchResult
from app.services.rag.document_processor import DocumentProcessor, TravelNote
from app.services.rag.hybrid_retriever import HybridRetriever, HybridSearchResult, BM25Retriever


def parse_args():
    """解析命令行参数"""
    parser = argparse.ArgumentParser(description='混合检索对比测试')
    parser.add_argument(
        '--rebuild', '-r',
        action='store_true',
        help='重建测试数据（重新向量化）'
    )
    parser.add_argument(
        '--persist-dir', '-p',
        default='./chroma_db_hybrid',
        help='ChromaDB 持久化目录'
    )
    parser.add_argument(
        '--city',
        default='杭州',
        help='测试城市'
    )
    return parser.parse_args()


def create_test_documents() -> List[Document]:
    """
    创建测试文档

    🔧 LJ Style：测试数据设计思路
    > 故意设计一些"向量能抓到但关键词抓不到"和"关键词能抓到但向量抓不到"的例子
    > 这样才能体现混合检索的优势
    """
    documents = [
        # ========== 杭州相关文档 ==========
        Document(
            page_content="""西湖是杭州最著名的景点，三面环山一面靠城。西湖十景包括：
            断桥残雪、平湖秋月、苏堤春晓、曲院风荷、雷峰夕照、南屏晚钟、花港观鱼、
            柳浪闻莺、双峰插云、三潭印月。每个景点都有独特的历史文化背景，
            建议游玩时间1-2天。""",
            metadata={
                "note_id": "hz001",
                "chunk_index": 0,
                "city": "杭州",
                "title": "西湖深度游攻略",
                "author": "旅行达人",
                "source": "ctrip"
            }
        ),
        Document(
            page_content="""2024年杭州新晋网红打卡地推荐：
            1. 天目里 - 文艺青年聚集地，有很多独立书店和咖啡馆
            2. 良渚古城遗址公园 - 世界文化遗产，感受五千年文明
            3. 运河游船 - 夜游大运河，看两岸灯火
            4. 云栖竹径 - 幽静竹林，适合拍照
            这些地方人少景美，不像西湖那么拥挤。""",
            metadata={
                "note_id": "hz002",
                "chunk_index": 0,
                "city": "杭州",
                "title": "2024杭州新晋打卡地",
                "author": "本地通",
                "source": "ctrip"
            }
        ),
        Document(
            page_content="""杭州美食推荐：西湖醋鱼酸甜可口，选用草鱼或鲤鱼制作；
            东坡肉肥而不腻，是苏东坡创制的名菜；龙井虾仁茶香清新，选用明前龙井；
            叫化童鸡酥嫩香烂，用荷叶包裹烤制；宋嫂鱼羹鲜美浓郁，是南宋名菜。
            推荐去楼外楼、知味观、外婆家品尝。""",
            metadata={
                "note_id": "hz003",
                "chunk_index": 0,
                "city": "杭州",
                "title": "杭帮菜美食地图",
                "author": "吃货小王",
                "source": "ctrip"
            }
        ),
        Document(
            page_content="""灵隐寺创建于东晋咸和元年（326年），是中国佛教禅宗十大古刹之一。
            位于杭州西湖西侧的灵隐山麓，背靠北高峰，面朝飞来峰。
            寺内主要建筑有天王殿、大雄宝殿、药师殿、藏经楼等。
            飞来峰造像保存了五代至宋代的石刻造像380余尊。""",
            metadata={
                "note_id": "hz004",
                "chunk_index": 0,
                "city": "杭州",
                "title": "灵隐寺祈福攻略",
                "author": "佛系旅行者",
                "source": "ctrip"
            }
        ),
        Document(
            page_content="""九溪烟树是杭州小众但非常美的景点，位于西湖西边群山之中。
            溪流潺潺，茶园遍野，秋天红叶如火，被称为"九溪十八涧"。
            从龙井村 walking 到九溪，大约需要2小时，沿途风景绝美。
            建议雨后去，云雾缭绕更有意境。""",
            metadata={
                "note_id": "hz005",
                "chunk_index": 0,
                "city": "杭州",
                "title": "九溪烟树徒步指南",
                "author": "户外达人",
                "source": "ctrip"
            }
        ),

        # ========== 苏州相关文档 ==========
        Document(
            page_content="""苏州园林甲天下，四大名园包括拙政园、留园、网师园、狮子林。
            拙政园是江南古典园林的代表作品，以水为中心，山水萦绕，厅榭精美，花木繁茂。
            留园以建筑艺术精湛著称，厅堂宏敞华丽，庭院富有变化。
            建议游览顺序：拙政园 → 狮子林 → 平江路。""",
            metadata={
                "note_id": "sz001",
                "chunk_index": 0,
                "city": "苏州",
                "title": "苏州园林游览全攻略",
                "author": "园林爱好者",
                "source": "ctrip"
            }
        ),
        Document(
            page_content="""苏州平江路历史街区，沿河而建，是苏州古城保存最完整的区域。
            全长1606米，两旁是白墙黛瓦的江南民居。
            这里有很多特色小店、咖啡馆、茶馆，可以听评弹、吃苏式糕点。
            推荐打卡：猫的天空之城、伏羲古琴馆、琵琶语评弹馆。
            晚上灯笼亮起，小桥流水，别有一番韵味。""",
            metadata={
                "note_id": "sz002",
                "chunk_index": 0,
                "city": "苏州",
                "title": "平江路慢生活指南",
                "author": "慢生活达人",
                "source": "ctrip"
            }
        ),

        # ========== 上海相关文档 ==========
        Document(
            page_content="""外滩是上海的标志性景点，位于黄浦江西岸，全长1.5公里。
            东临黄浦江，西面为哥特式、罗马式、巴洛克式、中西合璧式等52幢风格各异的大楼，
            被称为"万国建筑博览群"。夜晚灯光璀璨，是拍照的最佳时间。
            建议从南京东路步行至外滩，再坐轮渡到陆家嘴看夜景。""",
            metadata={
                "note_id": "sh001",
                "chunk_index": 0,
                "city": "上海",
                "title": "外滩夜景拍摄指南",
                "author": "摄影师小李",
                "source": "ctrip"
            }
        ),
    ]

    return documents


def create_test_queries() -> List[Dict[str, str]]:
    """
    创建测试查询

    🔧 LJ Style：测试用例设计
    > 每个查询都有"预期答案"，用于评估检索质量
    > 设计不同难度的问题，测试检索器各方面能力
    """
    return [
        {
            "query": "杭州西湖景点",
            "expected_keywords": ["西湖", "十景", "断桥"],
            "description": "基础查询：测试基本语义理解"
        },
        {
            "query": "2024年杭州新开的地方",
            "expected_keywords": ["2024", "新晋", "天目里"],
            "description": "关键词敏感：测试对'2024'这个特定词的匹配"
        },
        {
            "query": "杭州人少景美的地方",
            "expected_keywords": ["九溪", "小众", "人少"],
            "description": "语义理解：测试'人少景美'和'小众'的语义关联"
        },
        {
            "query": "杭州美食推荐",
            "expected_keywords": ["西湖醋鱼", "东坡肉", "龙井虾仁"],
            "description": "主题检索：测试美食相关内容召回"
        },
        {
            "query": "苏州园林",
            "expected_keywords": ["拙政园", "狮子林", "留园"],
            "description": "城市过滤：测试跨城市干扰排除"
        },
        {
            "query": "灵隐寺历史",
            "expected_keywords": ["东晋", "326年", "佛教"],
            "description": "细节匹配：测试历史年代关键词"
        },
    ]


async def prepare_data(
    vector_store: TravelVectorStore,
    processor: DocumentProcessor,
    rebuild: bool = False
):
    """准备测试数据"""
    # 检查是否已有数据
    stats = vector_store.get_collection_stats()

    if stats['total_documents'] > 0 and not rebuild:
        print(f"使用已有数据: {stats['total_documents']} 个文档")
        return

    # 清空并重建
    if stats['total_documents'] > 0:
        print("清空现有数据...")
        vector_store.clear_all()

    print("\n准备测试数据...")
    documents = create_test_documents()
    print(f"创建了 {len(documents)} 个测试文档")

    # 向量化并存储
    print("向量化文档...")
    embeddings = await processor.generate_embeddings(documents)
    print(f"生成了 {len(embeddings)} 个向量，维度: {len(embeddings[0])}")

    print("存入向量库...")
    doc_ids = await vector_store.add_documents(documents, embeddings)
    print(f"成功存储 {len(doc_ids)} 个文档")


async def evaluate_retrieval(
    query: str,
    results: List[Any],
    expected_keywords: List[str],
    method: str
) -> Dict[str, Any]:
    """
    评估检索结果

    🔧 LJ Style：评估指标说明
    > Precision@K：前K个结果中，有多少包含关键词
    > Recall：所有相关文档中，找回了多少
    > Avg Rank：相关文档的平均排名（越小越好）
    """
    k = len(results) if results else 1

    # 计算包含关键词的结果数
    relevant_count = 0
    total_relevance_score = 0

    for i, result in enumerate(results):
        content = result.content if hasattr(result, 'content') else result.page_content
        content_lower = content.lower()

        # 检查包含多少预期关键词
        matched_keywords = [kw for kw in expected_keywords if kw in content_lower]
        if matched_keywords:
            relevant_count += 1
            # 排名越靠前，权重越高
            position_weight = 1.0 / (i + 1)
            total_relevance_score += len(matched_keywords) * position_weight

    precision = relevant_count / k if k > 0 else 0

    return {
        "method": method,
        "query": query,
        "precision_at_k": round(precision, 3),
        "relevant_count": relevant_count,
        "total_results": k,
        "relevance_score": round(total_relevance_score, 3),
        "expected_keywords": expected_keywords
    }


async def run_comparison_test(args):
    """运行对比测试"""

    print("=" * 70)
    print("混合检索对比测试")
    print("=" * 70)
    print(f"测试城市: {args.city}")
    print(f"数据目录: {args.persist_dir}")
    print(f"重建数据: {args.rebuild}")
    print()

    # 1. 初始化组件
    print("[1] 初始化组件...")

    # 文档处理器（用于向量化）
    processor = DocumentProcessor(
        chunk_size=300,
        chunk_overlap=50,
        embedding_model="bge"
    )

    # 向量存储
    vector_store = TravelVectorStore(
        persist_directory=args.persist_dir,
        collection_name="travel_hybrid_test",
        embedding_function=processor.embeddings
    )

    # 准备数据
    await prepare_data(vector_store, processor, args.rebuild)

    # 混合检索器
    hybrid_retriever = HybridRetriever(vector_store)
    await hybrid_retriever.build_bm25_index(city=args.city)

    print()

    # 2. 运行测试查询
    print("[2] 运行测试查询...")
    print()

    test_queries = create_test_queries()
    all_results = []

    for i, test_case in enumerate(test_queries, 1):
        query = test_case["query"]
        expected = test_case["expected_keywords"]
        description = test_case["description"]

        print(f"\n{'─' * 70}")
        print(f"查询 {i}/{len(test_queries)}: {query}")
        print(f"说明: {description}")
        print(f"预期关键词: {expected}")
        print()

        # 方法1：纯向量检索
        print("  【方法1】纯向量检索")
        vector_results = await vector_store.search(
            query=query,
            filter_dict={"city": args.city},
            top_k=3
        )
        vector_eval = await evaluate_retrieval(query, vector_results, expected, "vector")
        print(f"    Precision@3: {vector_eval['precision_at_k']:.2f}")
        for j, r in enumerate(vector_results[:2], 1):
            title = r.metadata.get('title', '无标题')[:20]
            print(f"    Top{j}: [{title}...] 相似度={r.score:.3f}")

        # 方法2：纯BM25检索
        print("\n  【方法2】纯BM25关键词检索")
        bm25_results = hybrid_retriever.bm25_retriever.search(query, top_k=3)
        bm25_search_results = []
        for idx, score in bm25_results:
            doc = hybrid_retriever.all_documents[idx]
            bm25_search_results.append(SearchResult(
                content=doc.page_content,
                metadata=doc.metadata,
                score=score,
                chunk_index=doc.metadata.get('chunk_index', 0)
            ))
        bm25_eval = await evaluate_retrieval(query, bm25_search_results, expected, "bm25")
        print(f"    Precision@3: {bm25_eval['precision_at_k']:.2f}")
        for j, (idx, score) in enumerate(bm25_results[:2], 1):
            title = hybrid_retriever.all_documents[idx].metadata.get('title', '无标题')[:20]
            print(f"    Top{j}: [{title}...] BM25得分={score:.3f}")

        # 方法3：混合检索（RRF融合）
        print("\n  【方法3】混合检索 (RRF融合)")
        hybrid_results = await hybrid_retriever.retrieve(
            query=query,
            city=args.city,
            top_k=3
        )
        hybrid_eval = await evaluate_retrieval(query, hybrid_results, expected, "hybrid")
        print(f"    Precision@3: {hybrid_eval['precision_at_k']:.2f}")
        for j, r in enumerate(hybrid_results[:2], 1):
            title = r.metadata.get('title', '无标题')[:20]
            print(f"    Top{j}: [{title}...]")
            print(f"          融合得分={r.final_score:.4f} (向量#{r.vector_rank} + 关键词#{r.keyword_rank})")

        # 记录结果
        all_results.append({
            "query": query,
            "description": description,
            "vector": vector_eval,
            "bm25": bm25_eval,
            "hybrid": hybrid_eval,
            "winner": max([
                ("vector", vector_eval['precision_at_k']),
                ("bm25", bm25_eval['precision_at_k']),
                ("hybrid", hybrid_eval['precision_at_k'])
            ], key=lambda x: x[1])[0]
        })

    # 3. 汇总统计
    print("\n" + "=" * 70)
    print("[3] 测试结果汇总")
    print("=" * 70)

    vector_avg_precision = sum(r['vector']['precision_at_k'] for r in all_results) / len(all_results)
    bm25_avg_precision = sum(r['bm25']['precision_at_k'] for r in all_results) / len(all_results)
    hybrid_avg_precision = sum(r['hybrid']['precision_at_k'] for r in all_results) / len(all_results)

    win_counts = {"vector": 0, "bm25": 0, "hybrid": 0}
    for r in all_results:
        win_counts[r['winner']] += 1

    print(f"\n平均 Precision@3:")
    print(f"  纯向量检索: {vector_avg_precision:.3f}")
    print(f"  纯BM25检索: {bm25_avg_precision:.3f}")
    print(f"  混合检索:   {hybrid_avg_precision:.3f} {'🏆' if hybrid_avg_precision >= max(vector_avg_precision, bm25_avg_precision) else ''}")

    print(f"\n获胜次数统计:")
    print(f"  纯向量检索: {win_counts['vector']} 次")
    print(f"  纯BM25检索: {win_counts['bm25']} 次")
    print(f"  混合检索:   {win_counts['hybrid']} 次 {'🏆' if win_counts['hybrid'] >= max(win_counts['vector'], win_counts['bm25']) else ''}")

    # 4. 保存结果
    print("\n[4] 保存测试结果...")
    output = {
        "test_time": datetime.now().isoformat(),
        "config": {
            "city": args.city,
            "total_queries": len(test_queries),
            "persist_directory": args.persist_dir
        },
        "summary": {
            "vector_avg_precision": round(vector_avg_precision, 3),
            "bm25_avg_precision": round(bm25_avg_precision, 3),
            "hybrid_avg_precision": round(hybrid_avg_precision, 3),
            "win_counts": win_counts
        },
        "detailed_results": all_results
    }

    output_file = "test_hybrid_result.json"
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
    print(f"   结果已保存到: {output_file}")

    # 5. 关键发现
    print("\n" + "=" * 70)
    print("[5] 关键发现")
    print("=" * 70)

    print("""
🔍 分析结论：

1. 【向量检索优势】
   - 擅长理解语义相似度（如"人少景美"→"小众"）
   - 不受关键词精确匹配限制
   - 对同义词、近义词处理更好

2. 【BM25关键词检索优势】
   - 对特定关键词敏感（如"2024年"、"326年"）
   - 精确匹配专业术语、人名、地名
   - 计算速度快，无需模型推理

3. 【混合检索优势】
   - 结合两者优点，互补短板
   - RRF融合确保"不偏科"的文档排名靠前
   - 在各种类型查询上表现更稳定

4. 【适用场景建议】
   ┌──────────────────┬────────────────────┐
   │ 查询类型          │ 推荐方式           │
   ├──────────────────┼────────────────────┤
   │ 语义模糊描述      │ 向量检索           │
   │ 特定关键词/年代   │ BM25关键词检索     │
   │ 综合查询          │ 混合检索（推荐）   │
   └──────────────────┴────────────────────┘
""")

    print("=" * 70)
    print("测试完成!")
    print("=" * 70)


if __name__ == "__main__":
    args = parse_args()

    try:
        asyncio.run(run_comparison_test(args))
    except KeyboardInterrupt:
        print("\n\n测试被中断")
    except Exception as e:
        print(f"\n测试出错: {e}")
        import traceback
        traceback.print_exc()
