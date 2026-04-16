from __future__ import annotations
from app.tools import build_map_data
from typing import Dict, List
from app.chat_utils import extract_simple_overrides
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI

from app.config import get_settings
from app.llm_schemas import FinalNarrative, ParsedTripRequirements
from app.state import TravelState
from app.tools import (
    build_map_data,
    choose_hotel,
    estimate_budget,
    filter_foods_by_budget,
    geocode_city,
    get_default_budget_pois,
    get_weather,
    infer_food_cost_level,
    make_budget_itinerary,
    route_plan_driving,
    search_pois,
    sort_pois_by_budget_friendliness,
    enrich_pois_with_location,
)

def _get_llm() -> ChatOpenAI:
    settings = get_settings()
    if not settings.openai_api_key:
        raise ValueError("未检测到 OPENAI_API_KEY，请先在 .env 中配置。")

    return ChatOpenAI(
        model=settings.openai_model,
        temperature=settings.llm_temperature,
        timeout=settings.llm_timeout,
        api_key=settings.openai_api_key,
    )


def parse_requirements_node(state: TravelState) -> TravelState:
    llm = _get_llm().with_structured_output(ParsedTripRequirements)

    prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "你是旅行需求解析助手。"
                "请从用户输入中提取结构化旅行需求。"
                "hotel_level 只能输出 low、medium、high 三选一。"
                "days 必须是 1 到 14 的整数。"
                "如果预算未知，输出 null。"
                "如果用户未明确目的地，优先使用显式字段中的 destination。"
                "如果人数未知，默认为 1。"
                "如果是重规划，用户当前消息中明确提到的新条件，必须优先覆盖旧条件。"
            ),
            (
                "human",
                "用户原始需求：{user_query}\n"
                "当前已有目的地：{destination}\n"
                "当前已有天数：{days}\n"
                "当前已有预算：{budget}\n"
                "当前已有人数：{people_count}\n"
                "当前已有兴趣：{interests}\n"
                "当前已有酒店档次：{hotel_level}\n"
                "是否为重规划：{replan_mode}\n"
                "重规划原因：{replan_reason}"
            ),
        ]
    )

    parsed = llm.invoke(
        prompt.format_messages(
            user_query=state.get("user_query", ""),
            destination=state.get("destination", ""),
            days=state.get("days", 3),
            budget=state.get("budget"),
            people_count=state.get("people_count", 1),
            interests=state.get("interests", []),
            hotel_level=state.get("hotel_level", "medium"),
            replan_mode=state.get("replan_mode", False),
            replan_reason=state.get("replan_reason", ""),
        )
    )
    simple_overrides = extract_simple_overrides(state.get("user_query", ""))

    if simple_overrides.get("budget") is not None:
        parsed.budget = simple_overrides["budget"]

    if simple_overrides.get("days") is not None:
        parsed.days = simple_overrides["days"]

    if simple_overrides.get("hotel_level") is not None:
        parsed.hotel_level = simple_overrides["hotel_level"]
    # 旧值
    old_destination = state.get("destination")
    old_days = state.get("days")
    old_budget = state.get("budget")
    old_people_count = state.get("people_count")
    old_interests = state.get("interests")
    old_hotel_level = state.get("hotel_level")

    # 关键逻辑：
    # 对于 replan，优先采用 parsed 中这次消息解析出的新值；
    # 如果某字段本轮没有解析出来，再回退旧值。
    if state.get("replan_mode", False):
        destination = parsed.destination or old_destination or "北京"
        days = parsed.days if parsed.days is not None else (old_days or 3)
        budget = parsed.budget if parsed.budget is not None else old_budget
        people_count = parsed.people_count if parsed.people_count is not None else (old_people_count or 1)
        interests = parsed.interests if parsed.interests else (old_interests or [])
        hotel_level = parsed.hotel_level if parsed.hotel_level in {"low", "medium", "high"} else (old_hotel_level or "medium")
    else:
        destination = parsed.destination or old_destination or "北京"
        days = parsed.days if parsed.days is not None else (old_days or 3)
        budget = parsed.budget if parsed.budget is not None else old_budget
        people_count = parsed.people_count if parsed.people_count is not None else (old_people_count or 1)
        interests = parsed.interests if parsed.interests else (old_interests or [])
        hotel_level = parsed.hotel_level if parsed.hotel_level in {"low", "medium", "high"} else (old_hotel_level or "medium")

    final_parsed = {
        **parsed.model_dump(),
        "destination": destination,
        "days": max(1, min(14, days)),
        "budget": budget,
        "people_count": max(1, people_count),
        "interests": interests,
        "hotel_level": hotel_level,
    }

    return {
        **state,
        "destination": final_parsed["destination"],
        "days": final_parsed["days"],
        "budget": final_parsed["budget"],
        "people_count": final_parsed["people_count"],
        "interests": final_parsed["interests"],
        "hotel_level": final_parsed["hotel_level"],
        "parsed_requirements": final_parsed,
        "debug_info": {
            **state.get("debug_info", {}),
            "parsed_requirements_raw": parsed.model_dump(),
            "parsed_requirements": final_parsed,
        },
    }

