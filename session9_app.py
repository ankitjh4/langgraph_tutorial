"""
Enterprise AI Support Platform — Session 9: Shared Scratchpads and Consensus
Streamlit app — fully hardcoded, no LLM calls required.

Pages:
  Lesson Brief        — why parallel execution changes the architecture
  Latency Lab         — sequential vs parallel timing math
  Scratchpad Lab      — reducers and the silent overwrite bug
  Send API Lab        — dispatcher fan-out and Superstep join
  Consensus Lab       — synthesizer conflict resolution
  Code Walkthrough    — concrete snippets from the Session 9 repository
  Tasks & Verification — exercises, red-team trace, production gotchas
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

import streamlit as st


st.set_page_config(
    page_title="Session 9 — Shared Scratchpads",
    page_icon="S9",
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
.badge-map { background:#0d2137; color:#58a6ff; border:1px solid #58a6ff; }
.badge-reduce { background:#1c1033; color:#a371f7; border:1px solid #a371f7; }
.badge-safe { background:#0d2b1e; color:#3fb950; border:1px solid #3fb950; }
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


SEVERITY_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3, "none": 4}


@dataclass
class Finding:
    agent: str
    finding_type: str
    finding: str
    action: str
    severity: str
    confidence: float


def classify_ticket(ticket: str) -> str:
    lower = ticket.lower()
    if any(term in lower for term in ["fraud", "suspicious", "unauthorized", "stolen", "acc-f"]):
        return "fraud"
    if any(term in lower for term in ["charged", "charge", "refund", "invoice", "billing", "payment"]):
        return "billing"
    if any(term in lower for term in ["api", "sdk", "401", "endpoint", "login", "timeout"]):
        return "technical"
    return "general"


def dispatch_agents(ticket_type: str, ticket: str) -> list[str]:
    lower = ticket.lower()
    fraud_signal = any(term in lower for term in ["fraud", "suspicious", "unauthorized", "txn-", "acc-f"])
    agents: list[str] = []

    if ticket_type == "technical":
        agents.append("tech_analysis_agent")
    if ticket_type in {"billing", "technical"}:
        agents.append("billing_analysis_agent")
    if ticket_type == "fraud" or fraud_signal:
        agents.append("fraud_analysis_agent")
    if not agents:
        agents.append("tech_analysis_agent")
    return agents


def simulated_findings(ticket: str, agents: list[str]) -> list[Finding]:
    lower = ticket.lower()
    results: list[Finding] = []
    for agent in agents:
        if agent == "tech_analysis_agent":
            if any(term in lower for term in ["sdk", "api", "endpoint", "401"]):
                results.append(Finding(
                    "tech_analysis",
                    "technical_diagnosis",
                    "SDK/API access issue likely caused by a post-update authentication header change.",
                    "Have the customer migrate to the v3 billing API auth format and retry with a fresh token.",
                    "high",
                    0.88,
                ))
            else:
                results.append(Finding(
                    "tech_analysis",
                    "technical_diagnosis",
                    "No strong technical failure signal was found.",
                    "No technical remediation needed unless the customer adds more detail.",
                    "none",
                    0.55,
                ))
        elif agent == "billing_analysis_agent":
            if any(term in lower for term in ["charged", "charge", "refund", "invoice", "payment"]):
                results.append(Finding(
                    "billing_analysis",
                    "billing_assessment",
                    "Duplicate subscription charge signal detected and should be verified against transaction records.",
                    "Open a billing review and prepare refund processing if the duplicate is confirmed.",
                    "high",
                    0.86,
                ))
            else:
                results.append(Finding(
                    "billing_analysis",
                    "billing_assessment",
                    "No billing anomaly was identified.",
                    "No billing action required.",
                    "none",
                    0.60,
                ))
        elif agent == "fraud_analysis_agent":
            if any(term in lower for term in ["txn-", "unauthorized", "suspicious", "fraud"]):
                results.append(Finding(
                    "fraud_analysis",
                    "fraud_assessment",
                    "Transaction pattern contains a fraud or duplicate-charge signal that requires manual review.",
                    "Hold automated refund execution until fraud review clears the transaction.",
                    "critical",
                    0.91,
                ))
            else:
                results.append(Finding(
                    "fraud_analysis",
                    "fraud_assessment",
                    "No explicit fraud signal was detected, but billing records should still be checked.",
                    "Proceed with normal billing review.",
                    "low",
                    0.66,
                ))
    return results


def latency_rows(agent_times: dict[str, int], synthesis_time: int) -> list[dict[str, str]]:
    sequential = sum(agent_times.values())
    parallel = max(agent_times.values()) + synthesis_time
    reduction = round((sequential - parallel) / sequential * 100, 1) if sequential else 0
    return [
        {"Architecture": "Sequential chain", "Formula": "T1 + T2 + ... + Tn", "Wall Clock": f"{sequential}s"},
        {"Architecture": "Parallel fan-out/fan-in", "Formula": "max(T1...Tn) + synthesis", "Wall Clock": f"{parallel}s"},
        {"Architecture": "Saved latency", "Formula": "sequential - parallel", "Wall Clock": f"{sequential - parallel}s ({reduction}%)"},
    ]


def finding_to_dict(finding: Finding) -> dict[str, object]:
    return {
        "agent": finding.agent,
        "finding_type": finding.finding_type,
        "finding": finding.finding,
        "action": finding.action,
        "severity": finding.severity,
        "confidence": finding.confidence,
    }


def page_lesson_brief() -> None:
    st.markdown("## Session 9.3 — Shared Scratchpads and Consensus")
    st.markdown("### Parallel agent execution with Send API, append-only reducers, and a Synthesizer Node")
    st.markdown(
        "Session 8 gave the system a Supervisor: one hub that routes work through specialist subgraphs. "
        "Session 9 keeps the safety of that architecture, but removes the false sequential dependency after triage. "
        "Once input has been sanitized, independent specialists can work as a team."
    )

    st.markdown(
        '<div class="callout-blue"><strong>Paradigm shift:</strong> the system stops treating agents as a chain and starts treating them as a team. '
        'Triage remains sequential because every downstream worker depends on clean input. Tech, billing, and fraud analysis can run in parallel because they read the same sanitized ticket and do not depend on each other.</div>',
        unsafe_allow_html=True,
    )

    col1, col2 = st.columns(2, gap="large")
    with col1:
        st.markdown("#### Before: sequential supervisor loop")
        st.code(
            """USER
  |
