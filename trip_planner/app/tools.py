from __future__ import annotations

from typing import Any, Dict, List, Optional
import httpx

from app.config import get_settings


def _client() -> httpx.Client:
    return httpx.Client(timeout=20.0)


def _get(url: str, params: Dict[str, Any]) -> Dict[str, Any]:
    with _client() as client:
        resp = client.get(url, params=params)
        resp.raise_for_status()
        return resp.json()


def _require_amap_key() -> str:
    key = get_settings().amap_api_key
    if not key:
        raise ValueError("未检测到 AMAP_API_KEY，请先在 .env 中配置高德 Web 服务 Key。")
    return key


def geocode_city(city_name: str) -> Dict[str, Any]:
    key = _require_amap_key()
    settings = get_settings()
    data = _get(
        f"{settings.amap_base_url}/v3/geocode/geo",
        {"key": key, "address": city_name},
    )

    geocodes = data.get("geocodes", [])
    if not geocodes:
        raise ValueError(f"高德地理编码未找到城市：{city_name}")

    item = geocodes[0]
    return {
        "formatted_address": item.get("formatted_address", city_name),
        "location": item.get("location", ""),
        "adcode": item.get("adcode", ""),
        "city": item.get("city") or city_name,
        "province": item.get("province", ""),
    }


def get_weather(city_adcode_or_name: str) -> str:
    key = _require_amap_key()
    settings = get_settings()
    data = _get(
        f"{settings.amap_base_url}/v3/weather/weatherInfo",
        {"key": key, "city": city_adcode_or_name, "extensions": "base"},
    )
    lives = data.get("lives", [])
    if not lives:
        return "暂未获取到天气信息。"

    live = lives[0]
    city = live.get("city", "")
    weather = live.get("weather", "")
    temperature = live.get("temperature", "")
    winddirection = live.get("winddirection", "")
    windpower = live.get("windpower", "")
    humidity = live.get("humidity", "")
    reporttime = live.get("reporttime", "")

    return (
        f"{city}当前天气{weather}，气温{temperature}℃，"
        f"{winddirection}风{windpower}级，湿度{humidity}%，更新时间{reporttime}。"
    )


def search_pois(city: str, keywords: str, page_size: int = 5) -> List[Dict[str, Any]]:
    key = _require_amap_key()
    settings = get_settings()
    data = _get(
        f"{settings.amap_base_url}/v3/place/text",
        {
            "key": key,
            "keywords": keywords,
            "city": city,
            "offset": page_size,
            "page": 1,
            "extensions": "base",
        },
    )
    pois = data.get("pois", []) or []
    return [
        {
            "name": poi.get("name", ""),
            "address": poi.get("address", ""),
            "location": poi.get("location", ""),
            "type": poi.get("type", ""),
            "cityname": poi.get("cityname", ""),
            "adname": poi.get("adname", ""),
            "rating": poi.get("biz_ext", {}).get("rating") if isinstance(poi.get("biz_ext"), dict) else None,
        }
        for poi in pois
    ]


def route_plan_driving(origin: str, destination: str) -> Dict[str, Any]:
    key = _require_amap_key()
    settings = get_settings()
    data = _get(
        f"{settings.amap_base_url}/v3/direction/driving",
        {
            "key": key,
            "origin": origin,
            "destination": destination,
            "extensions": "base",
            "strategy": 0,
        },
    )

    route = data.get("route", {})
    paths = route.get("paths", []) or []
    taxi_cost = route.get("taxi_cost")

    if not paths:
        return {
            "distance_meters": None,
            "duration_seconds": None,
            "taxi_cost_estimate": None,
        }

    first = paths[0]
    return {
        "distance_meters": int(first["distance"]) if first.get("distance") else None,
        "duration_seconds": int(first["duration"]) if first.get("duration") else None,
        "taxi_cost_estimate": float(taxi_cost) if taxi_cost not in (None, "") else None,
    }


