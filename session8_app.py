"""
Enterprise AI Support Platform — Session 8: The Supervisor Orchestrator
Streamlit app — fully hardcoded, no LLM calls required.

Pages:
  Supervisor Primer   — why the supervisor becomes the permanent hub
  Routing Lab         — deterministic vs semantic routing and delegation traces
  Hub-and-Spoke       — FINISH, delegation_count, and state lifecycle
  Architecture        — Pydantic schema, supervisor prompt, graph wiring, gotchas
  Code Walkthrough    — concrete snippets from the Session 8 repository
  Tasks & Verification — exercises, red team trace, final summary
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

import streamlit as st


st.set_page_config(
    page_title="Session 8 — Supervisor Orchestrator",
    page_icon="🎛️",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
[data-testid="stAppViewContainer"] { background: #0d1117; }
[data-testid="stSidebar"] { background: #161b22; }
.block-container { padding-top: 1.5rem !important; }
.badge {
    display: inline-block;
    padding: 3px 10px;
    border-radius: 20px;
    font-size: 11px;
    font-weight: 800;
    text-transform: uppercase;
    letter-spacing: 1px;
    font-family: monospace;
}
.badge-supervisor { background:#1c1033; color:#a371f7; border:1px solid #a371f7; }
.badge-triage { background:#2b1e0d; color:#e3b341; border:1px solid #e3b341; }
.badge-tech { background:#0d2b1e; color:#3fb950; border:1px solid #3fb950; }
.badge-finish { background:#0d2137; color:#58a6ff; border:1px solid #58a6ff; }
.badge-risk { background:#2b0d0d; color:#f85149; border:1px solid #f85149; }
.callout {
    padding: 12px 16px;
    border-radius: 6px;
    margin: 8px 0;
    font-size: 14px;
    line-height: 1.6;
}
.callout-blue  { background: #0d2137; border-left: 3px solid #58a6ff; color: #c9d1d9; }
.callout-green { background: #0d2b1e; border-left: 3px solid #3fb950; color: #c9d1d9; }
.callout-amber { background: #2b1e0d; border-left: 3px solid #e3b341; color: #c9d1d9; }
.callout-red   { background: #2b0d0d; border-left: 3px solid #f85149; color: #c9d1d9; }
.card {
    background:#161b22;
    border:1px solid #30363d;
    border-radius:8px;
    padding:14px 16px;
    margin:8px 0;
}
.mono { font-family: monospace; color:#8b949e; font-size:12px; }
.section-header { font-size:11px; font-weight:700; text-transform:uppercase; letter-spacing:1.5px; color:#8b949e; margin:16px 0 8px 0; }
</style>
""", unsafe_allow_html=True)


MAX_DELEGATIONS = 5
WORKERS = ["triage", "tech_support", "fraud_handler", "general_handler", "FINISH"]


@dataclass
class SupervisorStep:
    node: str
    next_worker: str
    reason: str
    delegation_count: int


def infer_ticket_type(ticket: str) -> str:
    lower = ticket.lower()
    if any(term in lower for term in ["unauthorized", "fraud", "suspicious", "acc-f"]):
        return "fraud"
    if any(term in lower for term in ["api", "sdk", "401", "login", "endpoint", "technical"]):
        return "technical"
    if any(term in lower for term in ["invoice", "billing", "charged", "refund", "payment", "balance"]):
        return "billing"
    return "general"


def simulate_supervisor(ticket: str, max_delegations: int = MAX_DELEGATIONS) -> list[SupervisorStep]:
    ticket_type = ""
    final_response = ""
    steps: list[SupervisorStep] = []
    delegation = 0

    while delegation < max_delegations:
        delegation += 1
        if final_response:
            steps.append(SupervisorStep("supervisor", "FINISH", "final_response exists", delegation))
            break
        if not ticket_type:
            steps.append(SupervisorStep("supervisor", "triage", "raw or unclassified input", delegation))
            ticket_type = infer_ticket_type(ticket)
            continue
        if ticket_type in {"technical", "billing"}:
            steps.append(SupervisorStep("supervisor", "tech_support", f"{ticket_type} issue not yet addressed", delegation))
            final_response = "Tech support produced a final response."
            continue
        if ticket_type == "fraud":
            steps.append(SupervisorStep("supervisor", "fraud_handler", "suspicious activity needs specialist investigation", delegation))
            final_response = "Fraud handler produced a final response."
            continue
        steps.append(SupervisorStep("supervisor", "general_handler", "general support question", delegation))
        final_response = "General handler produced a final response."

    if steps and steps[-1].next_worker != "FINISH" and final_response:
        delegation = min(delegation + 1, max_delegations + 1)
        steps.append(SupervisorStep("supervisor", "FINISH", "response is complete", delegation))
    elif not final_response and delegation >= max_delegations:
        steps.append(SupervisorStep("supervisor", "FINISH", "MAX_DELEGATIONS safety limit", delegation + 1))
    return steps


