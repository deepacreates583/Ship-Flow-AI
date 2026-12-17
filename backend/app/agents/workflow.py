from langgraph.graph import END, START, StateGraph

from app.agents.state import EmailAgentState

from app.agents.nodes import (
    analyze_email_node,
    generate_reply_node,
)

from app.agents.decision_engine import (
    evaluate_decision_node,
)


def route_after_analysis(state: EmailAgentState) -> str:

    if state.get("processing_status") == "completed":
        return "evaluate_decision"

    return "stop"


def route_after_decision(state: EmailAgentState) -> str:

    if state.get("decision_status") != "completed":
        return "stop"

    action = state.get("recommended_action")

    if action in {"respond", "request_information"}:
        return "generate_reply"

    return "stop"


def build_email_agent():

    graph = StateGraph(EmailAgentState)

    graph.add_node(
        "analyze_email",
        analyze_email_node,
    )

    graph.add_node(
        "evaluate_decision",
        evaluate_decision_node,
    )

    graph.add_node(
        "generate_reply",
        generate_reply_node,
    )

    graph.add_edge(START, "analyze_email")

    graph.add_conditional_edges(
        "analyze_email",
        route_after_analysis,
        {
            "evaluate_decision": "evaluate_decision",
            "stop": END,
        },
    )

    graph.add_conditional_edges(
        "evaluate_decision",
        route_after_decision,
        {
            "generate_reply": "generate_reply",
            "stop": END,
        },
    )

    graph.add_edge("generate_reply", END)

    return graph.compile()


email_agent_workflow = build_email_agent()


def run_email_agent(
    email_data: EmailAgentState,
) -> EmailAgentState:

    return email_agent_workflow.invoke(email_data)