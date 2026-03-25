"""
混合检索模块 - Hybrid Retriever
结合向量检索 + BM25关键词检索 + RRF融合排序

🔧 LJ Style：为什么需要混合检索？一句话理解
> 就像【考试做题时的"双保险"】
>
> 纯向量检索 = 靠"理解意思"做题（可能漏掉关键词细节）
> 纯关键词检索 = 靠"死记硬背"做题（可能不理解整体语义）
> 混合检索 = 两个都做，综合得分，更稳！

【举例】
用户问："杭州2024年新开的小众咖啡馆"
- 向量检索：理解"杭州"、"小众咖啡馆"的语义 → 找到相关结果
- 关键词检索：精准匹配"2024年"、"新开" → 确保时效性
- RRF融合：两者结果综合排序 → 既相关又准确
"""

import asyncio
import math
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass, field
from collections import defaultdict

try:
    from langchain_core.documents import Document
except ImportError:
    from langchain.schema import Document
import numpy as np

from app.services.rag.vector_store import TravelVectorStore, SearchResult


@dataclass
class HybridSearchResult:
    """混合搜索结果"""
    content: str
    metadata: Dict[str, Any]
    vector_score: float = 0.0      # 向量检索分数 (RRF)
    keyword_score: float = 0.0     # 关键词检索分数 (RRF)
    final_score: float = 0.0       # 融合后的最终分数
    vector_rank: int = 999         # 向量检索排名
    keyword_rank: int = 999        # 关键词检索排名
    chunk_index: int = 0