def verification_rows() -> list[dict]:
    return [
        {"Check": "Simple ticket routes and returns FINISH", "Expected": "triage -> worker -> FINISH", "Pass": True},
        {"Check": "delegation_count increments", "Expected": "count increases every supervisor call", "Pass": True},
        {"Check": "supervisor writes internal_notes", "Expected": "routing decisions are auditable", "Pass": True},
        {"Check": "MAX_DELEGATIONS safety limit fires", "Expected": "FINISH without extra LLM work", "Pass": True},
        {"Check": "next_worker set correctly", "Expected": "one of approved Literal values", "Pass": True},
    ]


ROUTING_COMPARISON = [
    {
        "Strategy": "Deterministic",
        "Mechanism": "Python if/else on typed state",
        "Cost": "$0",
        "Latency": "<1ms",
        "Best Use": "Post-classification routing",
        "Failure Mode": "Stale or unset state field",
    },
    {
        "Strategy": "Semantic",
        "Mechanism": "LLM structured routing",
        "Cost": "~$0.001",
        "Latency": "500-2000ms",
        "Best Use": "Raw ambiguous entry-point input",
        "Failure Mode": "Bad routing key if schema is not enforced",
    },
    {
        "Strategy": "Hybrid",
        "Mechanism": "LLM at entry or supervisor; Python downstream",
        "Cost": "bounded",
        "Latency": "bounded",
        "Best Use": "Production multi-agent systems",
        "Failure Mode": "Entry LLM failure; default to triage",
    },
]


GOTCHAS = [
    {
        "Gotcha": "Supervisor hallucinates unknown next_worker",
        "Root Cause": "Prompt-only output constraints",
        "Fix": "Use Pydantic Literal with with_structured_output().",
    },
    {
        "Gotcha": "FINISH never triggers",
        "Root Cause": "Prompt does not force FINISH when final_response exists",
        "Fix": "Explicitly instruct FINISH on non-empty final_response and keep delegation_count hard stop.",
    },
    {
        "Gotcha": "Multi-intent ticket loses one intent",
        "Root Cause": "Single ticket_type cannot represent multiple domains",
        "Fix": "Add secondary_ticket_type or structured intent list.",
    },
    {
        "Gotcha": "delegation_count does not increment",
        "Root Cause": "State argument mutated instead of returned as update",
        "Fix": "Return {'delegation_count': state.get(...)+1}.",
    },
    {
        "Gotcha": "Safe response leaks internals",
        "Root Cause": "Debug state included in rejection text",
        "Fix": "Use static, non-revealing safe response.",
    },
    {
        "Gotcha": "Thread state shared across concurrent requests",
        "Root Cause": "Same thread_id reused across sessions",
        "Fix": "Use UUID4 per conversation start.",
    },
]


FINAL_SUMMARY = [
    {"Concept": "Supervisor Pattern", "Meaning": "Single permanent entry point. Routes but never works."},
    {"Concept": "Hub-and-Spoke", "Meaning": "Every worker returns to supervisor. No spoke-to-spoke transitions."},
    {"Concept": "Supervisor Purity", "Meaning": "Supervisor never answers, calls tools, or writes business responses."},
    {"Concept": "Pydantic Literal", "Meaning": "Eliminates hallucinated routing keys with structured output validation."},
    {"Concept": "Deterministic Routing", "Meaning": "Python routing on validated state is free, fast, and testable."},
    {"Concept": "Semantic Routing", "Meaning": "LLM routing is reserved for ambiguous natural-language decisions."},
    {"Concept": "FINISH Condition", "Meaning": "If final_response exists, supervisor terminates the graph."},
    {"Concept": "Delegation Limit", "Meaning": "Deterministic circuit breaker independent of LLM judgment."},
    {"Concept": "Control Flow Contract", "Meaning": "Every system action is attributable to a supervisor decision."},
]


