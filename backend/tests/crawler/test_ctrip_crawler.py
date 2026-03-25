#!/usr/bin/env python3
"""
携程攻略爬虫 - Playwright版本
用于爬取携程旅行攻略

使用方法:
    cd backend
    python test_ctrip_crawler.py
"""

import asyncio
import json
import re
from datetime import datetime
from typing import List, Dict, Optional, Any
from dataclasses import dataclass, asdict

from bs4 import BeautifulSoup

# 尝试导入Playwright，如果不可用则给出提示
try:
    from playwright.async_api import async_playwright
    PLAYWRIGHT_AVAILABLE = True
except ImportError:
    PLAYWRIGHT_AVAILABLE = False
    print("⚠️ Playwright未安装，请运行: pip install playwright && playwright install chromium")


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

    def to_dict(self) -> Dict:
        """转换为字典"""
        data = asdict(self)
        if self.publish_time:
            data['publish_time'] = self.publish_time.isoformat()
        return data


class CtripCrawler:
    """携程旅行攻略爬虫 - Playwright版本"""

    def __init__(self):
        self.base_url = "https://you.ctrip.com"
        self.browser = None
        self.context = None

    async def __aenter__(self):
        """初始化浏览器"""
        if not PLAYWRIGHT_AVAILABLE:
            raise ImportError("Playwright未安装，无法使用爬虫功能")

        self.playwright = await async_playwright().start()
        self.browser = await self.playwright.chromium.launch(headless=True)
        self.context = await self.browser.new_context(
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        )
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """关闭浏览器"""
        if self.context:
            await self.context.close()
        if self.browser:
            await self.browser.close()
        if hasattr(self, 'playwright'):
            await self.playwright.stop()

    async def search_guides(self, city: str, limit: int = 2) -> List[TravelNote]:
        """
        搜索携程攻略

        Args:
            city: 目标城市名称
            limit: 获取攻略数量

        Returns:
            攻略列表
        """
        print(f"\n[搜索] 开始搜索城市: {city}")

        # 第一步: 获取目的地页面
        guides_url = await self._get_guides_url(city)
        if not guides_url:
            print(f"[错误] 未找到城市攻略页: {city}")
            return []
        print(f"[成功] 获取到攻略列表页: {guides_url}")

        # 第二步: 获取攻略列表
        print(f"[列表] 正在获取攻略列表(限制{limit}条)...")
        guides = await self._fetch_guides(guides_url, city, limit)
        print(f"[成功] 获取到 {len(guides)} 条攻略列表")

        if not guides:
            return []

        # 第三步: 获取详情
        print("[详情] 正在获取攻略详情...")
        results = []
        for guide_info in guides:
            detail = await self._fetch_guide_detail(guide_info)
            if detail:
                results.append(detail)
            # 请求间隔，避免触发反爬
            await asyncio.sleep(1)

        return results

    async def _get_guides_url(self, city: str) -> Optional[str]:
        """
        获取城市攻略列表页URL
        携程攻略URL格式: https://you.ctrip.com/travels/{城市拼音}{数字}.html
        """
        # 常用城市URL映射表
        city_url_map = {
            '杭州': 'hangzhou14',
            '上海': 'shanghai2',
            '北京': 'beijing1',
            '成都': 'chengdu104',
            '西安': 'xian7',
            '重庆': 'chongqing158',
            '厦门': 'xiamen21',
            '南京': 'nanjing9',
            '苏州': 'suzhou11',
            '丽江': 'lijiang32',
            '大理': 'dali31',
            '三亚': 'sanya43',
            '青岛': 'qingdao5',
            '广州': 'guangzhou152',
            '深圳': 'shenzhen26',
            '武汉': 'wuhan145',
            '长沙': 'changsha148',
            '昆明': 'kunming29',
            '桂林': 'guilin28',
            '拉萨': 'lhasa36',
            '乌鲁木齐': 'urumqi23',
            '呼和浩特': 'huhehaote3',
            '银川': 'yinchuan239',
            '南宁': 'nanning166',
        }

        if city in city_url_map:
            return f"{self.base_url}/travels/{city_url_map[city]}.html"

        # 如果没有，返回None（搜索功能暂时不实现）
        return None

    async def _fetch_guides(self, guides_url: str, city: str, limit: int) -> List[Dict]:
        """获取攻略列表"""
        page = await self.context.new_page()
        try:
            await page.goto(guides_url, wait_until='networkidle', timeout=30000)
            await page.wait_for_timeout(3000)  # 等待JS渲染

            # 通过JavaScript提取游记链接
            links = await page.evaluate("""
                () => {
                    const results = [];
                    const allLinks = document.querySelectorAll('a[href*="/travels/"]');
                    for (const link of allLinks) {
                        const href = link.getAttribute('href');
                        if (href && href.match(/\\/travels\\/[^\\/]+\\/\\d+\\.html$/)) {
                            results.push({
                                href: href,
                                title: link.textContent?.trim() || ''
                            });
                        }
                    }
                    return results;
                }
            """)

            # 去重并格式化
            seen = set()
            guides = []
            for link in links:
                href = link['href']
                if href not in seen:
                    seen.add(href)
                    if not href.startswith('http'):
                        href = self.base_url + href
                    guides.append({
                        'url': href,
                        'title': link['title'],
                        'city': city
                    })

            return guides[:limit]

        finally:
            await page.close()

    async def _fetch_guide_detail(self, guide_info: Dict) -> Optional[TravelNote]:
        """获取攻略详情"""
        page = await self.context.new_page()
        try:
            await page.goto(guide_info['url'], wait_until='networkidle', timeout=30000)
            await page.wait_for_timeout(2000)

            # 提取标题
            title = await page.title()
            title = title.replace('_携程攻略', '').strip()

            # 提取内容 - 等待内容加载
            await page.wait_for_timeout(3000)

            content = await page.evaluate("""
                () => {
                    // 尝试多种可能的内容选择器
                    const selectors = [
                        '.e_article_content',
                        '.e_main',
                        '.article_main',
                        '.content_detail',
                        '[class*="article"]',
                        '[class*="content"]',
                        'article',
                        '.post',
                        '.detail'
                    ];
                    for (const selector of selectors) {
                        const elems = document.querySelectorAll(selector);
                        for (const elem of elems) {
                            const text = elem.innerText?.trim();
                            if (text && text.length > 200) {
                                return text;
                            }
                        }
                    }
                    // 如果都没找到，返回body文本但过滤掉脚本和样式
                    const bodyClone = document.body.cloneNode(true);
                    const scripts = bodyClone.querySelectorAll('script, style, nav, header, footer');
                    scripts.forEach(s => s.remove());
                    return bodyClone.innerText?.substring(0, 10000) || '';
                }
            """)

            # 提取作者
            author = await page.evaluate("""
                () => {
                    const authorElem = document.querySelector('.author_name, [class*="author"], [class*="user"]');
                    return authorElem?.textContent?.trim() || '未知作者';
                }
            """)

            # 提取ID
            match = re.search(r'/travels/[^/]+/(\d+)\.html', guide_info['url'])
            guide_id = match.group(1) if match else '0'

            return TravelNote(
                id=guide_id,
                source='ctrip',
                city=guide_info['city'],
                title=title or guide_info['title'],
                content=content[:5000] if content else '',  # 限制长度
                author=author,
                author_id='',
                likes=0,
                url=guide_info['url']
            )

        except Exception as e:
            print(f"[错误] 获取详情失败: {e}")
            return None
        finally:
            await page.close()


async def main():
    """测试主函数"""
    if not PLAYWRIGHT_AVAILABLE:
        print("❌ Playwright未安装，请先安装：")
        print("   pip install playwright")
        print("   playwright install chromium")
        return

    test_cities = ['杭州', '拉萨']

    async with CtripCrawler() as crawler:
        for city in test_cities:
            print(f"\n{'='*60}")
            print(f"🧪 测试城市: {city}")
            print(f"{'='*60}")

            notes = await crawler.search_guides(city, limit=2)

            print(f"\n📊 结果统计:")
            print(f"   成功获取: {len(notes)} 条攻略")

            for i, note in enumerate(notes, 1):
                print(f"\n[{i}] {note.title}")
                print(f"    作者: {note.author}")
                print(f"    内容长度: {len(note.content)} 字符")
                print(f"    预览: {note.content[:100]}...")


if __name__ == "__main__":
    asyncio.run(main())