def estimate_budget(
    days: int,
    people_count: int,
    hotel_level: str,
    poi_count: int,
    user_budget: Optional[float],
    route_info: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    hotel_daily_price_map = {
        "low": 160,
        "medium": 350,
        "high": 900,
    }

    # 更明显地区分不同档次
    attraction_unit_map = {
        "low": 40,
        "medium": 70,
        "high": 100,
    }

    food_daily_per_person = {
        "low": 90,
        "medium": 130,
        "high": 180,
    }

    hotel_daily = hotel_daily_price_map.get(hotel_level, 350)
    attraction_unit = attraction_unit_map.get(hotel_level, 70)
    food_daily = food_daily_per_person.get(hotel_level, 130)

    hotel_cost = hotel_daily * days
    food_cost = food_daily * days * people_count
    attraction_cost = attraction_unit * max(poi_count, 1) * people_count

    transport_cost = 35 * days * people_count
    if route_info and route_info.get("taxi_cost_estimate"):
        transport_cost += float(route_info["taxi_cost_estimate"])

    total_cost = round(hotel_cost + food_cost + attraction_cost + transport_cost, 2)
    within_budget = None if user_budget is None else total_cost <= user_budget

    return {
        "hotel_cost": round(hotel_cost, 2),
        "food_cost": round(food_cost, 2),
        "transport_cost": round(transport_cost, 2),
        "attraction_cost": round(attraction_cost, 2),
        "total_cost": total_cost,
        "within_budget": within_budget,
    }


def choose_hotel(destination: str, hotel_level: str) -> str:
    level_map = {
        "low": "经济型酒店，建议选择地铁站附近、评分较高的连锁酒店",
        "medium": "舒适型酒店，建议选择商圈或景点中间位置，兼顾通勤与休息",
        "high": "高端酒店，建议优先考虑核心景区或江景/湖景酒店",
    }
    return f"{destination}{level_map.get(hotel_level, level_map['medium'])}"

def build_map_data(city: str, city_location: str, pois: List[Dict[str, Any]], route_info: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    markers = []
    for poi in pois:
        if poi.get("location"):  # 只保留有坐标的点
            markers.append(
                {
                    "name": poi.get("name", ""),
                    "location": poi.get("location"),
                    "address": poi.get("address"),
                    "type": poi.get("type"),
                }
            )

    return {
        "city": city,
        "center": city_location,
        "markers": markers,
        "route": route_info,
    }

def sort_pois_by_budget_friendliness(pois: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    def get_cost_score(poi: Dict[str, Any]) -> float:
        # 目前高德 POI 没有门票价格，这里只能做弱规则
        # 名称里有这些词，通常更可能是收费/高消费景点
        name = poi.get("name", "")
        keywords_high = ["乐园", "塔", "索道", "博物馆", "景区", "公园"]
        score = 0
        for kw in keywords_high:
            if kw in name:
                score += 1
        return score

    return sorted(pois, key=get_cost_score)

def infer_poi_cost(poi: Dict[str, Any]) -> float:
    name = poi.get("name", "")
    poi_type = poi.get("type", "")

    low_keywords = ["广场", "老街", "古镇", "步行街", "公园", "湖", "外滩", "西湖"]
    high_keywords = ["乐园", "塔", "索道", "景区", "博物馆", "动物园", "海洋馆", "游船"]

    for kw in high_keywords:
        if kw in name:
            return 120.0

    for kw in low_keywords:
        if kw in name:
            return 0.0

    if "风景名胜" in poi_type or "博物馆" in poi_type:
        return 80.0

    return 40.0


def sort_pois_by_budget_friendliness(pois: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return sorted(pois, key=infer_poi_cost)


def estimate_budget(
    days: int,
    people_count: int,
    hotel_level: str,
    poi_count: int,
    user_budget: Optional[float],
    route_info: Optional[Dict[str, Any]] = None,
    pois: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    hotel_daily_price_map = {
        "low": 180,
        "medium": 350,
        "high": 900,
    }

    hotel_daily = hotel_daily_price_map.get(hotel_level, 350)
    hotel_cost = hotel_daily * days
    food_cost = 130 * days * people_count

    transport_cost = 40 * days * people_count
    if route_info and route_info.get("taxi_cost_estimate"):
        transport_cost += float(route_info["taxi_cost_estimate"])

    if pois:
        attraction_cost = sum(infer_poi_cost(p) for p in pois) * people_count
    else:
        attraction_cost = 80 * max(poi_count, 1) * people_count

    total_cost = round(hotel_cost + food_cost + attraction_cost + transport_cost, 2)
    within_budget = None if user_budget is None else total_cost <= user_budget

    return {
        "hotel_cost": round(hotel_cost, 2),
        "food_cost": round(food_cost, 2),
        "transport_cost": round(transport_cost, 2),
        "attraction_cost": round(attraction_cost, 2),
        "total_cost": total_cost,
        "within_budget": within_budget,
    }


def make_budget_itinerary(
    destination: str,
    days: int,
    pois: List[Dict[str, Any]],
    foods: List[str],
    budget_mode: bool = False,
) -> List[Dict[str, Any]]:
    poi_names = [p["name"] for p in pois] or [f"{destination}城市漫游"]
    food_names = foods or ["当地特色晚餐"]

    free_activity = f"{destination}自由活动/休闲步行"
    plan = []

    for i in range(days):
        morning = poi_names[i % len(poi_names)]

        if budget_mode:
            # 低预算模式：隔天使用景点+自由活动交替
            if i % 2 == 0 and len(poi_names) > 1:
                afternoon = poi_names[(i + 1) % len(poi_names)]
            else:
                afternoon = free_activity
            estimated_cost = 120.0
        else:
            afternoon = poi_names[(i + 1) % len(poi_names)] if len(poi_names) > 1 else free_activity
            estimated_cost = 220.0

        evening = food_names[i % len(food_names)]

        plan.append(
            {
                "day": i + 1,
                "morning": f"游览 {morning}",
                "afternoon": f"游览 {afternoon}" if not afternoon.endswith("休闲步行") and "自由活动" not in afternoon else f"安排 {afternoon}",
                "evening": f"品尝 {evening}",
                "estimated_cost": estimated_cost,
            }
        )

    return plan

def infer_food_cost_level(name: str) -> str:
    high_keywords = ["楼", "宴", "府", "会馆", "私房", "高端", "旗舰"]
    medium_keywords = ["酒家", "餐厅", "饭店", "小馆"]
    low_keywords = ["面馆", "小吃", "大排档", "快餐", "蒸菜", "馄饨", "烧饼"]

    for kw in high_keywords:
        if kw in name:
            return "high"
    for kw in low_keywords:
        if kw in name:
            return "low"
    for kw in medium_keywords:
        if kw in name:
            return "medium"
    return "medium"


def filter_foods_by_budget(foods: List[Dict[str, Any]], budget: float | None) -> List[Dict[str, Any]]:
    if not foods:
        return foods

    if budget is None:
        return foods

    # 预算较低时优先 low
    if budget <= 1500:
        low = [f for f in foods if infer_food_cost_level(f.get("name", "")) == "low"]
        medium = [f for f in foods if infer_food_cost_level(f.get("name", "")) == "medium"]
        return (low + medium)[:3]

    # 中等预算时 low + medium
    if budget <= 2500:
        low_medium = [f for f in foods if infer_food_cost_level(f.get("name", "")) in ("low", "medium")]
        return low_medium[:3] if low_medium else foods[:3]

    return foods[:3]

def get_default_budget_pois(destination: str) -> List[Dict[str, Any]]:
    defaults = {
        "杭州": [
            {"name": "西湖", "address": "杭州西湖", "location": None, "type": "自然景观"},
            {"name": "河坊街", "address": "杭州河坊街", "location": None, "type": "历史文化街区"},
            {"name": "钱塘江", "address": "杭州钱塘江", "location": None, "type": "城市景观"},
        ],
        "上海": [
            {"name": "外滩步行区", "address": "上海外滩", "location": None, "type": "城市地标"},
            {"name": "南京路步行街", "address": "上海南京东路", "location": None, "type": "商业街区"},
            {"name": "武康路街区", "address": "上海武康路", "location": None, "type": "城市漫游"},
        ],
        "北京": [
            {"name": "天安门广场周边", "address": "北京天安门", "location": None, "type": "城市地标"},
            {"name": "什刹海步行区", "address": "北京什刹海", "location": None, "type": "城市漫游"},
            {"name": "南锣鼓巷", "address": "北京南锣鼓巷", "location": None, "type": "历史文化街区"},
        ],
    }
    return defaults.get(destination, [{"name": f"{destination}城市漫游", "address": destination, "location": None, "type": "城市活动"}])

def geocode_address(address: str, city: str | None = None) -> str | None:
    key = _require_amap_key()
    settings = get_settings()

    query = address
    if city and city not in address:
        query = f"{city}{address}"

    data = _get(
        f"{settings.amap_base_url}/v3/geocode/geo",
        {
            "key": key,
            "address": query,
        },
    )

    geocodes = data.get("geocodes", [])
    if not geocodes:
        return None

    return geocodes[0].get("location")

def search_single_poi_in_city(city: str, keyword: str) -> dict | None:
    key = _require_amap_key()
    settings = get_settings()
    data = _get(
        f"{settings.amap_base_url}/v3/place/text",
        {
            "key": key,
            "keywords": keyword,
            "city": city,
            "offset": 1,
            "page": 1,
            "extensions": "base",
        },
    )
    pois = data.get("pois", []) or []
    if not pois:
        return None

    poi = pois[0]
    return {
        "name": poi.get("name", keyword),
        "address": poi.get("address", ""),
        "location": poi.get("location"),
        "type": poi.get("type", ""),
        "cityname": poi.get("cityname", ""),
        "adname": poi.get("adname", ""),
    }


def enrich_pois_with_location(city: str, pois: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    enriched = []

    for poi in pois:
        item = dict(poi)

        if not item.get("location"):
            # 先用城市内 POI 搜索补点
            found = search_single_poi_in_city(city, item.get("name", ""))
            if found and found.get("location"):
                item["location"] = found["location"]
                item["address"] = found.get("address") or item.get("address")
                item["type"] = found.get("type") or item.get("type")

        enriched.append(item)

    return enriched