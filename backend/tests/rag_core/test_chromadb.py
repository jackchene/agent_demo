#!/usr/bin/env python3
"""
ChromaDB 向量存储测试脚本
测试向量存储、检索、过滤功能

使用方法:
    python test_chromadb.py                    # 基础测试（需已有处理好的数据）
    python test_chromadb.py --with-embedding   # 包含向量化测试（需BGE模型）
    python test_chromadb.py --clear            # 清空现有数据

🔧 LJ Style：测试流程说明
> 就像【新餐厅试营业】
> 1. 准备食材（加载/生成测试数据）
> 2. 食材入库（存储到ChromaDB）
> 3. 顾客点菜（模拟搜索查询）
> 4. 上菜评价（检查结果质量）
"""

import asyncio
import json
import sys
import argparse
from datetime import datetime
from typing import List

from langchain.schema import Document

from app.services.rag.vector_store import TravelVectorStore, SearchResult
from app.services.rag.document_processor import DocumentProcessor, TravelNote


def parse_args():
    """解析命令行参数"""
    parser = argparse.ArgumentParser(description='ChromaDB 向量存储测试')
    parser.add_argument(
        '--with-embedding', '-e',
        action='store_true',
        help='包含向量化测试（需要下载BGE模型）'
    )
    parser.add_argument(
        '--clear', '-c',
        action='store_true',
        help='清空现有向量库数据'
    )
    parser.add_argument(
        '--persist-dir', '-p',
        default='./chroma_db',
        help='ChromaDB 持久化目录'
    )
    return parser.parse_args()


def create_sample_documents() -> List[Document]:
    """创建示例文档用于测试"""

    # 模拟已处理好的 chunks
    sample_docs = [
        Document(
            page_content="""西湖是杭州最著名的景点，位于杭州市区西部，三面环山，一面靠城。
            西湖十景包括：断桥残雪、平湖秋月、苏堤春晓、曲院风荷、雷峰夕照、南屏晚钟、
            花港观鱼、柳浪闻莺、双峰插云、三潭印月。每个景点都有独特的历史文化背景。""",
            metadata={
                "source": "ctrip",
                "city": "杭州",
                "title": "杭州西湖深度游攻略",
                "author": "旅行达人小王",
                "note_id": "hz001",
                "chunk_index": 0,
                "tags": "西湖,景点,十景"
            }
        ),
        Document(
            page_content="""断桥残雪位于白堤东端，是西湖十景之一。传说中白娘子与许仙
            在此相会，因此成为情侣们必打卡的景点。冬季雪后，桥的阳面冰雪融化，阴面
            仍有残雪，从远处看桥似断非断，故名"断桥残雪"。""",
            metadata={
                "source": "ctrip",
                "city": "杭州",
                "title": "杭州西湖深度游攻略",
                "author": "旅行达人小王",
                "note_id": "hz001",
                "chunk_index": 1,
                "tags": "断桥,白娘子,传说"
            }
        ),
        Document(
            page_content="""苏堤春晓是西湖十景之首，全长2.8公里，连接南山路与北山路。
            春天时，苏堤上桃红柳绿，景色宜人。建议清晨或傍晚漫步，人少景美。
            可以租一辆自行车骑行，也可以慢慢步行欣赏。""",
            metadata={
                "source": "ctrip",
                "city": "杭州",
                "title": "杭州西湖深度游攻略",
                "author": "旅行达人小王",
                "note_id": "hz001",
                "chunk_index": 2,
                "tags": "苏堤,春天,骑行"
            }
        ),
        Document(
            page_content="""杭州美食以杭帮菜为代表，清淡鲜美，注重原汁原味。
            推荐菜品：西湖醋鱼（酸甜可口）、东坡肉（肥而不腻）、龙井虾仁（茶香清新）、
            叫化童鸡（酥嫩香烂）、宋嫂鱼羹（鲜美浓郁）。推荐去楼外楼、知味观品尝。""",
            metadata={
                "source": "ctrip",
                "city": "杭州",
                "title": "杭州美食地图",
                "author": "吃货小李",
                "note_id": "hz002",
                "chunk_index": 0,
                "tags": "美食,杭帮菜,西湖醋鱼"
            }
        ),
        Document(
            page_content="""灵隐寺是中国佛教禅宗十大古刹之一，位于杭州西湖西侧的灵隐山麓。
            创建于东晋咸和元年（326年），距今已有1600多年历史。寺内主要建筑有天王殿、
            大雄宝殿、药师殿等。飞来峰造像也是必看的景点。""",
            metadata={
                "source": "ctrip",
                "city": "杭州",
                "title": "灵隐寺祈福攻略",
                "author": "佛系旅行者",
                "note_id": "hz003",
                "chunk_index": 0,
                "tags": "灵隐寺,佛教,古建筑"
            }
        ),
        Document(
            page_content="""苏州园林甲天下，拙政园、留园、网师园、狮子林并称苏州四大名园。
            拙政园是江南园林的代表，以水为中心，山水萦绕，厅榭精美。
            建议游玩时间2-3小时，春秋季最佳，可以避开节假日人流。""",
            metadata={
                "source": "ctrip",
                "city": "苏州",
                "title": "苏州园林游览指南",
                "author": "园林爱好者",
                "note_id": "sz001",
                "chunk_index": 0,
                "tags": "园林,拙政园,古典"
            }
        ),
        Document(
            page_content="""苏州平江路是保存最完整的历史街区，沿河而建，小桥流水人家。
            这里有很多特色小店、咖啡馆、茶馆，适合慢逛。晚上灯笼亮起，别有一番韵味。
            可以听评弹，吃苏式糕点，体验老苏州的生活气息。""",
            metadata={
                "source": "ctrip",
                "city": "苏州",
                "title": "苏州平江路漫步",
                "author": "慢生活达人",
                "note_id": "sz002",
                "chunk_index": 0,
                "tags": "平江路,历史街区,评弹"
            }
        ),
    ]

    return sample_docs


