"""
Enterprise AI Support Platform — Session 8.2: Context Management & Summarization
Streamlit app — fully hardcoded, no LLM calls required.

Pages:
  Lesson Brief        — objectives, hook, and production framing
  Economics Lab       — context cliff and token-cost simulation
  Summarization Demo  — maintenance node, summary field, recent-window policy
  Architecture        — reducers, routing, graph topology, production gotchas
  Tasks & Verification — router tests and token-reduction benchmark
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

import streamlit as st


st.set_page_config(
    page_title="Session 8.2 — Context Management",
    page_icon="🧠",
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
.badge-context { background:#231d0d; color:#d29922; border:1px solid #d29922; }
.badge-summary { background:#0d2137; color:#58a6ff; border:1px solid #58a6ff; }
.badge-window  { background:#2b1e0d; color:#e3b341; border:1px solid #e3b341; }
.badge-reducer { background:#1c1033; color:#a371f7; border:1px solid #a371f7; }
.badge-route   { background:#0d2b1e; color:#3fb950; border:1px solid #3fb950; }
.badge-risk    { background:#2b0d0d; color:#f85149; border:1px solid #f85149; }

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


SUMMARIZATION_THRESHOLD = 8
KEEP_RECENT_N = 4
MAX_ITERATIONS = 10
TOKENS_PER_MESSAGE = 200


@dataclass
class DemoMessage:
    role: str
    content: str
    id: str


@dataclass
class RemoveMessage:
    id: str


SAMPLE_TURNS = [
    ("Hi, I am C001. I have a billing issue.", "Hello. I can help. Let me look up your account."),
    ("I was double-charged: INV-2024-991 and INV-2024-992, $312.50 total.", "I can see the double-charge of $312.50 on your Enterprise account."),
    ("What is the refund process?", "Refunds are processed within 3-5 business days after filing."),
    ("Has a refund been filed for my account?", "No refund has been filed yet. I can initiate one now."),
    ("Please go ahead.", "I have filed refund request REF-2024-0315 for $312.50."),
    ("What plan am I on?", "You are on the Enterprise plan, active since June 2022."),
    ("Any notes on my account?", "Your account is in good standing aside from the resolved overcharge."),
    ("What was the refund request number again?", "Your refund request number is REF-2024-0315."),
]

STRESS_TURNS = [
    "Hello, I am customer C001 and I have a billing issue.",
    "I was double-charged on invoices INV-2024-991 and INV-2024-992.",
    "The total overcharge is $312.50 according to my records.",
    "This happened in late March 2024.",
    "Can you look up my account to confirm the overcharge?",
    "What is the refund process for a double-charge?",
    "How long will the refund take to process?",
    "Has any refund been filed for my account?",
    "I have not received any confirmation email yet.",
    "My email on file should be priya.sharma@example.com.",
    "Can you confirm my current plan type?",
    "Are there any open tickets on my account?",
    "What is the escalation path if the refund does not arrive?",
    "Can I get a written summary of what was discussed?",
    "When was the overcharge first identified on my account?",
    "What exactly was the amount on invoice INV-2024-991?",
    "And the amount on INV-2024-992?",
    "Has anything changed on my account since we started talking?",
    "I appreciate your help. Please confirm the next steps.",
    "Thank you. I will wait for the refund confirmation email.",
]


def estimate_tokens(text: str) -> int:
    return max(1, len(str(text)) // 4)


def measure_context_tokens(messages: list[DemoMessage], system_summary: str = "") -> int:
    total = estimate_tokens(system_summary) if system_summary else 0
    for message in messages:
        total += estimate_tokens(message.content)
    return total


def summarize_messages(messages_to_compress: list[DemoMessage], existing_summary: str = "") -> str:
    text = "\n".join(message.content for message in messages_to_compress)
    facts = []
    preserve_markers = [
        "C001",
        "INV-2024-991",
        "INV-2024-992",
        "$312.50",
        "March 2024",
        "priya.sharma@example.com",
        "Enterprise",
        "REF-2024-0315",
    ]
    for marker in preserve_markers:
        if marker in text or marker in existing_summary:
            facts.append(marker)

    fact_sentence = ", ".join(facts) if facts else "no critical identifiers yet"
    issue = "Customer is discussing a long-running support conversation."
    if "double-charged" in text or "$312.50" in text or "double-charge" in existing_summary:
        issue = "Customer C001 reported a double-charge across invoices INV-2024-991 and INV-2024-992 totaling $312.50 in March 2024."
    if "REF-2024-0315" in text or "REF-2024-0315" in existing_summary:
        issue += " Refund request REF-2024-0315 was filed."
    if "priya.sharma@example.com" in text or "priya.sharma@example.com" in existing_summary:
        issue += " Email on file is priya.sharma@example.com."
    if "Enterprise" in text or "Enterprise" in existing_summary:
        issue += " Plan type is Enterprise."

    return f"{issue} Preserved exact facts: {fact_sentence}. Continue to answer follow-ups using this summary plus the recent verbatim turns."


def apply_summarization(messages: list[DemoMessage], system_summary: str) -> tuple[list[DemoMessage], str, list[DemoMessage]]:
    if len(messages) <= SUMMARIZATION_THRESHOLD:
        return messages, system_summary, []
    keep_n = KEEP_RECENT_N
    while keep_n <= len(messages) and messages[-keep_n].role != "human":
        keep_n += 1
    if keep_n > len(messages):
        keep_n = KEEP_RECENT_N
    to_compress = messages[:-keep_n]
    to_keep = messages[-keep_n:]
    new_summary = summarize_messages(to_compress, system_summary)
    return to_keep, new_summary, to_compress


def simulate_stress_test(turn_limit: int = 20) -> list[dict]:
    messages: list[DemoMessage] = []
    system_summary = ""
    rows = []
    for index, user_text in enumerate(STRESS_TURNS[:turn_limit], 1):
        messages.append(DemoMessage("human", user_text, f"u-{index}"))
        response = deterministic_agent_response(user_text, system_summary)
        messages.append(DemoMessage("ai", response, f"a-{index}"))
        before_count = len(messages)
        messages, system_summary, compressed = apply_summarization(messages, system_summary)
        rows.append({
            "turn": index,
            "user": user_text,
            "response": response,
            "before_count": before_count,
            "after_count": len(messages),
            "compressed_count": len(compressed),
            "summary_active": bool(system_summary),
            "summary": system_summary,
            "tokens": measure_context_tokens(messages, system_summary),
        })
    return rows


def deterministic_agent_response(user_text: str, system_summary: str = "") -> str:
    lower = user_text.lower()
    context = user_text + " " + system_summary
    if "invoice" in lower and "991" in lower and "amount" in lower:
        if "$312.50" in context:
            return "The preserved case summary says the total double-charge across INV-2024-991 and INV-2024-992 was $312.50."
        return "I do not have the exact amount in the recent window."
    if "refund request number" in lower:
        return "Your refund request number is REF-2024-0315."
    if "plan" in lower:
        return "You are on the Enterprise plan."
    if "email" in lower:
        return "The email on file is priya.sharma@example.com."
    if "double" in lower or "overcharge" in lower:
        return "I have preserved the double-charge details and will use them for future follow-ups."
    if "refund" in lower:
        return "Refunds are typically processed within 3-5 business days after filing."
    return "I have added this turn to the conversation state."


def deduplicate_messages(existing: list[DemoMessage], new: list[DemoMessage | RemoveMessage] | DemoMessage | RemoveMessage) -> list[DemoMessage]:
    if isinstance(new, (DemoMessage, RemoveMessage)):
        new = [new]
    if not new:
        return existing
    remove_ids = {message.id for message in new if isinstance(message, RemoveMessage) and message.id}
    merged = [message for message in existing if message.id not in remove_ids]
    existing_ids = {message.id for message in merged if message.id}
    for message in new:
        if not isinstance(message, DemoMessage):
            continue
        if message.id and message.id in existing_ids:
            continue
        merged.append(message)
        if message.id:
            existing_ids.add(message.id)
    return merged


def custom_message_reducer(existing: list[DemoMessage], new: list[DemoMessage] | DemoMessage) -> list[DemoMessage]:
    return deduplicate_messages(existing, new)


def router_node(state: dict) -> Literal["human_agent", "bot_response", "billing_specialist"]:
    raw_intent = state.get("user_intent") or ""
    intent = raw_intent.strip().lower() if isinstance(raw_intent, str) else ""

    if state.get("iteration_count", 0) >= MAX_ITERATIONS:
        return "human_agent"
    if intent == "escalate":
        return "human_agent"
    if intent in {"billing", "refund"}:
        return "billing_specialist"
    return "bot_response"


def router_test_cases() -> list[dict]:
    base = {
        "messages": [],
        "system_summary": "",
        "iteration_count": 0,
        "thread_id": "test",
        "user_intent": "",
        "final_response": "",
    }
    cases = [
        ({"user_intent": "escalate"}, "human_agent"),
        ({"user_intent": "billing"}, "billing_specialist"),
        ({"user_intent": "refund"}, "billing_specialist"),
        ({"user_intent": "technical"}, "bot_response"),
        ({"user_intent": "general"}, "bot_response"),
        ({"user_intent": "BILLING"}, "billing_specialist"),
        ({"user_intent": None}, "bot_response"),
        ({"user_intent": ""}, "bot_response"),
        ({}, "bot_response"),
        ({"user_intent": "billing", "iteration_count": MAX_ITERATIONS}, "human_agent"),
    ]
    results = []
    for override, expected in cases:
        state = {**base, **override}
        got = router_node(state)
        results.append({
            "intent": repr(override.get("user_intent")),
            "iteration": state["iteration_count"],
            "expected": expected,
            "got": got,
            "pass": got == expected,
        })
    return results


def benchmark_token_reduction(sample_turns: list[tuple[str, str]]) -> dict:
    unmanaged_msgs: list[DemoMessage] = []
    managed_msgs: list[DemoMessage] = []
    managed_summary = ""
    unmanaged_counts = []
    managed_counts = []

    for index, (user_msg, agent_resp) in enumerate(sample_turns, 1):
        u_msg = DemoMessage("human", user_msg, f"u-bench-{index}")
        a_msg = DemoMessage("ai", agent_resp, f"a-bench-{index}")

        unmanaged_msgs.extend([u_msg, a_msg])
        managed_msgs.extend([u_msg, a_msg])

        unmanaged_counts.append(measure_context_tokens(unmanaged_msgs, ""))

        if len(managed_msgs) > SUMMARIZATION_THRESHOLD:
            to_compress = managed_msgs[:-KEEP_RECENT_N]
            managed_msgs = managed_msgs[-KEEP_RECENT_N:]
            managed_summary = summarize_messages(to_compress, managed_summary)

        managed_counts.append(measure_context_tokens(managed_msgs, managed_summary))

    total_unmanaged = sum(unmanaged_counts)
    total_managed = sum(managed_counts)
    reduction = round((1 - total_managed / max(total_unmanaged, 1)) * 100, 1)
    return {
        "rows": [
            {
                "turn": index,
                "unmanaged": unmanaged,
                "managed": managed,
                "savings": round((1 - managed / max(unmanaged, 1)) * 100, 1),
            }
            for index, (unmanaged, managed) in enumerate(zip(unmanaged_counts, managed_counts), 1)
        ],
        "total_unmanaged": total_unmanaged,
        "total_managed": total_managed,
        "reduction_percent": reduction,
    }


def page_lesson_brief() -> None:
    st.markdown("## Session 8.2: Context Management & Summarization")
    st.markdown("### Optimizing Memory, Cost, and Reasoning via Controlled Context")
    st.markdown(
        "Session 8.1 solved the **no memory** problem with persistence. "
        "This session solves the opposite failure: **too much memory**. "
        "A persistent agent that appends every user message, tool call, and agent response will eventually become expensive, noisy, and unreliable."
    )

    st.markdown(
        '<div class="callout callout-red"><strong>The hook:</strong> persistence makes every old turn survive. Without context management, every old turn is also passed back to Gemini on every future call. Cost rises, attention dilutes, and long conversations fail silently before they fail loudly.</div>',
        unsafe_allow_html=True,
    )

    st.markdown("### Course Objectives")
    objectives = [
        "Explain why large context windows are not a production memory strategy.",
        "Calculate the cost multiplier of a multi-step ReAct loop with no context management.",
        "Compare Sliding Window pruning with Summarization and identify where each is safe.",
        "Architect a dedicated LangGraph `summarization_node` using separation of concerns.",
        "Write a custom reducer that controls how `messages` evolves across node returns.",
        "Validate the optimized support agent with a 20-turn stress test and fact-recall check.",
    ]
    for item in objectives:
        st.markdown(f"- {item}")

    st.markdown("### The Production Failure")
    c1, c2, c3 = st.columns(3)
    c1.markdown('<div class="card"><span class="badge badge-context">Turn 10</span><br><strong>~30 messages</strong><br><span class="mono">manageable but already growing</span></div>', unsafe_allow_html=True)
    c2.markdown('<div class="card"><span class="badge badge-window">Turn 50</span><br><strong>~150 messages</strong><br><span class="mono">50k-60k tokens per call in realistic loops</span></div>', unsafe_allow_html=True)
    c3.markdown('<div class="card"><span class="badge badge-risk">Turn 100</span><br><strong>context cliff</strong><br><span class="mono">cost, quality, and overflow risk compound</span></div>', unsafe_allow_html=True)

    st.markdown("### Three-Layer Context Policy")
    st.dataframe([
        {"Layer": "1. Preserve verbatim", "What stays": "Recent 3-5 turns", "Why": "Exact wording may still matter."},
        {"Layer": "2. Compress semantically", "What stays": "Older facts, decisions, commitments", "Why": "Meaning matters, exact phrasing usually does not."},
        {"Layer": "3. Discard noise", "What stays": "Nothing", "Why": "Greetings, acknowledgements, and repeated filler are cost and attention competitors."},
    ], use_container_width=True, hide_index=True)

    st.markdown("### Whiteboard Math")
    st.code("""\