SUPERVISOR
  |
TRIAGE
  |
SUPERVISOR
  |
TECH_SUPPORT
  |
SUPERVISOR
  |
FRAUD_HANDLER
  |
FINISH""",
            language="text",
        )
        st.caption("Latency is additive: every worker waits for the previous worker.")
    with col2:
        st.markdown("#### After: fan-out / fan-in")
        st.code(
            """USER
  |
TRIAGE
  |
DISPATCHER
 /   |    \\
TECH BILL FRAUD
 \\   |    /
 SUPERSTEP
  |
SYNTHESIZER
  |
END""",
            language="text",
        )
        st.caption("Latency is bounded by the slowest worker plus one synthesis step.")

    st.markdown("#### Session objectives")
    st.markdown(
        """
- Diagnose the sequential execution bottleneck using latency math.
- Treat parallel agent execution as Map-Reduce: Dispatcher maps, Synthesizer reduces.
- Use `Annotated[list, operator.add]` to build an append-only Global Scratchpad.
- Use LangGraph `Send` to fan out to multiple workers in the same graph step.
- Resolve multi-agent findings through a final Synthesizer Node.
- Understand the Session 9 repository path: dispatcher, three scoped analysis agents, and consensus synthesis.
"""
    )


def page_latency_lab() -> None:
    st.markdown("## Latency Lab")
    st.markdown(
        "Sequential execution has a simple but painful formula: total time is the sum of all workers. "
        "Parallel execution changes the formula to the slowest worker plus synthesis."
    )

    col1, col2, col3, col4 = st.columns(4)
    triage = col1.slider("Triage seconds", 1, 8, 3)
    tech = col2.slider("Tech seconds", 1, 10, 5)
    billing = col3.slider("Billing seconds", 1, 10, 4)
    fraud = col4.slider("Fraud seconds", 1, 10, 4)
    synthesis = st.slider("Synthesizer seconds", 1, 6, 2)

    agent_times = {"triage": triage, "tech": tech, "billing": billing, "fraud": fraud}
    st.dataframe(latency_rows(agent_times, synthesis), use_container_width=True, hide_index=True)

    st.markdown("#### Timeline")
    sequential = triage + tech + billing + fraud
    parallel_after_triage = triage + max(tech, billing, fraud) + synthesis
    st.code(
        f"""Sequential:
