#!/usr/bin/env python3
"""
DocumentProcessor 测试脚本
测试文本清洗、分块、向量化功能

使用方法:
    python test_document_processor.py        # 默认跳过向量化
    python test_document_processor.py --embedding bge     # 使用 BGE 模型
    python test_document_processor.py --embedding openai  # 使用 OpenAI 模型
"""

import asyncio
import json
import sys
import argparse
from datetime import datetime
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, asdict

from app.services.rag.document_processor import DocumentProcessor, TravelNote


def parse_args():
    """解析命令行参数"""
    parser = argparse.ArgumentParser(description='DocumentProcessor 测试')
    parser.add_argument(
        '--embedding', '-e',
        choices=['bge', 'openai', 'none'],
        default='none',
        help='选择向量化模型: bge (免费开源), openai (需API Key), none (跳过)'
    )
    return parser.parse_args()


def load_test_data(file_path: str = "test_ctrip_playwright_result.json") -> List[TravelNote]:
    """加载测试数据"""
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        notes = []
        for item in data:
            note = TravelNote(
                id=item.get('id', ''),
                source=item.get('source', 'ctrip'),
                city=item.get('city', '杭州'),
                title=item.get('title', ''),
                content=item.get('content', ''),
                author=item.get('author', '未知'),
                author_id=item.get('author_id', ''),
                likes=item.get('likes', 0),
                views=item.get('views', 0),
                tags=item.get('tags', []),
                images=item.get('images', []),
                url=item.get('url', ''),
            )
            notes.append(note)

        return notes
    except FileNotFoundError:
        print(f"测试数据文件不存在: {file_path}")
        # 创建示例数据
        return create_sample_data()


def create_sample_data() -> List[TravelNote]:
    """创建示例数据用于测试"""
    sample_content = """
    <div class="content">
        <h1>杭州西湖一日游攻略</h1>
        <p>西湖是杭州最著名的景点，有着悠久的历史和美丽的风景。</p>
        <p>建议游玩路线：</p>
        <p>1. 断桥残雪 - 这里是白娘子与许仙相会的地方，非常有意境。</p>
        <p>2. 苏堤春晓 - 春天的苏堤杨柳依依，是赏春的好去处。</p>
        <p>3. 雷峰塔 - 可以俯瞰整个西湖美景，非常壮观。</p>
        <p>4. 三潭印月 - 人民币一元纸币背面的图案就是这里。</p>
        <p>美食推荐：</p>
        <p>西湖醋鱼、东坡肉、龙井虾仁都是必尝的美食。</p>
        <p>建议游玩时间：一天</p>
        <p>最佳季节：春秋两季</p>
        <p>注意事项：周末人较多，建议错峰出行。</p>
    </div>
    """

    return [
        TravelNote(
            id="sample_001",
            source="ctrip",
            city="杭州",
            title="杭州西湖一日游完整攻略",
            content=sample_content * 5,  # 重复以增加长度
            author="旅行达人",
            author_id="12345",
            likes=1250,
            views=5000,
            tags=["西湖", "一日游", "攻略"],
            url="https://you.ctrip.com/travels/hangzhou14/sample.html"
        )
    ]


async def test_document_processor(embedding_model: str = "none"):
    """测试 DocumentProcessor"""
    print("=" * 60)
    print("DocumentProcessor 测试")
    print("=" * 60)
    print(f"向量化模式: {embedding_model if embedding_model != 'none' else '跳过'}")

    # 1. 加载测试数据
    print("\n[1] 加载测试数据...")
    notes = load_test_data()
    print(f"   加载了 {len(notes)} 条笔记")

    if not notes:
        print("   没有测试数据，退出")
        return

    # 显示第一条笔记的信息
    note = notes[0]
    print(f"\n   标题: {note.title}")
    print(f"   作者: {note.author}")
    print(f"   城市: {note.city}")
    print(f"   原始内容长度: {len(note.content)} 字符")
    print(f"   原始内容预览: {note.content[:100]}...")

    # 2. 初始化处理器
    print("\n[2] 初始化 DocumentProcessor...")
    processor = DocumentProcessor(
        chunk_size=300,
        chunk_overlap=50,
        embedding_model=embedding_model if embedding_model != "none" else None
    )
    if embedding_model == "none":
        print("   初始化成功 (测试模式，跳过向量化)")
    else:
        print(f"   初始化成功 (使用 {embedding_model} 模型)")

    # 3. 测试文本清洗
    print("\n[3] 测试文本清洗...")
    cleaned = processor._clean_text(note.content)
    print(f"   清洗后长度: {len(cleaned)} 字符")
    print(f"   清洗后预览: {cleaned[:150]}...")

    # 4. 测试文本分块
    print("\n[4] 测试文本分块...")
    documents = processor.process_travel_note(note)
    print(f"   生成了 {len(documents)} 个 chunks")

    for i, doc in enumerate(documents[:3], 1):  # 只显示前3个
        print(f"\n   Chunk {i}/{len(documents)}:")
        print(f"   - 长度: {len(doc.page_content)} 字符")
        print(f"   - 预览: {doc.page_content[:80]}...")
        print(f"   - 元数据: {doc.metadata}")

    # 5. 测试向量化（强制，不跳过）
    print("\n[5] 测试向量化...")
    print("   注意: 向量化需要下载模型，可能需要几分钟")
    print("   使用镜像源: https://hf-mirror.com")
    vectors = await processor.generate_embeddings(documents[:2])
    print(f"   成功生成 {len(vectors)} 个向量")
    print(f"   向量维度: {len(vectors[0])}")
    print(f"   向量前5个值: {vectors[0][:5]}")

    # 6. 批量处理测试
    print("\n[6] 批量处理测试...")
    if len(notes) > 1:
        result = processor.process_batch(notes[:3])
        print(f"   处理完成!")
        print(f"   - 笔记数: {result['stats']['processed_notes']}/{result['stats']['total_notes']}")
        print(f"   - 总 chunks: {result['stats']['total_chunks']}")
        if result['stats']['failed_notes']:
            print(f"   - 失败: {len(result['stats']['failed_notes'])}")
    else:
        print("   数据不足，跳过批量测试")

    # 7. 保存结果
    print("\n[7] 保存处理结果...")
    output = {
        'test_time': datetime.now().isoformat(),
        'input_note': {
            'id': note.id,
            'title': note.title,
            'city': note.city,
            'original_length': len(note.content),
            'cleaned_length': len(cleaned),
        },
        'chunks': [
            {
                'index': doc.metadata['chunk_index'],
                'content': doc.page_content[:200] + "...",
                'metadata': doc.metadata
            }
            for doc in documents
        ],
        'total_chunks': len(documents)
    }

    with open("test_processor_result.json", "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
    print("   结果已保存到: test_processor_result.json")

    print("\n" + "=" * 60)
    print("测试完成!")
    print("=" * 60)


if __name__ == "__main__":
    # 解析命令行参数
    args = parse_args()

    try:
        asyncio.run(test_document_processor(embedding_model=args.embedding))
    except KeyboardInterrupt:
        print("\n\n测试被中断")
    except Exception as e:
        print(f"\n测试出错: {e}")
        import traceback
        traceback.print_exc()
