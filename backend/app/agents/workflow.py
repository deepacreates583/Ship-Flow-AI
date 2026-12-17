from langgraph.graph import END, START, StateGraph

from app.agents.state import EmailAgentState
from app.agents.nodes import (
    analyze_email_node,
    generate_reply_node,
)


def route_after_analysis(state: EmailAgentState) -> str:
    """
    Continue to reply generation only when analysis succeeds.
    """

    if state.get("processing_status") == "completed":
        return "generate_reply"

    return "stop"


def build_email_agent():
    """
    Build and compile the ShipFlow AI email agent workflow.
    """

    graph = StateGraph(EmailAgentState)

    graph.add_node("analyze_email", analyze_email_node)
    graph.add_node("generate_reply", generate_reply_node)

    graph.add_edge(START, "analyze_email")

    graph.add_conditional_edges(
        "analyze_email",
        route_after_analysis,
        {
            "generate_reply": "generate_reply",
            "stop": END,
        },
    )

    graph.add_edge("generate_reply", END)

    return graph.compile()


email_agent_workflow = build_email_agent()


def run_email_agent(email_data: EmailAgentState) -> EmailAgentState:
    """
    Execute the complete email processing workflow.
    """

    return email_agent_workflow.invoke(email_data)