def create_mock_embeddings(documents: List[Document], dim: int = 512) -> List[List[float]]:
    """
    创建模拟的embedding向量（用于测试存储功能）

    🔧 LJ Style：为什么用模拟向量？
    > 就像【餐厅试菜先用样品摆盘】
    > 真实向量需要下载大模型（几百MB到几个GB）
    > 测试存储功能时，先用随机向量验证流程是否正确
    > 等流程跑通了，再换成真实模型
    """
    import random
    random.seed(42)  # 固定种子，保证可重复

    embeddings = []
    for doc in documents:
        # 使用文档内容哈希的一部分来生成确定性的"伪向量"
        # 相同内容的文档会产生相同的向量，这样测试更稳定
        content_hash = hash(doc.page_content) % 10000
        random.seed(content_hash)

        # 生成随机但确定性的向量
        vector = [random.uniform(-1, 1) for _ in range(dim)]

        # 归一化（让向量长度为1，符合真实embedding特点）
        import math
        norm = math.sqrt(sum(x**2 for x in vector))
        vector = [x / norm for x in vector]

        embeddings.append(vector)

    return embeddings


async def test_vector_store(args):
    """测试向量存储功能"""

    print("=" * 70)
    print("ChromaDB 向量存储测试")
    print("=" * 70)
    print(f"持久化目录: {args.persist_dir}")
    print(f"向量化模式: {'真实BGE模型' if args.with_embedding else '模拟向量'}")
    print()

    # 1. 初始化向量存储
    print("[1] 初始化 TravelVectorStore...")

    processor = None
    if args.with_embedding:
        # 使用真实BGE模型
        print("   加载 BGE 嵌入模型（首次需要下载）...")
        processor = DocumentProcessor(
            chunk_size=300,
            chunk_overlap=50,
            embedding_model="bge"
        )
        embedding_func = processor.embeddings
    else:
        # 不使用embedding函数，传入预计算向量
        embedding_func = None

    vector_store = TravelVectorStore(
        persist_directory=args.persist_dir,
        collection_name="travel_knowledge",
        embedding_function=embedding_func,
        distance_metric="cosine"
    )
    print()

    # 2. 清空数据（如果需要）
    if args.clear:
        print("[2] 清空现有数据...")
        vector_store.clear_all()
        print()

    # 3. 准备测试数据
    print("[3] 准备测试数据...")
    documents = create_sample_documents()
    print(f"   创建了 {len(documents)} 个示例文档")

    # 为每个文档打印简要信息
    for i, doc in enumerate(documents, 1):
        city = doc.metadata.get('city', '未知')
        title = doc.metadata.get('title', '无标题')[:20]
        print(f"   文档{i}: [{city}] {title}... ({len(doc.page_content)}字)")
    print()

    # 4. 添加文档到向量库
    print("[4] 添加文档到向量库...")

    if args.with_embedding:
        # 使用真实向量化（DocumentProcessor会自动处理）
        doc_ids = await vector_store.add_documents(documents)
    else:
        # 使用模拟向量
        print("   生成模拟向量...")
        embeddings = create_mock_embeddings(documents, dim=512)
        print(f"   向量维度: {len(embeddings[0])}")
        doc_ids = await vector_store.add_documents(documents, embeddings=embeddings)

    print(f"   成功添加，文档ID示例: {doc_ids[0][:8]}...")
    print()

    # 5. 查看统计信息
    print("[5] 查看集合统计信息...")
    stats = vector_store.get_collection_stats()
    print(f"   总文档数: {stats['total_documents']}")
    print(f"   城市分布: {stats['city_distribution']}")
    print(f"   来源分布: {stats['source_distribution']}")
    print()

    # 6. 测试搜索功能
    print("[6] 测试语义搜索...")

    if args.with_embedding:
        # 真实向量搜索
        test_queries = [
            "杭州西湖有哪些景点",
            "苏州园林推荐",
            "杭州有什么好吃的",
        ]

        for query in test_queries:
            print(f"\n   查询: '{query}'")
            results = await vector_store.search(query, top_k=3)

            for i, result in enumerate(results, 1):
                city = result.metadata.get('city', '未知')
                print(f"   结果{i}: [{city}] 相似度={result.score:.3f}")
                print(f"          {result.content[:60]}...")
    else:
        # 模拟向量搜索（需要预计算查询向量）
        print("   模拟向量模式：使用预定义查询向量测试")

        # 创建一些"模拟查询"
        test_cases = [
            ("杭州西湖", {"city": "杭州", "content_keywords": ["西湖"]}),
            ("苏州园林", {"city": "苏州", "content_keywords": ["园林"]}),
            ("杭州美食", {"city": "杭州", "content_keywords": ["美食"]}),
        ]

        for query_text, expected in test_cases:
            print(f"\n   查询: '{query_text}'")

            # 生成模拟查询向量（这里简化处理，实际应该用相同方式生成）
            query_embedding = create_mock_embeddings(
                [Document(page_content=query_text, metadata={})],
                dim=512
            )[0]

            results = await vector_store.search(
                query=query_text,
                embedding=query_embedding,
                top_k=3
            )

            for i, result in enumerate(results, 1):
                city = result.metadata.get('city', '未知')
                title = result.metadata.get('title', '无标题')[:15]
                print(f"   结果{i}: [{city}] {title}... 相似度={result.score:.3f}")

    print()

    # 7. 测试城市过滤搜索
    print("[7] 测试城市过滤搜索...")

    for city in ["杭州", "苏州"]:
        print(f"\n   查询 '{city}' 的相关内容:")

        if args.with_embedding:
            results = await vector_store.search_by_city(
                query=f"{city}旅游推荐",
                city=city,
                top_k=2
            )
        else:
            # 模拟模式：直接使用filter获取
            results_raw = vector_store.get_documents_by_filter(
                filter_dict={"city": city},
                limit=2
            )
            # 转换为SearchResult格式
            results = [
                SearchResult(
                    content=r['content'],
                    metadata=r['metadata'],
                    score=1.0,  # 模拟分数
                    chunk_index=r['metadata'].get('chunk_index', 0)
                )
                for r in results_raw
            ]

        for i, result in enumerate(results, 1):
            title = result.metadata.get('title', '无标题')[:20]
            print(f"   结果{i}: {title}...")
            print(f"          {result.content[:50]}...")

    print()

    # 8. 保存测试结果
    print("[8] 保存测试结果...")
    output = {
        "test_time": datetime.now().isoformat(),
        "config": {
            "persist_directory": args.persist_dir,
            "embedding_mode": "bge" if args.with_embedding else "mock",
            "total_documents": len(documents)
        },
        "stats": stats,
        "sample_results": [
            {
                "query": "杭州西湖景点",
                "top_result": "见上文输出"
            }
        ]
    }

    output_file = "test_chromadb_result.json"
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
    print(f"   结果已保存到: {output_file}")
    print()

    print("=" * 70)
    print("测试完成!")
    print("=" * 70)
    print()
    print("📌 后续建议:")
    print("   1. 查看持久化目录:", args.persist_dir)
    print("   2. 使用 --with-embedding 参数测试真实向量化")
    print("   3. 使用 --clear 参数清空数据重新测试")
    print()


if __name__ == "__main__":
    args = parse_args()

    try:
        asyncio.run(test_vector_store(args))
    except KeyboardInterrupt:
        print("\n\n测试被中断")
    except Exception as e:
        print(f"\n测试出错: {e}")
        import traceback
        traceback.print_exc()
