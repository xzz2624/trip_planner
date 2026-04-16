from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class TripRequest(BaseModel):
    user_query: str = Field(..., description="用户原始旅行需求")
    destination: Optional[str] = Field(default=None, description="目的地")
    days: Optional[int] = Field(default=None, ge=1, le=14, description="旅行天数")
    budget: Optional[float] = Field(default=None, ge=0, description="预算")
    people_count: int = Field(default=1, ge=1, le=10, description="人数")
    interests: List[str] = Field(default_factory=list, description="兴趣偏好")
    hotel_level: str = Field(default="medium", description="酒店档次: low/medium/high")


class ReplanRequest(BaseModel):
    previous_plan: Dict[str, Any] = Field(..., description="上一次 /plan 返回的完整结果")
    user_query: str = Field(..., description="用户的重规划要求，例如预算降到1800，改成2天")
    budget: Optional[float] = Field(default=None, ge=0)
    days: Optional[int] = Field(default=None, ge=1, le=14)
    interests: Optional[List[str]] = Field(default=None)
    hotel_level: Optional[str] = Field(default=None)


class DailyItem(BaseModel):
    day: int
    morning: str
    afternoon: str
    evening: str
    estimated_cost: float


class BudgetBreakdown(BaseModel):
    hotel_cost: float
    food_cost: float
    transport_cost: float
    attraction_cost: float
    total_cost: float
    within_budget: Optional[bool] = None


class RouteInfo(BaseModel):
    origin: str
    destination: str
    origin_location: Optional[str] = None
    destination_location: Optional[str] = None
    distance_meters: Optional[int] = None
    duration_seconds: Optional[int] = None
    taxi_cost_estimate: Optional[float] = None

class PoiItem(BaseModel):
    name: str
    address: Optional[str] = None
    location: Optional[str] = None
    type: Optional[str] = None
    cityname: Optional[str] = None
    adname: Optional[str] = None
    rating: Optional[str] = None


class MapMarker(BaseModel):
    name: str
    location: Optional[str] = None
    address: Optional[str] = None
    type: Optional[str] = None


class MapData(BaseModel):
    city: str
    center: Optional[str] = None
    markers: List[MapMarker] = Field(default_factory=list)
    route: Optional[RouteInfo] = None


class SummaryCard(BaseModel):
    destination: str
    days: int
    budget: Optional[float] = None
    total_cost: float
    people_count: int
    hotel_level: str
    weather_summary: str


class TravelPlanResponse(BaseModel):
    destination: str
    days: int
    weather_summary: str

    summary: SummaryCard
    recommended_pois: List[str]
    poi_details: List[PoiItem]
    recommended_foods: List[str]
    hotel_recommendation: str

    daily_plan: List[DailyItem]
    budget_breakdown: BudgetBreakdown

    route_info: Optional[RouteInfo] = None
    map_data: Optional[MapData] = None

    tips: List[str]
    final_answer: str
    debug_info: Dict[str, Any] = Field(default_factory=dict)

class ChatMessage(BaseModel):
    role: str = Field(..., description="user 或 assistant")
    content: str = Field(..., description="消息内容")


class ChatPlanRequest(BaseModel):
    message: str = Field(..., description="用户当前输入的一条自然语言消息")
    previous_plan: Optional[Dict[str, Any]] = Field(default=None, description="若已有计划，则传上一次完整结果")
    chat_history: List[ChatMessage] = Field(default_factory=list, description="对话历史，可选")


class ChatPlanMeta(BaseModel):
    intent: str = Field(..., description="new_plan / replan")
    used_previous_plan: bool = Field(default=False)
    user_message: str
    assistant_reply: str


class ChatPlanResponse(BaseModel):
    plan: TravelPlanResponse
    meta: ChatPlanMeta