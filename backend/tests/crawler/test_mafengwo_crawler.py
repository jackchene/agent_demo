#!/usr/bin/env python3
"""
马蜂窝爬虫测试脚本
用于测试马蜂窝攻略爬取功能是否正常工作

使用方法:
    cd backend
    python test_mafengwo_crawler.py

注意:
    - 每次仅爬取少量数据(默认2条)用于测试
    - 包含请求延迟以避免触发反爬
"""

import asyncio
import json
import re
from datetime import datetime
from typing import List, Dict, Optional, Any
from dataclasses import dataclass, asdict

import aiohttp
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
        """转换为字典"""
        data = asdict(self)
        if self.publish_time:
            data['publish_time'] = self.publish_time.isoformat()
        return data


class MafengwoCrawler:
    """马蜂窝旅行攻略爬虫 - 测试版本

    注意: 马蜂窝有反爬机制，需要:
    1. 先访问首页获取cookie
    2. 使用浏览器级别的请求头
    3. 控制请求频率
    """

    def __init__(self):
        self.base_url = "https://www.mafengwo.cn"
        self.api_url = "https://mapi.mafengwo.cn"
        self.session: Optional[aiohttp.ClientSession] = None
        self.cookies = {}

        # 模拟桌面浏览器请求头（更不容易被拦截）
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate, br',
            'Cache-Control': 'no-cache',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'none',
            'Sec-Fetch-User': '?1',
        }

    async def __aenter__(self):
        """初始化会话并获取必要的cookie"""
        import aiohttp

        self.session = aiohttp.ClientSession(
            headers=self.headers,
            timeout=aiohttp.ClientTimeout(total=30),
            cookie_jar=aiohttp.CookieJar()
        )

        # 先访问首页获取cookie
        print("   正在初始化会话...")
        try:
            await self.session.get(self.base_url, ssl=False)
            await asyncio.sleep(0.5)
        except Exception as e:
            print(f"   初始化警告: {e}")

        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()

    async def search_guides(self, city: str, limit: int = 2) -> List[TravelNote]:
        """
        搜索马蜂窝攻略

        Args:
            city: 目标城市名称
            limit: 获取攻略数量（测试时建议设为2）

        Returns:
            攻略列表
        """
        print(f"\n🔍 开始搜索城市: {city}")

        # 第一步: 获取目的地ID
        mddid = await self._get_mddid(city)
        if not mddid:
            print(f"❌ 未找到城市: {city}")
            return []
        print(f"✅ 获取到目的地ID: {mddid}")

        # 第二步: 获取攻略列表
        print(f"📋 正在获取攻略列表(限制{limit}条)...")
        guides = await self._fetch_guides(mddid, city, limit)
        print(f"✅ 获取到 {len(guides)} 条攻略列表")

        # 第三步: 获取详情
        print("📄 正在获取攻略详情...")
        results = []
        for guide_info in guides:
            detail = await self._fetch_guide_detail(guide_info)
            if detail:
                results.append(detail)
            # 请求间隔，避免触发反爬
            await asyncio.sleep(1)

        return results

    async def _get_mddid(self, city: str) -> Optional[str]:
        """获取目的地的mddid - 使用内置目的地ID映射表"""
        # 常用城市mddid映射表
        city_mddid_map = {
            '杭州': '10156',
            '上海': '10099',
            '北京': '10065',
            '成都': '10035',
            '西安': '10195',
            '重庆': '10208',
            '厦门': '10132',
            '南京': '10684',
            '苏州': '10207',
            '丽江': '10186',
            '大理': '10487',
            '三亚': '10030',
            '青岛': '10444',
            '广州': '10088',
            '深圳': '10198',
            '武汉': '10133',
            '长沙': '10466',
            '昆明': '10807',
            '桂林': '10095',
            '拉萨': '10442',
        }

        # 直接查表
        if city in city_mddid_map:
            print(f"   从映射表找到mddid: {city_mddid_map[city]}")
            return city_mddid_map[city]

        # 如果没有，尝试搜索
        print(f"   映射表未找到，尝试搜索...")
        return await self._search_mddid(city)

    async def _search_mddid(self, city: str) -> Optional[str]:
        """通过搜索获取mddid"""
        search_url = f"{self.base_url}/search/q.php"
        params = {
            'q': city,
            't': 'mdd',
            'seid': 'A7A117F3-4A13-4D39-A9FC-1234567890AB',  # 模拟seid
        }

        try:
            async with self.session.get(
                search_url, params=params, ssl=False
            ) as response:
                html = await response.text()

                # 检查是否被拦截
                if 'probe.js' in html or len(html) < 1000:
                    print(f"   请求被拦截，返回验证页面")
                    return None

                # 尝试多种模式提取mddid
                patterns = [
                    r'href="/travel-scenic-spot/mafengwo/(\d+)\.html"[^>]*>\s*<[^>]*>\s*' + city,
                    r'data-id="(\d+)"[^>]*>\s*<[^>]*>\s*' + city,
                    r'href="/yj/(\d+)/',
                    r'href="/jd/(\d+)/',
                    r'/travel-scenic-spot/mafengwo/(\d+)\.html',
                ]

                for pattern in patterns:
                    matches = re.findall(pattern, html)
                    if matches:
                        print(f"   找到mddid: {matches[0]}")
                        return matches[0]

        except Exception as e:
            print(f"搜索失败: {e}")

        return None

    async def _verify_city(self, mddid: str, city: str) -> bool:
        """验证mddid对应的城市名称"""
        url = f"{self.base_url}/travel-scenic-spot/mafengwo/{mddid}.html"

        try:
            async with self.session.get(url, ssl=False) as response:
                html = await response.text()
                soup = BeautifulSoup(html, 'html.parser')

                # 尝试多种标题选择器
                title_selectors = [
                    'h1.title',
                    'h1',
                    '.title h1',
                    '.mdd-title',
                    '[data-mdd-name]',
                ]

                for selector in title_selectors:
                    title = soup.select_one(selector)
                    if title:
                        title_text = title.get_text(strip=True)
                        print(f"   验证页面标题: {title_text}")
                        if city in title_text:
                            print(f"   ✅ 验证成功: {mddid} 对应 {city}")
                            return True
                        else:
                            print(f"   ⚠️ 标题不包含 '{city}'")
                            return False

                # 如果没找到标题，检查整个页面内容
                if city in html[:5000]:
                    print(f"   ⚠️ 页面内容包含 '{city}'，但标题未找到")
                    return True

        except Exception as e:
            print(f"验证城市失败: {e}")
            import traceback
            traceback.print_exc()

        return False

    async def _fetch_guides(
        self, mddid: str, city: str, limit: int
    ) -> List[Dict]:
        """获取攻略列表"""
        guides = []

        # 方法1: 尝试API接口
        guides = await self._fetch_from_api(mddid, city, limit)

        # 如果API失败，尝试网页爬取
        if not guides:
            print("   API获取失败，尝试网页爬取...")
            guides = await self._fetch_from_webpage(mddid, city, limit)

        return guides[:limit]

    async def _fetch_from_api(self, mddid: str, city: str, limit: int) -> List[Dict]:
        """从API获取攻略列表"""
        guides = []
        page = 1

        while len(guides) < limit:
            # 马蜂窝游记列表API
            api_url = f"{self.api_url}/guide/detail"
            params = {
                'mddid': mddid,
                'page': page,
                'type': 'youji',
            }

            try:
                async with self.session.get(
                    api_url, params=params, ssl=False
                ) as response:
                    data = await response.json()

                    if data.get('ret') != 0:
                        print(f"   API返回错误: {data.get('msg', '未知错误')}")
                        return []

                    items = data.get('data', {}).get('list', [])
                    if not items:
                        print("   API没有返回数据")
                        return []

                    for item in items:
                        guides.append({
                            'id': str(item.get('id')),
                            'title': item.get('title', ''),
                            'url': f"{self.base_url}/i/{item.get('id')}.html",
                            'author': item.get('uname', ''),
                            'author_id': str(item.get('uid', '')),
                            'likes': item.get('like_num', 0),
                            'views': item.get('view_num', 0),
                            'cover_image': item.get('image', ''),
                            'publish_time': self._parse_time(
                                item.get('create_time')
                            ),
                            'city': city,
                        })

                        if len(guides) >= limit:
                            break

                    page += 1
                    await asyncio.sleep(0.5)

            except Exception as e:
                print(f"API获取失败: {e}")
                return []

        return guides

    async def _fetch_from_webpage(self, mddid: str, city: str, limit: int) -> List[Dict]:
        """从网页爬取攻略列表（备用方案）"""
        guides = []

        # 尝试多个可能的URL
        urls_to_try = [
            f"{self.base_url}/yj/{mddid}/",
            f"{self.base_url}/travel-scenic-spot/mafengwo/{mddid}.html",
            f"{self.base_url}/jd/{mddid}/gonglve.html",
        ]

        for url in urls_to_try:
            try:
                print(f"   尝试URL: {url}")
                async with self.session.get(url, ssl=False) as response:
                    html = await response.text()

                    # 检查是否被拦截
                    if 'probe.js' in html:
                        print(f"   请求被拦截(probe.js)")
                        continue

                    # 保存HTML用于调试
                    with open(f"debug_{mddid}.html", "w", encoding="utf-8") as f:
                        f.write(html[:5000])

                    soup = BeautifulSoup(html, 'html.parser')

                    # 策略1: 查找游记链接 (多种模式)
                    # 马蜂窝游记链接格式: /i/xxxx.html
                    links = soup.find_all('a', href=re.compile(r'/i/\d+\.html'))
                    print(f"   找到 {len(links)} 个游记链接")

                    if not links:
                        # 尝试其他模式
                        links = soup.find_all('a', href=re.compile(r'/youji/\d+'))

                    for link in links[:limit]:
                        try:
                            href = link.get('href', '')
                            if not href.startswith('http'):
                                href = self.base_url + href

                            # 提取ID
                            match = re.search(r'/i/(\d+)\.html', href)
                            if not match:
                                continue
                            guide_id = match.group(1)

                            # 提取标题
                            title = link.get_text(strip=True)
                            if not title:
                                # 尝试从父元素找标题
                                parent = link.find_parent(['div', 'li'])
                                if parent:
                                    title_elem = parent.find(['h3', 'h2', '.title'])
                                    if title_elem:
                                        title = title_elem.get_text(strip=True)

                            if not title:
                                title = f"游记{guide_id}"

                            guides.append({
                                'id': guide_id,
                                'title': title,
                                'url': href,
                                'author': '未知',
                                'author_id': '',
                                'likes': 0,
                                'views': 0,
                                'cover_image': '',
                                'publish_time': None,
                                'city': city,
                            })

                        except Exception as e:
                            print(f"   解析失败: {e}")
                            continue

                    if guides:
                        print(f"   成功从 {url} 获取 {len(guides)} 条数据")
                        return guides

            except Exception as e:
                print(f"   URL尝试失败: {e}")
                continue

        return guides

    async def _fetch_guide_detail(self, guide_info: Dict) -> Optional[TravelNote]:
        """获取攻略详情"""
        url = guide_info['url']

        try:
            async with self.session.get(url, ssl=False) as response:
                html = await response.text()
                soup = BeautifulSoup(html, 'html.parser')

                # 提取正文内容
                content_div = soup.find('div', class_='_j_content_box')
                if not content_div:
                    content_div = soup.find('div', class_='post_content')

                if content_div:
                    content = self._clean_content(content_div.get_text())
                else:
                    content = ""

                # 提取标签
                tags = self._extract_tags(soup)

                # 提取图片
                images = self._extract_images(soup)

                # 提取实用信息
                tips = self._extract_tips(soup)

                return TravelNote(
                    id=guide_info['id'],
                    source='mafengwo',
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
                    tips=tips,
                )

        except Exception as e:
            print(f"获取攻略详情失败 {url}: {e}")
            return None

    def _clean_content(self, text: str) -> str:
        """清洗正文内容"""
        text = re.sub(r'\s+', ' ', text)
        text = text.replace('\u200b', '').replace('\xa0', ' ')
        return text.strip()

    def _extract_tags(self, soup: BeautifulSoup) -> List[str]:
        """提取标签"""
        tags = []
        tag_elements = soup.find_all('a', class_='tag')
        for tag in tag_elements:
            text = tag.get_text(strip=True)
            if text:
                tags.append(text)
        return tags

    def _extract_images(self, soup: BeautifulSoup) -> List[str]:
        """提取图片URL"""
        images = []
        img_elements = soup.find_all('img', {'data-src': True})
        for img in img_elements[:5]:  # 限制数量
            src = img.get('data-src')
            if src and src.startswith('http'):
                images.append(src)
        return images

    def _extract_tips(self, soup: BeautifulSoup) -> Dict:
        """提取实用贴士"""
        tips = {}
        info_elements = soup.find_all('div', class_='travel_info')
        for info in info_elements:
            text = info.get_text(strip=True)
            if '人均' in text or '费用' in text:
                tips['cost'] = text
            elif '天' in text and '行程' in text:
                tips['duration'] = text
            elif '最佳' in text or '季节' in text:
                tips['best_time'] = text
        return tips

    def _parse_time(self, timestamp) -> Optional[datetime]:
        """解析时间戳"""
        if not timestamp:
            return None

        try:
            if isinstance(timestamp, int):
                return datetime.fromtimestamp(timestamp)
            elif isinstance(timestamp, str):
                for fmt in ['%Y-%m-%d', '%Y-%m-%d %H:%M:%S']:
                    try:
                        return datetime.strptime(timestamp, fmt)
                    except:
                        continue
        except:
            pass

        return None


