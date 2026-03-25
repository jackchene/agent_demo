#!/usr/bin/env python3
"""
携程攻略爬虫测试 - Playwright版本
用于测试动态渲染页面的爬取

使用方法:
    cd backend
    pip install playwright
    playwright install chromium
    python test_ctrip_playwright.py
"""

import asyncio
import json
import re
from datetime import datetime
from dataclasses import dataclass, asdict
from typing import List, Dict, Optional, Any

from playwright.async_api import async_playwright
from bs4 import BeautifulSoup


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
        data = asdict(self)
        if self.publish_time:
            data['publish_time'] = self.publish_time.isoformat()
        return data


class CtripPlaywrightCrawler:
    """携程攻略爬虫 - Playwright版本"""

    def __init__(self):
        self.base_url = "https://you.ctrip.com"
        self.browser = None
        self.context = None

    async def __aenter__(self):
        """初始化浏览器"""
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
        if self.playwright:
            await self.playwright.stop()

    async def search_guides(self, city: str, limit: int = 2) -> List[TravelNote]:
        """搜索携程攻略"""
        print(f"\n[搜索] 开始搜索城市: {city}")

        # 获取城市攻略列表页
        city_code = self._get_city_code(city)
        if not city_code:
            print(f"[错误] 未找到城市代码: {city}")
            return []

        guides_url = f"{self.base_url}/travels/{city_code}.html"
        print(f"[成功] 攻略列表页: {guides_url}")

        # 获取攻略列表
        print(f"[列表] 正在获取攻略列表(限制{limit}条)...")
        guides = await self._fetch_guides(guides_url, city, limit)
        print(f"[成功] 获取到 {len(guides)} 条攻略列表")

        # 获取详情
        print("[详情] 正在获取攻略详情...")
        results = []
        for guide_info in guides:
            detail = await self._fetch_guide_detail(guide_info)
            if detail:
                results.append(detail)
            await asyncio.sleep(1)  # 请求间隔

        return results

    def _get_city_code(self, city: str) -> Optional[str]:
        """获取城市代码"""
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
        }
        return city_url_map.get(city)

    async def _fetch_guides(self, guides_url: str, city: str, limit: int) -> List[Dict]:
        """使用Playwright获取攻略列表"""
        guides = []
        page = await self.context.new_page()

        try:
            print(f"   正在加载页面...")
            await page.goto(guides_url, wait_until='networkidle', timeout=30000)

            # 等待一下确保内容加载
            await asyncio.sleep(3)

            # 保存截图用于调试
            await page.screenshot(path='debug_ctrip_list.png', full_page=True)
            print(f"   已保存截图到 debug_ctrip_list.png")

            # 获取页面内容
            html = await page.content()

            # 保存HTML用于调试
            with open('debug_ctrip_list.html', 'w', encoding='utf-8') as f:
                f.write(html[:50000])
            print(f"   已保存HTML到 debug_ctrip_list.html")

            soup = BeautifulSoup(html, 'html.parser')

            # 查找游记列表 - 尝试多种选择器
            items = []
            selectors = [
                'li.journal-item', 'div.journal-item',
                'li.travellist', 'div.travellist',
                'li[data-id]', '.journal-list li',
                '.list_item', '.travel-item'
            ]
            for selector in selectors:
                items = soup.select(selector)
                if items:
                    print(f"   使用选择器 '{selector}' 找到 {len(items)} 条游记")
                    break

            # 如果还是没找到，尝试找所有游记链接
            if not items:
                links = soup.find_all('a', href=re.compile(r'/travels/[^/]+/\d+\.html'))
                print(f"   直接查找链接找到 {len(links)} 条")
                if links:
                    # 从链接创建虚拟items
                    items = [{'link': link} for link in links[:limit]]

            for item in items[:limit]:
                try:
                    # 处理两种格式: BeautifulSoup元素 或 字典{'link'}
                    if isinstance(item, dict):
                        link_elem = item['link']
                        parent = link_elem.find_parent(['li', 'div'])
                    else:
                        link_elem = item.find('a', href=re.compile(r'/travels/[^/]+/\d+\.html'))
                        if not link_elem:
                            continue
                        parent = item

                    href = link_elem.get('href', '')
                    if not href.startswith('http'):
                        href = self.base_url + href

                    # 提取ID
                    match = re.search(r'/travels/[^/]+/(\d+)\.html', href)
                    if not match:
                        continue
                    guide_id = match.group(1)

                    # 提取标题
                    title = '未知标题'
                    title_elem = link_elem.find('h3') or link_elem.find(class_='title')
                    if title_elem:
                        title = title_elem.get_text(strip=True)
                    else:
                        title = link_elem.get_text(strip=True) or '未知标题'

                    # 提取作者
                    author = '未知'
                    if parent:
                        author_elem = parent.find('span', class_='author') or \
                                     parent.find('a', class_='author')
                        if author_elem:
                            author = author_elem.get_text(strip=True)

                    # 提取点赞数
                    likes = 0
                    if parent:
                        like_elem = parent.find('span', class_=re.compile('like|num'))
                        if like_elem:
                            text = like_elem.get_text()
                            nums = re.findall(r'\d+', text)
                            if nums:
                                likes = int(nums[0])

                    guides.append({
                        'id': guide_id,
                        'title': title,
                        'url': href,
                        'author': author,
                        'author_id': '',
                        'likes': likes,
                        'views': 0,
                        'cover_image': '',
                        'publish_time': None,
                        'city': city,
                    })
                    print(f"   解析成功: {title[:30]}...")

                except Exception as e:
                    print(f"   解析游记失败: {e}")
                    continue

        except Exception as e:
            print(f"   获取列表失败: {e}")
            import traceback
            traceback.print_exc()

        finally:
            await page.close()

        return guides

    async def _fetch_guide_detail(self, guide_info: Dict) -> Optional[TravelNote]:
        """获取攻略详情"""
        url = guide_info['url']
        page = await self.context.new_page()

        try:
            print(f"   加载详情页: {url[:60]}...")
            await page.goto(url, wait_until='networkidle', timeout=30000)
            await asyncio.sleep(2)  # 等待内容加载

            html = await page.content()
            soup = BeautifulSoup(html, 'html.parser')

            # 提取正文 - 尝试多种选择器
            content_div = None
            selectors = ['.ctd_content', '.journal-content', '.content', '.post-content', '#content', 'article']
            for selector in selectors:
                content_div = soup.select_one(selector)
                if content_div:
                    print(f"   使用选择器 '{selector}' 找到内容")
                    break

            content = ""
            if content_div:
                content = self._clean_content(content_div.get_text())

            # 提取标签
            tags = []
            tag_elements = soup.find_all('a', class_='tag')
            for tag in tag_elements[:5]:
                text = tag.get_text(strip=True)
                if text:
                    tags.append(text)

            # 提取图片
            images = []
            img_elements = soup.find_all('img', {'src': True})
            for img in img_elements[:5]:
                src = img.get('src')
                if src and src.startswith('http'):
                    images.append(src)

            return TravelNote(
                id=guide_info['id'],
                source='ctrip',
                city=guide_info['city'],
                title=guide_info['title'],
                content=content,
                author=guide_info['author'],
                author_id=guide_info['author_id'],
                likes=guide_info['likes'],
                views=guide_info['views'],
                tags=tags,
                images=images,
                url=url,
                publish_time=guide_info['publish_time'],
                tips={},
            )

        except Exception as e:
            print(f"   获取详情失败: {e}")
            return None

        finally:
            await page.close()

    def _clean_content(self, text: str) -> str:
        """清洗正文内容"""
        text = re.sub(r'\s+', ' ', text)
        text = text.replace('\u200b', '').replace('\xa0', ' ')
        return text.strip()[:5000]


