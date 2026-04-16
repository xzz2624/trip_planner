from typing import Any, Dict


def merge_replan_request(previous_plan: Dict[str, Any], overrides: Dict[str, Any]) -> Dict[str, Any]:
    summary = previous_plan.get("summary", {})
    debug_info = previous_plan.get("debug_info", {})

    merged = {
        "user_query": overrides.get("user_query", ""),
        "destination": previous_plan.get("destination") or summary.get("destination") or "",
        "days": previous_plan.get("days") or summary.get("days") or 3,
        "budget": summary.get("budget"),
        "people_count": summary.get("people_count", 1),
        "interests": debug_info.get("parsed_requirements", {}).get("interests", []),
        "hotel_level": summary.get("hotel_level", "medium"),
        "replan_mode": True,
        "replan_reason": overrides.get("user_query", ""),
        "previous_plan": previous_plan,
        "debug_info": {},
    }

    for key in ["budget", "days", "interests", "hotel_level"]:
        if overrides.get(key) is not None:
            merged[key] = overrides[key]

    return merged