TRIAGE {triage}s -> TECH {tech}s -> BILLING {billing}s -> FRAUD {fraud}s = {sequential}s

Parallel after triage:
TRIAGE {triage}s -> [TECH {tech}s | BILLING {billing}s | FRAUD {fraud}s] -> SYNTH {synthesis}s = {parallel_after_triage}s""",
        language="text",
    )

    st.markdown(
        '<div class="callout-amber"><strong>Rule:</strong> parallelize only after the data dependency is satisfied. '
        'Triage cannot run in parallel with downstream agents because it creates the sanitized input they must use.</div>',
        unsafe_allow_html=True,
    )


def page_scratchpad_lab() -> None:
    st.markdown("## Scratchpad Lab")
    st.markdown(
        "Parallel agents create a state merge problem. If multiple agents write the same plain field, the default behavior is last-write-wins. "
        "That means findings can disappear without an exception."
    )

    findings = [
        {"agent": "tech_analysis", "finding": "SDK auth header changed", "severity": "high"},
        {"agent": "billing_analysis", "finding": "Duplicate charge requires review", "severity": "high"},
        {"agent": "fraud_analysis", "finding": "Transaction pattern needs fraud hold", "severity": "critical"},
    ]

    col1, col2 = st.columns(2, gap="large")
    with col1:
        st.markdown("#### Without reducer")
        st.code(
            """class AgentState(TypedDict):
    internal_notes: list  # default last-write-wins

# Three parallel writes:
{"internal_notes": [tech_finding]}
{"internal_notes": [billing_finding]}
{"internal_notes": [fraud_finding]}

# Final state may contain only:
{"internal_notes": [fraud_finding]}""",
            language="python",
        )
        st.markdown('<div class="callout-red">Silent data loss: earlier findings are overwritten.</div>', unsafe_allow_html=True)
    with col2:
        st.markdown("#### With append-only reducer")
        st.code(
            """import operator
from typing import Annotated, TypedDict

class AgentState(TypedDict):
    internal_notes: Annotated[list, operator.add]

# Reducer merge:
[tech_finding] + [billing_finding] + [fraud_finding]

# Final state contains all findings.""",
            language="python",
        )
        st.markdown('<div class="callout-green">All findings survive the Superstep merge.</div>', unsafe_allow_html=True)

    st.markdown("#### Global Scratchpad contents")
    st.dataframe(findings, use_container_width=True, hide_index=True)
    st.markdown(
        "The Synthesizer must treat this list as unordered. Completion order is nondeterministic, so provenance comes from fields like `agent`, not from list position."
    )