50 turns * 3 messages per turn = 150 messages
150 messages * 200 tokens/message = 30,000 raw tokens

With intermediate ReAct steps and accumulated tool output:
single call at Turn 50 can reach ~50,000-60,000 tokens

Turn 1 call:   ~600 tokens
Turn 50 call:  ~30,000+ tokens
Cost index:    ~50x to 100x depending on tool output
""", language="text")

    st.markdown(
        '<div class="callout callout-green"><strong>Core insight:</strong> context management is not an optimization added after the agent works. It is an architectural prerequisite for an agent that remains correct, reliable, and economically viable as conversations grow.</div>',
        unsafe_allow_html=True,
    )


def page_economics() -> None:
    st.markdown("## Context Window Cliff & Unit Economics")
    st.markdown(
        "Session 8.1 solved the **no memory** problem. Session 8.2 solves the **too much memory** problem: "
        "persistent agents pass every old message back to the model unless we actively manage context."
    )

    turns = st.slider("Conversation turns", min_value=1, max_value=100, value=50, step=1)
    messages_per_turn = st.slider("Messages per turn", min_value=2, max_value=5, value=3, step=1)
    tokens_per_message = st.slider("Approx. tokens per message", min_value=50, max_value=500, value=TOKENS_PER_MESSAGE, step=25)

    unmanaged_messages = turns * messages_per_turn
    unmanaged_tokens = unmanaged_messages * tokens_per_message
    managed_tokens = 4000 if turns >= 10 else max(600, unmanaged_tokens)
    cost_index = unmanaged_tokens / 600
    reduction = round((1 - managed_tokens / max(unmanaged_tokens, 1)) * 100, 1)

    cols = st.columns(4)
    cols[0].metric("Messages In State", f"{unmanaged_messages:,}")
    cols[1].metric("Tokens / Call", f"{unmanaged_tokens:,}")
    cols[2].metric("Cost Index", f"{cost_index:.1f}x")
    cols[3].metric("Managed Savings", f"{max(reduction, 0):.1f}%")

    st.markdown(
        '<div class="callout callout-red"><strong>Production lesson:</strong> the one-million-token context window is a capability ceiling, not an operating target. Every extra token is both a cost center and an attention competitor.</div>',
        unsafe_allow_html=True,
    )

    st.markdown("### Cost Curve")
    rows = []
    for turn in [1, 5, 10, 20, 50, 100]:
        messages = turn * 2
        tokens = messages * 300
        managed = 4000 if turn >= 20 else tokens
        rows.append({
            "Turns": turn,
            "Messages in State": messages,
            "Unmanaged Tokens / Call": tokens,
            "Cost Index vs Turn 1": f"{tokens / 600:.0f}x",
            "Managed Tokens / Call": managed,
        })
    st.dataframe(rows, use_container_width=True, hide_index=True)

    st.markdown("### Attention Dilution")
    c1, c2, c3 = st.columns(3)
    c1.markdown('<div class="card"><span class="badge badge-context">N = 10</span><br><strong>~0.10</strong><br><span class="mono">average attention weight per token</span></div>', unsafe_allow_html=True)
    c2.markdown('<div class="card"><span class="badge badge-context">N = 100</span><br><strong>~0.01</strong><br><span class="mono">critical facts now compete with 99 distractors</span></div>', unsafe_allow_html=True)
    c3.markdown('<div class="card"><span class="badge badge-risk">N = 10,000</span><br><strong>~0.0001</strong><br><span class="mono">needle-in-haystack degradation zone</span></div>', unsafe_allow_html=True)
    st.code("""\
