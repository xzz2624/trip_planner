# uvicorn app.main:app --reload
# http://127.0.0.1:8000/docs

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.chat_utils import (
    build_initial_state_from_message,
    build_replan_state_from_message,
    infer_chat_intent,
    summarize_plan_for_chat,
)
from app.graph import travel_graph
from app.replan_utils import merge_replan_request
from app.schemas import (
    BudgetBreakdown,
    ChatPlanMeta,
    ChatPlanRequest,
    ChatPlanResponse,
    DailyItem,
    MapData,
    PoiItem,
    ReplanRequest,
    RouteInfo,
    SummaryCard,
    TravelPlanResponse,
    TripRequest,
)

app = FastAPI(
    title="LangGraph Travel Assistant Backend V4",
    version="0.4.0",
    description="统一 chat_plan 接口的对话式旅行规划后端",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _build_response(result: dict) -> TravelPlanResponse:
    return TravelPlanResponse(
        destination=result["destination"],
        days=result["days"],
        weather_summary=result.get("weather_summary", ""),
        summary=SummaryCard(**result.get("summary", {})),
        recommended_pois=[poi["name"] for poi in result.get("recommended_pois", [])],
        poi_details=[PoiItem(**poi) for poi in result.get("recommended_pois", [])],
        recommended_foods=result.get("recommended_foods", []),
        hotel_recommendation=result.get("hotel_recommendation", ""),
        daily_plan=[DailyItem(**item) for item in result.get("daily_plan", [])],
        budget_breakdown=BudgetBreakdown(**result.get("budget_breakdown", {})),
        route_info=RouteInfo(**result["route_info"]) if result.get("route_info") else None,
        map_data=MapData(**result["map_data"]) if result.get("map_data") else None,
        tips=result.get("tips", []),
        final_answer=result.get("final_answer", ""),
        debug_info=result.get("debug_info", {}),
    )


@app.get("/health")
def health_check():
    return {"status": "ok", "version": "0.4.0"}


@app.post("/plan", response_model=TravelPlanResponse)
def generate_plan(req: TripRequest):
    try:
        initial_state = {
            "user_query": req.user_query,
            "destination": req.destination or "",
            "days": req.days or 3,
            "budget": req.budget,
            "people_count": req.people_count,
            "interests": req.interests,
            "hotel_level": req.hotel_level,
            "replan_mode": False,
            "replan_reason": "",
            "previous_plan": {},
            "debug_info": {},
        }
        result = travel_graph.invoke(initial_state)
        return _build_response(result)
    except Exception as e:
        import traceback
        return JSONResponse(
            status_code=500,
            content={"error": str(e), "traceback": traceback.format_exc()},
        )


@app.post("/replan", response_model=TravelPlanResponse)
def replan(req: ReplanRequest):
    try:
        merged_state = merge_replan_request(
            previous_plan=req.previous_plan,
            overrides={
                "user_query": req.user_query,
                "budget": req.budget,
                "days": req.days,
                "interests": req.interests,
                "hotel_level": req.hotel_level,
            },
        )
        result = travel_graph.invoke(merged_state)
        return _build_response(result)
    except Exception as e:
        import traceback
        return JSONResponse(
            status_code=500,
            content={"error": str(e), "traceback": traceback.format_exc()},
        )


@app.post("/chat_plan", response_model=ChatPlanResponse)
def chat_plan(req: ChatPlanRequest):
    try:
        intent = infer_chat_intent(
            message=req.message,
            previous_plan=req.previous_plan,
        )

        if intent == "replan" and req.previous_plan:
            graph_state = build_replan_state_from_message(
                message=req.message,
                previous_plan=req.previous_plan,
            )
            graph_result = travel_graph.invoke(graph_state)
            plan = _build_response(graph_result)
            assistant_reply = summarize_plan_for_chat(plan.model_dump(), is_replan=True)

            return ChatPlanResponse(
                plan=plan,
                meta=ChatPlanMeta(
                    intent="replan",
                    used_previous_plan=True,
                    user_message=req.message,
                    assistant_reply=assistant_reply,
                ),
            )

        graph_state = build_initial_state_from_message(req.message)
        graph_result = travel_graph.invoke(graph_state)
        plan = _build_response(graph_result)
        assistant_reply = summarize_plan_for_chat(plan.model_dump(), is_replan=False)

        return ChatPlanResponse(
            plan=plan,
            meta=ChatPlanMeta(
                intent="new_plan",
                used_previous_plan=False,
                user_message=req.message,
                assistant_reply=assistant_reply,
            ),
        )

    except Exception as e:
        import traceback
        return JSONResponse(
            status_code=500,
            content={"error": str(e), "traceback": traceback.format_exc()},
        )