def enrich_city_node(state: TravelState) -> TravelState:
    geo = geocode_city(state["destination"])
    weather = get_weather(geo["adcode"])

    return {
        **state,
        "city_code": geo["adcode"],
        "city_location": geo["location"],
        "weather_summary": weather,
        "debug_info": {
            **state.get("debug_info", {}),
            "geocode": geo,
        },
    }


def poi_search_node(state: TravelState) -> TravelState:
    interests = state.get("interests", [])
    city = state["destination"]
    budget = state.get("budget")
    days = state.get("days", 3)

    scenic_keyword = "旅游景点"
    if interests:
        scenic_keyword = " ".join(interests[:2]) + " 景点"

    food_keyword = city + " 特色美食"

    scenic_pois = search_pois(city=city, keywords=scenic_keyword, page_size=6)
    food_pois = search_pois(city=city, keywords=food_keyword, page_size=6)

    if not scenic_pois:
        scenic_pois = get_default_budget_pois(city)

    poi_limit = min(max(days + 1, 3), 5)
    if budget is not None and budget <= 1800:
        poi_limit = min(poi_limit, 2)

    scenic_pois = scenic_pois[:poi_limit]

    filtered_food_pois = filter_foods_by_budget(food_pois, budget)

    # 关键新增：补坐标
    scenic_pois = enrich_pois_with_location(city, scenic_pois)
    filtered_food_pois = enrich_pois_with_location(city, filtered_food_pois)

    food_names = [p["name"] for p in filtered_food_pois[:3]]
    hotel_recommendation = choose_hotel(city, state["hotel_level"])

    return {
        **state,
        "recommended_pois": scenic_pois,
        "recommended_foods": food_names,
        "hotel_recommendation": hotel_recommendation,
        "debug_info": {
            **state.get("debug_info", {}),
            "scenic_keyword": scenic_keyword,
            "food_keyword": food_keyword,
            "poi_limit": poi_limit,
            "poi_locations": [
                {"name": p.get("name"), "location": p.get("location")}
                for p in scenic_pois
            ],
        },
    }
def route_node(state: TravelState) -> TravelState:
    city_location = state.get("city_location")
    pois = state.get("recommended_pois", [])

    if not city_location or not pois or not pois[0].get("location"):
        return {
            **state,
            "route_info": {
                "origin": state["destination"],
                "destination": pois[0]["name"] if pois else state["destination"],
                "origin_location": city_location,
                "destination_location": pois[0].get("location") if pois else None,
                "distance_meters": None,
                "duration_seconds": None,
                "taxi_cost_estimate": None,
            },
        }

    route = route_plan_driving(origin=city_location, destination=pois[0]["location"])
    return {
        **state,
        "route_info": {
            "origin": state["destination"],
            "destination": pois[0]["name"],
            "origin_location": city_location,
            "destination_location": pois[0]["location"],
            **route,
        },
    }

def itinerary_node(state: TravelState) -> TravelState:
    daily_plan = make_budget_itinerary(
        destination=state["destination"],
        days=state["days"],
        pois=state.get("recommended_pois", []),
        foods=state.get("recommended_foods", []),
        budget_mode=False,
    )
    return {
        **state,
        "daily_plan": daily_plan,
    }

def budget_node(state: TravelState) -> TravelState:
    budget = estimate_budget(
        days=state["days"],
        people_count=state["people_count"],
        hotel_level=state["hotel_level"],
        poi_count=len(state.get("recommended_pois", [])),
        user_budget=state.get("budget"),
        route_info=state.get("route_info"),
        pois=state.get("recommended_pois", []),
    )
    return {
        **state,
        "budget_breakdown": budget,
    }

def finalize_node(state: TravelState) -> TravelState:
    pois = [p["name"] for p in state.get("recommended_pois", [])]
    foods = state.get("recommended_foods", [])
    budget_info = state.get("budget_breakdown", {})
    daily_plan = state.get("daily_plan", [])
    route_info = state.get("route_info", {})

    tips = []
    if "雨" in state.get("weather_summary", ""):
        tips.append("建议随身携带雨具，并准备室内备选行程。")
    if budget_info.get("within_budget") is False:
        tips.append("当前方案略超预算，可以优先下调酒店档次或减少高消费景点。")
    elif budget_info.get("within_budget") is True:
        tips.append("当前方案在预算范围内，可以直接作为出行初稿。")
    if state.get("replan_mode"):
        tips.append("这是根据你的新要求重新生成的行程方案。")
    if not tips:
        tips.append("建议提前预约热门景点并合理安排出发时间。")

    day_lines = []
    for item in daily_plan:
        day_lines.append(
            f"第{item['day']}天：上午{item['morning']}，下午{item['afternoon']}，晚上{item['evening']}，预计花费约{item['estimated_cost']}元。"
        )

    route_text = ""
    if route_info:
        route_text = (
            f"首个景点路线参考：前往 {route_info.get('destination', '')}，"
            f"距离 {route_info.get('distance_meters')} 米，预计耗时 {route_info.get('duration_seconds')} 秒。"
        )

    final_answer = (
        f"已为你生成 {state['destination']} {state['days']} 天旅行计划。\n"
        f"天气：{state.get('weather_summary', '')}\n"
        f"推荐景点：{', '.join(pois)}\n"
        f"推荐美食：{', '.join(foods)}\n"
        f"酒店建议：{state.get('hotel_recommendation', '')}\n"
        f"预算总计：{budget_info.get('total_cost', 0)} 元。\n"
        f"{route_text}\n"
        + "\n".join(day_lines)
    )

    return {
        **state,
        "final_answer": final_answer,
        "tips": tips[:4],
    }