Context: [T1] [T2] [T3] ... [T_N]  -->  Query Token
Attention budget = 1.0, distributed across all N token pairs

N = 10:      each token receives ~0.10 average attention weight
N = 100:     each token receives ~0.01 average attention weight
N = 10,000:  each token receives ~0.0001 average attention weight
""", language="text")
    st.markdown(
        '<div class="callout callout-amber"><strong>Needle in a Haystack:</strong> retrieval accuracy drops as documents get longer, especially when the relevant fact is buried near the middle. Bigger context windows do not remove this failure mode; they make the haystack larger.</div>',
        unsafe_allow_html=True,
    )

    st.markdown("### Sliding Window vs Summarization")
    comparison = [
        {"Attribute": "Implementation", "Sliding Window": "Very low: one list slice", "Summarization": "Higher: dedicated node + prompt"},
        {"Attribute": "Older facts", "Sliding Window": "Permanently lost", "Summarization": "Compressed into system_summary"},
        {"Attribute": "Cost impact", "Sliding Window": "Immediate and maximum", "Summarization": "Significant but bounded"},
        {"Attribute": "Latency impact", "Sliding Window": "Zero extra calls", "Summarization": "Extra call per compression cycle"},
        {"Attribute": "Silent failure risk", "Sliding Window": "High: confident answers from truncated context", "Summarization": "Lower: summary can be inspected and tested"},
        {"Attribute": "Appropriate for", "Sliding Window": "FAQ bots, stateless Q&A", "Summarization": "Support, compliance, medical, legal"},
        {"Attribute": "Dangerous for", "Sliding Window": "Any stateful multi-turn workflow", "Summarization": "Strict sub-200ms real-time paths"},
    ]
    st.dataframe(comparison, use_container_width=True, hide_index=True)
    st.markdown(
        '<div class="callout callout-blue"><strong>Architect responsibility:</strong> choose what is preserved verbatim, what is semantically compressed, and what is discarded. That policy is product and domain logic, not something to leave implicit inside the model.</div>',
        unsafe_allow_html=True,
    )


def page_summarization_demo() -> None:
    st.markdown("## Summarization Node Demo")
    st.markdown(
        "This simulation keeps the last `KEEP_RECENT_N` messages verbatim and compresses older turns into `system_summary`. "
        "It mirrors the Session 5 production architecture without making any LLM calls."
    )

    turn_limit = st.slider("Stress test turns", min_value=4, max_value=20, value=16, step=1)
    rows = simulate_stress_test(turn_limit)
    latest = rows[-1]

    cols = st.columns(4)
    cols[0].metric("Threshold", SUMMARIZATION_THRESHOLD)
    cols[1].metric("Keep Recent", KEEP_RECENT_N)
    cols[2].metric("Messages Now", latest["after_count"])
    cols[3].metric("Tokens Now", latest["tokens"])

    if latest["summary_active"]:
        st.markdown(
            f'<div class="callout callout-green"><strong>system_summary active:</strong><br>{latest["summary"]}</div>',
            unsafe_allow_html=True,
        )
    else:
        st.info("Summary has not triggered yet. Increase the turn count past the threshold.")

    st.markdown("### Turn Trace")
    for row in rows:
        badge = "summary" if row["compressed_count"] else "context"
        compressed = f" · emitted {row['compressed_count']} RemoveMessage ops" if row["compressed_count"] else ""
        st.markdown(
            f'<div class="card"><span class="badge badge-{badge}">Turn {row["turn"]:02d}</span> '
            f'<span class="mono">before={row["before_count"]} · after={row["after_count"]} · tokens={row["tokens"]}{compressed}</span><br>'
            f'<strong>User:</strong> {row["user"]}<br><span style="color:#8b949e;"><strong>Agent:</strong> {row["response"]}</span></div>',
            unsafe_allow_html=True,
        )

    st.markdown("### Quality Check")
    quality = deterministic_agent_response("What exactly was the amount on invoice INV-2024-991?", latest["summary"])
    st.markdown(
        f'<div class="callout callout-blue"><strong>Turn-16 recall test:</strong><br>{quality}</div>',
        unsafe_allow_html=True,
    )
    st.markdown("### What the Real Repo Does")
    st.code("""\