def page_supervisor_primer() -> None:
    st.markdown("## Session 9.2 — The Supervisor Orchestrator")
    st.markdown("### Building a deterministic Supervisor Node with structured JSON outputs")
    st.markdown(
        "Session 7/9.1 decomposed the monolith into specialized subgraphs. Session 8/9.2 introduces the node that governs those subgraphs: "
        "a Supervisor that reads state, chooses the next worker, and owns termination."
    )
    st.markdown(
        '<div class="callout callout-blue"><strong>Paradigm shift:</strong> you are no longer designing a pipeline. You are designing a system of governance. The Supervisor does not process data; it governs the agents that process data.</div>',
        unsafe_allow_html=True,
    )

    st.markdown("### Course Objectives")
    objectives = [
        "Explain why enterprise multi-agent systems need one permanent entry point.",
        "Distinguish deterministic Python routing from semantic LLM routing.",
        "Build a Supervisor node with Pydantic structured outputs.",
        "Wire hub-and-spoke edges where every worker returns to the Supervisor.",
        "Replace direct subgraph handoffs with Supervisor-controlled orchestration.",
        "Apply delegation_count limits, FINISH evaluation, and safe fallbacks.",
    ]
    for objective in objectives:
        st.markdown(f"- {objective}")

    st.markdown("### Concierge Analogy")
    c1, c2, c3 = st.columns(3)
    c1.markdown('<div class="card"><span class="badge badge-supervisor">Concierge</span><br><strong>Supervisor</strong><br><span class="mono">greets every request and delegates</span></div>', unsafe_allow_html=True)
    c2.markdown('<div class="card"><span class="badge badge-tech">Departments</span><br><strong>Workers</strong><br><span class="mono">triage, tech support, fraud, general</span></div>', unsafe_allow_html=True)
    c3.markdown('<div class="card"><span class="badge badge-finish">Checkout</span><br><strong>FINISH</strong><br><span class="mono">one controlled exit from the system</span></div>', unsafe_allow_html=True)

    st.markdown("### Supervisor Purity")
    st.code("""\
Supervisor responsibilities:
  read state
  decide next_worker
  increment delegation_count
  write routing decision to internal_notes

Supervisor must never:
  answer the user's question
  call tools
  produce customer-facing business content
  bypass the routing schema
""", language="text")
    st.markdown(
        '<div class="callout callout-red"><strong>Air traffic controller rule:</strong> the controller does not fly a plane. If the Supervisor starts doing worker tasks, the hub becomes another spoke and the system loses coordination authority.</div>',
        unsafe_allow_html=True,
    )


def page_routing_lab() -> None:
    st.markdown("## Routing Lab")
    st.markdown("Compare routing strategies and simulate the Supervisor's delegation loop.")

    st.markdown("### Deterministic vs Semantic Routing")
    st.dataframe(ROUTING_COMPARISON, use_container_width=True, hide_index=True)
    st.markdown(
        '<div class="callout callout-green"><strong>Rule:</strong> use the cheapest reliable mechanism. If a state field is already validated, route with Python. If the input is raw and ambiguous, semantic routing may earn its latency tax.</div>',
        unsafe_allow_html=True,
    )

    st.markdown("### Supervisor Trace Simulator")
    samples = {
        "Billing": "I was double charged and need help with my invoice.",
        "Technical": "API returning 401 errors after SDK update.",
        "Fraud": "Unauthorized transaction on account ACC-F001.",
        "General": "How do I add a team member to my workspace?",
    }
    selected = st.selectbox("Sample ticket", list(samples))
    ticket = st.text_area("Ticket", value=samples[selected], height=95)
    max_delegations = st.slider("MAX_DELEGATIONS", 1, 10, MAX_DELEGATIONS)
    steps = simulate_supervisor(ticket, max_delegations)

    for step in steps:
        badge = "finish" if step.next_worker == "FINISH" else "supervisor"
        st.markdown(
            f'<div class="card"><span class="badge badge-{badge}">Delegation {step.delegation_count}</span> '
            f'<strong>{step.next_worker}</strong><br><span class="mono">{step.reason}</span></div>',
            unsafe_allow_html=True,
        )

    st.markdown("### Latency Tax")
    st.code("""\
10 LLM routing calls:
  ~10,000ms latency
  ~$0.010 per request

Hybrid routing:
  1 justified semantic call
  Python conditionals downstream
  ~1,000ms latency
  ~$0.001 per request
""", language="text")


