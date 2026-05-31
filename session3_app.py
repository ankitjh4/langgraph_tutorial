"""
Enterprise AI Support Platform — Session 3: The ReAct Architecture
Streamlit app — fully hardcoded, no LLM calls required.

Pages:
  🔁 ReAct Demo   — 5 scenarios showing the Thought→Action→Observation loop
  📚 Theory       — 9 annotated tabs from the Session 7.3 instructor guide
"""

from __future__ import annotations
import streamlit as st

# ─────────────────────────────────────────────────────────────────────────────
# PAGE CONFIG
# ─────────────────────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="Session 3 — ReAct Architecture",
    page_icon="🔁",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
[data-testid="stAppViewContainer"] { background: #0d1117; }
[data-testid="stSidebar"] { background: #161b22; }
.block-container { padding-top: 1.5rem !important; }

/* Phase badges */
.phase-badge {
    display: inline-block;
    padding: 3px 10px;
    border-radius: 4px;
    font-size: 11px;
    font-weight: 800;
    text-transform: uppercase;
    letter-spacing: 1px;
    font-family: monospace;
}
.phase-classify  { background:#2b1e0d; color:#e3b341; border:1px solid #e3b341; }
.phase-thought   { background:#0d2137; color:#58a6ff; border:1px solid #58a6ff; }
.phase-action    { background:#0d2b1e; color:#3fb950; border:1px solid #3fb950; }
.phase-observe   { background:#231d0d; color:#d29922; border:1px solid #d29922; }
.phase-answer    { background:#1c1033; color:#a371f7; border:1px solid #a371f7; }
.phase-breaker   { background:#2b0d0d; color:#f85149; border:1px solid #f85149; }
.phase-duplicate { background:#2b0d0d; color:#f85149; border:1px solid #f85149; }
.phase-escalate  { background:#2b0d0d; color:#ff7b72; border:1px solid #ff7b72; }

/* Step card */
.step-card {
    background: #161b22;
    border: 1px solid #30363d;
    border-radius: 8px;
    padding: 12px 16px;
    margin: 6px 0;
}
.step-card-breaker { border-left: 3px solid #f85149 !important; }
.step-card-thought { border-left: 3px solid #58a6ff; }
.step-card-action  { border-left: 3px solid #3fb950; }
.step-card-observe { border-left: 3px solid #d29922; }
.step-card-answer  { border-left: 3px solid #a371f7; }
.step-card-classify{ border-left: 3px solid #e3b341; }

/* Iteration counter */
.iter-pill {
    display: inline-block;
    background: #21262d;
    border: 1px solid #30363d;
    border-radius: 12px;
    padding: 2px 10px;
    font-size: 11px;
    color: #8b949e;
    margin-left: 8px;
    font-family: monospace;
}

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
.section-header { font-size:11px; font-weight:700; text-transform:uppercase; letter-spacing:1.5px; color:#8b949e; margin:16px 0 8px 0; }
</style>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
# HARDCODED SCENARIOS (zero LLM calls)
# ─────────────────────────────────────────────────────────────────────────────

SCENARIOS = {
    "1 — Billing: Past Due Check (2 iterations)": {
        "ticket": "My account C-1002 shows past due. Check it.",
        "description": "Normal 2-iteration ReAct loop. Agent classifies → thinks → calls CRM tool → observes data → writes final answer.",
        "max_iterations": 5,
        "steps": [
            {
                "node": "classify_node", "phase": "CLASSIFY", "iteration": 0,
                "content": 'Gemini reads the ticket → classifies as **billing**',
                "state": {"category": "billing", "iteration_count": 0},
            },
            {
                "node": "agent_node", "phase": "THOUGHT", "iteration": 1,
                "content": "The user is asking about billing for account C-1002. I need to retrieve their account data from the CRM before I can give an accurate answer. I should call `get_customer_details` with `customer_id='C-1002'`.",
                "state": {"iteration_count": 1},
            },
            {
                "node": "agent_node", "phase": "ACTION", "iteration": 1,
                "content": "Calling tool...",
                "tool_name": "get_customer_details",
                "tool_args": {"customer_id": "C-1002"},
                "state": {"iteration_count": 1},
            },
            {
                "node": "tool_node", "phase": "OBSERVE", "iteration": 1,
                "content": "Tool returned CRM data",
                "tool_name": "get_customer_details",
                "tool_result": {
                    "name": "Arjun Mehta",
                    "billing_status": "Past Due",
                    "subscription_tier": "Pro",
                    "last_payment_date": "2026-03-01",
                    "last_payment_amount": 499.00,
                    "outstanding_balance": 998.00,
                    "recent_transactions": [
                        {"date": "2026-03-01", "description": "Pro Plan — March", "amount": 499.00, "status": "paid"},
                        {"date": "2026-04-01", "description": "Pro Plan — April", "amount": 499.00, "status": "missed"},
                        {"date": "2026-05-01", "description": "Pro Plan — May",   "amount": 499.00, "status": "missed"},
                    ]
                },
                "state": {"iteration_count": 1},
            },
            {
                "node": "agent_node", "phase": "FINAL ANSWER", "iteration": 2,
                "content": "I've reviewed account C-1002 for Arjun Mehta. The account is currently **Past Due** with an outstanding balance of **$998.00**. Two consecutive payments were missed — April and May 2026. To restore your account, please visit your billing portal and settle the outstanding balance. Failed payments retry automatically for 3 days — you can also update your payment method under Billing > Payment Methods.",
                "state": {"iteration_count": 2},
            },
        ]
    },

    "2 — Technical: API 401 Error (2 iterations)": {
        "ticket": "Getting 401 auth errors on every API call after SDK v3 update.",
        "description": "Technical issue. Agent searches the knowledge base and generates a grounded answer — no CRM needed.",
        "max_iterations": 5,
        "steps": [
            {
                "node": "classify_node", "phase": "CLASSIFY", "iteration": 0,
                "content": "Gemini reads the ticket → classifies as **technical**",
                "state": {"category": "technical", "iteration_count": 0},
            },
            {
                "node": "agent_node", "phase": "THOUGHT", "iteration": 1,
                "content": "This is a technical issue about API authentication failures after an SDK update. Before responding I should search the knowledge base for relevant troubleshooting steps. I'll search with 'API 401 error SDK' as keywords.",
                "state": {"iteration_count": 1},
            },
            {
                "node": "agent_node", "phase": "ACTION", "iteration": 1,
                "content": "Calling tool...",
                "tool_name": "search_knowledge_base",
                "tool_args": {"query": "API 401 authentication error SDK update"},
                "state": {"iteration_count": 1},
            },
            {
                "node": "tool_node", "phase": "OBSERVE", "iteration": 1,
                "content": "KB search matched 2 articles",
                "tool_name": "search_knowledge_base",
                "tool_result": {
                    "matched": True,
                    "count": 2,
                    "results": [
                        "API troubleshooting: (1) Auth header must be 'Authorization: Bearer <key>' — never basic auth. (2) On 401 errors, regenerate your API key in Account > API Keys. (3) On 429 rate-limit errors, implement exponential backoff starting at 1s. (4) SDK v3+ requires client.initialize() before first call.",
                        "SDK compatibility: (1) SDK v3.x requires Node 18+ or Python 3.10+. (2) Migration from v2 to v3: replace client.get() with client.fetch(), update auth to client.initialize({apiKey}). (3) Breaking changes: callback-style API removed, promises only."
                    ]
                },
                "state": {"iteration_count": 1},
            },
            {
                "node": "agent_node", "phase": "FINAL ANSWER", "iteration": 2,
                "content": "The 401 errors after your SDK v3 update are likely caused by a missing `client.initialize()` call. Here's what to check:\n\n1. **Add initialize call** — SDK v3+ requires `client.initialize({apiKey: 'your-key'})` before the first API call\n2. **Verify auth header** — must be `Authorization: Bearer <your-key>` (not Basic auth)\n3. **Regenerate API key** — go to Account > API Keys if the key may have expired\n4. **Migration checklist** — in v3, `client.get()` is replaced with `client.fetch()` and callbacks are removed (promises only)\n\nFull migration guide: docs.nexus.io/sdk/v3-migration",
                "state": {"iteration_count": 2},
            },
        ]
    },

    "3 — Multi-Tool: Billing + Login (3 iterations)": {
        "ticket": "Account C-1003 billing looks fine but I can't log in after the update.",
        "description": "3-iteration loop requiring two different tools. Agent chains KB search → CRM lookup → synthesises final answer.",
        "max_iterations": 5,
        "steps": [
            {
                "node": "classify_node", "phase": "CLASSIFY", "iteration": 0,
                "content": "Gemini reads the ticket → classifies as **technical** (login issue takes precedence)",
                "state": {"category": "technical", "iteration_count": 0},
            },
            {
                "node": "agent_node", "phase": "THOUGHT", "iteration": 1,
                "content": "The user has two issues: a login problem after an update, and wants to confirm billing is fine. I'll tackle the login issue first by searching the knowledge base for post-update login troubleshooting.",
                "state": {"iteration_count": 1},
            },
            {
                "node": "agent_node", "phase": "ACTION", "iteration": 1,
                "content": "Calling tool...",
                "tool_name": "search_knowledge_base",
                "tool_args": {"query": "login update 2fa troubleshooting"},
                "state": {"iteration_count": 1},
            },
            {
                "node": "tool_node", "phase": "OBSERVE", "iteration": 1,
                "content": "KB search matched 2 articles",
                "tool_name": "search_knowledge_base",
                "tool_result": {
                    "matched": True,
                    "count": 2,
                    "results": [
                        "Login troubleshooting: (1) Clear browser cache and cookies. (2) MFA: use the 6-digit code within 30 seconds. (3) Password reset: login page > 'Forgot password'. (4) If locked out after 5 attempts, wait 15 minutes.",
                        "Post-update troubleshooting: (1) Clear application cache: Settings > Cache > Clear All. (2) Rollback: Admin > Versions > select previous stable version. (3) Check changelog at docs.nexus.io/changelog for breaking changes."
                    ]
                },
                "state": {"iteration_count": 1},
            },
            {
                "node": "agent_node", "phase": "THOUGHT", "iteration": 2,
                "content": "I have login and update troubleshooting steps. Now I should verify the billing claim — the user said 'billing looks fine' but I should confirm by checking their CRM record to give a complete, accurate answer.",
                "state": {"iteration_count": 2},
            },
            {
                "node": "agent_node", "phase": "ACTION", "iteration": 2,
                "content": "Calling tool...",
                "tool_name": "get_customer_details",
                "tool_args": {"customer_id": "C-1003"},
                "state": {"iteration_count": 2},
            },
            {
                "node": "tool_node", "phase": "OBSERVE", "iteration": 2,
                "content": "CRM returned account data",
                "tool_name": "get_customer_details",
                "tool_result": {
                    "name": "Kavya Nair",
                    "billing_status": "Active",
                    "subscription_tier": "Starter",
                    "last_payment_date": "2026-05-01",
                    "last_payment_amount": 99.00,
                    "outstanding_balance": 0.00,
                },
                "state": {"iteration_count": 2},
            },
            {
                "node": "agent_node", "phase": "FINAL ANSWER", "iteration": 3,
                "content": "**Billing:** Confirmed — account C-1003 (Kavya Nair, Starter Plan) is Active with no outstanding balance. Last payment of $99.00 was received on May 1, 2026. ✓\n\n**Login issue after update:**\n1. Clear browser cache: Settings > Cache > Clear All\n2. Check the changelog at docs.nexus.io/changelog for any breaking changes in the latest update\n3. If MFA is broken — use the 6-digit TOTP code within 30 seconds, or use a backup code\n4. If locked out — wait 15 minutes after 5 failed attempts, then retry\n5. Rollback option: Admin > Versions > select the previous stable version",
                "state": {"iteration_count": 3},
            },
        ]
    },

    "4 — Circuit Breaker: MAX_ITERATIONS fired": {
        "ticket": "Check account C-9999 and resolve my billing issue.",
        "description": "The agent hits MAX_ITERATIONS=3 (demo limit). Shows graceful escalation instead of a crash.",
        "max_iterations": 3,
        "steps": [
            {
                "node": "classify_node", "phase": "CLASSIFY", "iteration": 0,
                "content": "Gemini reads the ticket → classifies as **billing**",
                "state": {"category": "billing", "iteration_count": 0},
            },
            {
                "node": "agent_node", "phase": "THOUGHT", "iteration": 1,
                "content": "The user mentioned account C-9999. I need to look this up in the CRM to understand their billing situation.",
                "state": {"iteration_count": 1},
            },
            {
                "node": "agent_node", "phase": "ACTION", "iteration": 1,
                "content": "Calling tool...",
                "tool_name": "get_customer_details",
                "tool_args": {"customer_id": "C-9999"},
                "state": {"iteration_count": 1},
            },
            {
                "node": "tool_node", "phase": "OBSERVE", "iteration": 1,
                "content": "Tool returned an error",
                "tool_name": "get_customer_details",
                "tool_result": {"error": "Customer 'C-9999' not found. Please verify the ID with the customer."},
                "state": {"iteration_count": 1},
            },
            {
                "node": "agent_node", "phase": "THOUGHT", "iteration": 2,
                "content": "CRM returned an error — customer C-9999 not found. The user may have the wrong ID. Let me search the knowledge base for general billing help in case that's useful.",
                "state": {"iteration_count": 2},
            },
            {
                "node": "agent_node", "phase": "ACTION", "iteration": 2,
                "content": "Calling tool...",
                "tool_name": "search_knowledge_base",
                "tool_args": {"query": "billing account not found help"},
                "state": {"iteration_count": 2},
            },
            {
                "node": "tool_node", "phase": "OBSERVE", "iteration": 2,
                "content": "KB search returned no match",
                "tool_name": "search_knowledge_base",
                "tool_result": {"matched": False, "count": 0, "fallback": "No specific article found. General guidance: check account status, verify ID, review recent configuration changes."},
                "state": {"iteration_count": 2},
            },
            {
                "node": "agent_node", "phase": "THOUGHT", "iteration": 3,
                "content": "Both tools failed to resolve the issue. The CRM ID is invalid and KB has no match. I have no more productive actions to take.",
                "state": {"iteration_count": 3},
            },
            {
                "node": "agent_node", "phase": "CIRCUIT BREAKER", "iteration": 3,
                "content": "iteration_count (3) ≥ MAX_ITERATIONS (3) → **Circuit breaker fires**. Routing to graceful escalation instead of another tool call.",
                "state": {"iteration_count": 3, "circuit_breaker_fired": True},
            },
            {
                "node": "agent_node", "phase": "ESCALATION", "iteration": 3,
                "content": "I investigated your request thoroughly but was unable to fully resolve it automatically. The customer ID C-9999 was not found in our system, and our knowledge base did not contain a matching resolution path. **A human support specialist will review your case and contact you within 24 hours.** Reference: ESC-20260524-003. We sincerely apologise for the inconvenience.",
                "state": {"iteration_count": 3, "circuit_breaker_fired": True},
            },
        ]
    },

    "5 — Duplicate Detection: infinite loop caught": {
        "ticket": "What is the status of account C-1001?",
        "description": "Agent tries to call the same tool twice with identical arguments. The fingerprint guard catches it before execution.",
        "max_iterations": 5,
        "steps": [
            {
                "node": "classify_node", "phase": "CLASSIFY", "iteration": 0,
                "content": "Gemini reads the ticket → classifies as **billing**",
                "state": {"category": "billing", "iteration_count": 0},
            },
            {
                "node": "agent_node", "phase": "THOUGHT", "iteration": 1,
                "content": "The user wants account status for C-1001. I'll retrieve the CRM record now.",
                "state": {"iteration_count": 1},
            },
            {
                "node": "agent_node", "phase": "ACTION", "iteration": 1,
                "content": "Calling tool...",
                "tool_name": "get_customer_details",
                "tool_args": {"customer_id": "C-1001"},
                "state": {"iteration_count": 1, "fingerprints": []},
            },
            {
                "node": "tool_node", "phase": "OBSERVE", "iteration": 1,
                "content": "CRM returned account data",
                "tool_name": "get_customer_details",
                "tool_result": {
                    "name": "Priya Sharma",
                    "billing_status": "Active",
                    "subscription_tier": "Enterprise",
                    "last_payment_date": "2026-04-01",
                    "outstanding_balance": 0.00,
                },
                "state": {"iteration_count": 1, "fingerprints": ['get_customer_details::{"customer_id": "C-1001"}']},
            },
            {
                "node": "agent_node", "phase": "THOUGHT", "iteration": 2,
                "content": "I received the data. Let me verify it's up-to-date by calling get_customer_details again for C-1001...",
                "state": {"iteration_count": 2},
            },
            {
                "node": "agent_node", "phase": "ACTION", "iteration": 2,
                "content": "Attempting to call same tool again with same arguments...",
                "tool_name": "get_customer_details",
                "tool_args": {"customer_id": "C-1001"},
                "state": {"iteration_count": 2},
            },
            {
                "node": "agent_node", "phase": "DUPLICATE DETECTED", "iteration": 2,
                "content": '🔍 **Fingerprint check:** `get_customer_details::{"customer_id": "C-1001"}` **already in history!**\n\nThis exact tool call was made in iteration 1. Calling it again would return identical data and create an infinite loop. **Escalating immediately.**',
                "state": {"iteration_count": 2, "duplicate_detected": True},
            },
            {
                "node": "agent_node", "phase": "ESCALATION", "iteration": 2,
                "content": "Tool `get_customer_details` was already called with arguments `{customer_id: C-1001}`. Escalating to human support to avoid a loop. (Note: account C-1001 for Priya Sharma is Active with no outstanding balance — the retrieved data was sufficient for resolution but the reasoning loop was stuck.)",
                "state": {"iteration_count": 2, "duplicate_detected": True},
            },
        ]
    },
}

# ─────────────────────────────────────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────────────────────────────────────

PHASE_META = {
    "CLASSIFY":          ("#e3b341", "classify", "🧭"),
    "THOUGHT":           ("#58a6ff", "thought",  "💭"),
    "ACTION":            ("#3fb950", "action",   "⚡"),
    "OBSERVE":           ("#d29922", "observe",  "👁️"),
    "FINAL ANSWER":      ("#a371f7", "answer",   "✅"),
    "CIRCUIT BREAKER":   ("#f85149", "breaker",  "🔴"),
    "ESCALATION":        ("#ff7b72", "escalate", "🚨"),
    "DUPLICATE DETECTED":("#f85149", "duplicate","⚠️"),
}

def render_step(step: dict, sim_tokens: int) -> int:
    phase = step["phase"]
    color, css, icon = PHASE_META.get(phase, ("#8b949e", "thought", "•"))
    iteration = step.get("iteration", 0)
    node = step["node"]

    border_map = {
        "CLASSIFY": "classify", "THOUGHT": "thought", "ACTION": "action",
        "OBSERVE": "observe", "FINAL ANSWER": "answer",
        "CIRCUIT BREAKER": "breaker", "ESCALATION": "breaker", "DUPLICATE DETECTED": "breaker",
    }
    border_cls = border_map.get(phase, "thought")

    iter_html = f'<span class="iter-pill">iter {iteration}</span>' if iteration > 0 else ""
    node_html  = f'<span class="iter-pill">{node}</span>'

    st.markdown(
        f'<div class="step-card step-card-{border_cls}">'
        f'<div style="display:flex;align-items:center;gap:8px;margin-bottom:8px;">'
        f'<span class="phase-badge phase-{css}">{icon} {phase}</span>'
        f'{iter_html}{node_html}'
        f'</div>'
        f'<div style="color:#c9d1d9;font-size:14px;line-height:1.6;">{step["content"]}</div>'
        f'</div>',
        unsafe_allow_html=True,
    )

    if "tool_args" in step and phase == "ACTION":
        import json as _json
        st.markdown(
            f'<div style="margin:-4px 0 4px 16px;padding:8px 12px;background:#0d2137;'
            f'border-radius:4px;border-left:2px solid #3fb950;">'
            f'<code style="font-size:12px;color:#3fb950;">{step["tool_name"]}({_json.dumps(step["tool_args"])})</code>'
            f'</div>',
            unsafe_allow_html=True,
        )

    if "tool_result" in step and phase == "OBSERVE":
        st.json(step["tool_result"])

    # Simulate token accumulation
    token_inc = {"CLASSIFY": 120, "THOUGHT": 180, "ACTION": 60,
                 "OBSERVE": 280, "FINAL ANSWER": 350,
                 "CIRCUIT BREAKER": 40, "ESCALATION": 200, "DUPLICATE DETECTED": 80}
    return sim_tokens + token_inc.get(phase, 100)


# ─────────────────────────────────────────────────────────────────────────────
# SIDEBAR
# ─────────────────────────────────────────────────────────────────────────────

with st.sidebar:
    st.markdown("## 🔁 Session 3")
    st.markdown("**The ReAct Architecture**")
    st.divider()

    page = st.radio("Navigate", ["🔁 ReAct Demo", "📚 Theory"], label_visibility="collapsed")

    st.divider()
    st.markdown('<p class="section-header">Session 3 Safety Layers</p>', unsafe_allow_html=True)

    st.markdown("""
<div style="font-size:13px;color:#c9d1d9;line-height:2;">
🔴 <b>Circuit Breaker</b> — fires at MAX_ITERATIONS<br>
✂️ <b>Context Trim</b> — rolling window at threshold<br>
🔍 <b>Duplicate Detection</b> — fingerprint guard<br>
</div>
""", unsafe_allow_html=True)

    st.divider()
    st.markdown('<p class="section-header">Constants</p>', unsafe_allow_html=True)
    col_a, col_b = st.columns(2)
    col_a.metric("MAX_ITERATIONS", "5")
    col_b.metric("CONTEXT_THRESHOLD", "12")

    st.caption("Demo uses MAX_ITERATIONS=3 for Scenario 4 to keep the trace short.")

# ─────────────────────────────────────────────────────────────────────────────
# PAGE 1: REACT DEMO
# ─────────────────────────────────────────────────────────────────────────────

if page == "🔁 ReAct Demo":
    st.markdown("## Enterprise AI Support Platform")
    st.markdown(
        "Session 3 — **The ReAct Architecture**. "
        "Watch the agent **Reason**, **Act**, and **Observe** in a loop. "
        "All scenarios are hardcoded — no API key required."
    )

    scenario_key = st.selectbox("Choose a scenario", list(SCENARIOS.keys()))
    scenario = SCENARIOS[scenario_key]

    st.markdown(
        f'<div class="callout callout-blue" style="margin:8px 0 16px 0;">'
        f'<strong>Ticket:</strong> <em>"{scenario["ticket"]}"</em><br>'
        f'<span style="color:#8b949e;font-size:13px;">{scenario["description"]}</span>'
        f'</div>',
        unsafe_allow_html=True,
    )

    run = st.button("▶  Run ReAct Loop", type="primary")

    if run:
        steps = scenario["steps"]
        max_iter = scenario["max_iterations"]

        col_left, col_right = st.columns([3, 1], gap="large")

        with col_right:
            st.markdown("### Loop Metrics")
            iter_metric   = st.empty()
            token_metric  = st.empty()
            status_metric = st.empty()
            st.divider()
            st.markdown("### Fingerprint Log")
            fp_container = st.empty()

        fingerprints: list[str] = []
        sim_tokens = 0
        circuit_fired = False
        duplicate_fired = False
        final_iters = 0

        with col_left:
            st.markdown("### Execution Trace")

            for step in steps:
                import json as _j
                sim_tokens = render_step(step, sim_tokens)
                final_iters = max(final_iters, step.get("iteration", 0))

                # Track fingerprints for display
                if step["phase"] == "ACTION" and "tool_args" in step:
                    fp = f'{step["tool_name"]}::{_j.dumps(step["tool_args"], sort_keys=True)}'
                    if fp in fingerprints:
                        duplicate_fired = True
                    fingerprints.append(fp)

                if step["phase"] == "CIRCUIT BREAKER":
                    circuit_fired = True

                # Update right column metrics
                status = "✅ Resolved" if step["phase"] == "FINAL ANSWER" else (
                    "🔴 Circuit Breaker" if circuit_fired else (
                    "⚠️ Duplicate Detected" if duplicate_fired else
                    "🔄 Running…"))

                iter_metric.metric("Iterations Used", f"{final_iters} / {max_iter}")
                token_metric.metric("~Tokens (simulated)", f"{sim_tokens:,}")
                status_metric.metric("Status", status)

                fp_html = ""
                for i, fp in enumerate(fingerprints):
                    color = "#f85149" if fingerprints.count(fp) > 1 else "#3fb950"
                    fp_html += f'<div style="font-size:11px;color:{color};font-family:monospace;margin:3px 0;word-break:break-all;">{i+1}. {fp}</div>'
                fp_container.markdown(
                    f'<div style="background:#0d1117;padding:8px;border-radius:4px;">{fp_html or "<span style=color:#8b949e;font-size:12px;>None yet</span>"}</div>',
                    unsafe_allow_html=True,
                )

        # Summary bar
        st.divider()
        summary_cols = st.columns(4)
        summary_cols[0].metric("Total Steps", len(steps))
        summary_cols[1].metric("Tool Calls", sum(1 for s in steps if s["phase"] == "ACTION"))
        summary_cols[2].metric("Iterations", final_iters)
        summary_cols[3].metric("Circuit Breaker", "🔴 YES" if circuit_fired else "✅ NO")

# ─────────────────────────────────────────────────────────────────────────────
# PAGE 2: THEORY
# ─────────────────────────────────────────────────────────────────────────────

else:
    st.markdown("## 📚 Theory — Session 3: The ReAct Architecture")
    st.markdown(
        "All theory from the Session 7.3 instructor guide, distilled into "
        "annotated tabs with production-grade code snippets."
    )

    tabs = st.tabs([
        "① ReAct Overview",
        "② The 4 Phases",
        "③ State Schema",
        "④ Circuit Breaker",
        "⑤ Context Trimming",
        "⑥ Duplicate Detection",
        "⑦ agent_node (Full)",
        "⑧ Graph Assembly",
        "⑨ Production Gotchas",
    ])

    # ─── TAB 1: REACT OVERVIEW ───────────────────────────────────────────────
    with tabs[0]:
        st.markdown("### The Paradigm Shift")
        st.markdown(
            "Session 2 gave the agent **hands** — it could call tools. "
            "But it only had **one chance** to get it right: one tool call, one observation, one response. "
            "If the data was wrong, there was no recovery. Session 3 adds the **loop**."
        )

        st.markdown(
            '<div class="callout callout-red">'
            '<strong>The uncomfortable truth about Session 2:</strong> '
            'If the CRM returned incomplete data, the agent generated a confident, incorrect response. '
            'It had no mechanism to detect the error, request more data, or revise its conclusion. '
            'A human support agent would notice the mismatch and ask a follow-up. '
            'Our Session 2 agent could not.'
            '</div>',
            unsafe_allow_html=True,
        )

        st.markdown("### Single-Pass vs ReAct")
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("**Session 2 — Single-Pass Tool Call**")
            st.code("""\
User Query
    ↓
classify_node
    ↓
agent_node  (one LLM call)
    ↓ (if tool_calls present)
tool_node   (one execution)
    ↓
respond_node
    ↓
END

❌ No recovery if tool fails
❌ No chaining across multiple tools
❌ No self-correction
""", language="text")

        with col2:
            st.markdown("**Session 3 — ReAct Loop**")
            st.code("""\
User Query
    ↓
classify_node
    ↓
agent_node ←────────────┐
    │                    │
    ├── tool_calls? ──► tool_node
    │                    │
    └── no tools    ──► END

✅ Loops until the agent is satisfied
✅ Chains multiple tools across iterations
✅ Detects and corrects errors
✅ Circuit breaker prevents infinite loops
""", language="text")

        st.markdown("### Architecture Comparison")
        arch_rows = [
            ("Tool calls per turn", "1 (fixed)", "N (dynamic, up to MAX_ITERATIONS)"),
            ("Self-correction", "Not possible", "Built-in — agent re-reads prior observations"),
            ("Multi-tool chaining", "Not possible", "Native — each iteration adds a new tool"),
            ("Context growth", "Fixed (base + 1 obs)", "Grows per iteration — needs trimming"),
            ("Failure transparency", "Partial", "Full reasoning trace every iteration"),
            ("Latency", "Low (1 LLM call)", "Variable (N × LLM call latency)"),
            ("When to use", "Single deterministic lookup", "Multi-step reasoning, ambiguous data, self-correction"),
        ]
        header = st.columns([2, 2, 3])
        for h, t in zip(["Dimension", "Session 2", "Session 3 (ReAct)"], header):
            t.markdown(f"<small style='color:#8b949e;font-weight:700;text-transform:uppercase;'>{h}</small>", unsafe_allow_html=True)
        for dim, s2, s3 in arch_rows:
            row = st.columns([2, 2, 3])
            row[0].markdown(f"**{dim}**")
            row[1].markdown(f"<span style='color:#8b949e;'>{s2}</span>", unsafe_allow_html=True)
            row[2].markdown(f"<span style='color:#3fb950;'>{s3}</span>", unsafe_allow_html=True)

        st.markdown("### The Human Analogy")
        st.markdown(
            '<div class="callout callout-blue">'
            '<strong>A senior physician encountering an unusual patient presentation</strong> does not '
            'look at the patient, state a diagnosis, and walk out. They <em>think</em>: '
            '"The symptom pattern suggests X, but the comorbidities make Y more likely. I need a lab result." '
            'They order a test. They receive the result. They think again. Only after multiple rounds '
            'of reasoning and observation do they commit.<br><br>'
            'This is precisely the ReAct loop. '
            '<strong>Thought</strong> = differential diagnosis. '
            '<strong>Action</strong> = ordering a test. '
            '<strong>Observation</strong> = reading the result. '
            '<strong>Termination</strong> = professional judgment that there\'s sufficient evidence. '
            '<strong>Circuit Breaker</strong> = hospital policy to escalate after N diagnostic steps.'
            '</div>',
            unsafe_allow_html=True,
        )

        st.markdown(
            '<div class="callout callout-amber">'
            '<strong>ReAct is not always better.</strong> '
            'For a simple FAQ lookup or a single deterministic ID lookup, ReAct adds latency, '
            'context bloat, and cost with zero benefit. Match the architecture to the problem class: '
            'pure LLM → parametric Q&A, single-step tool → deterministic lookup, '
            'ReAct loop → multi-step reasoning or self-correction required.'
            '</div>',
            unsafe_allow_html=True,
        )

    # ─── TAB 2: THE 4 PHASES ─────────────────────────────────────────────────
    with tabs[1]:
        st.markdown("### The 4-Phase ReAct Loop")
        st.markdown(
            "Every iteration of the loop has four distinct phases. Each has a different owner, "
            "a different failure mode, and a different production concern."
        )

        phases = [
            ("💭 THOUGHT", "#58a6ff", "Agent (LLM)",
             "The LLM generates a natural language reasoning trace — its internal monologue. "
             "It articulates what it knows, what gaps remain, and why it plans a specific next action. "
             "This is never shown to the user. It is internal scratchpad text that conditions every subsequent token.",
             "Vague or incomplete thought leads to wrong action selection. The quality of the Thought is the single most important determinant of agent performance.",
             "Poor Thought → wrong tool → wrong args → wrong Observation → wrong final answer."),
            ("⚡ ACTION", "#3fb950", "Agent (LLM) — constrained by tool schema",
             "The LLM decides which tool to call and with what arguments. The output is a structured `tool_calls` list on the AIMessage — not free text. "
             "The action is always a concrete tool call request conforming to the JSON schema.",
             "The LLM may hallucinate arguments that were never mentioned (e.g., fabricating a customer ID). Always validate args inside the tool.",
             "Agent calls `get_customer_details(customer_id='C-HALLUCINATED')` — tool returns error — agent must handle gracefully."),
            ("👁️ OBSERVE", "#d29922", "ToolNode (Python runtime)",
             "ToolNode executes the Python function, captures the return value, and appends it as a `ToolMessage` to the state's `messages` list. "
             "The observation is objective — whatever the tool returns, unfiltered.",
             "A tool error swallowed as empty dict `{}` — LLM sees nothing and may hallucinate data to fill the gap.",
             "Always return `{'error': '...'}` from tools on failure. Never return `{}`. The LLM cannot detect an empty dict as a failure."),
            ("✅ FINAL ANSWER", "#a371f7", "Agent (LLM) — no tool_calls",
             "When the LLM generates a response with no `tool_calls`, the router detects this and terminates the loop. "
             "The LLM has decided it has enough information. This is self-determined — the agent chooses when to stop.",
             "Premature termination: agent answers after the first observation without checking if the data fully resolves the query.",
             "System prompt must instruct the agent to verify completeness before terminating."),
        ]

        for phase_name, color, owner, desc, failure, example in phases:
            with st.expander(f"**{phase_name}**  —  Owner: {owner}", expanded=True):
                st.markdown(f'<div style="color:#c9d1d9;font-size:14px;margin-bottom:10px;">{desc}</div>', unsafe_allow_html=True)
                col1, col2 = st.columns(2)
                col1.markdown(
                    f'<div class="callout callout-red" style="font-size:13px;">'
                    f'<strong>Failure mode:</strong><br>{failure}</div>',
                    unsafe_allow_html=True,
                )
                col2.markdown(
                    f'<div class="callout callout-amber" style="font-size:13px;">'
                    f'<strong>Example:</strong><br>{example}</div>',
                    unsafe_allow_html=True,
                )

        st.markdown("### The Scratchpad Concept")
        st.markdown(
            '<div class="callout callout-blue">'
            '<strong>Why does writing thoughts down improve LLM performance?</strong><br><br>'
            'Transformer models are stateless sequence processors — they have no working memory register '
            'separate from the context window. The <em>only</em> mechanism to make a model "think" is to '
            'make it write its thoughts as tokens. Each thought token conditions all subsequent tokens, '
            'effectively giving the model a computational scratchpad for multi-step reasoning.<br><br>'
            'Chain-of-thought research proves this: a model that first writes '
            '"17 × 23 = 391, 391 + 45 = 436, 436 = 4 × 109, not prime" dramatically outperforms '
            'a model asked to answer directly. ReAct applies this principle to agentic reasoning.'
            '</div>',
            unsafe_allow_html=True,
        )

        st.markdown("### The Termination Condition")
        st.code("""\
def route_after_agent(state: SupportState) -> str:
    \"\"\"
    Pure structural inspection. Zero business logic.
    The entire intelligence of the routing decision lives in the LLM's output.
    \"\"\"
    messages = state.get('messages', [])
    last = messages[-1] if messages else None

    has_tools = hasattr(last, 'tool_calls') and bool(last.tool_calls)

    # tool_calls present → loop continues
    # tool_calls absent  → agent has decided it's done → END
    return 'tool_node' if has_tools else 'respond_node'
""", language="python")

        st.markdown(
            '<div class="callout callout-green">'
            '<strong>Never put business logic in the router.</strong> '
            'The router\'s only job is to inspect message structure — is <code>tool_calls</code> non-empty? '
            'If you\'re writing <code>if intent == "billing": call_tool_A</code> in a router, stop. '
            'That logic belongs in the system prompt or a classifier node. '
            'Routers that contain business logic become maintenance nightmares as the agent grows.'
            '</div>',
            unsafe_allow_html=True,
        )

    # ─── TAB 3: STATE SCHEMA ─────────────────────────────────────────────────
    with tabs[2]:
        st.markdown("### Session 3 State Changes")
        st.markdown(
            "Session 3 starts **actively populating** two fields that were defined in Session 1 "
            "but never used. It also relies on `messages` (Session 2) for the full reasoning history."
        )

        st.code("""\
class SupportState(TypedDict):
    # ── Session 1 — unchanged ────────────────────────────────────────
    raw_input:         str
    sanitized_input:   str
    category:          str
    is_safe:           bool
    pii_detected:      bool
    injection_detected:bool
    final_response:    str

    # ── Session 2 — unchanged, now carries the full ReAct trace ──────
    messages:          Annotated[list, add_messages]   # grows every iteration
    customer_data:     dict
    tool_results:      Annotated[list, operator.add]

    # ── Session 3 — NOW ACTIVELY USED ★ ──────────────────────────────
    iteration_count:   int    # incremented by agent_node every loop
                              # checked against MAX_ITERATIONS for circuit breaker

    # ── Future sessions — defined but not yet populated ───────────────
    system_summary:    str    # Session 5 — compressed message history
    internal_notes:    Annotated[list, operator.add]
    delegation_count:  int
    next_worker:       str
    github_draft:      dict
    github_issue_url:  str
""", language="python")

        st.markdown("### The `messages` Field Across Iterations")
        st.markdown(
            "The `add_messages` reducer is what enables multi-iteration reasoning. "
            "After N iterations, `messages` contains the **full trace**:"
        )

        messages_timeline = [
            ("HumanMessage", "#3fb950",  "Iter 0", '"My account C-1002 shows past due."'),
            ("AIMessage",    "#58a6ff",  "Iter 1", 'content="", tool_calls=[{name:"get_customer_details", args:{customer_id:"C-1002"}}]'),
            ("ToolMessage",  "#d29922",  "Iter 1", 'name="get_customer_details", content=\'{"billing_status":"Past Due","outstanding_balance":998.0,...}\''),
            ("AIMessage",    "#a371f7",  "Iter 2", 'content="Your account C-1002 is Past Due...", tool_calls=[]  ← FINAL ANSWER'),
        ]
        for msg_type, color, iteration, content in messages_timeline:
            st.markdown(
                f'<div style="display:flex;gap:10px;align-items:start;margin:4px 0;">'
                f'<span style="background:{color};color:#000;padding:2px 8px;border-radius:4px;font-size:11px;font-weight:700;white-space:nowrap;flex-shrink:0;">{msg_type}</span>'
                f'<span style="background:#161b22;padding:2px 8px;border-radius:4px;font-size:11px;color:#8b949e;flex-shrink:0;">{iteration}</span>'
                f'<code style="font-size:12px;color:#c9d1d9;">{content}</code>'
                f'</div>',
                unsafe_allow_html=True,
            )

        st.markdown(
            '<div class="callout callout-blue">'
            'When <code>agent_node</code> runs for the second time (iteration 2), it receives '
            '<strong>all three prior messages</strong>: the user\'s original query, its own first Thought+Action, '
            'and the Observation from the tool. This is how observations feed back into LLM reasoning — '
            'not through any special API, but simply through the accumulation of messages in the context window.'
            '</div>',
            unsafe_allow_html=True,
        )

    # ─── TAB 4: CIRCUIT BREAKER ──────────────────────────────────────────────
    with tabs[3]:
        st.markdown("### The Circuit Breaker Pattern")
        st.markdown(
            "Borrowed from distributed systems engineering. The circuit breaker detects when a dependency "
            "is failing and stops forwarding requests to it, returning a graceful error instead."
        )

        st.markdown(
            '<div class="callout callout-red">'
            '<strong>A stuck ReAct agent is expensive.</strong> '
            'At 1,000ms per iteration, 10,000 tokens per iteration: '
            '20-iteration loop = 20 seconds, ~200,000 tokens input. '
            'At 100 iterations (if no limit): minutes of execution, millions of tokens. '
            '<strong>EVERY production ReAct agent must have a hard recursion_limit. It is non-negotiable.</strong>'
            '</div>',
            unsafe_allow_html=True,
        )

        st.markdown("### Two-Level Protection")
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("**Level 1 — Application Circuit Breaker**")
            st.markdown(
                '<div class="callout callout-amber">'
                'Checks <code>iteration_count</code> at the top of <code>agent_node</code> '
                'on <strong>every iteration</strong>. When it fires, generates a human-readable '
                'escalation message and routes gracefully. User gets a professional response, not a crash.'
                '</div>',
                unsafe_allow_html=True,
            )
            st.code("MAX_ITERATIONS = 5  # application threshold", language="python")

        with col2:
            st.markdown("**Level 2 — Infrastructure Recursion Limit**")
            st.markdown(
                '<div class="callout callout-red">'
                'LangGraph\'s <code>recursion_limit</code> is the last resort. '
                'If application logic fails to catch a loop, this raises <code>GraphRecursionError</code>. '
                'Set it higher than MAX_ITERATIONS so the application-level breaker always fires first.'
                '</div>',
                unsafe_allow_html=True,
            )
            st.code("""\
graph.compile()
# At invocation:
graph.invoke(state, config={
    "recursion_limit": MAX_ITERATIONS * 3
})
""", language="python")

        st.markdown("### Implementation — Inside `agent_node`")
        st.code("""\
MAX_ITERATIONS = 5

def agent_node(state: SupportState) -> dict:
    # ── LAYER 1: CIRCUIT BREAKER ──────────────────────────────────────
    current_iter = state.get('iteration_count', 0) + 1

    if current_iter > MAX_ITERATIONS:
        # Generate escalation WITHOUT another LLM call
        # (do NOT call llm here — it might also fail or hallucinate)
        escalation = build_escalation_response(state, current_iter)
        return {
            'messages':        [AIMessage(content=escalation)],
            'iteration_count': current_iter,
            'final_response':  escalation,
        }

    # ... normal ReAct logic continues below
""", language="python")

        st.code("""\
def build_escalation_response(state: SupportState, iteration: int) -> str:
    \"\"\"
    Hardcoded escalation template — never LLM-generated.
    When the circuit breaker fires, you don't want another LLM call
    that might also fail. Use a deterministic template instead.
    \"\"\"
    import uuid
    ref = str(uuid.uuid4())[:8].upper()

    # Summarise what tool calls were actually made
    tools_tried = []
    for msg in state.get('messages', []):
        if hasattr(msg, 'tool_calls') and msg.tool_calls:
            for tc in msg.tool_calls:
                tools_tried.append(tc.get('name', '?'))

    tools_str = ', '.join(set(tools_tried)) or 'none'

    return (
        f'I investigated your request across {iteration} reasoning steps '
        f'(tools tried: {tools_str}) but was unable to fully resolve it automatically. '
        f'A human support specialist will review your case within 24 hours. '
        f'Reference: ESC-{ref}. We apologise for the inconvenience.'
    )
""", language="python")

        st.markdown(
            '<div class="callout callout-green">'
            '<strong>Two exits from the graph:</strong> (1) graceful escalation when iteration_count ≥ MAX_ITERATIONS, '
            '(2) normal termination when the agent generates a final answer with no tool_calls. '
            'The infrastructure recursion_limit is the emergency stop — it should never fire in production '
            'if the application circuit breaker is correct.'
            '</div>',
            unsafe_allow_html=True,
        )

    # ─── TAB 5: CONTEXT TRIMMING ─────────────────────────────────────────────
    with tabs[4]:
        st.markdown("### Context Window Bloat — The Hidden Production Killer")
        st.markdown(
            "Context window bloat does not cause an immediate crash. It causes **gradual, progressive degradation** — "
            "performance that degrades slowly until the context is too large to recover without starting over."
        )

        st.markdown(
            '<div class="callout callout-red">'
            '<strong>The O(N²) growth problem:</strong> '
            'Each iteration adds ~Thought (100 tokens) + Action (60 tokens) + Observation (300 tokens) = ~460 tokens. '
            'But each subsequent LLM call must process ALL prior messages too. '
            'Total input tokens ≈ Σ(k=1→N)[base + Σ(j=1→k)(thought_j + action_j + obs_j)]. '
            'This is <strong>O(N²)</strong> growth. A 10-iteration loop costs ~5× more than a 5-iteration loop. '
            'At 10,000 tickets/day with 20 iterations and 500-token observations: ~1 billion input tokens/day.'
            '</div>',
            unsafe_allow_html=True,
        )

        st.markdown("### Strategy 1 — Rolling Window Trim (used in Session 3)")
        st.code("""\
CONTEXT_THRESHOLD = 12  # messages before trimming activates

def agent_node(state: SupportState) -> dict:
    # ... circuit breaker check above ...

    # ── LAYER 2: CONTEXT TRIM ─────────────────────────────────────────
    msgs = state.get('messages', [])

    if len(msgs) > CONTEXT_THRESHOLD:
        # Always preserve:
        #   messages[0] — the original user query (the agent's objective)
        # Keep last (CONTEXT_THRESHOLD - 1) messages for recent context
        first_user_msg = msgs[0]
        recent = msgs[-(CONTEXT_THRESHOLD - 1):]
        msgs = [first_user_msg] + recent
        # msgs[0] is never lost — the agent always knows its objective

    full_messages = [SystemMessage(content=AGENT_SYSTEM_PROMPT)] + msgs
    response = llm_with_tools.invoke(full_messages)
    # ...
""", language="python")

        st.markdown("### The Three Strategies")
        strategies = [
            ("Rolling Window Trim", "callout-green",
             "Keep first message + last N messages. Discard everything in between. Simple, predictable, zero extra LLM calls.",
             "Information loss — early observations may be discarded. Fine for short sessions where early context isn't critical."),
            ("Summarization Node", "callout-blue",
             "Insert an LLM node that compresses the accumulated history into a structured summary when threshold is exceeded. Preserves semantic content.",
             "Adds latency and cost. Summarization LLM may lose critical numerical facts (IDs, amounts, dates). Use a cheaper model for this node."),
            ("Selective Fact Extraction", "callout-amber",
             "Parse each ToolMessage and extract key facts into a structured state field (e.g., customer_facts dict). Trim messages aggressively since facts are already preserved.",
             "Most implementation effort. But produces the best results for agents that need high factual precision across many iterations."),
        ]
        for title, color, pro, con in strategies:
            st.markdown(
                f'<div class="callout {color}" style="margin:6px 0;">'
                f'<strong>{title}</strong><br>'
                f'<span style="font-size:13px;">✅ {pro}<br>❌ {con}</span>'
                f'</div>',
                unsafe_allow_html=True,
            )

        st.markdown("### Critical Rule: Always Preserve the First Message")
        st.markdown(
            '<div class="callout callout-red">'
            'A naive "keep last K messages" strategy will <strong>discard the original user query</strong> if K is small. '
            'This catastrophically destroys the agent\'s knowledge of its own objective. '
            'The agent will continue calling tools without knowing why. '
            '<strong>Always preserve <code>messages[0]</code> (the original user message) regardless of the trim strategy.</strong>'
            '</div>',
            unsafe_allow_html=True,
        )

    # ─── TAB 6: DUPLICATE DETECTION ──────────────────────────────────────────
    with tabs[5]:
        st.markdown("### Tool Call Fingerprinting — Detecting the Stuck Loop")
        st.markdown(
            "An agent calling the same tool with the same arguments more than once is "
            "**almost always a stuck-loop indicator**. The fingerprint guard catches this "
            "before the second execution."
        )

        st.code("""\
def get_tool_fingerprint(tool_call: dict) -> str:
    \"\"\"
    Creates a stable string identifier for a tool call.
    Same tool + same args = same fingerprint = duplicate detected.
    \"\"\"
    name = tool_call.get('name', '')
    args = tool_call.get('args', {})
    # sort_keys=True ensures argument order doesn't matter
    return f\"{name}::{json.dumps(args, sort_keys=True)}\"
""", language="python")

        st.code("""\
def agent_node(state: SupportState) -> dict:
    # ... circuit breaker + context trim above ...

    response = llm_with_tools.invoke(full_messages)

    # ── LAYER 3: DUPLICATE TOOL CALL DETECTION ────────────────────────
    seen_fingerprints = set(state.get('tool_results', []))  # persisted in state
    new_fingerprints  = list(seen_fingerprints)

    if response.tool_calls:
        for tc in response.tool_calls:
            fp = get_tool_fingerprint(tc)

            if fp in seen_fingerprints:
                # Same tool + same args = stuck loop
                warning = (
                    f\"Tool {tc['name']} was already called with these arguments. \"
                    \"Escalating to human support to avoid an infinite loop.\"
                )
                return {
                    'messages':        [AIMessage(content=warning)],
                    'iteration_count': current_iter,
                    'final_response':  warning,
                }
            new_fingerprints.append(fp)

    return {
        'messages':        [response],
        'iteration_count': current_iter,
        'tool_results':    new_fingerprints,  # persisted via operator.add
    }
""", language="python")

        st.markdown("### Why This Works")
        steps_html = ""
        for i, (title, body) in enumerate([
            ("Iteration 1 — tool call logged",
             "Agent calls <code>get_customer_details(C-1001)</code>. Fingerprint <code>get_customer_details::{'customer_id':'C-1001'}</code> stored in state."),
            ("Iteration 2 — same tool, same args",
             "Agent (stuck) tries to call <code>get_customer_details(C-1001)</code> again. Fingerprint computed. Match found in state."),
            ("Guard fires before tool_node executes",
             "The check happens inside <code>agent_node</code>, <em>before</em> routing to <code>tool_node</code>. The duplicate call never executes."),
            ("Synthetic escalation returned",
             "A structured escalation message is returned instead. The loop is bounded — it cannot become infinite."),
        ], 1):
            steps_html += (
                f'<div style="display:flex;gap:10px;margin:6px 0;">'
                f'<div style="min-width:24px;height:24px;border-radius:50%;background:#58a6ff;color:#000;'
                f'display:flex;align-items:center;justify-content:center;font-weight:700;font-size:12px;flex-shrink:0;">{i}</div>'
                f'<div><strong style="color:#c9d1d9;">{title}</strong><br>'
                f'<span style="color:#8b949e;font-size:13px;">{body}</span></div>'
                f'</div>'
            )
        st.markdown(steps_html, unsafe_allow_html=True)

        st.markdown(
            '<div class="callout callout-green">'
            '<strong>Cost savings at scale:</strong> '
            'Preventing one 20-iteration stuck loop per 1,000 tickets eliminates '
            '19,000 wasted tool calls per day at high volume. '
            'Each wasted call costs LLM tokens + potential DB/API latency. '
            'The fingerprint check is a microsecond Python dict lookup.'
            '</div>',
            unsafe_allow_html=True,
        )

    # ─── TAB 7: AGENT_NODE FULL CODE ─────────────────────────────────────────
    with tabs[6]:
        st.markdown("### `agent_node` — All Three Safety Layers")
        st.markdown(
            "This is the complete `agent_node` from `support_agent.py` with all Session 3 additions. "
            "The three layers execute **in order** on every single iteration."
        )

        st.code("""\
MAX_ITERATIONS = 5
CONTEXT_THRESHOLD = 12

AGENT_SYSTEM_PROMPT = (
    \"You are a senior customer support specialist with access to the CRM system \"
    \"and the internal knowledge base. Use your tools to provide accurate, \"
    \"data-backed answers.\\n\\n\"
    # ... (full prompt)
)

def agent_node(state: SupportState) -> dict:
    \"\"\"
    Core ReAct reasoning node — Session 3.
    Extends Session 2 agent_node with 3 safety layers.
    \"\"\"

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # LAYER 1: CIRCUIT BREAKER
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    current_iter = state.get('iteration_count', 0) + 1

    if current_iter > MAX_ITERATIONS:
        escalation = build_escalation_response(state, current_iter)
        return {
            'messages':        [AIMessage(content=escalation)],
            'iteration_count': current_iter,
            'final_response':  escalation,
        }

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # LAYER 2: CONTEXT TRIM (rolling window)
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    msgs = state.get('messages', [])

    if len(msgs) > CONTEXT_THRESHOLD:
        first_user_msg = msgs[0]               # NEVER discard
        recent = msgs[-(CONTEXT_THRESHOLD - 1):]
        msgs = [first_user_msg] + recent

    full_messages = [SystemMessage(content=AGENT_SYSTEM_PROMPT)] + msgs

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # LLM CALL
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    response = llm_with_tools.invoke(full_messages)

    tool_count = len(response.tool_calls) if response.tool_calls else 0
    print(f'[Agent] iter={current_iter} tool_calls={tool_count}')

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # LAYER 3: DUPLICATE TOOL CALL DETECTION
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    seen = set(state.get('tool_results', []))

    if response.tool_calls:
        for tc in response.tool_calls:
            fp = get_tool_fingerprint(tc)
            if fp in seen:
                warning = (
                    f\"Duplicate tool call detected: {tc['name']} with args {tc['args']}. \"
                    \"Escalating immediately to avoid an infinite loop.\"
                )
                return {
                    'messages':        [AIMessage(content=warning)],
                    'iteration_count': current_iter,
                    'final_response':  warning,
                }
            seen.add(fp)

    return {
        'messages':        [response],
        'iteration_count': current_iter,
        'tool_results':    list(seen),  # persisted for next iteration
    }
""", language="python")

        st.markdown("### What's Unchanged From Session 2")
        st.markdown(
            '<div class="callout callout-amber">'
            'The <strong>core LLM call is identical</strong> to Session 2. '
            'The Session 3 additions are pure wrappers around it — they run before the LLM call '
            '(circuit breaker + trim) and after (duplicate detection). '
            'This is the "extend, never remove" principle of the 12-session arc: '
            'every session adds layers on top of prior work without touching the core.'
            '</div>',
            unsafe_allow_html=True,
        )

    # ─── TAB 8: GRAPH ASSEMBLY ───────────────────────────────────────────────
    with tabs[7]:
        st.markdown("### Graph Assembly — The Loop Back-Edge")
        st.markdown(
            "The only graph change from Session 2 is that `tool_node` now has a **cycle back** "
            "to `agent_node`. This single edge converts a DAG into a state machine."
        )

        st.code("""\
def build_graph():
    builder = StateGraph(SupportState)

    # Register nodes (same as Session 2)
    builder.add_node('classify_node',    classify_node)
    builder.add_node('agent_node',       agent_node)   # ← now has 3 safety layers
    builder.add_node('tool_node',        tool_node)
    builder.add_node('respond_node',     respond_node)
    builder.add_node('fraud_handler',    fraud_handler)
    builder.add_node('general_handler',  general_handler)

    builder.set_entry_point('classify_node')

    # Classifier routes billing/technical to agent_node
    builder.add_conditional_edges('classify_node', route_by_category, {
        'technical_handler': 'agent_node',
        'billing_handler':   'agent_node',
        'fraud_handler':     'fraud_handler',
        'general_handler':   'general_handler',
    })

    # ReAct conditional edge — core of the architecture
    builder.add_conditional_edges('agent_node', route_after_agent, {
        'tool_node':    'tool_node',
        'respond_node': 'respond_node',
    })

    # ★ THE LOOP BACK-EDGE — this is the only change from Session 2
    builder.add_edge('tool_node', 'agent_node')

    # Terminal edges
    builder.add_edge('respond_node',    END)
    builder.add_edge('fraud_handler',   END)
    builder.add_edge('general_handler', END)

    return builder.compile()
""", language="python")

        st.markdown("### Session 2 vs Session 3 Graph Diff")
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("**Session 2**")
            st.code("""\
# Session 2 — tool_node exits to respond_node
builder.add_edge('tool_node', 'agent_node')
# ↑ WAIT — this was already a loop in Session 2!
# The tool loop existed but with no safety layers.
# agent_node would loop indefinitely if the
# LLM kept issuing tool calls.
""", language="python")
        with c2:
            st.markdown("**Session 3 — Same Edge, Safe agent_node**")
            st.code("""\
# Same graph edge!
builder.add_edge('tool_node', 'agent_node')

# But now agent_node checks:
#   1. iteration_count < MAX_ITERATIONS?
#   2. context needs trimming?
#   3. duplicate tool call?
# The loop is the same. The safety is new.
""", language="python")

        st.markdown(
            '<div class="callout callout-blue">'
            '<strong>The graph topology is identical to Session 2.</strong> '
            'The safety layers live entirely inside <code>agent_node</code>. '
            'This is intentional: graph structure is the skeleton, node logic is the muscle. '
            'You can upgrade node logic without touching the graph wiring.'
            '</div>',
            unsafe_allow_html=True,
        )

    # ─── TAB 9: PRODUCTION GOTCHAS ───────────────────────────────────────────
    with tabs[8]:
        st.markdown("### Production Gotchas — Session 3 Specific")

        gotchas = [
            {
                "title": "Agent calls same tool repeatedly",
                "label": "Infinite Loop",
                "color": "#f85149",
                "cause": "No duplicate call detection. LLM not instructed to detect repeats. Loop runs until infrastructure recursion limit.",
                "fix": "Implement call fingerprinting in <code>agent_node</code>. Add 'never repeat identical calls' to system prompt. Use <code>tool_results</code> state field to persist fingerprints across iterations.",
            },
            {
                "title": "Context window overflow crash",
                "label": "Token Explosion",
                "color": "#e3b341",
                "cause": "Long ReAct loops without trimming. Large tool observations. O(N²) token growth makes long sessions catastrophically expensive.",
                "fix": "Implement rolling window trim at <code>CONTEXT_THRESHOLD</code>. Cap observation size at 500 tokens before adding to state. Always preserve <code>messages[0]</code>.",
            },
            {
                "title": "GraphRecursionError in production",
                "label": "No Recursion Limit",
                "color": "#f85149",
                "cause": "<code>recursion_limit</code> not set, or set too high. Application circuit breaker missing or broken. Infinite loop reaches infrastructure limit and crashes ungracefully.",
                "fix": "Always compile with <code>recursion_limit = MAX_ITERATIONS * 3</code>. Application-level circuit breaker should always fire first. Test both code paths.",
            },
            {
                "title": "Tool failure swallowed silently",
                "label": "Silent Swallow",
                "color": "#f85149",
                "cause": "ToolNode returns ToolMessage with error content but agent treats it as success. LLM may hallucinate a resolution based on the empty/error response.",
                "fix": "Parse all ToolMessage content for <code>error</code> keys. Implement consecutive failure counter. Route to escalation after 3 consecutive tool errors.",
            },
            {
                "title": "Final response never extracted",
                "label": "Orphan Response",
                "color": "#e3b341",
                "cause": "Messages accumulate but <code>final_response</code> state field is never populated. Downstream consumers (API, UI) read empty string.",
                "fix": "In <code>respond_node</code>, explicitly extract text from the last AIMessage and set <code>final_response</code>. Handle Gemini's list-of-blocks content format.",
            },
            {
                "title": "Classifier runs inside the loop",
                "label": "Wiring Error",
                "color": "#8b949e",
                "cause": "<code>classify_node</code> wired inside the agent loop instead of before it. Intent gets re-classified on every iteration — possibly changing mid-session.",
                "fix": "<code>classify_node</code> must run exactly once, on the original user message, before <code>agent_node</code>. Never include it in the tool-execution cycle.",
            },
            {
                "title": "Hallucinated tool arguments",
                "label": "Argument Injection",
                "color": "#e3b341",
                "cause": "LLM fabricates customer IDs or transaction IDs not present in the conversation. Tool receives garbage input, returns error, loop gets stuck.",
                "fix": "Validate tool arguments against known patterns before execution (Layer 1 of tool function). Return structured error dict. System prompt: 'never guess or fabricate an ID'.",
            },
            {
                "title": "Temperature > 0 in routing/classification",
                "label": "Non-Deterministic Router",
                "color": "#8b949e",
                "cause": "Non-zero temperature causes non-deterministic classification. Same ticket may route to different nodes on different runs. Intermittent failures in production.",
                "fix": "Always use <code>temperature=0</code> for classifier and router LLM calls. Non-zero temperature only for the final response generation node.",
            },
        ]

        for g in gotchas:
            st.markdown(
                f'<div style="border:1px solid #30363d;border-radius:8px;padding:14px;margin:8px 0;'
                f'border-left:4px solid {g["color"]};">'
                f'<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">'
                f'<strong style="color:#c9d1d9;font-size:14px;">{g["title"]}</strong>'
                f'<span style="background:#21262d;border:1px solid {g["color"]};color:{g["color"]};'
                f'padding:2px 8px;border-radius:12px;font-size:11px;font-weight:700;">{g["label"]}</span>'
                f'</div>'
                f'<div style="margin-bottom:6px;font-size:13px;">'
                f'<span style="color:#8b949e;font-weight:600;">Cause: </span>'
                f'<span style="color:#8b949e;">{g["cause"]}</span>'
                f'</div>'
                f'<div style="font-size:13px;">'
                f'<span style="color:#3fb950;font-weight:600;">Fix: </span>'
                f'<span style="color:#c9d1d9;">{g["fix"]}</span>'
                f'</div>'
                f'</div>',
                unsafe_allow_html=True,
            )

        st.divider()
        st.markdown("### Final Summary Table")
        concepts = [
            ("ReAct Loop", "Cyclical execution: Thought → Action → Observation → repeat. The architectural foundation of all reasoning agents."),
            ("Scratchpad (Thought)", "LLM writes reasoning trace before each action. The only mechanism for multi-step computation in transformer models."),
            ("route_after_agent", "Pure structural function: tool_calls present → continue. No tool_calls → END. Zero business logic."),
            ("add_messages reducer", "Accumulates all messages across iterations. How observations feed back into LLM reasoning."),
            ("iteration_count", "Application-level circuit breaker counter. Checked at top of every agent_node execution."),
            ("Circuit Breaker (app)", "Fires when iteration_count ≥ MAX_ITERATIONS. Returns graceful escalation, not a crash."),
            ("recursion_limit", "Infrastructure-level last resort. Set to MAX_ITERATIONS × 3. Should never fire if app circuit breaker is correct."),
            ("Tool Fingerprinting", "Hash of tool_name + sorted(args). Detects stuck loops before the second identical call executes."),
            ("Context Trim", "Rolling window preserves messages[0] + last N. Prevents O(N²) token growth. Applied before every LLM call."),
            ("Graceful Escalation", "Hardcoded template (NOT LLM-generated). States what was attempted, what was found, and what happens next."),
        ]
        for concept, meaning in concepts:
            st.markdown(
                f'<div style="display:flex;gap:12px;margin:4px 0;padding:8px 12px;'
                f'background:#161b22;border-radius:6px;">'
                f'<div style="min-width:180px;font-weight:600;color:#58a6ff;font-size:13px;">{concept}</div>'
                f'<div style="color:#8b949e;font-size:13px;">{meaning}</div>'
                f'</div>',
                unsafe_allow_html=True,
            )
