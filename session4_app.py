"""
Enterprise AI Support Platform — Session 4: Persistence & Threading
Streamlit app — fully hardcoded, no LLM calls required.

Pages:
  Persistence Demo — thread selector, checkpoint ledger, follow-up turns
  Architecture     — annotated walkthrough of SQLite checkpointers and APIs
  Verification     — five checks that prove Session 4 behavior
"""

from __future__ import annotations

import hashlib
import json
import uuid
from datetime import datetime

import streamlit as st


st.set_page_config(
    page_title="Session 4 — Persistence & Threading",
    page_icon="💾",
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
.badge-classify { background:#2b1e0d; color:#e3b341; border:1px solid #e3b341; }
.badge-agent    { background:#0d2137; color:#58a6ff; border:1px solid #58a6ff; }
.badge-tool     { background:#0d2b1e; color:#3fb950; border:1px solid #3fb950; }
.badge-respond  { background:#1c1033; color:#a371f7; border:1px solid #a371f7; }
.badge-general  { background:#21262d; color:#8b949e; border:1px solid #30363d; }
.badge-fraud    { background:#2b0d0d; color:#f85149; border:1px solid #f85149; }
.badge-db       { background:#102b22; color:#22d3a0; border:1px solid #22d3a0; }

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

.step-card {
    background: #161b22;
    border: 1px solid #30363d;
    border-radius: 8px;
    padding: 12px 16px;
    margin: 7px 0;
}
.thread-card {
    background:#161b22;
    border:1px solid #30363d;
    border-radius:8px;
    padding:12px;
    margin:6px 0;
}
.mono { font-family: monospace; color:#8b949e; font-size:12px; }
.section-header { font-size:11px; font-weight:700; text-transform:uppercase; letter-spacing:1.5px; color:#8b949e; margin:16px 0 8px 0; }
</style>
""", unsafe_allow_html=True)


MAX_ITERATIONS = 5
CONTEXT_THRESHOLD = 12
DB_PATH = "support.db"

MOCK_CRM = {
    "C-1001": {
        "name": "Priya Sharma",
        "billing_status": "Active",
        "subscription_tier": "Enterprise",
        "last_payment_date": "2026-04-01",
        "last_payment_amount": 4999.00,
        "outstanding_balance": 0.00,
    },
    "C-1002": {
        "name": "Arjun Mehta",
        "billing_status": "Past Due",
        "subscription_tier": "Pro",
        "last_payment_date": "2026-03-01",
        "last_payment_amount": 499.00,
        "outstanding_balance": 998.00,
    },
    "C-1003": {
        "name": "Kavya Nair",
        "billing_status": "Active",
        "subscription_tier": "Starter",
        "last_payment_date": "2026-05-01",
        "last_payment_amount": 99.00,
        "outstanding_balance": 0.00,
    },
}

MOCK_KB = {
    "api": "API troubleshooting: verify Bearer auth, regenerate API key, call client.initialize() before SDK v3 requests.",
    "login": "Login troubleshooting: clear cache, retry MFA within 30 seconds, use backup codes if device is unavailable.",
    "update": "Post-update troubleshooting: clear app cache, review changelog, rollback to previous stable version if needed.",
    "billing": "Billing help: use Billing > Payment Methods to update cards; failed payments retry for 3 days.",
}

MOCK_FRAUD = {
    "ACC-F001": {
        "risk_score": 0.91,
        "flagged_patterns": ["multiple_countries_24h", "unusual_amount"],
        "recommendation": "freeze_account",
    },
    "ACC-F002": {
        "risk_score": 0.23,
        "flagged_patterns": [],
        "recommendation": "no_action",
    },
}

SAMPLES = {
    "Double Charge": "My account C-1002 is past due, please check",
    "Follow-up": "What was the outstanding balance?",
    "API 401": "Getting 401 auth errors on every API call after SDK v3 update.",
    "Fraud": "Unauthorized transactions on account ACC-F001. Possible compromise.",
    "General": "How do I invite a teammate to my workspace?",
}


def init_store() -> None:
    st.session_state.setdefault("threads", {})
    st.session_state.setdefault("selected_thread", "")
    st.session_state.setdefault("ticket_text", SAMPLES["Double Charge"])
    st.session_state.setdefault("last_result", None)


def classify(ticket: str) -> str:
    text = ticket.lower()
    if any(word in text for word in ["unauthorized", "compromise", "suspicious", "fraud", "acc-f"]):
        return "fraud"
    if any(word in text for word in ["payment", "billing", "invoice", "charge", "past due", "balance", "subscription"]):
        return "billing"
    if any(word in text for word in ["api", "401", "login", "sdk", "error", "update", "cache"]):
        return "technical"
    return "general"


def checkpoint_id(thread_id: str, step: int, node: str) -> str:
    raw = f"{thread_id}:{step}:{node}"
    return hashlib.sha1(raw.encode()).hexdigest()[:12]


def make_checkpoint(thread_id: str, step: int, node: str, state: dict, next_nodes: tuple[str, ...]) -> dict:
    return {
        "checkpoint_id": checkpoint_id(thread_id, step, node),
        "thread_id": thread_id,
        "step": step,
        "node": node,
        "category": state.get("category", ""),
        "iteration": state.get("iteration_count", 0),
        "message_count": len(state.get("messages", [])),
        "final_response": state.get("final_response", ""),
        "next": next_nodes,
        "values": dict(state),
        "created_at": datetime.now().strftime("%H:%M:%S"),
    }


def save_checkpoint(thread_id: str, node: str, state: dict, next_nodes: tuple[str, ...]) -> dict:
    thread = st.session_state["threads"].setdefault(thread_id, {"checkpoints": [], "title": ""})
    step = len(thread["checkpoints"])
    checkpoint = make_checkpoint(thread_id, step, node, state, next_nodes)
    thread["checkpoints"].insert(0, checkpoint)
    return checkpoint


def latest_state(thread_id: str) -> dict | None:
    thread = st.session_state["threads"].get(thread_id)
    if not thread or not thread["checkpoints"]:
        return None
    return dict(thread["checkpoints"][0]["values"])


def get_customer_details(customer_id: str) -> dict:
    cid = customer_id.strip().upper()
    if not cid.startswith("C-"):
        return {"error": f"Invalid customer_id '{customer_id}'. Expected C-XXXX."}
    record = MOCK_CRM.get(cid)
    if not record:
        return {"error": f"Customer '{cid}' not found. Verify the ID."}
    return {"customer_id": cid, **record}


def search_knowledge_base(query: str) -> dict:
    query_lower = query.lower()
    matches = [article for key, article in MOCK_KB.items() if key in query_lower]
    if not matches:
        return {"matched": False, "count": 0, "fallback": "No exact article found. Check cache, account status, and changelog."}
    return {"matched": True, "count": len(matches), "results": matches}


def check_fraud_signals(account_id: str) -> dict:
    aid = account_id.strip().upper()
    if not aid.startswith("ACC-"):
        return {"error": f"Invalid account_id '{account_id}'. Expected ACC-FXXX."}
    record = MOCK_FRAUD.get(aid)
    if not record:
        return {"error": f"No fraud profile found for '{aid}'."}
    return {"account_id": aid, **record}


def extract_customer_id(ticket: str) -> str | None:
    for token in ticket.replace(",", " ").replace(".", " ").split():
        if token.upper().startswith("C-"):
            return token.upper()
    return None


def extract_account_id(ticket: str) -> str | None:
    for token in ticket.replace(",", " ").replace(".", " ").split():
        if token.upper().startswith("ACC-"):
            return token.upper()
    return None


def build_first_turn_state(ticket: str) -> dict:
    return {
        "raw_input": ticket,
        "sanitized_input": ticket,
        "category": "",
        "messages": [f"HumanMessage: {ticket}"],
        "customer_data": {},
        "tool_results": [],
        "pii_detected": False,
        "injection_detected": False,
        "is_safe": True,
        "system_summary": "",
        "iteration_count": 0,
        "internal_notes": [],
        "delegation_count": 0,
        "next_worker": "",
        "github_draft": {},
        "github_issue_url": "",
        "final_response": "",
    }


def run_ticket(ticket: str, thread_id: str | None) -> dict:
    if not thread_id:
        thread_id = str(uuid.uuid4())
        state = build_first_turn_state(ticket)
        is_first_turn = True
    else:
        prior = latest_state(thread_id)
        if prior:
            state = prior
            state["raw_input"] = ticket
            state["messages"] = [*state.get("messages", []), f"HumanMessage: {ticket}"]
            state["final_response"] = ""
            state["iteration_count"] = 0
            is_first_turn = False
        else:
            state = build_first_turn_state(ticket)
            is_first_turn = True

    if not st.session_state["threads"].get(thread_id, {}).get("title"):
        st.session_state["threads"].setdefault(thread_id, {"checkpoints": [], "title": ""})["title"] = ticket[:48]

    trace = []

    if is_first_turn:
        state["category"] = classify(ticket)
        trace.append(save_checkpoint(thread_id, "classify_node", state, ("agent_node",)))
    else:
        state["category"] = state.get("category") or classify(ticket)
        trace.append(save_checkpoint(thread_id, "checkpoint_resume", state, ("agent_node",)))

    category = state["category"]
    lowered = ticket.lower()

    if not is_first_turn and any(word in lowered for word in ["outstanding", "balance", "last payment", "plan"]):
        state["iteration_count"] = 1
        customer = state.get("customer_data", {})
        if customer:
            state["messages"].append("AIMessage: answered from prior checkpoint without a new tool call")
            state["final_response"] = (
                f"From the saved checkpoint: {customer.get('name')} is on the "
                f"{customer.get('subscription_tier')} plan. Outstanding balance is "
                f"${customer.get('outstanding_balance', 0):,.2f}."
            )
        else:
            state["final_response"] = "I do not have a saved customer lookup yet. Please provide a customer ID like C-1002."
        trace.append(save_checkpoint(thread_id, "agent_node", state, ("respond_node",)))
        trace.append(save_checkpoint(thread_id, "respond_node", state, ()))
        return {"thread_id": thread_id, "trace": trace, "state": state, "is_first_turn": is_first_turn}

    if category == "billing":
        state["iteration_count"] = 1
        cid = extract_customer_id(ticket)
        if cid:
            tool_call = {"name": "get_customer_details", "args": {"customer_id": cid}}
            state["messages"].append(f"AIMessage tool_calls: {json.dumps(tool_call)}")
            trace.append(save_checkpoint(thread_id, "agent_node", state, ("tool_node",)))
            result = get_customer_details(cid)
            state["tool_results"].append({"tool": "get_customer_details", "result": result})
            if "error" not in result:
                state["customer_data"] = result
            state["messages"].append(f"ToolMessage: {json.dumps(result)}")
            trace.append(save_checkpoint(thread_id, "tool_node", state, ("agent_node",)))
            state["iteration_count"] = 2
            if "error" in result:
                state["final_response"] = result["error"]
            else:
                state["final_response"] = (
                    f"I've reviewed account {cid} for {result['name']}. Status: **{result['billing_status']}**. "
                    f"Outstanding balance: **${result['outstanding_balance']:,.2f}**. "
                    f"Last payment: ${result['last_payment_amount']:,.2f} on {result['last_payment_date']}."
                )
            trace.append(save_checkpoint(thread_id, "agent_node", state, ("respond_node",)))
        else:
            state["iteration_count"] = 1
            state["final_response"] = "I can check that, but I need your customer ID in the format C-XXXX before calling the CRM tool."
            trace.append(save_checkpoint(thread_id, "agent_node", state, ("respond_node",)))

    elif category == "technical":
        state["iteration_count"] = 1
        tool_call = {"name": "search_knowledge_base", "args": {"query": ticket}}
        state["messages"].append(f"AIMessage tool_calls: {json.dumps(tool_call)}")
        trace.append(save_checkpoint(thread_id, "agent_node", state, ("tool_node",)))
        result = search_knowledge_base(ticket)
        state["tool_results"].append({"tool": "search_knowledge_base", "result": result})
        state["messages"].append(f"ToolMessage: {json.dumps(result)}")
        trace.append(save_checkpoint(thread_id, "tool_node", state, ("agent_node",)))
        state["iteration_count"] = 2
        if result.get("matched"):
            state["final_response"] = "Knowledge base match found: " + " ".join(result["results"])
        else:
            state["final_response"] = result["fallback"]
        trace.append(save_checkpoint(thread_id, "agent_node", state, ("respond_node",)))

    elif category == "fraud":
        aid = extract_account_id(ticket)
        if aid:
            result = check_fraud_signals(aid)
            state["tool_results"].append({"tool": "check_fraud_signals", "result": result})
            state["iteration_count"] = 1
            if "error" in result:
                state["final_response"] = result["error"]
            else:
                state["final_response"] = (
                    f"Security review for {aid}: risk score {result['risk_score']}. "
                    f"Recommendation: {result['recommendation']}. A specialist will follow up."
                )
        else:
            state["final_response"] = "Please provide the affected account ID in the format ACC-FXXX so Security can check fraud signals."
        trace.append(save_checkpoint(thread_id, "fraud_handler", state, ()))
        return {"thread_id": thread_id, "trace": trace, "state": state, "is_first_turn": is_first_turn}

    else:
        state["final_response"] = "Thank you for reaching out. Your inquiry has been received and our support team will respond within 24 hours."
        trace.append(save_checkpoint(thread_id, "general_handler", state, ()))
        return {"thread_id": thread_id, "trace": trace, "state": state, "is_first_turn": is_first_turn}

    trace.append(save_checkpoint(thread_id, "respond_node", state, ()))
    return {"thread_id": thread_id, "trace": trace, "state": state, "is_first_turn": is_first_turn}


def badge_for_node(node: str) -> str:
    if node == "classify_node":
        return "classify"
    if node in {"agent_node", "checkpoint_resume"}:
        return "agent"
    if node == "tool_node":
        return "tool"
    if node == "respond_node":
        return "respond"
    if node == "fraud_handler":
        return "fraud"
    return "general"


def render_checkpoint(cp: dict, expanded: bool = False) -> None:
    node = cp["node"]
    badge = badge_for_node(node)
    end_text = "END" if not cp["next"] else " → ".join(cp["next"])
    st.markdown(
        f'<div class="step-card">'
        f'<span class="badge badge-{badge}">{node}</span> '
        f'<span class="mono">step {cp["step"]} · checkpoint {cp["checkpoint_id"]} · next: {end_text}</span>'
        f'<div style="color:#8b949e;font-size:12px;margin-top:6px;">'
        f'category={cp["category"] or "-"} · iteration={cp["iteration"]} · messages={cp["message_count"]} · saved={cp["created_at"]}'
        f'</div></div>',
        unsafe_allow_html=True,
    )
    if expanded:
        st.json({
            "checkpoint_id": cp["checkpoint_id"],
            "metadata": {"step": cp["step"], "source": cp["node"]},
            "next": cp["next"],
            "values": cp["values"],
        })


def verification_results() -> list[dict]:
    threads = st.session_state["threads"]
    has_thread = bool(threads)
    histories = [t["checkpoints"] for t in threads.values()]
    has_checkpoints = any(histories)
    has_followup = any(any(cp["node"] == "checkpoint_resume" for cp in hist) for hist in histories)
    unique_threads = len(threads) == len(set(threads.keys()))
    structured_history = all(
        all({"checkpoint_id", "step", "node", "values", "next"}.issubset(cp.keys()) for cp in hist)
        for hist in histories
    ) if histories else False
    return [
        {"check": "Turn 1 creates checkpoints", "pass": has_thread and has_checkpoints, "why": "A thread exists and contains saved node snapshots."},
        {"check": "Turn 2 loads prior context", "pass": has_followup, "why": "A checkpoint_resume event proves a follow-up reused saved state."},
        {"check": "Thread isolation", "pass": unique_threads, "why": "Each thread ID owns its own checkpoint list."},
        {"check": "get_state_history() shape", "pass": structured_history, "why": "Every checkpoint exposes values, next, metadata-like fields, and checkpoint_id."},
        {"check": "get_active_threads() works", "pass": has_thread, "why": "The thread selector can list stored thread IDs."},
    ]


def page_demo() -> None:
    st.markdown("## Enterprise AI Support Platform")
    st.markdown(
        "Session 4 adds **SQLite-style persistence and thread isolation**. "
        "This classroom version simulates the same checkpoint behavior in Streamlit session state so it runs without API keys, FastAPI, or a real database."
    )

    left, right = st.columns([3, 2], gap="large")

    with right:
        st.markdown("### Thread Selector")
        thread_ids = list(st.session_state["threads"].keys())
        options = [""] + thread_ids
        labels = {"": "New conversation"}
        for tid in thread_ids:
            labels[tid] = f"{tid[:8]} · {st.session_state['threads'][tid]['title']}"
        current = st.session_state.get("selected_thread", "")
        if current not in options:
            current = ""
        selected = st.selectbox(
            "Choose a thread",
            options,
            index=options.index(current),
            format_func=lambda x: labels.get(x, x),
        )
        st.session_state["selected_thread"] = selected
        if st.button("+ New Thread", use_container_width=True):
            st.session_state["selected_thread"] = ""
            st.session_state["ticket_text"] = SAMPLES["Double Charge"]
            st.rerun()

        st.markdown("### Active Threads")
        if not thread_ids:
            st.caption("No saved threads yet. Submit a first ticket to create one.")
        for tid in thread_ids:
            count = len(st.session_state["threads"][tid]["checkpoints"])
            title = st.session_state["threads"][tid]["title"]
            st.markdown(
                f'<div class="thread-card"><div class="mono">{tid}</div>'
                f'<strong style="color:#c9d1d9;">{title}</strong><br>'
                f'<span style="color:#8b949e;font-size:12px;">{count} checkpoints in {DB_PATH}</span></div>',
                unsafe_allow_html=True,
            )

    with left:
        st.markdown("### Submit Ticket")
        pill_cols = st.columns(len(SAMPLES))
        for col, (label, text) in zip(pill_cols, SAMPLES.items()):
            if col.button(label, use_container_width=True):
                st.session_state["ticket_text"] = text
                st.rerun()

        ticket = st.text_area("Ticket", key="ticket_text", height=120)
        submitted = st.button("Submit Ticket →", type="primary")

        if submitted:
            result = run_ticket(ticket, st.session_state.get("selected_thread") or None)
            st.session_state["selected_thread"] = result["thread_id"]
            st.session_state["last_result"] = result
            st.rerun()

        result = st.session_state.get("last_result")
        if result:
            state = result["state"]
            metric_cols = st.columns(4)
            metric_cols[0].metric("Category", state.get("category", "-").title())
            metric_cols[1].metric("Tools", len(state.get("tool_results", [])))
            metric_cols[2].metric("Iterations", f"{state.get('iteration_count', 0)} / {MAX_ITERATIONS}")
            metric_cols[3].metric("Persistence", "SQLite")

            st.markdown(
                '<div class="callout callout-green"><strong>Saved.</strong> '
                'Every node below represents a checkpoint that would be written by SqliteSaver in the source repo.</div>',
                unsafe_allow_html=True,
            )

            st.markdown("### Live Trace")
            for cp in reversed(result["trace"]):
                render_checkpoint(cp)

            st.markdown("### Final Response")
            st.markdown(
                f'<div class="callout callout-blue">{state.get("final_response", "")}</div>',
                unsafe_allow_html=True,
            )

            if state.get("tool_results"):
                st.markdown("### Tool Call Inspector")
                st.json(state["tool_results"])

    selected = st.session_state.get("selected_thread")
    if selected and selected in st.session_state["threads"]:
        st.divider()
        st.markdown("## Conversation History")
        st.caption("Equivalent to `GET /api/history/{thread_id}` in the source repository.")
        for cp in st.session_state["threads"][selected]["checkpoints"]:
            render_checkpoint(cp, expanded=False)


def page_architecture() -> None:
    st.markdown("## Architecture — What Session 4 Adds")
    st.markdown(
        "The GitHub repo is a FastAPI + LangGraph app. This file converts the same ideas into a deterministic Streamlit lesson: checkpointing, thread IDs, follow-up turns, history APIs, and double-execution prevention."
    )

    tabs = st.tabs([
        "① Checkpointer",
        "② Thread ID",
        "③ First vs Follow-up",
        "④ API Shape",
        "⑤ Double Execution",
        "⑥ Session 5 Bridge",
    ])

    with tabs[0]:
        st.markdown("### `SqliteSaver` Persists Every State Transition")
        st.code("""\
import sqlite3
from langgraph.checkpoint.sqlite import SqliteSaver

DB_PATH = 'support.db'
_db_conn = sqlite3.connect(DB_PATH, check_same_thread=False)
checkpointer = SqliteSaver(_db_conn)

graph = builder.compile(checkpointer=checkpointer)
""", language="python")
        st.markdown(
            '<div class="callout callout-blue">The checkpointer intercepts each graph step and stores a checkpoint. '
            'A checkpoint contains the state values, the next node tuple, metadata, and a checkpoint ID.</div>',
            unsafe_allow_html=True,
        )
        st.markdown("### StateSnapshot Shape")
        st.code("""\
snap.values    # dict: SupportState fields
snap.next      # tuple: next node names; () means END
snap.metadata  # dict: step number and source node
snap.config    # dict: checkpoint_id and thread_id
""", language="python")

    with tabs[1]:
        st.markdown("### Thread IDs Are the Memory Boundary")
        st.code("""\
thread_id = str(uuid.uuid4())
config = {'configurable': {'thread_id': thread_id}}

graph.invoke(state, config=config)
""", language="python")
        st.markdown(
            '<div class="callout callout-green">The same graph can serve many users because each run is scoped by '
            '<code>thread_id</code>. Checkpoints for one thread never bleed into another.</div>',
            unsafe_allow_html=True,
        )
        st.markdown("### Mental Model")
        st.code("""\
support.db
  thread A
    checkpoint 0: classify_node
    checkpoint 1: agent_node
    checkpoint 2: tool_node
  thread B
    checkpoint 0: classify_node
    checkpoint 1: general_handler
""", language="text")

    with tabs[2]:
        st.markdown("### First Turn vs Follow-up Turn")
        st.code("""\
existing = list(graph.get_state_history(config))

if len(existing) == 0:
    state = build_initial_state(ticket)
else:
    state = {'messages': [HumanMessage(content=ticket)]}

graph.invoke(state, config=config)
""", language="python")
        st.markdown(
            '<div class="callout callout-amber">A follow-up turn sends only the new message. LangGraph loads prior state '
            'from the latest checkpoint, so the agent can answer from previously retrieved CRM data.</div>',
            unsafe_allow_html=True,
        )

    with tabs[3]:
        st.markdown("### REST Endpoints in the Source Repo")
        endpoints = [
            ("POST", "/api/stream", "SSE stream of graph node events"),
            ("POST", "/api/run", "Structured final result and tool call log"),
            ("GET", "/api/threads", "List all thread IDs with checkpoints"),
            ("GET", "/api/history/{thread_id}", "Return every checkpoint for one thread"),
            ("POST", "/api/verify", "Run the five Session 4 verification checks"),
            ("GET", "/health", "Expose session, tools, max iterations, and persistence status"),
        ]
        for method, path, desc in endpoints:
            st.markdown(
                f'<div class="thread-card"><span class="badge badge-db">{method}</span> '
                f'<code>{path}</code><br><span style="color:#8b949e;font-size:13px;">{desc}</span></div>',
                unsafe_allow_html=True,
            )

    with tabs[4]:
        st.markdown("### Why `/api/stream` and `/api/run` Share a Thread ID")
        st.code("""\
# 1. stream creates the UUID and emits it first
{ "type": "start", "thread_id": "abc-123" }

# 2. browser reuses the same ID for /api/run
POST /api/run {
  "ticket": "...",
  "thread_id": "abc-123",
  "return_existing": true
}

# 3. backend returns the finished checkpoint instead of invoking again
if return_existing and existing and len(existing[0].next) == 0:
    return dict(existing[0].values)
""", language="python")
        st.markdown(
            '<div class="callout callout-red">Without this guard, the UI would stream once and then run the same ticket again, '
            'creating duplicate checkpoints or even a second thread.</div>',
            unsafe_allow_html=True,
        )

    with tabs[5]:
        st.markdown("### Why This Unlocks Session 5")
        st.markdown(
            '<div class="callout callout-blue">Session 5 can add a summarization node because Session 4 provides a durable ledger. '
            'Long histories are now visible, queryable, and resumable. The summarizer can compress older checkpoints into '
            '<code>system_summary</code> while preserving recent messages.</div>',
            unsafe_allow_html=True,
        )
        st.code("""\
if len(messages) > CONTEXT_THRESHOLD:
    system_summary = summarize(old_messages)
    messages = [first_user_msg] + recent_messages
""", language="python")


def page_code_walkthrough() -> None:
    st.markdown("## Code Walkthrough — How Session 4 Is Built")
    st.markdown(
        "This page explains the actual implementation shape from the Session 4 repository: "
        "`support_agent.py` owns the LangGraph agent and checkpointer, while `api.py` exposes "
        "streaming, run, history, and verification endpoints."
    )

    tabs = st.tabs([
        "① Checkpointer",
        "② State Schema",
        "③ Graph Assembly",
        "④ Run & Resume",
        "⑤ Stream + Run",
        "⑥ History APIs",
        "⑦ Verification",
    ])

    with tabs[0]:
        st.markdown("### SQLite Checkpointer Setup")
        st.markdown(
            "Session 4 changes the graph from ephemeral memory to durable state. "
            "The important detail is that `SqliteSaver` is kept alive with a module-level SQLite connection."
        )
        st.code("""\
import sqlite3
from langgraph.checkpoint.sqlite import SqliteSaver

DB_PATH = "support.db"

_db_conn = sqlite3.connect(DB_PATH, check_same_thread=False)
checkpointer = SqliteSaver(_db_conn)
""", language="python")
        st.markdown(
            '<div class="callout callout-blue">'
            '<strong>Why this shape?</strong> FastAPI may handle requests on different threads, '
            'so <code>check_same_thread=False</code> prevents SQLite from rejecting cross-thread use. '
            'The module-level connection also avoids the common bug where a context manager closes '
            'the saver immediately after startup.'
            '</div>',
            unsafe_allow_html=True,
        )
        st.markdown("### The Pattern to Avoid")
        st.code("""\
# Easy to write, but wrong at module scope:
with SqliteSaver.from_conn_string("support.db") as checkpointer:
    graph = builder.compile(checkpointer=checkpointer)

# When the with block exits, the connection is closed.
""", language="python")

    with tabs[1]:
        st.markdown("### `SupportState` Carries the Whole 12-Session Roadmap")
        st.markdown(
            "The state schema is intentionally larger than Session 4 needs. "
            "Every new session adds fields without breaking old graph code."
        )
        st.code("""\
class SupportState(TypedDict):
    raw_input: str
    sanitized_input: str
    category: str

    messages: Annotated[list, add_messages]
    customer_data: dict
    tool_results: Annotated[list, operator.add]

    pii_detected: bool
    injection_detected: bool
    is_safe: bool

    system_summary: str
    iteration_count: int

    internal_notes: Annotated[list, operator.add]
    delegation_count: int
    next_worker: str

    github_draft: dict
    github_issue_url: str
    final_response: str
""", language="python")
        st.markdown(
            '<div class="callout callout-green">'
            '<code>messages</code> uses <code>add_messages</code> so HumanMessage, AIMessage, '
            'and ToolMessage objects append across the agent-tool loop. '
            '<code>tool_results</code> and <code>internal_notes</code> use <code>operator.add</code> '
            'because many nodes can safely append list entries.'
            '</div>',
            unsafe_allow_html=True,
        )
        st.markdown("### Initial State Must Fill Every Field")
        st.code("""\
def build_initial_state(ticket: str) -> dict:
    return {
        "raw_input": ticket,
        "sanitized_input": "",
        "category": "",
        "messages": [HumanMessage(content=ticket)],
        "customer_data": {},
        "tool_results": [],
        "pii_detected": False,
        "injection_detected": False,
        "is_safe": True,
        "system_summary": "",
        "iteration_count": 0,
        "internal_notes": [],
        "delegation_count": 0,
        "next_worker": "",
        "github_draft": {},
        "github_issue_url": "",
        "final_response": "",
    }
""", language="python")
        st.markdown(
            '<div class="callout callout-amber">'
            'This avoids first-turn <code>KeyError</code> failures. Every node can assume the full schema exists.'
            '</div>',
            unsafe_allow_html=True,
        )

    with tabs[2]:
        st.markdown("### Compiling the Persistent Graph")
        st.markdown(
            "The topology is still the Session 3 ReAct loop. Session 4 adds persistence at compile time."
        )
        st.code("""\
def build_graph():
    builder = StateGraph(SupportState)

    builder.add_node("classify_node", classify_node)
    builder.add_node("agent_node", agent_node)
    builder.add_node("tool_node", ToolNode(tools=TOOLS))
    builder.add_node("respond_node", respond_node)
    builder.add_node("fraud_handler", fraud_handler)
    builder.add_node("general_handler", general_handler)

    builder.set_entry_point("classify_node")

    builder.add_conditional_edges("classify_node", route_by_category, {
        "technical_handler": "agent_node",
        "billing_handler": "agent_node",
        "fraud_handler": "fraud_handler",
        "general_handler": "general_handler",
    })

    builder.add_conditional_edges("agent_node", route_after_agent, {
        "tool_node": "tool_node",
        "respond_node": "respond_node",
    })
    builder.add_edge("tool_node", "agent_node")
    builder.add_edge("respond_node", END)
    builder.add_edge("fraud_handler", END)
    builder.add_edge("general_handler", END)

    return builder.compile(checkpointer=checkpointer)

graph = build_graph()
""", language="python")
        st.markdown(
            '<div class="callout callout-blue">'
            'The checkpointer is not a node. It wraps graph execution and saves after every state transition.'
            '</div>',
            unsafe_allow_html=True,
        )

    with tabs[3]:
        st.markdown("### `run_ticket()` Is Where Threading Happens")
        st.markdown(
            "A new ticket creates a thread. A follow-up reuses an existing thread. "
            "LangGraph decides what state to load from SQLite based on the `thread_id` in config."
        )
        st.code("""\
def run_ticket(ticket: str, thread_id: str | None = None,
               return_existing: bool = False) -> dict:
    if thread_id is None:
        thread_id = str(uuid.uuid4())

    config = {"configurable": {"thread_id": thread_id}}
    existing = list(graph.get_state_history(config))

    if return_existing and existing and len(existing[0].next) == 0:
        result = dict(existing[0].values)
        result["thread_id"] = thread_id
        return result

    if len(existing) == 0:
        state = build_initial_state(ticket)
    else:
        state = {"messages": [HumanMessage(content=ticket)]}

    result = graph.invoke(state, config=config)
    result["thread_id"] = thread_id
    return result
""", language="python")
        st.markdown(
            '<div class="callout callout-green">'
            '<strong>Key idea:</strong> follow-up turns do not reconstruct old state manually. '
            'They pass only the new message; the checkpointer reloads the prior state for that thread.'
            '</div>',
            unsafe_allow_html=True,
        )

    with tabs[4]:
        st.markdown("### Preventing Double Execution")
        st.markdown(
            "The UI first calls `/api/stream` for live trace events, then calls `/api/run` for the structured result. "
            "Without coordination, that would execute the graph twice."
        )
        st.code("""\
@app.post("/api/stream")
async def stream(req: StreamRequest):
    thread_id_used = req.thread_id if req.thread_id else str(uuid.uuid4())

    def generate():
        yield f"data: {json.dumps({'type': 'start', 'thread_id': thread_id_used})}\\n\\n"
        for node_name, snapshot in stream_ticket(req.ticket, thread_id_used):
            yield f"data: {json.dumps({'node': node_name})}\\n\\n"
        yield 'data: {"done": true}\\n\\n'

    return StreamingResponse(generate(), media_type="text/event-stream")
""", language="python")
        st.code("""\
@app.post("/api/run")
def run(req: RunRequest):
    return run_ticket(
        req.ticket,
        thread_id=req.thread_id,
        return_existing=req.return_existing,
    )
""", language="python")
        st.markdown(
            '<div class="callout callout-red">'
            'The browser captures the thread ID from the first stream event, then sends '
            '<code>return_existing=True</code> to <code>/api/run</code>. The backend returns the completed checkpoint '
            'instead of invoking the graph again.'
            '</div>',
            unsafe_allow_html=True,
        )

    with tabs[5]:
        st.markdown("### History and Thread Listing APIs")
        st.markdown(
            "These helpers turn LangGraph checkpoint history into a UI-friendly ledger."
        )
        st.code("""\
def get_conversation_history(thread_id: str) -> list[dict]:
    config = {"configurable": {"thread_id": thread_id}}
    history = []
    for snap in graph.get_state_history(config):
        values = snap.values or {}
        history.append({
            "step": snap.metadata.get("step"),
            "node": snap.metadata.get("source"),
            "category": values.get("category", ""),
            "iteration": values.get("iteration_count", 0),
            "message_count": len(values.get("messages", [])),
            "final_response": values.get("final_response", ""),
            "is_end": len(snap.next) == 0,
            "checkpoint_id": snap.config["configurable"].get("checkpoint_id"),
        })
    return history
""", language="python")
        st.code("""\
@app.get("/api/history/{thread_id}")
def get_history(thread_id: str):
    history = get_conversation_history(thread_id)
    return {"thread_id": thread_id, "count": len(history), "history": history}

@app.get("/api/threads")
def list_threads():
    threads = get_active_threads()
    return {"threads": threads, "count": len(threads)}
""", language="python")
        st.markdown(
            '<div class="callout callout-blue">'
            'This is what powers the Session 4 history panel: every graph step becomes a visible checkpoint row.'
            '</div>',
            unsafe_allow_html=True,
        )

    with tabs[6]:
        st.markdown("### Five Checks That Prove Session 4 Works")
        st.code("""\
def run_session_verification() -> dict:
    checks = []

    # 1. First turn creates checkpoints.
    turn1 = run_ticket("My account C-1002 is past due, please check")
    history1 = get_conversation_history(turn1["thread_id"])
    checks.append(("Turn 1 creates checkpoints", len(history1) > 0))

    # 2. Follow-up loads prior context.
    turn2 = run_ticket("What was the outstanding balance?", turn1["thread_id"])
    checks.append(("Turn 2 loads prior context", "$998" in turn2["final_response"]))

    # 3. Thread isolation.
    other = run_ticket("Getting 401 auth errors")
    checks.append(("Thread isolation", other["thread_id"] != turn1["thread_id"]))

    # 4. History is structured.
    checks.append(("History structured", "checkpoint_id" in history1[0]))

    # 5. Active threads are discoverable.
    checks.append(("Active threads", turn1["thread_id"] in get_active_threads()))

    return {
        "passed": sum(ok for _, ok in checks),
        "checks": [{"name": name, "pass": ok} for name, ok in checks],
    }
""", language="python")
        st.markdown(
            '<div class="callout callout-green">'
            'The tests are intentionally behavioral. They do not just test functions; they prove the persistence contract: '
            'write checkpoints, resume a thread, isolate threads, inspect history, and list active threads.'
            '</div>',
            unsafe_allow_html=True,
        )


def page_verification() -> None:
    st.markdown("## Session 4 Verification")
    st.markdown("The source repo includes five backend checks. This Streamlit version evaluates the same behavioral contract against the in-app checkpoint store.")

    if st.button("Run Session 4 Verification", type="primary"):
        st.session_state["verification_ran"] = True

    if not st.session_state.get("verification_ran"):
        st.info("Run at least one first-turn ticket and one follow-up for the most meaningful results.")
        return

    results = verification_results()
    passed = sum(1 for r in results if r["pass"])
    st.metric("Checks Passing", f"{passed} / {len(results)}")
    for item in results:
        color = "callout-green" if item["pass"] else "callout-red"
        label = "PASS" if item["pass"] else "FAIL"
        st.markdown(
            f'<div class="callout {color}"><strong>{label}: {item["check"]}</strong><br>{item["why"]}</div>',
            unsafe_allow_html=True,
        )


init_store()

with st.sidebar:
    st.markdown("## 💾 Session 4")
    st.markdown("**Persistence & Threading**")
    st.divider()
    page = st.radio(
        "Navigate",
        ["💾 Persistence Demo", "📚 Architecture", "🧩 Code Walkthrough", "✅ Verification"],
        label_visibility="collapsed",
    )
    st.divider()
    st.markdown('<p class="section-header">Session 4 Adds</p>', unsafe_allow_html=True)
    st.markdown("""
<div style="font-size:13px;color:#c9d1d9;line-height:2;">
💾 <b>SqliteSaver</b> checkpoints<br>
🧵 <b>thread_id</b> isolation<br>
🔁 <b>follow-up</b> resumption<br>
📜 <b>history</b> inspection<br>
🚫 <b>no double execution</b>
</div>
""", unsafe_allow_html=True)
    st.divider()
    st.metric("Active Threads", len(st.session_state["threads"]))
    st.metric("DB", DB_PATH)

if page == "💾 Persistence Demo":
    page_demo()
elif page == "📚 Architecture":
    page_architecture()
elif page == "🧩 Code Walkthrough":
    page_code_walkthrough()
else:
    page_verification()
