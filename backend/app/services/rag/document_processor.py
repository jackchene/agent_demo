"""
RAG 文档处理模块
负责文本清洗、分块、向量化
"""

import re
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from datetime import datetime

from bs4 import BeautifulSoup
from langchain.schema import Document
from langchain.text_splitter import RecursiveCharacterTextSplitter


@dataclass
class TravelNote:
    """旅行笔记数据类"""
    id: str
    source: str
    city: str
    title: str
    content: str
    author: str
    author_id: str
    likes: int
    views: int = 0
    tags: List[str] = None
    images: List[str] = None
    url: str = ""
    publish_time: Optional[datetime] = None
    tips: Dict[str, Any] = None


class DocumentProcessor:
    """
    文档处理器：清洗、分块、向量化

    处理流程:
    1. 清洗HTML标签和特殊字符
    2. 文本分块 (Chunking)
    3. 生成Embedding向量
    """

    def __init__(
        self,
        chunk_size: int = 500,
        chunk_overlap: int = 100,
        embedding_model: str = "openai"  # 或 "bge"
    ):
        """
        初始化文档处理器

        Args:
            chunk_size: 每块最大字符数
            chunk_overlap: 块间重叠字符数
            embedding_model: 向量化模型选择
        """
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.embedding_model = embedding_model

        # 初始化文本分割器
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            separators=["\n\n", "\n", "。", "；", " ", ""],
            length_function=len,
        )

        # 初始化Embedding模型
        self.embeddings = self._init_embeddings()

    def _init_embeddings(self):
        """初始化Embedding模型"""
        if self.embedding_model == "openai":
            try:
                from langchain_openai import OpenAIEmbeddings
                import os

                # 读取 API Key 和 Base URL（支持多种环境变量名）
                api_key = os.getenv("OPENAI_API_KEY") or os.getenv("LLM_API_KEY")
                base_url = os.getenv("OPENAI_BASE_URL") or os.getenv("LLM_BASE_URL")

                if not api_key:
                    print("警告: 未设置 OPENAI_API_KEY 或 LLM_API_KEY，向量化功能不可用")
                    return None

                # 检测是否为智谱 AI (GLM)
                if base_url and "bigmodel.cn" in base_url:
                    # 智谱 AI 使用不同的嵌入模型名称
                    embedding_model = "embedding-3"
                    print(f"   检测到智谱 AI API，使用嵌入模型: {embedding_model}")
                else:
                    # 标准 OpenAI
                    embedding_model = "text-embedding-3-small"

                return OpenAIEmbeddings(
                    model=embedding_model,
                    api_key=api_key,
                    base_url=base_url if base_url else None,
                )
            except ImportError:
                print("警告: langchain-openai 未安装，向量化功能不可用")
                return None
        elif self.embedding_model == "bge":
            try:
                # 直接使用 sentence-transformers，避免 langchain-huggingface 依赖问题
                from sentence_transformers import SentenceTransformer

                class BGEEmbeddings:
                    """简单的 BGE Embeddings 包装器"""
                    def __init__(self, model_name="BAAI/bge-small-zh-v1.5"):
                        print(f"   正在加载 BGE 模型: {model_name}...")
                        self.model = SentenceTransformer(model_name)
                        print("   模型加载完成")

                    async def aembed_documents(self, texts):
                        """异步嵌入文档"""
                        import asyncio
                        loop = asyncio.get_event_loop()
                        return await loop.run_in_executor(
                            None,
                            lambda: self.model.encode(texts).tolist()
                        )

                    async def aembed_query(self, text):
                        """异步嵌入查询"""
                        import asyncio
                        loop = asyncio.get_event_loop()
                        return await loop.run_in_executor(
                            None,
                            lambda: self.model.encode(text).tolist()
                        )

                return BGEEmbeddings()
            except ImportError:
                print("警告: sentence-transformers 未安装，向量化功能不可用")
                return None
        elif self.embedding_model is None:
            # 测试模式，不加载模型
            return None
        else:
            raise ValueError(f"不支持的模型: {self.embedding_model}")

    def process_travel_note(self, note: TravelNote) -> List[Document]:
        """
        处理单篇旅行笔记

        Args:
            note: TravelNote 对象

        Returns:
            Document 列表，每个包含文本块和元数据
        """
        # 1. 清洗内容
        clean_content = self._clean_text(note.content)

        # 2. 构建元数据
        metadata = {
            'source': note.source,
            'city': note.city,
            'title': note.title,
            'author': note.author,
            'likes': note.likes,
            'views': note.views,
            'url': note.url,
            'tags': note.tags or [],
            'note_id': note.id,
        }

        # 3. 文本分块
        chunks = self._split_text(clean_content, metadata)

        return chunks

    def _clean_text(self, text: str) -> str:
        """
        清洗文本内容

        - 去除HTML标签
        - 去除特殊字符
        - 去除多余空白
        - 去除无意义的公告文字
        """
        if not text:
            return ""

        # 如果包含HTML标签，先解析
        if '<' in text and '>' in text:
            soup = BeautifulSoup(text, 'html.parser')
            text = soup.get_text(separator='\n', strip=True)

        # 去除特定公告文字
        announcements = [
            "公告：亲爱的用户：感谢您对游记业务的长久支持。",
            "由于战略方向的调整，我们将于2025-11-30 23:59 停止游记业务的运维。",
            "您已发布的游记会继续保留，但不再提供'编辑'功能。",
            "后续您可以通过【发布笔记】，记录您的美好旅行。",
        ]
        for announcement in announcements:
            text = text.replace(announcement, "")

        # 去除特殊字符，但保留中文标点
        text = re.sub(r'[\u200b\ufeff\xa0]', '', text)

        # 去除多余空白行
        lines = [line.strip() for line in text.split('\n') if line.strip()]
        text = '\n'.join(lines)

        # 去除连续的空格
        text = re.sub(r' +', ' ', text)

        return text.strip()

    def _split_text(self, text: str, metadata: Dict) -> List[Document]:
        """
        将文本分割成块

        Args:
            text: 清洗后的文本
            metadata: 元数据

        Returns:
            Document 列表
        """
        if not text:
            return []

        # 使用 LangChain 的文本分割器
        documents = self.text_splitter.create_documents(
            texts=[text],
            metadatas=[metadata]
        )

        # 为每个块添加额外信息
        for i, doc in enumerate(documents):
            doc.metadata['chunk_index'] = i
            doc.metadata['chunk_total'] = len(documents)
            # 添加块标题（前50字）
            doc.metadata['chunk_preview'] = doc.page_content[:50] + "..."

        return documents

    async def generate_embeddings(self, documents: List[Document]) -> List[List[float]]:
        """
        为文档生成 Embedding 向量

        Args:
            documents: Document 列表

        Returns:
            向量列表，每个向量是 float 列表
        """
        texts = [doc.page_content for doc in documents]

        # 批量生成向量
        vectors = await self.embeddings.aembed_documents(texts)

        return vectors

    def process_batch(
        self,
        notes: List[TravelNote],
        batch_size: int = 10
    ) -> Dict[str, Any]:
        """
        批量处理旅行笔记

        Args:
            notes: TravelNote 列表
            batch_size: 批处理大小

        Returns:
            处理结果统计
        """
        all_documents = []
        stats = {
            'total_notes': len(notes),
            'processed_notes': 0,
            'total_chunks': 0,
            'failed_notes': [],
        }

        for i, note in enumerate(notes):
            try:
                documents = self.process_travel_note(note)
                all_documents.extend(documents)

                stats['processed_notes'] += 1
                stats['total_chunks'] += len(documents)

                print(f"处理进度: {i+1}/{len(notes)} - {note.title[:30]}... "
                      f"生成 {len(documents)} 个 chunks")

            except Exception as e:
                print(f"处理失败: {note.title} - {e}")
                stats['failed_notes'].append({
                    'id': note.id,
                    'title': note.title,
                    'error': str(e)
                })

        return {
            'documents': all_documents,
            'stats': stats
        }
