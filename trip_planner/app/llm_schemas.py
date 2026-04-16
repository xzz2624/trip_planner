from typing import List, Optional
from pydantic import BaseModel, Field


class ParsedTripRequirements(BaseModel):
    destination: str = Field(description="目的地城市，如北京、上海、杭州")
    days: int = Field(description="旅行天数")
    budget: Optional[float] = Field(default=None, description="预算，无法确定则为 null")
    people_count: int = Field(default=1, description="出行人数")
    interests: List[str] = Field(default_factory=list, description="兴趣偏好列表")
    hotel_level: str = Field(description="酒店档次，仅可为 low/medium/high")


class FinalNarrative(BaseModel):
    final_answer: str = Field(description="面向用户的最终旅行计划说明，语言自然、清晰")
    tips: List[str] = Field(default_factory=list, description="补充建议")