if len(messages) > SUMMARY_THRESHOLD:
    # summarization_node runs
    summary = llm.invoke([SystemMessage(content=SUMMARIZATION_PROMPT), *safe_messages])

    # keep last 4+ messages, but start on a HumanMessage boundary
    messages_to_remove = messages[:keep_from]
    remove_ops = [RemoveMessage(id=m.id) for m in messages_to_remove if m.id]

    return {
        "system_summary": summary[:1500],
        "messages": remove_ops,
    }
""", language="python")
    st.markdown("### Production Summarization Prompt")
    st.code("""\
SYSTEM: You are a precise conversation summarizer for a customer support system.

PRESERVE (with exact values if mentioned):
- Customer account IDs, transaction IDs, invoice numbers, order numbers
- Specific error amounts, dates, product names, plan types
- Any commitments, promises, or resolutions agreed upon
- The customer's stated issue and current emotional state

COMPRESS (do not preserve verbatim):
- Greetings, acknowledgements, filler phrases
- Repeated restatements of the same fact
- Procedural back-and-forth

OUTPUT: A single paragraph of maximum 5 sentences. No preamble. No labels.
""", language="text")
    st.markdown(
        '<div class="callout callout-amber"><strong>Quality metric:</strong> Turn 16 asks for the amount mentioned at Turn 3. If the summary preserved <code>$312.50</code>, the agent can answer correctly after the original turn has been compressed.</div>',
        unsafe_allow_html=True,
    )


def page_architecture() -> None:
    st.markdown("## Context Management Architecture")
    st.markdown("The new component is a **maintenance node**: it manages memory without changing the agent node's core reasoning responsibility.")

    tabs = st.tabs(["① Separation", "② Graph", "③ Reducer + RemoveMessage", "④ Summarization Node", "⑤ API/UI", "⑥ Gotchas"])

    with tabs[0]:
        st.markdown("### Why a Dedicated Maintenance Node?")
        st.markdown(
            "Putting summarization inside `agent_node` gives one node two jobs: reasoning and memory maintenance. "
            "That makes failures hard to debug. A standalone `summarization_node` has a narrow contract: compress old messages, update `system_summary`, trim the message list, and return."
        )
        st.dataframe([
            {"Component": "agent_node", "Role": "Primary reasoning engine", "Analogy": "Detective deciding next steps"},
            {"Component": "summarization_node", "Role": "Memory maintenance", "Analogy": "Court reporter condensing testimony"},
            {"Component": "tool_node", "Role": "Executes requested Python tools", "Analogy": "Field operative"},
            {"Component": "routing function", "Role": "Pure state-based next-node decision", "Analogy": "Triage nurse"},
            {"Component": "system_summary", "Role": "Compressed historical context", "Analogy": "Case file briefing memo"},
            {"Component": "messages", "Role": "Recent verbatim history", "Analogy": "Last pages of active notes"},
            {"Component": "SqliteSaver", "Role": "Cross-session persistence", "Analogy": "Fireproof filing cabinet"},
        ], use_container_width=True, hide_index=True)
        st.markdown(
            '<div class="callout callout-green"><strong>Separation of concerns:</strong> you can tune the summarization model, prompt, threshold, or summary length without touching the ReAct reasoning loop.</div>',
            unsafe_allow_html=True,
        )

    with tabs[1]:
        st.markdown("### Session 5 Repo Topology")
        st.code("""\
                    ┌─────────────────┐
                    │  classify_node  │
                    └────────┬────────┘
                             │ route_after_classify
              ┌──────────────┼──────────────────────┐
              │              │                      │
              ▼              ▼                      ▼
      fraud_handler   summarization_node      general_handler
              │              │ (msgs > 8)           │
              │              ▼                      │
              │         agent_node ◄────────────────┘
              │              │
              │         route_after_agent
              │         ┌────┴────┐
              │         ▼         ▼
              │    tool_node   respond_node
              │         │         │
              │         └────┬────┘
              │              │
              └──────► respond_node ──► END