async def test_crawler():
    """测试爬虫功能"""
    print("=" * 60)
    print("携程攻略爬虫测试 - Playwright版本")
    print("=" * 60)

    test_city = "杭州"
    test_limit = 2

    try:
        async with CtripPlaywrightCrawler() as crawler:
            import time
            start_time = time.time()

            guides = await crawler.search_guides(test_city, limit=test_limit)

            duration = time.time() - start_time

            print("\n" + "=" * 60)
            print("[结果] 测试结果")
            print("=" * 60)
            print(f"测试城市: {test_city}")
            print(f"请求数量: {test_limit}")
            print(f"成功获取: {len(guides)}")
            print(f"耗时: {duration:.2f}秒")

            if guides:
                print("\n[详情] 获取到的攻略:")
                for i, guide in enumerate(guides, 1):
                    print(f"\n{'-' * 50}")
                    print(f"[{i}] {guide.title}")
                    print(f"    作者: {guide.author}")
                    print(f"    点赞: {guide.likes}")
                    print(f"    链接: {guide.url}")
                    print(f"    内容预览: {guide.content[:150]}...")

                # 保存结果
                output_file = "test_ctrip_playwright_result.json"
                with open(output_file, "w", encoding="utf-8") as f:
                    json.dump([g.to_dict() for g in guides], f, ensure_ascii=False, indent=2)
                print(f"\n[保存] 结果已保存到: {output_file}")

                print("\n[成功] 测试通过！爬虫工作正常")
                return True
            else:
                print("\n[错误] 测试失败！未获取到数据")
                return False

    except ImportError:
        print("\n[错误] 请先安装Playwright:")
        print("    pip install playwright")
        print("    playwright install chromium")
        return False
    except Exception as e:
        print(f"\n[错误] 测试出错: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    result = asyncio.run(test_crawler())
    exit(0 if result else 1)
