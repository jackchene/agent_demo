"""
工具模块
"""

from .rag_logger import get_logger, RAGLogger

# 工具函数
def view_log_report() -> str:
    """查看日志统计报告"""
    logger = get_logger()
    return logger.generate_report()


def clear_logs():
    """清空日志"""
    logger = get_logger()
    logger.clear_log()


__all__ = [
    "get_logger",
    "RAGLogger",
    "view_log_report",
    "clear_logs",
]