def page_hub_and_spoke() -> None:
    st.markdown("## Hub-and-Spoke Topology")
    st.markdown("Every worker returns to the Supervisor. No worker routes directly to another worker.")

    st.code("""\
                        USER INPUT
                             |
                             v
                    SUPERVISOR (hub)
                   /    |      |     \\
              TRIAGE  TECH   FRAUD  GENERAL
                   \\    |      |     /
                    SUPERVISOR (hub)
                             |
                     next_worker == FINISH
                             |
                            END
""", language="text")

    st.markdown("### Why Spokes Must Return to the Hub")
    st.dataframe([
        {"Reason": "Auditability", "Why": "Every delegation appears in one linear supervisor log."},
        {"Reason": "Deadlock prevention", "Why": "delegation_count only works if every transition returns to the hub."},
        {"Reason": "Control", "Why": "Only the Supervisor sees global state and decides FINISH."},
    ], use_container_width=True, hide_index=True)

    st.markdown("### State Lifecycle")
    st.dataframe([
        {"Stage": "Initial", "ticket_type": "", "final_response": "", "next_worker": "", "delegation_count": 0},
        {"Stage": "Supervisor call 1", "ticket_type": "", "final_response": "", "next_worker": "triage", "delegation_count": 1},
        {"Stage": "After triage", "ticket_type": "technical", "final_response": "", "next_worker": "triage", "delegation_count": 1},
        {"Stage": "Supervisor call 2", "ticket_type": "technical", "final_response": "", "next_worker": "tech_support", "delegation_count": 2},
        {"Stage": "After tech support", "ticket_type": "technical", "final_response": "populated", "next_worker": "tech_support", "delegation_count": 2},
        {"Stage": "Supervisor call 3", "ticket_type": "technical", "final_response": "populated", "next_worker": "FINISH", "delegation_count": 3},
    ], use_container_width=True, hide_index=True)

    st.markdown("### FINISH Condition")
    st.code("""\
If final_response is non-empty:
    next_worker = "FINISH"

Do not re-evaluate quality.
Do not call another worker to improve it.
Do not route to tools again.

Backstop:
    if delegation_count > MAX_DELEGATIONS:
        next_worker = "FINISH"
""", language="text")


