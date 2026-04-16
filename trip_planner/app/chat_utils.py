from __future__ import annotations

from typing import Any, Dict, List, Optional


REPLAN_HINTS = [
    "改成",
    "改为",
    "改到",
    "调整",
    "重新规划",
    "重规划",
    "预算降到",
    "预算改到",
    "便宜一点",
    "酒店便宜",
    "少玩一天",
    "多玩一天",
    "减少",
    "增加",
    "保留",
    "不要",
    "换成",
    "尽量",
]


def infer_chat_intent(message: str, previous_plan: Optional[Dict[str, Any]]) -> str:
    text = (message or "").strip()

    if previous_plan:
        for hint in REPLAN_HINTS:
            if hint in text:
                return "replan"
        # 只要已有 previous_plan，默认优先按 replan 处理
        return "replan"

    return "new_plan"


def summarize_plan_for_chat(plan: Dict[str, Any], is_replan: bool = False) -> str:
    summary = plan.get("summary", {})
    recommended_pois = plan.get("recommended_pois", []) or []
    recommended_foods = plan.get("recommended_foods", []) or []
    tips = plan.get("tips", []) or []

    prefix = "已根据你的新要求重新规划。" if is_replan else "已为你生成旅行计划。"

    parts = [
        prefix,
        f"目的地：{summary.get('destination', '-')}",
        f"天数：{summary.get('days', '-')}",
        f"预算：{summary.get('budget', '-')}",
        f"预估总花费：{summary.get('total_cost', '-')}",
        f"推荐景点：{'、'.join(recommended_pois[:4]) if recommended_pois else '-'}",
        f"推荐美食：{'、'.join(recommended_foods[:3]) if recommended_foods else '-'}",
    ]

    if tips:
        parts.append(f"建议：{'；'.join(tips[:2])}")

    parts.append("你可以继续告诉我，比如：预算降到1800、改成2天、保留自然景点、换便宜酒店。")
    return "\n".join(parts)


def build_initial_state_from_message(message: str) -> Dict[str, Any]:
    return {
        "user_query": message,
        "destination": "",
        "days": 3,
        "budget": None,
        "people_count": 1,
        "interests": [],
        "hotel_level": "medium",
        "replan_mode": False,
        "replan_reason": "",
        "previous_plan": {},
        "debug_info": {},
    }


def build_replan_state_from_message(message: str, previous_plan: Dict[str, Any]) -> Dict[str, Any]:
    summary = previous_plan.get("summary", {})
    debug_info = previous_plan.get("debug_info", {})
    parsed_requirements = debug_info.get("parsed_requirements", {}) if isinstance(debug_info, dict) else {}

    return {
        "user_query": message,

        # 保留旧值作为“回退值”，但不要在这里强行锁死
        "destination": previous_plan.get("destination") or summary.get("destination") or "",
        "days": previous_plan.get("days") or summary.get("days") or 3,
        "budget": summary.get("budget"),
        "people_count": summary.get("people_count", 1),
        "interests": parsed_requirements.get("interests", []),
        "hotel_level": summary.get("hotel_level", "medium"),

        "replan_mode": True,
        "replan_reason": message,
        "previous_plan": previous_plan,
        "debug_info": {
            "replan_base": {
                "destination": previous_plan.get("destination") or summary.get("destination") or "",
                "days": previous_plan.get("days") or summary.get("days") or 3,
                "budget": summary.get("budget"),
                "people_count": summary.get("people_count", 1),
                "interests": parsed_requirements.get("interests", []),
                "hotel_level": summary.get("hotel_level", "medium"),
            }
        },
    }

import re


def extract_simple_overrides(message: str) -> Dict[str, Any]:
    result = {}

    budget_match = re.search(r"预算(?:降到|改到|控制在|调整到)?\s*(\d+)", message)
    if budget_match:
        result["budget"] = float(budget_match.group(1))

    days_match = re.search(r"改成\s*(\d+)\s*天|玩\s*(\d+)\s*天", message)
    if days_match:
        day_val = days_match.group(1) or days_match.group(2)
        if day_val:
            result["days"] = int(day_val)

    if "便宜一点" in message or "酒店便宜" in message or "经济型" in message:
        result["hotel_level"] = "low"
    elif "舒适型" in message:
        result["hotel_level"] = "medium"
    elif "高端" in message or "豪华" in message:
        result["hotel_level"] = "high"

    return result