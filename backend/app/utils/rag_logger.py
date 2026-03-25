"""
RAG 检索日志记录模块
记录每次检索操作的详细情况，便于追踪和调试

日志格式:
[时间] | [城市] | [操作类型] | [状态] | [耗时] | [详情]
"""

import os
import json
from datetime import datetime
from typing import Dict, Any, Optional
from pathlib import Path


class RAGLogger:
    """
    RAG 检索日志记录器

    功能:
    1. 记录每次检索/爬取操作
    2. 支持数据库查询统计
    3. 支持自动爬取触发记录
    4. 生成操作报告
    """

    def __init__(self, log_file: str = "log.txt", log_dir: str = "./logs"):
        """
        初始化日志记录器

        Args:
            log_file: 日志文件名
            log_dir: 日志目录
        """
        self.log_dir = Path(log_dir)
        self.log_file = self.log_dir / log_file

        # 确保日志目录存在
        self.log_dir.mkdir(parents=True, exist_ok=True)

        # 创建日志文件（如果不存在）
        if not self.log_file.exists():
            self._write_header()

    def _write_header(self):
        """写入日志文件头部"""
        header = f"""{'='*100}
RAG 检索日志记录
启动时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
日志文件: {self.log_file.name}
{'='*100}

格式说明:
[时间] | [城市] | [操作类型] | [状态] | [耗时] | [结果数/详情]

操作类型:
- DB_CHECK    : 检查数据库
- DB_SEARCH   : 数据库检索
- CRAWL_START : 开始爬取
- CRAWL_END   : 爬取完成
- PROCESS     : 数据处理
- STORE       : 数据存储
- ERROR       : 错误记录

{'='*100}

"""
        with open(self.log_file, 'w', encoding='utf-8') as f:
            f.write(header)

    def log(self,
            operation: str,
            city: str = "",
            status: str = "INFO",
            duration_ms: float = 0,
            details: str = "",
            extra_data: Optional[Dict[str, Any]] = None):
        """
        记录一条日志

        Args:
            operation: 操作类型
            city: 城市名称
            status: 状态 (INFO/SUCCESS/WARNING/ERROR)
            duration_ms: 耗时（毫秒）
            details: 详情描述
            extra_data: 额外数据（会记录在单独行）
        """
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S.%f')[:-3]

        # 构建日志行
        log_line = f"[{timestamp}] | [{city:8s}] | [{operation:12s}] | [{status:8s}] | [{duration_ms:6.1f}ms] | {details}\n"

        # 写入日志文件
        with open(self.log_file, 'a', encoding='utf-8') as f:
            f.write(log_line)

            # 如果有额外数据，以JSON格式记录
            if extra_data:
                extra_json = json.dumps(extra_data, ensure_ascii=False, indent=2)
                # 缩进多行JSON
                indented_extra = '\n'.join('  ' + line for line in extra_json.split('\n'))
                f.write(f"  额外数据:\n{indented_extra}\n")

    def log_db_check(self, city: str, has_data: bool, doc_count: int = 0, duration_ms: float = 0):
        """记录数据库检查"""
        status = "HIT" if has_data else "MISS"
        details = f"数据库{'有' if has_data else '无'}数据 | 文档数: {doc_count}"
        self.log("DB_CHECK", city, status, duration_ms, details)

    def log_db_search(self, city: str, query: str, result_count: int, duration_ms: float = 0):
        """记录数据库检索"""
        details = f"查询: '{query}' | 返回: {result_count} 条"
        self.log("DB_SEARCH", city, "SUCCESS", duration_ms, details)

    def log_crawl_start(self, city: str, target_count: int = 20):
        """记录开始爬取"""
        details = f"目标: {target_count} 条攻略"
        self.log("CRAWL_START", city, "INFO", 0, details)

    def log_crawl_end(self, city: str, success_count: int, fail_count: int, duration_ms: float = 0):
        """记录爬取完成"""
        status = "SUCCESS" if success_count > 0 else "FAILED"
        details = f"成功: {success_count} | 失败: {fail_count}"
        self.log("CRAWL_END", city, status, duration_ms, details)

    def log_process(self, city: str, raw_count: int, chunk_count: int, duration_ms: float = 0):
        """记录数据处理"""
        details = f"原始: {raw_count} 条 → 分块: {chunk_count} 块"
        self.log("PROCESS", city, "SUCCESS", duration_ms, details)

    def log_store(self, city: str, doc_count: int, duration_ms: float = 0):
        """记录数据存储"""
        details = f"存入向量库: {doc_count} 个文档"
        self.log("STORE", city, "SUCCESS", duration_ms, details)

    def log_error(self, city: str, operation: str, error_msg: str):
        """记录错误"""
        details = f"操作: {operation} | 错误: {error_msg[:100]}"
        self.log("ERROR", city, "ERROR", 0, details)

    def generate_report(self) -> str:
        """
        生成日志统计报告

        Returns:
            报告文本
        """
        if not self.log_file.exists():
            return "暂无日志数据"

        stats = {
            "total_operations": 0,
            "db_hits": 0,
            "db_misses": 0,
            "crawl_attempts": 0,
            "crawl_success": 0,
            "errors": 0,
            "cities": set()
        }

        with open(self.log_file, 'r', encoding='utf-8') as f:
            for line in f:
                if '|' not in line or line.startswith('=') or line.startswith('格式') or line.startswith('操作'):
                    continue

                stats["total_operations"] += 1

                # 解析日志行
                parts = line.split('|')
                if len(parts) >= 4:
                    city = parts[1].strip().strip('[]')
                    op_type = parts[2].strip().strip('[]')
                    status = parts[3].strip().strip('[]')

                    stats["cities"].add(city)

                    if op_type == "DB_CHECK":
                        if status == "HIT":
                            stats["db_hits"] += 1
                        else:
                            stats["db_misses"] += 1
                    elif op_type == "CRAWL_START":
                        stats["crawl_attempts"] += 1
                    elif op_type == "CRAWL_END" and status == "SUCCESS":
                        stats["crawl_success"] += 1
                    elif status == "ERROR":
                        stats["errors"] += 1

        report = f"""
{'='*60}
RAG 检索统计报告
生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
{'='*60}

操作统计:
  - 总操作次数: {stats['total_operations']}
  - 数据库命中: {stats['db_hits']}
  - 数据库未命中: {stats['db_misses']}
  - 命中率: {(lambda h, m: f"{h/(h+m)*100:.1f}%" if (h+m) > 0 else "N/A")(stats['db_hits'], stats['db_misses'])}
  - 爬取尝试: {stats['crawl_attempts']}
  - 爬取成功: {stats['crawl_success']}
  - 错误次数: {stats['errors']}

覆盖城市: {len(stats['cities'])}
  {', '.join(sorted(stats['cities'])) if stats['cities'] else '无'}

{'='*60}
"""
        return report

    def clear_log(self):
        """清空日志文件"""
        self._write_header()
        print(f"日志已清空: {self.log_file}")


# 全局日志实例（单例模式）
_logger_instance: Optional[RAGLogger] = None


def get_logger(log_file: str = "log.txt", log_dir: str = "./logs") -> RAGLogger:
    """获取日志记录器实例"""
    global _logger_instance
    if _logger_instance is None:
        _logger_instance = RAGLogger(log_file, log_dir)
    return _logger_instance