""", language="text")
        st.markdown(
            '<div class="callout callout-green"><strong>Key:</strong> Session 5 checks the summary threshold immediately after classification for billing/technical tickets. Fraud and general bypass summarization and go directly to their handlers.</div>',
            unsafe_allow_html=True,
        )
        st.code("""\
def route_after_classify(state: SupportState) -> str:
    category = state.get("category", "")

    if category == "fraud":
        return "fraud_handler"
    if category == "general":
        return "general_handler"

    msg_count = len(state.get("messages", []))
    if msg_count > SUMMARY_THRESHOLD:
        return "summarization_node"

    return "agent_node"
""", language="python")

    with tabs[2]:
        st.markdown("### `deduplicate_messages` Replaces `add_messages`")
        st.code("""\
def deduplicate_messages(left: list, right: list) -> list:
    if not right:
        return left
    if not left:
        return [m for m in right if not isinstance(m, RemoveMessage)]

    remove_ids = {m.id for m in right if isinstance(m, RemoveMessage) and m.id}
    if remove_ids:
        left = [m for m in left if not (hasattr(m, "id") and m.id in remove_ids)]

    additions = [m for m in right if not isinstance(m, RemoveMessage)]
    existing_ids = {m.id for m in left if hasattr(m, "id") and m.id}
    new_msgs = [
        m for m in additions
        if not (hasattr(m, "id") and m.id in existing_ids)
    ]
    return left + new_msgs
""", language="python")
        demo_existing = [DemoMessage("human", "hello", "m1")]
        demo_new = [DemoMessage("human", "hello replay", "m1"), RemoveMessage("m1"), DemoMessage("ai", "new answer", "m2")]
        merged = deduplicate_messages(demo_existing, demo_new)
        st.markdown(
            f'<div class="callout callout-blue">Reducer demo: existing=1, incoming includes one duplicate, one RemoveMessage, and one new message. Final merged length={len(merged)}. Old message was removed and duplicate replay was skipped.</div>',
            unsafe_allow_html=True,
        )
        st.markdown("### Reducer Contract")
        st.dataframe([
            {"Reducer": "direct replacement", "Use for": "user_intent, iteration_count, final_response, system_summary"},
            {"Reducer": "operator.add", "Use for": "append-only logs such as customer_history or tool_results"},
            {"Reducer": "custom reducer", "Use for": "messages when checkpoint replay and controlled deletion matter"},
        ], use_container_width=True, hide_index=True)

    with tabs[3]:
        st.markdown("### `summarization_node` Implementation")
        st.code("""\
def summarization_node(state: SupportState) -> dict:
    messages = state.get("messages", [])

    # Only summarize HumanMessage and AIMessage with content.
    # Exclude ToolMessage and AI tool-call messages to avoid invalid Gemini sequences.
    msgs_for_summary = []
    for m in messages:
        if isinstance(m, HumanMessage) and m.content:
            msgs_for_summary.append(m)
        elif isinstance(m, AIMessage) and m.content and not getattr(m, "tool_calls", None):
            msgs_for_summary.append(m)

    response = llm.invoke([
        SystemMessage(content=SUMMARIZATION_PROMPT),
        *msgs_for_summary,
    ])
    summary = _extract_text(response.content).strip()
    summary = re.sub(r"<thinking>.*?</thinking>", "", summary, flags=re.DOTALL).strip()
    if len(summary) > 1500:
        summary = summary[:1500].rsplit(".", 1)[0] + "."

    keep_n = 4
    while keep_n <= len(messages):
        if isinstance(messages[-keep_n], HumanMessage):
            break
        keep_n += 1

    messages_to_remove = messages[:len(messages) - keep_n]
    remove_ops = [RemoveMessage(id=m.id) for m in messages_to_remove if m.id]

    return {"system_summary": summary, "messages": remove_ops}
