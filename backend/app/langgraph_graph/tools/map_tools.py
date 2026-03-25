"""
地图工具 - 完整模板
====================

对照此文件完成 map_tools.py 的实现
"""

import json
from langchain_core.tools import BaseTool
from pydantic import BaseModel, Field
from typing import Type

from app.services.amap_service import get_amap_service


class SearchAttractionsInput(BaseModel):
    """搜索景点的输入参数"""
    city: str = Field(description="城市名称，如'北京'")
    keyword: str = Field(default="景点", description="搜索关键词")


class SearchAttractionsTool(BaseTool):
    """景点搜索工具"""

    name: str = "search_attractions"
    description: str = "搜索指定城市的景点信息，返回景点列表"
    args_schema: Type[BaseModel] = SearchAttractionsInput

    def _run(self, city: str, keyword: str = "景点") -> str:
        """同步执行"""
        service = get_amap_service()
        results = service.search_poi(keyword, city, offset=10)
        return json.dumps(results, ensure_ascii=False)

    async def _arun(self, city: str, keyword: str = "景点") -> str:
        """异步执行"""
        return self._run(city, keyword)


class SearchHotelsInput(BaseModel):
    """搜索酒店的输入参数"""
    city: str = Field(description="城市名称")
    hotel_type: str = Field(default="酒店", description="酒店类型，如'豪华酒店'")


class SearchHotelsTool(BaseTool):
    """酒店搜索工具"""

    name: str = "search_hotels"
    description: str = "搜索指定城市的酒店信息"
    args_schema: Type[BaseModel] = SearchHotelsInput

    def _run(self, city: str, hotel_type: str = "酒店") -> str:
        """同步执行"""
        service = get_amap_service()
        results = service.search_poi(f"{hotel_type} 酒店", city, offset=10)
        return json.dumps(results, ensure_ascii=False)

    async def _arun(self, city: str, hotel_type: str = "酒店") -> str:
        """异步执行"""
        return self._run(city, hotel_type)
