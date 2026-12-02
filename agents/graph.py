import os
from typing import TypedDict, List, Dict, Any
from langgraph.graph import StateGraph, END
from langchain_openai import ChatOpenAI
from agents.guardrails import sanitize_html_context


class AgentState(TypedDict):
    target_url: str
    defects: List[Dict[str, Any]]
    console_errors: List[str]
    page_load_ms: float
    ml_anomaly_score: float
    past_issue_summary: str
    past_fix_patch: str
    html_snippet: str
    diagnosis: str
    suggested_patch: str
    tokens_used: int
    estimated_cost_usd: float


def _rule_based_fallback(state: AgentState) -> Dict[str, Any]:
    defect_details = "; ".join([d["detail"] for d in state["defects"]]) or "Latency/DOM drift detected"
    return {
        "diagnosis": (
            f"Root Cause Identified (ML Risk {state['ml_anomaly_score']:.2f}): "
            f"{defect_details}. Matched historical pattern: {state['past_issue_summary']}"
        ),
        "suggested_patch": state["past_fix_patch"],
        "tokens_used": 0,
        "estimated_cost_usd": 0.0,
    }


def triage_node(state: AgentState) -> Dict[str, Any]:
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key or api_key == "your_openai_api_key_here":
        return _rule_based_fallback(state)

    try:
        llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.1, max_tokens=450)
        safe_html = sanitize_html_context(state["html_snippet"])

        prompt = (
            f"You are an expert Frontend & Site Reliability Engineer.\n"
            f"Target URL: {state['target_url']}\n"
            f"ML Anomaly Score: {state['ml_anomaly_score']} | Load Time: {state['page_load_ms']} ms\n"
            f"Visual Defects: {state['defects']}\n"
            f"Console Errors: {state['console_errors'][:5]}\n"
            f"Historical Similar Bug: {state['past_issue_summary']}\n"
            f"Historical Fix Pattern: {state['past_fix_patch']}\n"
            f"HTML Snippet: {safe_html}\n\n"
            f"Provide:\n"
            f"1) ROOT_CAUSE: Concise 2-sentence explanation.\n"
            f"2) PATCH: Clean CSS/JS code fix."
        )

        response = llm.invoke(prompt)
        content = str(response.content)

        usage = response.response_metadata.get("token_usage", {})
        total_tokens = int(usage.get("total_tokens", 350))
        cost_usd = round((total_tokens / 1_000_000) * 0.30, 6)

        if "PATCH:" in content:
            parts = content.split("PATCH:", 1)
            diagnosis = parts[0].replace("ROOT_CAUSE:", "").strip()
            patch = parts[1].strip()
        else:
            diagnosis = content.strip()
            patch = state["past_fix_patch"]

        return {
            "diagnosis": diagnosis,
            "suggested_patch": patch,
            "tokens_used": total_tokens,
            "estimated_cost_usd": cost_usd,
        }
    except Exception:
        return _rule_based_fallback(state)


def build_agent_graph():
    workflow = StateGraph(AgentState)
    workflow.add_node("triage_and_patch", triage_node)
    workflow.set_entry_point("triage_and_patch")
    workflow.add_edge("triage_and_patch", END)
    return workflow.compile()


agent_executor = build_agent_graph()