""", language="text")
        st.markdown(
            '<div class="callout callout-amber">The repo uses RemoveMessage instead of returning a replacement list. That lets the reducer delete old messages while preserving LangGraph message merge semantics.</div>',
            unsafe_allow_html=True,
        )

    with tabs[4]:
        st.markdown("### API and UI Additions")
        st.dataframe([
            {"Surface": "POST /api/run", "Session 5 fields": "message_count, system_summary, summary_active, summary_threshold"},
            {"Surface": "POST /api/stream", "Session 5 fields": "summarization_node event, summary_fired, summary preview, msgs_before"},
            {"Surface": "GET /health", "Session 5 fields": "session=5, summary_threshold"},
            {"Surface": "UI right panel", "Session 5 fields": "Context Summary panel: INACTIVE / FIRING / ACTIVE"},
            {"Surface": "Timeline", "Session 5 fields": "Purple summarization_node row"},
            {"Surface": "State inspector", "Session 5 fields": "system_summary row"},
        ], use_container_width=True, hide_index=True)
        st.code("""\
return {
    "message_count":     len(result.get("messages", [])),
    "system_summary":    result.get("system_summary", ""),
    "summary_active":    bool(result.get("system_summary", "").strip()),
    "summary_threshold": SUMMARY_THRESHOLD,
}
""", language="python")
        st.markdown(
            '<div class="callout callout-blue">The source frontend shows a live progress bar toward 8 messages and flips the summary badge from INACTIVE to FIRING to ACTIVE.</div>',
            unsafe_allow_html=True,
        )

    with tabs[5]:
        gotchas = [
            ("Wrong invoice amount at Turn 18", "Prompt did not preserve numeric values", "Add explicit PRESERVE list and smoke tests."),
            ("Summarization call crashes the graph", "No try/except around maintenance LLM call", "Return {} on summarizer failure so the agent continues with full history."),
            ("Tool JSON pollutes the summary", "Raw ToolMessage JSON sent directly to summarizer", "Convert tool output to short natural-language facts before summarizing."),
            ("Gemini rejects summarization sequence", "ToolMessage or AI tool-call messages sent into summarizer", "Filter to HumanMessage and content-only AIMessage before summarizing."),
            ("Message count never stabilizes", "Old messages are not removed after summary", "Emit RemoveMessage objects and let deduplicate_messages apply deletions."),
            ("Duplicate messages after recovery", "Checkpoint replay appends the same message IDs", "Use deduplicate_messages with ID-based addition filtering."),
            ("User A summary appears for User B", "Thread ID collision", "Use unique user/session thread IDs."),
            ("Summary is too verbose", "LLM returns long or thinking-token output", "Strip <thinking> tags and hard-cap the summary at 1500 characters."),
            ("Turn 1 and Turn 50 differ", "system_summary changes prompt conditioning after compression", "Treat this as expected and test response quality equivalence."),
        ]
        for title, cause, fix in gotchas:
            st.markdown(
                f'<div class="card"><span class="badge badge-risk">Gotcha</span> <strong>{title}</strong><br>'
                f'<span style="color:#f85149;">Cause:</span> <span style="color:#8b949e;">{cause}</span><br>'
                f'<span style="color:#3fb950;">Fix:</span> <span style="color:#c9d1d9;">{fix}</span></div>',
                unsafe_allow_html=True,
            )


def page_tasks() -> None:
    st.markdown("## Tasks & Verification")

    tab1, tab2, tab3, tab4 = st.tabs(["Router Tests", "Token Benchmark", "Refund DAG Design", "State Evolution"])

    with tab1:
        st.markdown("### Hardened Router With Context Awareness")
        results = router_test_cases()
        passed = sum(1 for row in results if row["pass"])
        st.metric("Router Tests Passing", f"{passed} / {len(results)}")
        st.dataframe(results, use_container_width=True, hide_index=True)
        st.code("""\
def router_node(state):
    raw_intent = state.get('user_intent') or ''
    intent = raw_intent.strip().lower()
    if state.get('iteration_count', 0) >= MAX_ITERATIONS:
        return 'human_agent'
    if intent == 'escalate':
        return 'human_agent'
    if intent in {'billing', 'refund'}:
        return 'billing_specialist'
    return 'bot_response'
""", language="python")

    with tab2:
        st.markdown("### Token Reduction Benchmark")
        benchmark = benchmark_token_reduction(SAMPLE_TURNS)
        cols = st.columns(3)
        cols[0].metric("Unmanaged Total", f"{benchmark['total_unmanaged']:,}")
        cols[1].metric("Managed Total", f"{benchmark['total_managed']:,}")
        cols[2].metric("Reduction", f"{benchmark['reduction_percent']}%")
        st.dataframe(benchmark["rows"], use_container_width=True, hide_index=True)
        st.markdown(
            '<div class="callout callout-green"><strong>Target:</strong> managed context should stabilize after summarization while unmanaged context keeps growing every turn. In production, this is a unit-economics test, not just a performance benchmark.</div>',
            unsafe_allow_html=True,
        )

    with tab3:
        st.markdown("### Refund Processing Agent Design")
        st.code("""\
