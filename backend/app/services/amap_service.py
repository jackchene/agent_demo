"""高德地图服务封装 - 直接调用REST API"""

import requests
import json
from typing import List, Dict, Any, Optional
from ..config import get_settings
from ..models.schemas import Location, POIInfo, WeatherInfo


class AmapService:
    """高德地图服务封装类 - 直接调用REST API"""

    def __init__(self):
        """初始化服务"""
        settings = get_settings()
        self.api_key = settings.amap_api_key
        self.base_url = "https://restapi.amap.com/v3"

        if not self.api_key:
            raise ValueError("高德地图API Key未配置,请在.env文件中设置AMAP_API_KEY")

    def search_poi(self, keywords: str, city: str, citylimit: bool = True, offset: int = 20) -> List[Dict[str, Any]]:
        """
        搜索POI - 使用高德地点搜索API

        Args:
            keywords: 搜索关键词
            city: 城市
            citylimit: 是否限制在城市范围内
            offset: 返回结果数量

        Returns:
            POI信息列表
        """
        try:
            url = f"{self.base_url}/place/text"
            params = {
                "key": self.api_key,
                "keywords": keywords,
                "city": city,
                "citylimit": "true" if citylimit else "false",
                "offset": offset,
                "page": 1,
                "extensions": "all",
                "output": "json"
            }

            response = requests.get(url, params=params, timeout=10)
            data = response.json()

            if data.get("status") == "1" and data.get("pois"):
                pois = data["pois"]
                result = []
                for poi in pois:
                    # 解析位置坐标
                    location_str = poi.get("location", ",")
                    lng, lat = location_str.split(",") if "," in location_str else (0, 0)

                    result.append({
                        "id": poi.get("id", ""),
                        "name": poi.get("name", ""),
                        "type": poi.get("type", ""),
                        "address": poi.get("address", ""),
                        "location": {
                            "longitude": float(lng) if lng else 0,
                            "latitude": float(lat) if lat else 0
                        },
                        "tel": poi.get("tel", ""),
                        "rating": poi.get("biz_ext", {}).get("rating", ""),
                        "cost": poi.get("biz_ext", {}).get("cost", ""),
                        "photos": poi.get("photos", []),
                        "business_area": poi.get("business_area", "")
                    })
                return result
            else:
                print(f"POI搜索返回空结果: {data.get('info', '未知错误')}")
                return []

        except Exception as e:
            print(f"❌ POI搜索失败: {str(e)}")
            return []

    def get_weather(self, city: str) -> List[Dict[str, Any]]:
        """
        查询天气 - 使用高德天气查询API

        Args:
            city: 城市名称或adcode

        Returns:
            天气信息列表
        """
        try:
            # 如果是城市名称，先获取adcode
            adcode = city
            if not city.isdigit():
                adcode = self._get_city_adcode(city)
                if not adcode:
                    print(f"无法获取城市 {city} 的adcode")
                    return []

            url = f"{self.base_url}/weather/weatherInfo"
            params = {
                "key": self.api_key,
                "city": adcode,
                "extensions": "all",  # 返回预报天气
                "output": "json"
            }

            response = requests.get(url, params=params, timeout=10)
            data = response.json()

            if data.get("status") == "1" and data.get("forecasts"):
                forecasts = data["forecasts"][0].get("casts", [])
                result = []
                for cast in forecasts:
                    result.append({
                        "date": cast.get("date", ""),
                        "day_weather": cast.get("dayweather", ""),
                        "night_weather": cast.get("nightweather", ""),
                        "day_temp": cast.get("daytemp", ""),
                        "night_temp": cast.get("nighttemp", ""),
                        "day_wind": cast.get("daywind", ""),
                        "night_wind": cast.get("nightwind", ""),
                        "day_power": cast.get("daypower", ""),
                        "night_power": cast.get("nightpower", "")
                    })
                return result
            else:
                print(f"天气查询返回空结果: {data.get('info', '未知错误')}")
                return []

        except Exception as e:
            print(f"❌ 天气查询失败: {str(e)}")
            return []

    def _get_city_adcode(self, city_name: str) -> Optional[str]:
        """根据城市名称获取adcode"""
        try:
            url = f"{self.base_url}/config/district"
            params = {
                "key": self.api_key,
                "keywords": city_name,
                "subdistrict": 0,
                "output": "json"
            }

            response = requests.get(url, params=params, timeout=10)
            data = response.json()

            if data.get("status") == "1" and data.get("districts"):
                for district in data["districts"]:
                    if district.get("name") == city_name or city_name in district.get("name", ""):
                        return district.get("adcode")
            return None

        except Exception as e:
            print(f"❌ 获取城市adcode失败: {str(e)}")
            return None

    def geocode(self, address: str, city: Optional[str] = None) -> Optional[Location]:
        """
        地理编码(地址转坐标)

        Args:
            address: 地址
            city: 城市

        Returns:
            经纬度坐标
        """
        try:
            url = f"{self.base_url}/geocode/geo"
            params = {
                "key": self.api_key,
                "address": address,
                "output": "json"
            }
            if city:
                params["city"] = city

            response = requests.get(url, params=params, timeout=10)
            data = response.json()

            if data.get("status") == "1" and data.get("geocodes"):
                location_str = data["geocodes"][0].get("location", ",")
                lng, lat = location_str.split(",") if "," in location_str else (0, 0)
                return Location(
                    longitude=float(lng),
                    latitude=float(lat)
                )
            return None

        except Exception as e:
            print(f"❌ 地理编码失败: {str(e)}")
            return None

    def regeocode(self, longitude: float, latitude: float) -> Dict[str, Any]:
        """
        逆地理编码(坐标转地址)

        Args:
            longitude: 经度
            latitude: 纬度

        Returns:
            地址信息
        """
        try:
            url = f"{self.base_url}/geocode/regeo"
            params = {
                "key": self.api_key,
                "location": f"{longitude},{latitude}",
                "extensions": "all",
                "output": "json"
            }

            response = requests.get(url, params=params, timeout=10)
            data = response.json()

            if data.get("status") == "1" and data.get("regeocode"):
                return data["regeocode"]
            return {}

        except Exception as e:
            print(f"❌ 逆地理编码失败: {str(e)}")
            return {}

    def plan_route(
        self,
        origin: str,
        destination: str,
        route_type: str = "walking"
    ) -> Dict[str, Any]:
        """
        规划路线

        Args:
            origin: 起点坐标(经度,纬度)或地址
            destination: 终点坐标(经度,纬度)或地址
            route_type: 路线类型 (walking/driving/transit)

        Returns:
            路线信息
        """
        try:
            # 判断是否是坐标
            if "," in origin and origin.replace(",", "").replace(".", "").isdigit():
                origin_param = origin
            else:
                # 地址转坐标
                loc = self.geocode(origin)
                origin_param = f"{loc.longitude},{loc.latitude}" if loc else ""

            if "," in destination and destination.replace(",", "").replace(".", "").isdigit():
                dest_param = destination
            else:
                loc = self.geocode(destination)
                dest_param = f"{loc.longitude},{loc.latitude}" if loc else ""

            if not origin_param or not dest_param:
                return {"error": "无法解析起点或终点"}

            # 根据不同类型选择API
            if route_type == "walking":
                url = f"{self.base_url}/direction/walking"
            elif route_type == "driving":
                url = f"{self.base_url}/direction/driving"
            elif route_type == "transit":
                url = f"{self.base_url}/direction/transit/integrated"
            else:
                url = f"{self.base_url}/direction/walking"

            params = {
                "key": self.api_key,
                "origin": origin_param,
                "destination": dest_param,
                "output": "json"
            }

            response = requests.get(url, params=params, timeout=10)
            data = response.json()

            if data.get("status") == "1" and data.get("route"):
                route = data["route"]
                paths = route.get("paths", [])
                if paths:
                    path = paths[0]
                    return {
                        "distance": path.get("distance", 0),
                        "duration": path.get("duration", 0),
                        "steps": path.get("steps", [])
                    }
            return {}

        except Exception as e:
            print(f"❌ 路线规划失败: {str(e)}")
            return {}

    def get_poi_detail(self, poi_id: str) -> Dict[str, Any]:
        """
        获取POI详情

        Args:
            poi_id: POI ID

        Returns:
            POI详情信息
        """
        try:
            url = f"{self.base_url}/place/detail"
            params = {
                "key": self.api_key,
                "id": poi_id,
                "output": "json"
            }

            response = requests.get(url, params=params, timeout=10)
            data = response.json()

            if data.get("status") == "1" and data.get("pois"):
                return data["pois"][0]
            return {}

        except Exception as e:
            print(f"❌ 获取POI详情失败: {str(e)}")
            return {}


# 创建全局服务实例
_amap_service = None


def get_amap_service() -> AmapService:
    """获取高德地图服务实例(单例模式)"""
    global _amap_service

    if _amap_service is None:
        _amap_service = AmapService()

    return _amap_service
