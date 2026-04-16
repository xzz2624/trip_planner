from langgraph.graph import END, StateGraph

from app.nodes import (
    budget_guard_node,
    budget_node,
    enrich_city_node,
    finalize_node,
    itinerary_node,
    parse_requirements_node,
    poi_search_node,
    route_node,
    summary_node,
)
from app.state import TravelState


def build_travel_graph():
    graph = StateGraph(TravelState)

    graph.add_node("parse_requirements", parse_requirements_node)
    graph.add_node("enrich_city", enrich_city_node)
    graph.add_node("poi_search", poi_search_node)
    graph.add_node("route_plan", route_node)
    graph.add_node("itinerary", itinerary_node)
    graph.add_node("budget", budget_node)
    graph.add_node("budget_guard", budget_guard_node)
    graph.add_node("summary", summary_node)
    graph.add_node("finalize", finalize_node)

    graph.set_entry_point("parse_requirements")
    graph.add_edge("parse_requirements", "enrich_city")
    graph.add_edge("enrich_city", "poi_search")
    graph.add_edge("poi_search", "route_plan")
    graph.add_edge("route_plan", "itinerary")
    graph.add_edge("itinerary", "budget")
    graph.add_edge("budget", "budget_guard")
    graph.add_edge("budget_guard", "summary")
    graph.add_edge("summary", "finalize")
    graph.add_edge("finalize", END)

    return graph.compile()


travel_graph = build_travel_graph()