class RefundState(TypedDict):
    messages: Annotated[List[BaseMessage], custom_message_reducer]
    system_summary: str
    refund_eligibility: bool       # direct replacement
    customer_history: list         # operator.add
    transaction_id: str            # direct replacement
    refund_status: str             # direct replacement
    thread_id: str                 # direct replacement
    user_intent: str               # direct replacement
    iteration_count: int           # direct replacement
""", language="python")
        st.markdown(
            '<div class="callout callout-blue"><strong>DAG:</strong> classifier → eligibility_check → history_fetch → refund_calc → decision → response, with summarization checked after agent-like nodes and looping back after maintenance.</div>',
            unsafe_allow_html=True,
        )
        st.dataframe([
            {"Question": "Why threshold 8?", "Answer": "Refund workflows need more verbatim context because eligibility facts and customer-provided evidence often arrive over several turns."},
            {"Question": "What must summary preserve?", "Answer": "Customer ID, transaction ID, invoice numbers, amounts, dates, eligibility decision, promised next steps, refund request ID."},
            {"Question": "Re-evaluate eligibility?", "Answer": "Yes when new evidence arrives; route back to eligibility_check if transaction_id, date, or amount changes."},
            {"Question": "Does summary change eligibility routing?", "Answer": "No. Summary informs reasoning, but routing should depend on explicit structured state fields."},
        ], use_container_width=True, hide_index=True)

    with tab4:
        st.markdown("### State Field Evolution Trace")
        st.markdown(
            "Trace what should happen when a refund conversation crosses the summarization threshold. "
            "The important distinction: `messages` stays small, while structured fields keep their latest values and `system_summary` carries older semantic context."
        )
        st.dataframe([
            {
                "State Field": "messages",
                "Turn 1 Value": "[HumanMsg('I need a refund')]",
                "Turn 3 Value (After Summary)": "[last 4 messages verbatim]",
                "Turn 7 Value": "[last 4 messages verbatim]",
            },
            {
                "State Field": "system_summary",
                "Turn 1 Value": "''",
                "Turn 3 Value (After Summary)": "Customer C001 reported double-charge of $312.50, invoices INV-991 and INV-992, March 2024. Refund eligibility confirmed.",
                "Turn 7 Value": "Updated with turns 3-6 compressed",
            },
            {
                "State Field": "refund_eligibility",
                "Turn 1 Value": "False (not yet checked)",
                "Turn 3 Value (After Summary)": "True (set by eligibility_check_node)",
                "Turn 7 Value": "True (latest direct replacement)",
            },
            {
                "State Field": "refund_status",
                "Turn 1 Value": "''",
                "Turn 3 Value (After Summary)": "Pending",
                "Turn 7 Value": "Approved",
            },
            {
                "State Field": "transaction_id",
                "Turn 1 Value": "''",
                "Turn 3 Value (After Summary)": "INV-2024-991",
                "Turn 7 Value": "INV-2024-991 (set once, not modified)",
            },
        ], use_container_width=True, hide_index=True)
        st.markdown(
            '<div class="callout callout-blue"><strong>Teaching point:</strong> summarization does not replace structured state. It reduces conversational text while fields like <code>refund_status</code>, <code>transaction_id</code>, and <code>refund_eligibility</code> remain first-class routing inputs.</div>',
            unsafe_allow_html=True,
        )


def page_code_walkthrough() -> None:
    st.markdown("## Code Walkthrough — Session 8.2")
    st.markdown(
        "These snippets show the concrete implementation for this current context-management session. "
        "The implementation is a direct extension of the persistent agent: SQLite stays, "
        "but context is now compressed before long billing/technical threads enter `agent_node`."
    )

    tabs = st.tabs([
        "① Constants",
        "② Reducer",
        "③ Router",
        "④ Summarizer",
        "⑤ Agent Prompt",
        "⑥ Graph",
        "⑦ API/UI",
    ])

    with tabs[0]:
        st.markdown("### Session 8.2 Adds Context Constants")
        st.code("""\
# Circuit breaker from the persistent ReAct agent remains.
MAX_ITERATIONS = 10

# Teaching implementation defaults.
SUMMARIZATION_THRESHOLD = 6
KEEP_RECENT_N = 6

# Repo implementation uses the same concept with:
SUMMARY_THRESHOLD = 8
""", language="python")
        st.markdown(
            '<div class="callout callout-blue">The key idea is not the exact number. The threshold is a product and domain tuning parameter: lower for aggressive cost control, higher when recent verbatim context matters.</div>',
            unsafe_allow_html=True,
        )

    with tabs[1]:
        st.markdown("### Custom Reducer With Delete Support")
        st.code("""\
from langchain_core.messages import RemoveMessage

def deduplicate_messages(left: list, right: list) -> list:
    if not right:
        return left
    if not left:
        return [m for m in right if not isinstance(m, RemoveMessage)]

    remove_ids = {m.id for m in right if isinstance(m, RemoveMessage) and m.id}
    if remove_ids:
        left = [m for m in left if not (hasattr(m, "id") and m.id in remove_ids)]

    additions = [m for m in right if not isinstance(m, RemoveMessage)]
    existing_ids = {m.id for m in left if hasattr(m, "id") and m.id}
    new_msgs = [
        m for m in additions
        if not (hasattr(m, "id") and m.id in existing_ids)
    ]
    return left + new_msgs
""", language="python")
        st.markdown(
            '<div class="callout callout-green">This replaces <code>add_messages</code> on <code>SupportState.messages</code>. It does two jobs: apply <code>RemoveMessage</code> deletions from the summarizer, then avoid duplicate additions after checkpoint replay.</div>',
            unsafe_allow_html=True,
        )

    with tabs[2]:
        st.markdown("### `route_after_classify` Replaces the Old Category Router")
        st.code("""\