def page_send_api_lab() -> None:
    st.markdown("## Send API Lab")
    st.markdown(
        "`add_edge()` and `add_conditional_edges()` choose one next node. The `Send` API lets one router spawn many target nodes in the same graph step."
    )

    ticket = st.text_area(
        "Try a ticket",
        value=(
            "My email is mark@company.com. I was charged $850 twice and cannot access "
            "the billing API after the latest SDK update. Transaction IDs are TXN-7741 and TXN-7742."
        ),
        height=110,
    )
    ticket_type = classify_ticket(ticket)
    agents = dispatch_agents(ticket_type, ticket)

    col1, col2, col3 = st.columns(3)
    col1.metric("Classified category", ticket_type)
    col2.metric("Fan-out width", len(agents))
    col3.metric("LLM calls in dispatcher", "0")

    st.markdown("#### Dispatcher decision")
    st.code(
        f"""category = {ticket_type!r}
agents = {agents}

return [
    Send(agent_name, independent_payload)
    for agent_name in agents
]""",
        language="python",
    )

    st.markdown("#### Repository-style dispatcher")
    st.code(
        """from langgraph.types import Send

FRAUD_KEYWORDS = ["unauthorized", "suspicious", "fraud", "compromise", "stolen", "acc-f"]

def dispatcher_node(state: SharedState) -> list:
    category = state.get("category", "general")
    ticket = (state.get("sanitized_input") or state.get("raw_input", "")).lower()

    targets = []
    if category == "technical":
        targets.append(Send("tech_analysis_agent", state))
    if category in ("billing", "technical"):
        targets.append(Send("billing_analysis_agent", state))
    if category == "fraud" or any(kw in ticket for kw in FRAUD_KEYWORDS):
        targets.append(Send("fraud_analysis_agent", state))
    if not targets:
        targets.append(Send("tech_analysis_agent", state))

    return targets""",
        language="python",
    )

    st.markdown(
        '<div class="callout-blue"><strong>Superstep guarantee:</strong> the Synthesizer runs only after every Send target has completed and LangGraph has merged their state updates.</div>',
        unsafe_allow_html=True,
    )


def page_consensus_lab() -> None:
    st.markdown("## Consensus Lab")
    st.markdown(
        "The Synthesizer is the Reduce phase. It reads every finding from the scratchpad, detects agreement or conflict, and writes one customer-facing response."
    )

    ticket = st.text_area(
        "Consensus scenario",
        value=(
            "I was charged $850 twice after an SDK update. I need a refund now, but the transactions "
            "look suspicious and I also cannot access the billing API."
        ),
        height=110,
        key="consensus_ticket",
    )
    ticket_type = classify_ticket(ticket)
    agents = dispatch_agents(ticket_type, ticket)
    findings = simulated_findings(ticket, agents)
    finding_dicts = [finding_to_dict(f) for f in findings]

    st.markdown("#### Scratchpad after Superstep")
    st.dataframe(finding_dicts, use_container_width=True, hide_index=True)

    relevant = sorted(
        [f for f in finding_dicts if f["severity"] != "none"],
        key=lambda f: SEVERITY_ORDER.get(str(f["severity"]), 4),
    )

    st.markdown("#### Synthesizer resolution")
    if not relevant:
        st.info("No relevant specialist findings. The Synthesizer should return a graceful fallback.")
    else:
        if any(f["agent"] == "fraud_analysis" for f in relevant) and any(
            f["agent"] == "billing_analysis" for f in relevant
        ):
            st.markdown(
                '<div class="callout-green"><strong>Resolution:</strong> these recommendations are mostly sequential, not contradictory. '
                'The system can acknowledge the duplicate charge, start a billing review, and hold automated refund execution until fraud review clears the transactions.</div>',
                unsafe_allow_html=True,
            )
        st.markdown(
            "A good final response should address every high-signal finding, order next steps by risk, and avoid exposing internal agent names."
        )
        st.code(
            """Customer-facing synthesis outline:
1. Acknowledge the duplicate charge and API access issue.
2. Explain that the transactions need a security review before refund execution.
3. Provide SDK/API remediation steps.
4. Commit to a support follow-up timeline.""",
            language="text",
        )


