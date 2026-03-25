#!/usr/bin/env python3
"""
携程攻略爬虫简化测试
直接测试单个游记页面
"""

import asyncio
import json
import re
from datetime import datetime
from dataclasses import dataclass, asdict
from typing import List, Dict, Optional, Any

import aiohttp
from bs4 import BeautifulSoup


@dataclass
class TravelNote:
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

    def to_dict(self) -> Dict:
        data = asdict(self)
        if self.publish_time:
            data['publish_time'] = self.publish_time.isoformat()
        return data


async def test_single_guide():
    """测试爬取单个游记"""
    url = "https://you.ctrip.com/travels/hangzhou14/4061559.html"

    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        'Accept-Language': 'zh-CN,zh;q=0.9',
    }

    print("=" * 60)
    print("携程单个游记页面测试")
    print("=" * 60)
    print(f"测试URL: {url}")

    async with aiohttp.ClientSession(headers=headers) as session:
        try:
            async with session.get(url, ssl=False) as response:
                print(f"状态码: {response.status}")

                html = await response.text()
                print(f"页面大小: {len(html)} 字节")

                # 保存HTML用于分析
                with open("debug_ctrip_guide.html", "w", encoding="utf-8") as f:
                    f.write(html[:20000])
                print("已保存HTML到 debug_ctrip_guide.html")

                soup = BeautifulSoup(html, 'html.parser')

                # 提取标题
                title = None
                for selector in ['h1.title', 'h1', '.ctd_head h1', '.post_title']:
                    elem = soup.select_one(selector)
                    if elem:
                        title = elem.get_text(strip=True)
                        break
                print(f"\n标题: {title or '未找到'}")

                # 提取作者
                author = None
                for selector in ['.author_name', '.user_name', '.ctd_author']:
                    elem = soup.select_one(selector)
                    if elem:
                        author = elem.get_text(strip=True)
                        break
                print(f"作者: {author or '未找到'}")

                # 提取内容
                content = ""
                for selector in ['.ctd_content', '.post_content', '.e_main', 'article', '.content']:
                    elem = soup.select_one(selector)
                    if elem:
                        content = elem.get_text(separator='\n', strip=True)
                        break

                if content:
                    print(f"内容长度: {len(content)} 字符")
                    print(f"内容预览: {content[:200]}...")
                else:
                    print("内容: 未找到")

                # 检查结果
                if title and content:
                    print("\n[成功] 爬取成功！")
                    return True
                else:
                    print("\n[失败] 关键字段缺失")
                    return False

        except Exception as e:
            print(f"[错误] 请求失败: {e}")
            import traceback
            traceback.print_exc()
            return False


if __name__ == "__main__":
    result = asyncio.run(test_single_guide())
    exit(0 if result else 1)
