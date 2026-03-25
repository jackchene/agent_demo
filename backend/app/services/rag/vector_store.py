"""
RAG 向量存储模块
基于 ChromaDB 实现向量存储和相似度检索

🔧 LJ Style：什么是向量存储？一句话理解
> 就像【图书馆的索引系统】
>
> 想象你要在一个有100万本书的图书馆找"杭州美食"相关内容：
> - 没有索引：一本一本翻（太慢了！）
> - 有索引：直接查目录找到相关书架（秒级！）
>
> 向量数据库 = 给每段文本生成一个"语义指纹"（向量），
> 相似的内容指纹也相似，检索时通过比对指纹快速找到相关内容。
"""

import os
import uuid
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime

import chromadb
from chromadb.config import Settings
from langchain.schema import Document


@dataclass
class SearchResult:
    """搜索结果数据类"""
    content: str
    metadata: Dict[str, Any]
    score: float  # 相似度分数 (0-1, 越接近1越相似)
    chunk_index: int


class TravelVectorStore:
    """
    旅行知识向量存储

    功能:
    1. 存储文档向量到 ChromaDB
    2. 基于语义相似度检索相关内容
    3. 支持按城市、标签等元数据过滤

    🔧 LJ Style：类初始化参数解读
    > 就像【租房时的配置选择】
>    > - persist_directory: 房子位置（数据存哪）
    > - collection_name: 房间号（数据集合名称）
    > - embedding_function: 翻译器（把文字转成向量的工具）
    """

    def __init__(
        self,
        persist_directory: str = "./chroma_db",
        collection_name: str = "travel_knowledge",
        embedding_function = None,
        distance_metric: str = "cosine"
    ):
        """
        初始化向量存储

        Args:
            persist_directory: 数据持久化目录
            collection_name: 集合名称（类似数据库表名）
            embedding_function: 向量化函数（如果为None，需要外部提供向量）
            distance_metric: 距离度量方式 (cosine/l2/ip)
                - cosine: 余弦相似度（推荐，不受文本长度影响）
                - l2: 欧氏距离
                - ip: 内积
        """
        self.persist_directory = persist_directory
        self.collection_name = collection_name
        self.embedding_function = embedding_function
        self.distance_metric = distance_metric

        # 确保目录存在
        os.makedirs(persist_directory, exist_ok=True)

        # 初始化 ChromaDB 客户端
        # 🔧 LJ Style：Settings 配置解读
        # > 就像【手机APP的设置页】
        # > - persist_directory: 数据保存位置（类似微信聊天记录保存路径）
        # > - anonymized_telemetry: 是否发送匿名统计（隐私设置）
        self.client = chromadb.PersistentClient(
            path=persist_directory,
            settings=Settings(
                anonymized_telemetry=False,  # 关闭匿名统计
            )
        )

        # 获取或创建集合（类似 SQL 的表）
        # 🔧 LJ Style：Collection 解读
        # > 就像【Excel 的工作表】
        # > - 一个 Collection = 一张工作表
        # > - documents: 存储的原始文本（A列）
        # > - embeddings: 向量数据（B列，不可见但用于计算）
        # > - metadatas: 元数据（C列及以后，记录额外信息）
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": distance_metric}  # 设置距离度量方式
        )

        print(f"向量存储初始化完成")
        print(f"  - 存储路径: {persist_directory}")
        print(f"  - 集合名称: {collection_name}")
        print(f"  - 距离度量: {distance_metric}")
        print(f"  - 现有文档数: {self.collection.count()}")

    async def add_documents(
        self,
        documents: List[Document],
        embeddings: Optional[List[List[float]]] = None
    ) -> List[str]:
        """
        添加文档到向量库

        Args:
            documents: Document 列表
            embeddings: 预计算的向量（如果为None，使用 embedding_function 生成）

        Returns:
            文档ID列表

        🔧 LJ Style：添加文档流程
        > 就像【给新书编目入库】
        > 1. 给每本书分配唯一编号（生成ID）
        > 2. 扫描书的内容生成指纹（计算embedding）
        > 3. 记录书的元数据（作者、出版社等）
        > 4. 把书和指纹一起放入书架（存入数据库）
        """
        if not documents:
            return []

        # 生成唯一ID
        ids = [str(uuid.uuid4()) for _ in documents]

        # 提取文本内容
        texts = [doc.page_content for doc in documents]

        # 准备元数据
        metadatas = []
        for doc in documents:
            meta = doc.metadata.copy()
            # 确保所有值都是 ChromaDB 支持的类型
            meta = self._sanitize_metadata(meta)
            meta['added_at'] = datetime.now().isoformat()
            metadatas.append(meta)

        # 获取向量
        if embeddings is None and self.embedding_function is not None:
            # 使用 embedding_function 生成向量
            embeddings = await self.embedding_function.aembed_documents(texts)
        elif embeddings is None:
            raise ValueError("必须提供 embeddings 或 embedding_function")

        # 批量添加到 ChromaDB
        # 🔧 LJ Style：add 参数解读
        # > ids: 每本书的条形码（唯一标识）
        # > embeddings: 书的指纹（用于比对）
        # > documents: 书的原文（返回结果时展示）
        # > metadatas: 书的档案（作者、出版社、分类等）
        self.collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=texts,
            metadatas=metadatas
        )

        print(f"成功添加 {len(documents)} 个文档到向量库")
        return ids

    async def search(
        self,
        query: str,
        top_k: int = 5,
        filter_dict: Optional[Dict[str, Any]] = None,
        embedding: Optional[List[float]] = None
    ) -> List[SearchResult]:
        """
        语义搜索

        Args:
            query: 查询文本
            top_k: 返回结果数量
            filter_dict: 元数据过滤条件
                示例: {"city": "杭州", "tags": ["美食"]}
            embedding: 预计算的查询向量（如果为None，自动生成）

        Returns:
            SearchResult 列表

        🔧 LJ Style：搜索流程
        > 就像【在图书馆找书】
        > 1. 告诉管理员你想找什么（输入query）
        > 2. 管理员把你描述转成指纹（query向量化）
        > 3. 比对所有书的指纹找最接近的（相似度计算）
        > 4. 返回最相关的前N本书（top_k结果）
        """
        # 获取查询向量
        if embedding is None and self.embedding_function is not None:
            embedding = await self.embedding_function.aembed_query(query)
        elif embedding is None:
            raise ValueError("必须提供 embedding 或 embedding_function")

        # 执行搜索
        # 🔧 LJ Style：query 参数解读
        # > query_embeddings: 你的需求指纹
        # > n_results: 最多找几本
        # > where: 筛选条件（只要某出版社的书）
        # > include: 返回时要哪些信息
        results = self.collection.query(
            query_embeddings=[embedding],
            n_results=top_k,
            where=filter_dict,
            include=["documents", "metadatas", "distances"]
        )

        # 解析结果
        search_results = []
        if results['ids'] and len(results['ids'][0]) > 0:
            for i in range(len(results['ids'][0])):
                # 距离转相似度分数
                # cosine距离范围[0,2]，越接近0越相似
                # 转换为[0,1]分数，1表示完全相同
                distance = results['distances'][0][i]
                score = 1 - (distance / 2) if self.distance_metric == "cosine" else 1 - distance

                result = SearchResult(
                    content=results['documents'][0][i],
                    metadata=results['metadatas'][0][i],
                    score=round(score, 4),
                    chunk_index=results['metadatas'][0][i].get('chunk_index', 0)
                )
                search_results.append(result)

        return search_results

    async def search_by_city(
        self,
        query: str,
        city: str,
        top_k: int = 5
    ) -> List[SearchResult]:
        """
        按城市过滤搜索

        Args:
            query: 查询文本
            city: 城市名称（如"杭州"）
            top_k: 返回结果数量

        Returns:
            SearchResult 列表
        """
        return await self.search(
            query=query,
            top_k=top_k,
            filter_dict={"city": city}
        )

    def get_collection_stats(self) -> Dict[str, Any]:
        """
        获取集合统计信息

        Returns:
            统计信息字典
        """
        count = self.collection.count()

        # 获取所有元数据中的城市分布
        if count > 0:
            results = self.collection.get(
                include=["metadatas"]
            )
            cities = {}
            sources = {}
            for meta in results['metadatas']:
                city = meta.get('city', '未知')
                cities[city] = cities.get(city, 0) + 1

                source = meta.get('source', '未知')
                sources[source] = sources.get(source, 0) + 1
        else:
            cities = {}
            sources = {}

        return {
            "total_documents": count,
            "collection_name": self.collection_name,
            "persist_directory": self.persist_directory,
            "distance_metric": self.distance_metric,
            "city_distribution": cities,
            "source_distribution": sources
        }

    def delete_collection(self):
        """删除整个集合（危险操作！）"""
        self.client.delete_collection(self.collection_name)
        print(f"集合 {self.collection_name} 已删除")

    def clear_all(self):
        """清空集合中所有数据"""
        # 获取所有ID并删除
        results = self.collection.get()
        if results['ids']:
            self.collection.delete(ids=results['ids'])
            print(f"已清空 {len(results['ids'])} 个文档")
        else:
            print("集合已经是空的")

    def _sanitize_metadata(self, metadata: Dict[str, Any]) -> Dict[str, Any]:
        """
        清理元数据，确保只包含 ChromaDB 支持的类型

        ChromaDB 只支持: str, int, float, bool
        """
        sanitized = {}
        for key, value in metadata.items():
            if isinstance(value, (str, int, float, bool)):
                sanitized[key] = value
            elif isinstance(value, list):
                # 列表转为逗号分隔字符串
                sanitized[key] = ", ".join(str(v) for v in value)
            elif value is None:
                sanitized[key] = ""
            else:
                sanitized[key] = str(value)
        return sanitized

    def get_documents_by_filter(
        self,
        filter_dict: Dict[str, Any],
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """
        根据过滤条件获取文档

        Args:
            filter_dict: 过滤条件
            limit: 最大返回数量

        Returns:
            文档列表
        """
        results = self.collection.get(
            where=filter_dict,
            limit=limit,
            include=["documents", "metadatas"]
        )

        documents = []
        for i in range(len(results['ids'])):
            documents.append({
                'id': results['ids'][i],
                'content': results['documents'][i],
                'metadata': results['metadatas'][i]
            })

        return documents
