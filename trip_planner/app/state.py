from typing import Any, Dict, List, Optional, TypedDict


class TravelState(TypedDict, total=False):
    # input
    user_query: str
    destination: str
    days: int
    budget: Optional[float]
    people_count: int
    interests: List[str]
    hotel_level: str

    # replan
    replan_mode: bool
    replan_reason: str
    previous_plan: Dict[str, Any]

    # parsed
    parsed_requirements: Dict[str, Any]

    # tools
    city_code: str
    city_location: str
    weather_summary: str
    recommended_pois: List[Dict[str, Any]]
    recommended_foods: List[str]
    hotel_recommendation: str
    route_info: Dict[str, Any]

    # frontend friendly
    map_data: Dict[str, Any]
    summary: Dict[str, Any]

    # plan
    daily_plan: List[Dict[str, Any]]
    budget_breakdown: Dict[str, Any]
    tips: List[str]
    issues: List[str]

    # final
    final_answer: str
    debug_info: Dict[str, Any]