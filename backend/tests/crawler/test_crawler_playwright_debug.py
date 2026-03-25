#!/usr/bin/env python3
"""
使用 Playwright 调试携程爬虫
"""

import asyncio
from playwright.async_api import async_playwright


async def test_with_playwright():
    """使用 Playwright 测试爬取"""
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()

        # 设置用户代理
        await page.set_extra_http_headers({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })

        try:
            print("🌐 访问拉萨攻略页面...")
            await page.goto(
                "https://you.ctrip.com/travels/lhasa36.html",
                wait_until='networkidle',
                timeout=30000
            )

            # 等待内容加载 - 等待游记列表出现
            print("⏳ 等待游记列表加载...")
            try:
                # 尝试多种可能的选择器
                selectors = [
                    '.travellist',
                    '[class*="travel-list"]',
                    '[class*="TravelList"]',
                    'a[href*="/travels/"][href*=".html"]'
                ]

                for selector in selectors:
                    try:
                        await page.wait_for_selector(selector, timeout=5000)
                        print(f"   ✅ 找到选择器: {selector}")
                        break
                    except:
                        continue

            except Exception as e:
                print(f"   ⚠️ 等待选择器超时: {e}")

            await page.wait_for_timeout(2000)  # 额外等待确保渲染完成

            # 获取页面内容
            content = await page.content()
            print(f"📄 页面内容长度: {len(content)} 字符")

            # 保存完整HTML用于分析
            with open("debug_lhasa_full.html", "w", encoding="utf-8") as f:
                f.write(content)
            print("💾 已保存完整HTML到 debug_lhasa_full.html")

            # 尝试提取游记列表
            items = await page.query_selector_all('.travellist')
            print(f"🔍 CSS选择器找到 {len(items)} 条游记 (.travellist)")

            # 通过 JavaScript 提取所有游记链接和标题
            print("\n📌 通过 JavaScript 提取游记数据...")
            links = await page.evaluate("""
                () => {
                    const results = [];
                    const allLinks = document.querySelectorAll('a[href*="/travels/"]');
                    for (const link of allLinks) {
                        const href = link.getAttribute('href');
                        if (href && href.match(/\\/travels\\/[^\\/]+\\/\\d+\\.html$/)) {
                            results.push({
                                href: href,
                                title: link.textContent?.trim() || '',
                                fullText: link.innerText?.trim() || ''
                            });
                        }
                    }
                    return results.slice(0, 5);
                }
            """)

            print(f"   找到 {len(links)} 条游记链接:")
            for i, link in enumerate(links, 1):
                title = link['title'][:60] if link['title'] else '无标题'
                print(f"   [{i}] {title}...")
                print(f"       链接: {link['href']}")

        except Exception as e:
            print(f"❌ 错误: {e}")
            import traceback
            traceback.print_exc()

        finally:
            await browser.close()


if __name__ == "__main__":
    asyncio.run(test_with_playwright())
