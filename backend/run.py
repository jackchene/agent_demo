"""TravelMind AI 后端启动脚本"""

import os
import sys
from pathlib import Path

# 首先加载 .env 文件（在导入 app 之前）
from dotenv import load_dotenv
env_path = Path(__file__).parent / ".env"
if env_path.exists():
    load_dotenv(dotenv_path=env_path)
    print(f"✅ 已加载 .env: {env_path}")


def check_env():
    """检查必要的环境变量"""
    missing = []

    # 检查高德API Key
    if not os.getenv("AMAP_API_KEY"):
        missing.append("AMAP_API_KEY")

    # 检查LLM配置 (不是强制，但建议)
    if not (os.getenv("OPENAI_API_KEY") or os.getenv("LLM_API_KEY")):
        print("\n⚠️  警告: 未配置 OPENAI_API_KEY 或 LLM_API_KEY")
        print("   LangGraph LLM 功能可能无法正常工作\n")

    if missing:
        print("\n❌ 缺少必要的环境变量:")
        for var in missing:
            print(f"   - {var}")
        print("\n请设置环境变量后重试:")
        print("   Windows PowerShell: $env:变量名=\"值\"")
        print("   Windows CMD: set 变量名=值")
        print("   或创建 .env 文件\n")
        return False

    return True


def main():
    """主函数"""
    print("=" * 60)
    print("🚀 TravelMind AI 后端服务 (LangGraph 版)")
    print("=" * 60)
    print()

    # 检查环境变量
    if not check_env():
        sys.exit(1)

    # 打印配置
    from app.config import print_config
    print_config()
    print()

    # 导入 uvicorn
    import uvicorn
    from app.config import get_settings

    settings = get_settings()

    print(f"🌐 启动服务: http://{settings.host}:{settings.port}")
    print(f"📖 API 文档: http://{settings.host}:{settings.port}/docs")
    print(f"🔧 调试模式: {'开启' if settings.debug else '关闭'}")
    print("=" * 60)
    print()

    uvicorn.run(
        "app.api.main:app",
        host=settings.host,
        port=settings.port,
        reload=not settings.debug,  # 非debug模式启用热重载
        log_level=settings.log_level.lower()
    )


if __name__ == "__main__":
    main()