class BM25Retriever:
    """
    BM25 关键词检索器

    🔧 LJ Style：BM25是什么？
    > 就像【搜索引擎的核心算法】
    >
    > TF-IDF的升级版，专门评估"查询词"和"文档"的相关性
    > - TF (Term Frequency)：词在文档中出现次数（越多越相关）
    > - IDF (Inverse Document Frequency)：词在所有文档中的稀有度（越稀有越重要）
    > - BM25：加入文档长度归一化，避免长文档占优势

    【公式】
    score = IDF * (TF * (k1 + 1)) / (TF + k1 * (1 - b + b * |D|/avgDL))

    其中：
    - k1=1.5：控制TF饱和度（词频再高也有上限）
    - b=0.75：控制文档长度影响（0=不考虑长度，1=完全归一化）
    """

    def __init__(self, k1: float = 1.5, b: float = 0.75):
        """
        初始化 BM25 检索器

        Args:
            k1: TF 饱和度参数（通常 1.2-2.0）
            b: 文档长度归一化参数（通常 0.75）
        """
        self.k1 = k1
        self.b = b
        self.documents: List[Document] = []
        self.tokenized_docs: List[List[str]] = []
        self.idf: Dict[str, float] = {}
        self.avgdl: float = 0.0
        self.doc_freq: Dict[str, int] = defaultdict(int)
        self.N: int = 0

    def fit(self, documents: List[Document]):
        """
        构建 BM25 索引

        🔧 LJ Style：就像【给所有书制作词汇索引】
        > 1. 统计每本书有哪些词（分词）
        > 2. 计算每个词的重要性（IDF）
        > 3. 记录平均书的长度（用于后续比较）
        """
        self.documents = documents
        self.N = len(documents)

        # 分词并统计
        all_terms = set()
        total_length = 0

        for doc in documents:
            # 简单分词：按空格和标点分割
            tokens = self._tokenize(doc.page_content)
            self.tokenized_docs.append(tokens)
            total_length += len(tokens)

            # 统计文档频率（每个词出现在多少文档中）
            unique_terms = set(tokens)
            all_terms.update(unique_terms)
            for term in unique_terms:
                self.doc_freq[term] += 1

        # 计算平均文档长度
        self.avgdl = total_length / self.N if self.N > 0 else 0

        # 计算 IDF
        for term in all_terms:
            # IDF = log((N - n + 0.5) / (n + 0.5) + 1)
            n = self.doc_freq[term]
            self.idf[term] = math.log((self.N - n + 0.5) / (n + 0.5) + 1)

        print(f"BM25 索引构建完成: {self.N} 个文档, {len(all_terms)} 个词")

    def search(self, query: str, top_k: int = 10) -> List[Tuple[int, float]]:
        """
        执行 BM25 检索

        Args:
            query: 查询文本
            top_k: 返回结果数量

        Returns:
            (文档索引, BM25分数) 列表，按分数降序

        🔧 LJ Style：就像【在索引卡片中找最匹配的书】
        > 1. 把查询拆成关键词
        > 2. 计算每本书与这些关键词的匹配度
        > 3. 按匹配度排序返回
        """
        query_tokens = self._tokenize(query)

        scores = []
        for idx, doc_tokens in enumerate(self.tokenized_docs):
            score = self._calc_bm25_score(query_tokens, doc_tokens)
            if score > 0:
                scores.append((idx, score))

        # 按分数降序排序
        scores.sort(key=lambda x: x[1], reverse=True)
        return scores[:top_k]

    def _calc_bm25_score(self, query_tokens: List[str], doc_tokens: List[str]) -> float:
        """计算单个文档的 BM25 分数"""
        if not doc_tokens:
            return 0.0

        score = 0.0
        doc_len = len(doc_tokens)
        token_counts = defaultdict(int)

        # 统计文档中每个词的出现次数
        for token in doc_tokens:
            token_counts[token] += 1

        # 计算 BM25 分数
        for term in query_tokens:
            if term not in self.idf:
                continue

            tf = token_counts[term]
            if tf == 0:
                continue

            idf = self.idf[term]
            numerator = tf * (self.k1 + 1)
            denominator = tf + self.k1 * (1 - self.b + self.b * (doc_len / self.avgdl))
            score += idf * (numerator / denominator)

        return score

    def _tokenize(self, text: str) -> List[str]:
        """
        简单中文分词

        🔧 LJ Style：就像【把句子切成一个个词】
        > "杭州西湖很美" → ["杭州", "西湖", "很美"]
        >
        > 这里用简单规则：2-4字的滑动窗口 + 常用词过滤
        """
        import re

        # 清理文本
        text = re.sub(r'[^\u4e00-\u9fa5a-zA-Z0-9]', ' ', text)
        text = text.lower().strip()

        tokens = []

        # 提取中文字符的2-4元组
        chars = [c for c in text if '\u4e00' <= c <= '\u9fa5']
        for n in [2, 3, 4]:
            for i in range(len(chars) - n + 1):
                token = ''.join(chars[i:i+n])
                tokens.append(token)

        # 提取英文单词
        words = re.findall(r'[a-zA-Z]+', text)
        tokens.extend(words)

        # 过滤停用词
        stopwords = {'的', '了', '在', '是', '我', '有', '和', '就', '不', '人', '都', '一', '一个', '上', '也', '很', '到', '说', '要', '去', '你', '会', '着', '没有', '看', '好', '自己', '这'}
        tokens = [t for t in tokens if t not in stopwords and len(t) > 1]

        return tokens