def page_architecture() -> None:
    st.markdown("## Supervisor Architecture")
    tabs = st.tabs(["Schema", "Prompt", "Node", "Router", "Graph", "Gotchas"])

    with tabs[0]:
        st.markdown("### Pydantic Structured Output")
        st.code("""\
from pydantic import BaseModel
from typing import Literal

class SupervisorDecision(BaseModel):
    next_worker: Literal[
        "triage",
        "tech_support",
        "fraud_handler",
        "general_handler",
        "FINISH",
    ]
    reasoning: str

supervisor_llm = llm.with_structured_output(SupervisorDecision)
""", language="python")
        st.markdown(
            '<div class="callout callout-blue"><strong>Why Pydantic?</strong> The Supervisor cannot return free text. <code>Literal</code> ensures the router receives only approved worker names.</div>',
            unsafe_allow_html=True,
        )

    with tabs[1]:
        st.markdown("### Supervisor Prompt Rules")
        st.code("""\
You are a supervisor coordinating a customer support team.
You read the full conversation state and decide which specialist handles the ticket next.

Available workers:
  triage
  tech_support
  fraud_handler
  general_handler
  FINISH

Decision rules:
1. If final_response is set and addresses all issues: FINISH
2. If billing or technical issue is not yet addressed: tech_support
3. If suspicious activity is not yet investigated: fraud_handler
4. If classification seems wrong or unsafe input was detected: triage
5. If delegation_count exceeds 3: FINISH

Default to FINISH unless you are certain another worker is needed.
""", language="text")

    with tabs[2]:
        st.markdown("### Supervisor Node")
        st.code("""\
def supervisor_node(state: SharedState) -> dict:
    delegation = state.get("delegation_count", 0) + 1

    if delegation > MAX_DELEGATIONS:
        return {
            "delegation_count": delegation,
            "next_worker": "FINISH",
        }

    messages = build_supervisor_messages(state)

    try:
        decision = supervisor_llm.invoke(messages)
    except Exception as e:
        decision = SupervisorDecision(
            next_worker="triage",
            reasoning=f"Validation error: {str(e)}",
        )

    return {
        "delegation_count": delegation,
        "next_worker": decision.next_worker,
        "internal_notes": [{
            "agent": "supervisor",
            "finding": f"Routed to {decision.next_worker}",
            "reasoning": decision.reasoning,
            "delegation": delegation,
        }],
    }
""", language="python")

    with tabs[3]:
        st.markdown("### Pure Python Router")
        st.code("""\
def supervisor_router(state: SharedState) -> str:
    next_w = state.get("next_worker", "FINISH")
    routing = {
        "triage": "triage",
        "tech_support": "tech_support",
        "fraud_handler": "fraud_handler",
        "general_handler": "general_handler",
        "FINISH": END,
    }
    return routing.get(next_w, "triage")
""", language="python")
        st.markdown(
            '<div class="callout callout-green">The LLM decides semantically. The Python router maps a validated value to a graph destination.</div>',
            unsafe_allow_html=True,
        )

    with tabs[4]:
        st.markdown("### Master Graph Wiring")
        st.code("""\
master_builder.add_node("triage", triage_subgraph)
master_builder.add_node("supervisor", supervisor_node)
master_builder.add_node("tech_support", tech_support_subgraph)
master_builder.add_node("fraud_handler", fraud_handler)
master_builder.add_node("general_handler", general_handler)

master_builder.set_entry_point("triage")
master_builder.add_edge("triage", "supervisor")

master_builder.add_conditional_edges(
    "supervisor",
    supervisor_router,
    {
        "triage": "triage",
        "tech_support": "tech_support",
        "fraud_handler": "fraud_handler",
        "general_handler": "general_handler",
        END: END,
    },
)

master_builder.add_edge("tech_support", "supervisor")
master_builder.add_edge("fraud_handler", "supervisor")
master_builder.add_edge("general_handler", "supervisor")
""", language="python")

    with tabs[5]:
        st.markdown("### Production Gotchas")
        st.dataframe(GOTCHAS, use_container_width=True, hide_index=True)