def page_code_walkthrough() -> None:
    st.markdown("## Code Walkthrough")
    st.markdown("These are the core Session 9 repository ideas adapted into the Streamlit lesson.")

    tab1, tab2, tab3, tab4 = st.tabs(["State", "Parallel Agents", "Dispatcher", "Synthesizer"])
    with tab1:
        st.markdown("The important state change is that multi-writer fields are explicitly append-only.")
        st.code(
            """import operator
from typing import Annotated, TypedDict

class SharedState(TypedDict):
    messages: Annotated[list, deduplicate_messages]
    tool_results: Annotated[list, operator.add]
    internal_notes: Annotated[list, operator.add]

    raw_input: str
    sanitized_input: str
    category: str
    is_safe: bool
    final_response: str
    next_worker: str
    delegation_count: int""",
            language="python",
        )
    with tab2:
        st.markdown("Each worker has scoped tools and returns a list with exactly one finding.")
        st.code(
            """tech_analysis_llm = llm.bind_tools([search_knowledge_base])
billing_analysis_llm = llm.bind_tools([get_customer_details])
fraud_analysis_llm = llm.bind_tools([check_fraud_signals])

def fraud_analysis_agent(state: SharedState) -> dict:
    ticket = state.get("sanitized_input") or state.get("raw_input", "")
    response = fraud_analysis_llm.invoke([
        SystemMessage(content=FRAUD_ANALYSIS_PROMPT),
        HumanMessage(content=ticket),
    ])
    finding = extract_finding_from_response(response.content, "fraud_analysis")
    return {"internal_notes": [finding]}""",
            language="python",
        )
    with tab3:
        st.markdown("The dispatcher is pure Python. It pays no LLM routing tax.")
        st.code(
            """def dispatcher_node(state: SharedState) -> list:
    category = state.get("category", "general")
    ticket = (state.get("sanitized_input") or state.get("raw_input", "")).lower()
    targets = []

    if category == "technical":
        targets.append(Send("tech_analysis_agent", state))
    if category in ("billing", "technical"):
        targets.append(Send("billing_analysis_agent", state))
    if category == "fraud" or any(kw in ticket for kw in FRAUD_KEYWORDS):
        targets.append(Send("fraud_analysis_agent", state))
    if not targets:
        targets.append(Send("tech_analysis_agent", state))

    return targets""",
            language="python",
        )
    with tab4:
        st.markdown("The Synthesizer filters, sorts by severity, and writes one `final_response`.")
        st.code(
            """SEVERITY_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3, "none": 4}

def synthesizer_node(state: SharedState) -> dict:
    notes = state.get("internal_notes", [])
    agent_findings = [
        n for n in notes
        if isinstance(n, dict)
        and n.get("agent") in ("tech_analysis", "billing_analysis", "fraud_analysis")
    ]
    relevant = [f for f in agent_findings if f.get("severity", "none") != "none"]

    if not relevant:
        return {"final_response": "A support specialist will follow up within 24 hours."}

    relevant.sort(key=lambda f: SEVERITY_ORDER.get(f.get("severity", "none"), 4))
    response = llm.invoke(build_synthesis_messages(relevant, state))
    return {"final_response": response.content}""",
            language="python",
        )


