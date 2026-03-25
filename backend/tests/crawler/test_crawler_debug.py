#!/usr/bin/env python3
"""
爬虫调试脚本 - 检查携程爬虫失败原因
"""

import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from test_ctrip_crawler import CtripCrawler


async def test_city(city: str):
    """测试单个城市的爬取"""
    print(f"\n{'='*60}")
    print(f"🧪 测试城市: {city}")
    print(f"{'='*60}")

    async with CtripCrawler() as crawler:
        # 第一步：获取攻略URL
        print(f"\n[1] 获取攻略列表页URL...")
        guides_url = await crawler._get_guides_url(city)
        print(f"    URL: {guides_url}")

        if not guides_url:
            print("    ❌ 无法获取攻略页URL")
            return

        print(f"    ✅ 成功获取URL")

        # 第二步：获取攻略列表
        print(f"\n[2] 获取攻略列表...")
        guides = await crawler._fetch_guides(guides_url, city, limit=2)
        print(f"    获取到 {len(guides)} 条攻略列表")

        if not guides:
            print("    ❌ 未获取到攻略列表")
            return

        for i, guide in enumerate(guides[:2], 1):
            print(f"    [{i}] {guide.get('title', '未知')} - {guide.get('url', '无URL')}")

        # 第三步：获取详情
        print(f"\n[3] 获取攻略详情...")
        for guide_info in guides[:1]:
            detail = await crawler._fetch_guide_detail(guide_info)
            if detail:
                print(f"    ✅ 成功获取详情: {detail.title}")
                print(f"       作者: {detail.author}")
                print(f"       内容长度: {len(detail.content)} 字符")
                print(f"       内容预览: {detail.content[:100]}...")
            else:
                print("    ❌ 获取详情失败")


async def main():
    """主函数"""
    # 测试两个城市：一个已知工作的（杭州），一个失败的（拉萨）
    await test_city("杭州")
    await test_city("拉萨")

    print(f"\n{'='*60}")
    print("测试完成")
    print(f"{'='*60}")


if __name__ == "__main__":
    asyncio.run(main())