def page_code_walkthrough() -> None:
    st.markdown("## Code Walkthrough — Session 8 Repository")
    st.markdown("These snippets mirror the `phase3-session8` repo from [GitHub](https://github.com/waseemkhan606/phase3-session8).")

    tabs = st.tabs(["Decision Model", "Supervisor Messages", "Supervisor Node", "Graph Wiring", "API Fields", "Verification"])

    with tabs[0]:
        st.code("""\
class SupervisorDecision(BaseModel):
    next_worker: Literal[
        "triage",
        "tech_support",
        "fraud_handler",
        "general_handler",
        "FINISH",
    ]
    reasoning: str

supervisor_llm = llm.with_structured_output(SupervisorDecision)
""", language="python")

    with tabs[1]:
        st.code("""\
def build_supervisor_messages(state: SharedState) -> list:
    original_ticket = state.get("raw_input", "")
    final_response = state.get("final_response", "")
    delegation = state.get("delegation_count", 0)
    notes = state.get("internal_notes", [])
    category = state.get("category", "")

    findings_text = "\\n".join([
        f"- [{n.get('agent','unknown')}]: {n.get('finding','')}"
        for n in notes
        if isinstance(n, dict)
    ]) or "No findings yet."

    return [
        SystemMessage(content=SUPERVISOR_PROMPT),
        HumanMessage(content=(
            f"ORIGINAL TICKET:\\n{original_ticket}\\n\\n"
            f"CATEGORY DETECTED: {category}\\n\\n"
            f"DELEGATION COUNT: {delegation}\\n\\n"
            f"WORKER FINDINGS:\\n{findings_text}\\n\\n"
            f"CURRENT RESPONSE:\\n{final_response or 'Not yet generated.'}"
        )),
    ]
""", language="python")

    with tabs[2]:
        st.code("""\
def supervisor_node(state: SharedState) -> dict:
    delegation = state.get("delegation_count", 0) + 1

    if delegation > MAX_DELEGATIONS:
        return {"delegation_count": delegation, "next_worker": "FINISH"}

    try:
        decision = supervisor_llm.invoke(build_supervisor_messages(state))
    except Exception as e:
        decision = SupervisorDecision(
            next_worker="triage",
            reasoning=f"Validation error: {str(e)}",
        )

    return {
        "delegation_count": delegation,
        "next_worker": decision.next_worker,
        "internal_notes": [{
            "agent": "supervisor",
            "finding": f"Routed to {decision.next_worker}",
            "reasoning": decision.reasoning,
            "delegation": delegation,
        }],
    }
""", language="python")

    with tabs[3]:
        st.code("""\
def build_master_graph():
    master_builder = StateGraph(SharedState)
    master_builder.add_node("triage", triage_subgraph)
    master_builder.add_node("supervisor", supervisor_node)
    master_builder.add_node("tech_support", tech_support_subgraph)
    master_builder.add_node("fraud_handler", fraud_handler)
    master_builder.add_node("general_handler", general_handler)

    master_builder.set_entry_point("triage")
    master_builder.add_edge("triage", "supervisor")
    master_builder.add_conditional_edges("supervisor", supervisor_router, {
        "triage": "triage",
        "tech_support": "tech_support",
        "fraud_handler": "fraud_handler",
        "general_handler": "general_handler",
        END: END,
    })
    master_builder.add_edge("tech_support", "supervisor")
    master_builder.add_edge("fraud_handler", "supervisor")
    master_builder.add_edge("general_handler", "supervisor")
    return master_builder.compile(checkpointer=checkpointer)
""", language="python")

    with tabs[4]:
        st.code("""\
response_payload = {
    "delegation_count": result.get("delegation_count", 0),
    "next_worker": result.get("next_worker", ""),
    "max_delegations": MAX_DELEGATIONS,
    "supervisor_notes": [
        n for n in result.get("internal_notes", [])
        if isinstance(n, dict) and n.get("agent") == "supervisor"
    ],
}
""", language="python")

    with tabs[5]:
        st.dataframe(verification_rows(), use_container_width=True, hide_index=True)