def summary_node(state: TravelState) -> TravelState:
    summary = {
        "destination": state["destination"],
        "days": state["days"],
        "budget": state.get("budget"),
        "total_cost": state.get("budget_breakdown", {}).get("total_cost", 0),
        "people_count": state.get("people_count", 1),
        "hotel_level": state.get("hotel_level", "medium"),
        "weather_summary": state.get("weather_summary", ""),
    }

    map_data = build_map_data(
        city=state["destination"],
        city_location=state.get("city_location", ""),
        pois=state.get("recommended_pois", []),
        route_info=state.get("route_info"),
    )

    return {
        **state,
        "summary": summary,
        "map_data": map_data,
        "debug_info": {
            **state.get("debug_info", {}),
            "final_poi_count": len(state.get("recommended_pois", [])),
            "final_hotel_level": state.get("hotel_level", "medium"),
        },
    }
def budget_guard_node(state: TravelState) -> TravelState:
    budget_info = state.get("budget_breakdown", {})
    user_budget = state.get("budget")
    total_cost = budget_info.get("total_cost", 0)
    within_budget = budget_info.get("within_budget")

    if user_budget is None or within_budget is True:
        return state

    adjusted_state = {**state}
    adjusted_notes = []

    original_hotel_level = adjusted_state.get("hotel_level", "medium")
    original_pois = adjusted_state.get("recommended_pois", [])
    destination = adjusted_state["destination"]
    days = adjusted_state["days"]

    # 第一步：强制降酒店档次
    if original_hotel_level == "high":
        adjusted_state["hotel_level"] = "medium"
        adjusted_notes.append("预算超限：酒店由 high 下调为 medium。")
    if adjusted_state["hotel_level"] == "medium":
        adjusted_state["hotel_level"] = "low"
        adjusted_notes.append("预算超限：酒店由 medium 下调为 low。")

    adjusted_state["hotel_recommendation"] = choose_hotel(
        destination,
        adjusted_state["hotel_level"]
    )

    # 第二步：强制保留更省钱的景点，并减少数量
    cheaper_pois = sort_pois_by_budget_friendliness(original_pois)

    if user_budget <= 1800:
        target_poi_count = 2
    elif user_budget <= 2500:
        target_poi_count = min(3, max(2, days))
    else:
        target_poi_count = min(len(cheaper_pois), max(3, days))

    adjusted_pois = cheaper_pois[:target_poi_count]

    if [p.get("name") for p in adjusted_pois] != [p.get("name") for p in original_pois]:
        adjusted_notes.append("预算超限：已切换为更省预算的景点组合。")

    adjusted_state["recommended_pois"] = adjusted_pois

    # 第三步：强制用 budget mode 重建行程
    adjusted_state["daily_plan"] = make_budget_itinerary(
        destination=destination,
        days=days,
        pois=adjusted_pois,
        foods=adjusted_state.get("recommended_foods", []),
        budget_mode=True,
    )
    adjusted_notes.append("预算超限：已将下午行程调整为低成本/免费活动优先。")

    # 第四步：重新计算预算
    new_budget = estimate_budget(
        days=adjusted_state["days"],
        people_count=adjusted_state["people_count"],
        hotel_level=adjusted_state["hotel_level"],
        poi_count=len(adjusted_state.get("recommended_pois", [])),
        user_budget=adjusted_state.get("budget"),
        route_info=adjusted_state.get("route_info"),
        pois=adjusted_state.get("recommended_pois", []),
    )
    adjusted_state["budget_breakdown"] = new_budget

    adjusted_state["debug_info"] = {
        **adjusted_state.get("debug_info", {}),
        "budget_adjustments": adjusted_notes,
        "budget_before_adjust": total_cost,
        "budget_after_adjust": new_budget.get("total_cost", 0),
        "original_hotel_level": original_hotel_level,
        "adjusted_hotel_level": adjusted_state["hotel_level"],
        "original_pois": [p.get("name") for p in original_pois],
        "adjusted_pois": [p.get("name") for p in adjusted_pois],
    }

    return adjusted_state