class HybridRetriever:
    """
    混合检索器：向量检索 + BM25关键词检索 + RRF融合

    🔧 LJ Style：三种检索方式对比
    ┌─────────────┬─────────────────┬────────────────┬──────────────┐
    │   检索方式   │     优点        │     缺点       │   适用场景    │
    ├─────────────┼─────────────────┼────────────────┼──────────────┤
    │  向量检索    │ 理解语义相似     │ 关键词不敏感   │ "找类似的"   │
    │  BM25       │ 关键词精准匹配   │ 不理解语义     │ "找确切的"   │
    │  混合+RRF   │ 两者优点结合     │ 计算量稍大     │ "又快又准"   │
    └─────────────┴─────────────────┴────────────────┴──────────────┘

    【使用示例】
    retriever = HybridRetriever(vector_store)
    results = await retriever.retrieve("杭州小众景点", city="杭州", top_k=5)
    """

    def __init__(
        self,
        vector_store: TravelVectorStore,
        rrf_k: int = 60,
        vector_weight: float = 1.0,
        keyword_weight: float = 1.0
    ):
        """
        初始化混合检索器

        Args:
            vector_store: 向量存储实例
            rrf_k: RRF 融合参数（默认60，越大则排名差异影响越小）
            vector_weight: 向量检索权重
            keyword_weight: 关键词检索权重

        🔧 LJ Style：RRF_k参数调优
        > k=60 是论文推荐值，相当于：
        > - 排名第1的文档：得分为 1/61 = 0.0164
        > - 排名第10的文档：得分为 1/70 = 0.0143
        > - 差距不大，避免单一检索方式主导结果
        >
        > 如果想让排名差异更明显：调小k（如k=10）
        > 如果想让排名差异更平缓：调大k（如k=100）
        """
        self.vector_store = vector_store
        self.rrf_k = rrf_k
        self.vector_weight = vector_weight
        self.keyword_weight = keyword_weight
        self.bm25_retriever: Optional[BM25Retriever] = None
        self.all_documents: List[Document] = []

    async def build_bm25_index(self, city: Optional[str] = None):
        """
        为指定城市构建 BM25 索引

        Args:
            city: 城市名称（None则构建全局索引）
        """
        # 从向量库获取所有文档
        if city:
            raw_results = self.vector_store.get_documents_by_filter(
                filter_dict={"city": city},
                limit=10000
            )
        else:
            # 获取所有文档
            raw_results = self.vector_store.get_documents_by_filter(
                filter_dict={},
                limit=10000
            )

        # 转换为 Document 对象
        self.all_documents = [
            Document(
                page_content=r['content'],
                metadata=r['metadata']
            )
            for r in raw_results
        ]

        # 构建 BM25 索引
        self.bm25_retriever = BM25Retriever()
        self.bm25_retriever.fit(self.all_documents)

        print(f"BM25 索引构建完成: {len(self.all_documents)} 个文档")

    async def retrieve(
        self,
        query: str,
        city: Optional[str] = None,
        top_k: int = 10,
        use_vector: bool = True,
        use_keyword: bool = True
    ) -> List[HybridSearchResult]:
        """
        执行混合检索

        Args:
            query: 查询文本
            city: 城市过滤
            top_k: 返回结果数
            use_vector: 是否使用向量检索
            use_keyword: 是否使用关键词检索

        Returns:
            融合排序后的结果列表

        🔧 LJ Style：检索流程图解
        ┌─────────────────────────────────────────────┐
        │  用户查询: "杭州西湖小众景点"                │
        │              ↓                              │
        │  ┌─────────────────┐  ┌─────────────────┐  │
        │  │   向量检索分支   │  │  关键词检索分支  │  │
        │  │                 │  │                 │  │
        │  │ ① 查询向量化    │  │ ① 查询分词      │  │
        │  │    ↓            │  │    ↓            │  │
        │  │ ② ANN最近邻搜索 │  │ ② BM25计算分数  │  │
        │  │    ↓            │  │    ↓            │  │
        │  │ ③ 返回Top-K     │  │ ③ 返回Top-K     │  │
        │  │    ↓            │  │    ↓            │  │
        │  │ 排名: [A:1, B:2,│  │ 排名: [B:1, C:2,│  │
        │  │       C:3, D:4] │  │       A:3, E:4] │  │
        │  └────────┬────────┘  └────────┬────────┘  │
        │           └──────────┬──────────┘         │
        │                      ↓                    │
        │              ┌───────────────┐            │
        │              │   RRF 融合    │            │
        │              │               │            │
        │              │ A: 1/61+1/63  │            │
        │              │ B: 1/62+1/61  │ ← 最高！   │
        │              │ C: 1/63+1/62  │            │
        │              │               │            │
        │              └───────┬───────┘            │
        │                      ↓                    │
        │              返回排序后结果 [B, A, C...]  │
        └─────────────────────────────────────────────┘
        """
        # 确保 BM25 索引已构建
        if use_keyword and self.bm25_retriever is None:
            await self.build_bm25_index(city)

        # 执行向量检索
        vector_results: List[SearchResult] = []
        if use_vector:
            vector_results = await self.vector_store.search(
                query=query,
                top_k=top_k * 2,  # 多取一些用于融合
                filter_dict={"city": city} if city else None
            )

        # 执行 BM25 检索
        keyword_results: List[Tuple[int, float]] = []
        if use_keyword and self.bm25_retriever:
            keyword_results = self.bm25_retriever.search(query, top_k=top_k * 2)

        # RRF 融合
        fused_results = self._rrf_fusion(
            vector_results,
            keyword_results,
            top_k
        )

        return fused_results

    def _rrf_fusion(
        self,
        vector_results: List[SearchResult],
        keyword_results: List[Tuple[int, float]],
        top_k: int
    ) -> List[HybridSearchResult]:
        """
        RRF (Reciprocal Rank Fusion) 融合排序

        🔧 LJ Style：RRF 算法详解
        > 公式：score = Σ 1 / (k + rank)
        >
        > 假设 k=60：
        > ┌────────┬──────────┬───────────┬───────────┐
        > │ 文档   │ 向量排名 │ 关键词排名│ RRF得分   │
        > ├────────┼──────────┼───────────┼───────────┤
        > │ A      │ 1        │ 5         │ 0.0164+0.0154=0.0318 │
        > │ B      │ 3        │ 2         │ 0.0159+0.0161=0.0320 │ ← 最高！
        > │ C      │ 2        │ 8         │ 0.0161+0.0147=0.0308 │
        > └────────┴──────────┴───────────┴───────────┘
        >
        > 【为什么B最高？】
        > B在两个检索中表现都很稳定（第3和第2）
        > A虽然向量检索第1，但关键词只排第5
        > RRF鼓励"不偏科"的文档！
        """
        # 文档得分字典
        doc_scores: Dict[str, Dict[str, Any]] = defaultdict(lambda: {
            'vector_rank': 999,
            'keyword_rank': 999,
            'content': '',
            'metadata': {}
        })

        # 记录向量检索排名
        for rank, result in enumerate(vector_results, 1):
            doc_id = result.metadata.get('note_id', '') + '_' + str(result.chunk_index)
            doc_scores[doc_id]['vector_rank'] = rank
            doc_scores[doc_id]['content'] = result.content
            doc_scores[doc_id]['metadata'] = result.metadata
            doc_scores[doc_id]['chunk_index'] = result.chunk_index

        # 记录关键词检索排名
        for rank, (doc_idx, bm25_score) in enumerate(keyword_results, 1):
            if doc_idx < len(self.all_documents):
                doc = self.all_documents[doc_idx]
                doc_id = doc.metadata.get('note_id', '') + '_' + str(doc.metadata.get('chunk_index', 0))
                doc_scores[doc_id]['keyword_rank'] = rank
                doc_scores[doc_id]['content'] = doc.page_content
                doc_scores[doc_id]['metadata'] = doc.metadata
                doc_scores[doc_id]['chunk_index'] = doc.metadata.get('chunk_index', 0)
                doc_scores[doc_id]['bm25_score'] = bm25_score

        # 计算 RRF 分数
        results = []
        for doc_id, info in doc_scores.items():
            # RRF 公式
            vector_rrf = self.vector_weight / (self.rrf_k + info['vector_rank'])
            keyword_rrf = self.keyword_weight / (self.rrf_k + info['keyword_rank'])
            final_score = vector_rrf + keyword_rrf

            results.append(HybridSearchResult(
                content=info['content'],
                metadata=info['metadata'],
                vector_score=vector_rrf,
                keyword_score=keyword_rrf,
                final_score=final_score,
                vector_rank=info['vector_rank'],
                keyword_rank=info['keyword_rank'],
                chunk_index=info.get('chunk_index', 0)
            ))

        # 按最终分数降序排序
        results.sort(key=lambda x: x.final_score, reverse=True)
        return results[:top_k]

    def format_results(self, results: List[HybridSearchResult]) -> str:
        """
        格式化检索结果为字符串

        Args:
            results: 检索结果列表

        Returns:
            格式化的结果文本
        """
        if not results:
            return "未找到相关结果"

        output = []
        output.append(f"找到 {len(results)} 个相关结果：\n")

        for i, r in enumerate(results, 1):
            title = r.metadata.get('title', '无标题')[:30]
            city = r.metadata.get('city', '未知')
            author = r.metadata.get('author', '未知')

            output.append(f"[{i}] {title}...")
            output.append(f"    城市: {city} | 作者: {author}")
            output.append(f"    融合得分: {r.final_score:.4f} (向量:{r.vector_score:.4f} 关键词:{r.keyword_score:.4f})")
            output.append(f"    排名: 向量#{r.vector_rank} 关键词#{r.keyword_rank}")
            output.append(f"    内容: {r.content[:150]}...")
            output.append("")

        return "\n".join(output)


