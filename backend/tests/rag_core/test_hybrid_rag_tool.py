#!/usr/bin/env python3
"""
混合模式 RAG 工具测试
测试自动爬取 + 检索的完整流程

使用方法:
    cd backend
    python test_hybrid_rag_tool.py [城市名]

示例:
    python test_hybrid_rag_tool.py 杭州    # 测试杭州（数据库有数据直接检索）
    python test_hybrid_rag_tool.py 拉萨    # 测试拉萨（数据库无数据自动爬取）

查看日志:
    cat logs/log.txt           # 查看详细日志
    python -c "from app.utils import view_log_report; print(view_log_report())"
"""

import sys
import os
import time
import argparse

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.agents.tools.rag_tools import TravelGuideRetrievalTool, view_log_report, clear_logs


def parse_args():
    """解析命令行参数"""
    parser = argparse.ArgumentParser(description='测试混合模式 RAG 工具')
    parser.add_argument(
        'city',
        nargs='?',
        default='杭州',
        help='测试城市名称（默认: 杭州）'
    )
    parser.add_argument(
        '--query', '-q',
        default='小众景点推荐',
        help='查询内容（默认: 小众景点推荐）'
    )
    parser.add_argument(
        '--clear-log',
        action='store_true',
        help='测试前清空日志'
    )
    parser.add_argument(
        '--report', '-r',
        action='store_true',
        help='只显示日志报告'
    )
    return parser.parse_args()


def test_retrieval(city: str, query: str):
    """
    测试检索功能

    Args:
        city: 城市名称
        query: 查询内容
    """
    print("=" * 70)
    print(f"🧪 测试混合模式 RAG 工具")
    print(f"   城市: {city}")
    print(f"   查询: {query}")
    print("=" * 70)
    print()

    # 创建工具实例
    print("🔄 初始化工具...")
    tool = TravelGuideRetrievalTool()
    print("✅ 工具初始化完成\n")

    # 执行检索
    print(f"🔍 开始检索: '{city}, {query}'")
    print("-" * 70)

    start_time = time.time()

    # 构建查询
    full_query = f"{city}，{query}"
    result = tool._run(query=full_query)

    end_time = time.time()
    total_time = (end_time - start_time) * 1000

    print("-" * 70)
    print(f"\n📊 执行结果:\n{result}\n")
    print(f"⏱️ 总耗时: {total_time:.0f}ms")


def show_log_report():
    """显示日志报告"""
    print("=" * 70)
    print("📊 日志统计报告")
    print("=" * 70)
    print()
    print(view_log_report())
    print()

    # 显示最近日志内容
    log_file = "./logs/log.txt"
    if os.path.exists(log_file):
        print("📝 最近日志内容（最后 30 行）:")
        print("-" * 70)

        with open(log_file, 'r', encoding='utf-8') as f:
            lines = f.readlines()
            # 显示最后30行
            for line in lines[-30:]:
                print(line.rstrip())
    else:
        print(f"⚠️ 日志文件不存在: {log_file}")


def main():
    """主函数"""
    args = parse_args()

    # 如果只显示报告
    if args.report:
        show_log_report()
        return

    # 清空日志
    if args.clear_log:
        print("🗑️ 清空日志...")
        clear_logs()
        print()

    # 运行测试
    try:
        test_retrieval(args.city, args.query)
    except KeyboardInterrupt:
        print("\n\n⚠️ 测试被用户中断")
        return
    except Exception as e:
        print(f"\n❌ 测试出错: {e}")
        import traceback
        traceback.print_exc()
        return

    # 显示日志报告
    print("\n")
    show_log_report()

    print("\n" + "=" * 70)
    print("✅ 测试完成!")
    print("=" * 70)
    print()
    print("💡 提示:")
    print("   - 查看完整日志: cat ./logs/log.txt")
    print("   - 清空日志: python test_hybrid_rag_tool.py --clear-log")
    print("   - 只看报告: python test_hybrid_rag_tool.py --report")


if __name__ == "__main__":
    main()