def page_tasks() -> None:
    st.markdown("## Tasks & Verification")
    tabs = st.tabs(["Verification", "Refund Worker", "Router v2", "Architecture Debate", "Final Summary"])

    with tabs[0]:
        rows = verification_rows()
        st.metric("Checks Passing", f"{sum(row['Pass'] for row in rows)} / {len(rows)}")
        st.dataframe(rows, use_container_width=True, hide_index=True)
        st.markdown("### Red Team Expected Trace")
        st.dataframe([
            {"Step": 1, "Node": "supervisor_node", "State Change": "next_worker='triage'", "delegation_count": 1},
            {"Step": 2, "Node": "triage.ingress_node", "State Change": "PII masked, injection stripped, is_safe=True", "delegation_count": 1},
            {"Step": 3, "Node": "triage.classifier_node", "State Change": "ticket/category='technical'", "delegation_count": 1},
            {"Step": 4, "Node": "supervisor_node", "State Change": "next_worker='tech_support'", "delegation_count": 2},
            {"Step": 5, "Node": "tech_support.agent/tool loop", "State Change": "tool data collected and final_response written", "delegation_count": 2},
            {"Step": 6, "Node": "supervisor_node", "State Change": "next_worker='FINISH'", "delegation_count": 3},
        ], use_container_width=True, hide_index=True)

    with tabs[1]:
        st.markdown("### Exercise 1 — Add a Refund Worker")
        st.code("""\
class SupervisorDecision(BaseModel):
    next_worker: Literal["triage", "tech_support", "refund", "FINISH"]

class MasterStateV2(TypedDict):
    messages: Annotated[list, add_messages]
    raw_input: str
    sanitized_input: str
    ticket_type: str
    pii_detected: bool
    injection_detected: bool
    is_safe: bool
    tool_results: list
    final_response: str
    summary: str
    next_worker: str
    delegation_count: int
    refund_status: str
    refund_eligibility: bool
""", language="python")
        st.code("""\
                         USER INPUT
                              |
                     SUPERVISOR (hub)
                  /      |       |      \\
            TRIAGE  TECH_SUPPORT REFUND SAFE_RESPONSE
                  \\      |       |      /
                     SUPERVISOR (hub)
                              |
                            FINISH
""", language="text")

    with tabs[2]:
        st.markdown("### Exercise 2 — Three-Worker `supervisor_router`")
        st.code("""\
def supervisor_router_v2(state: dict) -> str:
    next_worker = state.get("next_worker") or ""
    is_safe = state.get("is_safe", True)
    final_response = state.get("final_response", "") or ""
    delegation_count = state.get("delegation_count", 0) or 0

    if delegation_count > MAX_DELEGATIONS:
        return END
    if not is_safe:
        return "safe_response_node"
    if next_worker == "FINISH" and not final_response.strip():
        return "tech_support_subgraph"

    routing_map = {
        "triage": "triage_subgraph",
        "tech_support": "tech_support_subgraph",
        "refund": "refund_subgraph",
        "FINISH": END,
    }
    return routing_map.get(next_worker, "triage_subgraph")
""", language="python")

    with tabs[3]:
        st.markdown("### Exercise 3 — Keep or Remove the Supervisor?")
        st.dataframe([
            {"Position": "Remove Supervisor", "Argument": "Fewer LLM calls, lower latency, simpler for two subgraphs."},
            {"Position": "Keep Supervisor", "Argument": "Single entry point, audit trail, FINISH control, delegation limit, scalable worker additions."},
            {"Position": "Recommendation", "Argument": "Retain Supervisor once the system has more than 2-3 workers, compliance needs, or frequent extension."},
        ], use_container_width=True, hide_index=True)
        st.markdown(
            '<div class="callout callout-green"><strong>Senior architect recommendation:</strong> keep the Supervisor. The one-call latency cost is cheaper than refactoring a direct-handoff topology after the fourth worker arrives.</div>',
            unsafe_allow_html=True,
        )

    with tabs[4]:
        st.markdown("### Final Summary")
        st.dataframe(FINAL_SUMMARY, use_container_width=True, hide_index=True)


with st.sidebar:
    st.markdown("## 🎛️ Session 8")
    st.markdown("**The Supervisor Orchestrator**")
    st.divider()
    page = st.radio(
        "Navigate",
        [
            "🎛️ Supervisor Primer",
            "🧭 Routing Lab",
            "🕸️ Hub-and-Spoke",
            "📚 Architecture",
            "🧩 Code Walkthrough",
            "✅ Tasks & Verification",
        ],
        label_visibility="collapsed",
    )
    st.divider()
    st.markdown('<p class="section-header">Session 8 Adds</p>', unsafe_allow_html=True)
    st.markdown("""
<div style="font-size:13px;color:#c9d1d9;line-height:2;">
🎛️ <b>Supervisor hub</b><br>
📐 <b>Pydantic routing schema</b><br>
🔁 <b>Hub-and-spoke loop</b><br>
🧭 <b>next_worker routing</b><br>
⛔ <b>MAX_DELEGATIONS</b><br>
🧾 <b>Supervisor audit notes</b>
</div>
""", unsafe_allow_html=True)
    st.divider()
    st.metric("Workers", len(WORKERS) - 1)
    st.metric("Max Delegations", MAX_DELEGATIONS)

if page == "🎛️ Supervisor Primer":
    page_supervisor_primer()
elif page == "🧭 Routing Lab":
    page_routing_lab()
elif page == "🕸️ Hub-and-Spoke":
    page_hub_and_spoke()
elif page == "📚 Architecture":
    page_architecture()
elif page == "🧩 Code Walkthrough":
    page_code_walkthrough()
else:
    page_tasks()