async def test_crawler():
    """测试爬虫功能"""
    print("=" * 60)
    print("🧪 马蜂窝爬虫测试")
    print("=" * 60)

    test_city = "杭州"
    test_limit = 2  # 仅测试2条数据

    async with MafengwoCrawler() as crawler:
        start_time = asyncio.get_event_loop().time()

        guides = await crawler.search_guides(test_city, limit=test_limit)

        end_time = asyncio.get_event_loop().time()
        duration = end_time - start_time

        print("\n" + "=" * 60)
        print("📊 测试结果")
        print("=" * 60)
        print(f"测试城市: {test_city}")
        print(f"请求数量: {test_limit}")
        print(f"成功获取: {len(guides)}")
        print(f"耗时: {duration:.2f}秒")

        if guides:
            print("\n📄 获取到的攻略:")
            for i, guide in enumerate(guides, 1):
                print(f"\n{'─' * 50}")
                print(f"[{i}] {guide.title}")
                print(f"    作者: {guide.author}")
                print(f"    点赞: {guide.likes} | 浏览: {guide.views}")
                print(f"    标签: {', '.join(guide.tags[:3]) if guide.tags else '无'}")
                print(f"    链接: {guide.url}")
                print(f"    内容预览: {guide.content[:150]}...")
                if guide.tips:
                    print(f"    实用信息: {guide.tips}")

            # 保存测试结果到文件
            output_file = "test_mafengwo_result.json"
            with open(output_file, "w", encoding="utf-8") as f:
                json.dump([g.to_dict() for g in guides], f, ensure_ascii=False, indent=2)
            print(f"\n💾 结果已保存到: {output_file}")

            print("\n✅ 测试通过！爬虫工作正常")
            return True
        else:
            print("\n❌ 测试失败！未获取到数据")
            return False


if __name__ == "__main__":
    try:
        result = asyncio.run(test_crawler())
        exit(0 if result else 1)
    except KeyboardInterrupt:
        print("\n\n⚠️ 测试被用户中断")
        exit(1)
    except Exception as e:
        print(f"\n❌ 测试出错: {e}")
        import traceback
        traceback.print_exc()
        exit(1)