async def test_hybrid_search():
    """简单测试混合检索"""
    print("=" * 60)
    print("混合检索测试")
    print("=" * 60)

    # 创建测试数据
    test_docs = [
        Document(page_content="杭州西湖风景优美，断桥残雪是著名景点", metadata={"note_id": "1", "chunk_index": 0, "city": "杭州", "title": "西湖攻略"}),
        Document(page_content="西湖龙井茶产自杭州，是中国十大名茶", metadata={"note_id": "2", "chunk_index": 0, "city": "杭州", "title": "龙井茶介绍"}),
        Document(page_content="苏州园林甲天下，拙政园是江南园林代表", metadata={"note_id": "3", "chunk_index": 0, "city": "苏州", "title": "苏州园林"}),
        Document(page_content="杭州美食有西湖醋鱼、东坡肉、叫化鸡", metadata={"note_id": "4", "chunk_index": 0, "city": "杭州", "title": "杭州美食"}),
    ]

    # 测试 BM25
    print("\n[1] 测试 BM25 检索")
    bm25 = BM25Retriever()
    bm25.fit(test_docs)

    results = bm25.search("杭州西湖", top_k=3)
    print(f"查询'杭州西湖'，找到 {len(results)} 个结果")
    for idx, score in results:
        print(f"  文档{idx}: {test_docs[idx].page_content[:20]}... (得分: {score:.4f})")

    print("\n[2] 测试 RRF 融合")
    # 模拟向量检索结果（不同顺序）
    from app.services.rag.vector_store import SearchResult

    vector_results = [
        SearchResult(content=test_docs[0].page_content, metadata=test_docs[0].metadata, score=0.9, chunk_index=0),
        SearchResult(content=test_docs[1].page_content, metadata=test_docs[1].metadata, score=0.8, chunk_index=0),
        SearchResult(content=test_docs[2].page_content, metadata=test_docs[2].metadata, score=0.7, chunk_index=0),
    ]

    # 模拟关键词检索结果（不同顺序）
    keyword_results = [(1, 2.5), (0, 2.0), (3, 1.5)]  # (doc_idx, score)

    print("向量检索排名: [0, 1, 2]")
    print("关键词检索排名: [1, 0, 3]")

    # 手动计算 RRF
    k = 60
    doc_scores = {}

    for rank, r in enumerate(vector_results, 1):
        doc_id = r.metadata.get('note_id', '')
        doc_scores[doc_id] = doc_scores.get(doc_id, 0) + 1 / (k + rank)

    for rank, (doc_idx, _) in enumerate(keyword_results, 1):
        doc_id = test_docs[doc_idx].metadata.get('note_id', '')
        doc_scores[doc_id] = doc_scores.get(doc_id, 0) + 1 / (k + rank)

    print("\nRRF 融合得分:")
    sorted_scores = sorted(doc_scores.items(), key=lambda x: x[1], reverse=True)
    for doc_id, score in sorted_scores:
        print(f"  文档{doc_id}: {score:.4f}")

    print("\n文档0和文档1的综合得分最高，因为它们在两个检索中都排名靠前！")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(test_hybrid_search())