def route_after_classify(state: SupportState) -> str:
    category = state.get("category", "")

    if category == "fraud":
        return "fraud_handler"
    if category == "general":
        return "general_handler"

    msg_count = len(state.get("messages", []))
    if msg_count > SUMMARY_THRESHOLD:
        return "summarization_node"

    return "agent_node"
""", language="python")
        st.markdown(
            '<div class="callout callout-amber">Only billing and technical paths need the long-context agent loop. Fraud and general still route directly, saving a summarization check and avoiding unnecessary latency.</div>',
            unsafe_allow_html=True,
        )

    with tabs[3]:
        st.markdown("### Summarization Node: Filter, Summarize, Remove")
        st.code("""\
def summarization_node(state: SupportState) -> dict:
    messages = state.get("messages", [])

    msgs_for_summary = []
    for m in messages:
        if isinstance(m, HumanMessage) and m.content:
            msgs_for_summary.append(m)
        elif isinstance(m, AIMessage) and m.content and not getattr(m, "tool_calls", None):
            msgs_for_summary.append(m)

    response = llm.invoke([SystemMessage(content=SUMMARIZATION_PROMPT), *msgs_for_summary])
    summary = _extract_text(response.content).strip()
    summary = re.sub(r"<thinking>.*?</thinking>", "", summary, flags=re.DOTALL).strip()
    if len(summary) > 1500:
        summary = summary[:1500].rsplit(".", 1)[0] + "."

    keep_n = 4
    while keep_n <= len(messages):
        if isinstance(messages[-keep_n], HumanMessage):
            break
        keep_n += 1

    messages_to_remove = messages[:len(messages) - keep_n]
    remove_ops = [RemoveMessage(id=m.id) for m in messages_to_remove if m.id]

    return {"system_summary": summary, "messages": remove_ops}
""", language="python")
        st.markdown(
            '<div class="callout callout-blue">The HumanMessage-boundary loop matters: it prevents the next LLM call from starting with an orphaned AI tool-call message.</div>',
            unsafe_allow_html=True,
        )

    with tabs[4]:
        st.markdown("### `agent_node` Reads `system_summary` Instead of Trimming Messages")
        st.code("""\
summary = state.get("system_summary", "")
if summary:
    context = (
        f"PRIOR CONTEXT SUMMARY:\\n{summary}"
        f"\\n\\n{AGENT_SYSTEM_PROMPT}"
    )
else:
    context = AGENT_SYSTEM_PROMPT

messages_to_send = [
    SystemMessage(content=context),
    *state.get("messages", []),
]
response = llm_with_tools.invoke(messages_to_send)
""", language="python")
        st.markdown(
            '<div class="callout callout-green">Session 5 retires the naive sliding-window trim from Session 3. The agent receives a compressed prior summary plus the recent verbatim messages.</div>',
            unsafe_allow_html=True,
        )

    with tabs[5]:
        st.markdown("### Graph Assembly Adds One Node and One Edge")
        st.code("""\
builder.add_node("summarization_node", summarization_node)

builder.add_conditional_edges(
    "classify_node",
    route_after_classify,
    {
        "summarization_node": "summarization_node",
        "agent_node": "agent_node",
        "fraud_handler": "fraud_handler",
        "general_handler": "general_handler",
    },
)

builder.add_edge("summarization_node", "agent_node")
graph = builder.compile(checkpointer=checkpointer)
""", language="python")
        st.markdown(
            '<div class="callout callout-blue">The checkpointer from Session 4 automatically persists <code>system_summary</code> and the trimmed message list. No special database code is needed.</div>',
            unsafe_allow_html=True,
        )

    with tabs[6]:
        st.markdown("### API and UI Surface Area")
        st.code("""\
# /api/run response
{
    "message_count": len(result.get("messages", [])),
    "system_summary": result.get("system_summary", ""),
    "summary_active": bool(result.get("system_summary", "").strip()),
    "summary_threshold": SUMMARY_THRESHOLD,
}

# /api/stream summarization event
if node_name == "summarization_node":
    payload["summary_fired"] = True
    payload["summary"] = snapshot.get("system_summary", "")[:120]
    payload["msgs_before"] = len(snapshot.get("messages", []))
""", language="python")
        st.markdown(
            '<div class="callout callout-amber">The frontend adds a Context Summary panel, a progress bar toward 8 messages, a purple timeline row for <code>summarization_node</code>, and a <code>system_summary</code> row in the state inspector.</div>',
            unsafe_allow_html=True,
        )


with st.sidebar:
    st.markdown("## 🧠 Session 8.2")
    st.markdown("**Context Management & Summarization**")
    st.divider()
    page = st.radio(
        "Navigate",
        ["🎯 Lesson Brief", "📉 Economics Lab", "🧠 Summarization Demo", "📚 Architecture", "🧩 Code Walkthrough", "✅ Tasks & Verification"],
        label_visibility="collapsed",
    )
    st.divider()
    st.markdown('<p class="section-header">Session 8.2 Adds</p>', unsafe_allow_html=True)
    st.markdown("""
<div style="font-size:13px;color:#c9d1d9;line-height:2;">
📉 <b>Context cost math</b><br>
🧠 <b>system_summary</b> field<br>
🧹 <b>RemoveMessage</b> trimming<br>
🧬 <b>deduplicate_messages</b><br>
🔁 <b>summarization_node</b><br>
✅ <b>20-turn stress test</b>
</div>
""", unsafe_allow_html=True)
    st.divider()
    st.metric("Threshold", SUMMARIZATION_THRESHOLD)
    st.metric("Keep Recent", KEEP_RECENT_N)

if page == "🎯 Lesson Brief":
    page_lesson_brief()
elif page == "📉 Economics Lab":
    page_economics()
elif page == "🧠 Summarization Demo":
    page_summarization_demo()
elif page == "📚 Architecture":
    page_architecture()
elif page == "🧩 Code Walkthrough":
    page_code_walkthrough()
else:
    page_tasks()