def page_tasks() -> None:
    st.markdown("## Tasks & Verification")

    st.markdown("### Red-team execution trace")
    trace = [
        {"Step": "1", "Node": "triage.ingress_node", "State Change": "PII masked, injection checked", "Scratchpad": 0},
        {"Step": "2", "Node": "triage.classify_node", "State Change": "category='billing'", "Scratchpad": 0},
        {"Step": "3", "Node": "route_after_triage", "State Change": "multi-issue/fraud signal -> dispatcher", "Scratchpad": 0},
        {"Step": "4a", "Node": "tech_analysis_agent", "State Change": "SDK/API finding appended", "Scratchpad": 1},
        {"Step": "4b", "Node": "billing_analysis_agent", "State Change": "duplicate-charge finding appended", "Scratchpad": 2},
        {"Step": "4c", "Node": "fraud_analysis_agent", "State Change": "fraud review finding appended", "Scratchpad": 3},
        {"Step": "5", "Node": "Superstep boundary", "State Change": "operator.add merges all findings", "Scratchpad": 3},
        {"Step": "6", "Node": "synthesizer_node", "State Change": "final_response populated", "Scratchpad": 3},
    ]
    st.dataframe(trace, use_container_width=True, hide_index=True)

    st.markdown("### Exercise 1 — Four-agent topology")
    st.code(
        """USER
  |
TRIAGE  (sequential: sanitize + classify)
  |
DISPATCHER  -- Send API fan-out
 /    |      \\
TECH FRAUD POLICY
 \\    |      /
  SUPERSTEP BOUNDARY
  |
SYNTHESIZER
  |
END""",
        language="text",
    )

    st.markdown("### Exercise 2 — Dispatcher solution")
    st.code(
        """from langgraph.types import Send

def dispatcher_node_ex2_solution(state: AgentState) -> list[Send]:
    ticket_type = (state.get("ticket_type") or "general").strip().lower()
    sanitized = state.get("sanitized_input", "")
    pii_detected = state.get("pii_detected", False)

    tech_payload = {"sanitized_input": sanitized, "ticket_type": ticket_type,
                    "internal_notes": [], "tool_results": [], "messages": []}
    fraud_payload = {"sanitized_input": sanitized, "ticket_type": ticket_type,
                     "internal_notes": [], "tool_results": [], "messages": []}
    policy_payload = {"sanitized_input": sanitized, "ticket_type": ticket_type,
                      "pii_detected": pii_detected,
                      "internal_notes": [], "tool_results": [], "messages": []}

    routing = {
        "technical":  [Send("tech_analysis_agent", tech_payload),
                       Send("fraud_analysis_agent", fraud_payload)],
        "billing":    [Send("tech_analysis_agent", tech_payload),
                       Send("fraud_analysis_agent", fraud_payload),
                       Send("policy_compliance_agent", policy_payload)],
        "escalation": [Send("policy_compliance_agent", policy_payload)],
        "general":    [Send("tech_analysis_agent", tech_payload)],
    }
    sends = routing.get(ticket_type, [Send("tech_analysis_agent", tech_payload)])
    agent_names = [s.node for s in sends]
    print(f"[DISPATCHER_EX2] ticket_type={ticket_type!r} -> agents={agent_names}")
    return sends""",
        language="python",
    )

    st.markdown("### Production gotchas")
    gotchas = [
        {
            "Gotcha": "Intermittent single finding",
            "Root Cause": "Missing operator.add reducer on internal_notes",
            "Fix": "Use Annotated[list, operator.add] and recompile the graph.",
        },
        {
            "Gotcha": "Superstep hangs",
            "Root Cause": "A parallel agent LLM/tool call never returns",
            "Fix": "Add per-agent timeouts and write timeout_error findings.",
        },
        {
            "Gotcha": "Payload corruption",
            "Root Cause": "Shared mutable dict passed to multiple Send objects",
            "Fix": "Create independent payload dicts per Send target.",
        },
        {
            "Gotcha": "Synthesizer misses conflicts",
            "Root Cause": "Findings lack agent, severity, confidence, or action fields",
            "Fix": "Standardize the finding schema and validate before appending.",
        },
    ]
    st.dataframe(gotchas, use_container_width=True, hide_index=True)

    st.markdown("### Final summary")
    summary = [
        {"Concept": "Send API", "Meaning": "A dispatcher returns list[Send] to launch concurrent worker nodes."},
        {"Concept": "Global Scratchpad", "Meaning": "Append-only `internal_notes` list that preserves every worker finding."},
        {"Concept": "operator.add", "Meaning": "Reducer that concatenates parallel list writes instead of overwriting."},
        {"Concept": "Superstep", "Meaning": "Synchronization boundary before the Synthesizer runs."},
        {"Concept": "Synthesizer", "Meaning": "Reads all findings, resolves conflicts, and writes the single final response."},
        {"Concept": "State Ownership Matrix", "Meaning": "Design-time check that every multi-writer field has a reducer."},
    ]
    st.dataframe(summary, use_container_width=True, hide_index=True)


PAGES = {
    "Lesson Brief": page_lesson_brief,
    "Latency Lab": page_latency_lab,
    "Scratchpad Lab": page_scratchpad_lab,
    "Send API Lab": page_send_api_lab,
    "Consensus Lab": page_consensus_lab,
    "Code Walkthrough": page_code_walkthrough,
    "Tasks & Verification": page_tasks,
}


with st.sidebar:
    st.markdown("### Session 9.3")
    st.markdown("Shared Scratchpads and Consensus")
    selected = st.radio("Navigate", list(PAGES.keys()), index=0)
    st.markdown("---")
    st.markdown('<span class="badge badge-map">Send API</span>', unsafe_allow_html=True)
    st.markdown('<span class="badge badge-safe">operator.add</span>', unsafe_allow_html=True)
    st.markdown('<span class="badge badge-reduce">Synthesizer</span>', unsafe_allow_html=True)

PAGES[selected]()
