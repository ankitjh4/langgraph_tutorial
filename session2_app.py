"""
Enterprise AI Support Platform — Session 2: Tool Binding & Execution
Streamlit app with:
  • Live Demo  — submit tickets, watch the agent-tool loop execute
  • Code Explainer — annotated walkthrough of every code element
"""

from __future__ import annotations

import json
import streamlit as st

# ─────────────────────────────────────────────────────────────────────────────
# PAGE CONFIG
# ─────────────────────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="Session 2 — Tool Binding",
    page_icon="🔧",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─────────────────────────────────────────────────────────────────────────────
# CUSTOM CSS
# ─────────────────────────────────────────────────────────────────────────────

st.markdown("""
<style>
/* Page background */
[data-testid="stAppViewContainer"] { background: #0d1117; }
[data-testid="stSidebar"] { background: #161b22; }

/* Remove default top padding */
.block-container { padding-top: 1.5rem !important; }

/* Card-like containers */
div[data-testid="stVerticalBlock"] > div[data-testid="stVerticalBlockBorderWrapper"] {
    background: #161b22;
    border: 1px solid #30363d;
    border-radius: 8px;
}

/* Custom badges */
.badge {
    display: inline-block;
    padding: 3px 10px;
    border-radius: 20px;
    font-size: 12px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.5px;
}
.badge-billing   { background: #1f4d3a; color: #3fb950; border: 1px solid #3fb950; }
.badge-technical { background: #1a3a5c; color: #58a6ff; border: 1px solid #58a6ff; }
.badge-fraud     { background: #4d1f1f; color: #f85149; border: 1px solid #f85149; }
.badge-general   { background: #3d3514; color: #e3b341; border: 1px solid #e3b341; }

/* Node chip */
.node-chip {
    display: inline-block;
    padding: 2px 8px;
    border-radius: 4px;
    font-size: 11px;
    font-family: monospace;
    background: #21262d;
    color: #c9d1d9;
    border: 1px solid #30363d;
    margin: 2px;
}

/* Concept callout */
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

/* Timeline item */
.timeline-item {
    display: flex;
    align-items: flex-start;
    gap: 12px;
    padding: 10px 0;
    border-bottom: 1px solid #21262d;
}
.timeline-dot {
    width: 10px;
    height: 10px;
    border-radius: 50%;
    margin-top: 5px;
    flex-shrink: 0;
}

/* Section headers */
.section-header {
    font-size: 11px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 1.5px;
    color: #8b949e;
    margin: 16px 0 8px 0;
}
</style>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
# HARDCODED SCENARIOS (zero LLM calls — fully self-contained)
# ─────────────────────────────────────────────────────────────────────────────


def _load_agent_DISABLED():
    """Import and compile the graph exactly once per server session."""
    from langchain_core.messages import HumanMessage, AIMessage, SystemMessage, ToolMessage
    from langchain_core.tools import tool
    from langchain_google_genai import ChatGoogleGenerativeAI
    from langgraph.graph import StateGraph, END
    from langgraph.prebuilt import ToolNode

    llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=0)

    # ── State ──────────────────────────────────────────────────────────────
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

    # ── Mock data ──────────────────────────────────────────────────────────
    MOCK_CRM = {
        "C-1001": {
            "name": "Priya Sharma", "billing_status": "Active",
            "subscription_tier": "Enterprise", "last_payment_date": "2026-04-01",
            "last_payment_amount": 4999.00, "outstanding_balance": 0.00,
            "recent_transactions": [
                {"date": "2026-04-01", "description": "Enterprise Plan — April",    "amount": 4999.00, "status": "paid"},
                {"date": "2026-03-01", "description": "Enterprise Plan — March",    "amount": 4999.00, "status": "paid"},
            ],
            "internal_crm_id": "CRM-88123", "sales_rep_code": "SR-042",
            "geo_region_tag": "APAC", "last_login_ip": "192.168.10.5",
        },
        "C-1002": {
            "name": "Arjun Mehta", "billing_status": "Past Due",
            "subscription_tier": "Pro", "last_payment_date": "2026-03-01",
            "last_payment_amount": 499.00, "outstanding_balance": 998.00,
            "recent_transactions": [
                {"date": "2026-03-01", "description": "Pro Plan — March", "amount": 499.00, "status": "paid"},
                {"date": "2026-04-01", "description": "Pro Plan — April", "amount": 499.00, "status": "missed"},
                {"date": "2026-05-01", "description": "Pro Plan — May",   "amount": 499.00, "status": "missed"},
            ],
            "internal_crm_id": "CRM-88456", "sales_rep_code": "SR-017",
            "geo_region_tag": "APAC", "last_login_ip": "10.0.0.44",
        },
        "C-1003": {
            "name": "Kavya Nair", "billing_status": "Active",
            "subscription_tier": "Starter", "last_payment_date": "2026-05-01",
            "last_payment_amount": 99.00, "outstanding_balance": 0.00,
            "recent_transactions": [
                {"date": "2026-05-01", "description": "Starter Plan — May", "amount": 99.00, "status": "paid"},
            ],
            "internal_crm_id": "CRM-88789", "sales_rep_code": "SR-031",
            "geo_region_tag": "EMEA", "last_login_ip": "172.16.0.9",
        },
    }

    MOCK_KB = {
        "api": (
            "API troubleshooting: (1) Check rate limits — free: 100 req/min, pro: 1000 req/min, "
            "enterprise: unlimited. (2) Auth header must be 'Authorization: Bearer <key>'. "
            "(3) On 401 errors, regenerate your API key in Account > API Keys. "
            "(4) On 429 errors, implement exponential backoff starting at 1s. "
            "(5) SDK v3+ requires client.initialize() before first call."
        ),
        "login": (
            "Login troubleshooting: (1) Clear browser cache and cookies, then retry. "
            "(2) MFA: use the 6-digit code within 30 seconds. "
            "(3) Password reset: login page > 'Forgot password' > check email within 5 min. "
            "(4) If locked out after 5 attempts, wait 15 minutes. "
            "(5) SSO users: ensure your identity provider session is active."
        ),
        "billing": (
            "Billing help: (1) Invoice portal: account.nexus.io/billing/invoices. "
            "(2) Update payment method: Billing > Payment Methods > Add New Card. "
            "(3) Refund policy: eligible within 30 days, processed in 5-10 business days. "
            "(4) Subscription changes take effect on next billing cycle. "
            "(5) Failed payments retry automatically for 3 days."
        ),
        "update": (
            "Post-update troubleshooting: (1) Clear application cache: Settings > Cache > Clear All. "
            "(2) Rollback: Admin > Versions > select previous stable version > Rollback. "
            "(3) Check changelog at docs.nexus.io/changelog for breaking changes."
        ),
        "2fa": (
            "2FA help: (1) Backup codes: stored during setup. "
            "(2) Lost device: login > 'Use backup code'. "
            "(3) Reset 2FA: Account > Security > Two-Factor Auth > Reset. "
            "(4) TOTP apps: Google Authenticator, Authy, 1Password."
        ),
        "sdk": (
            "SDK guide: (1) v3.x requires Node 18+ or Python 3.10+. "
            "(2) Migration: replace client.get() with client.fetch(). "
            "(3) Breaking changes: callback-style API removed, promises only. "
            "(4) Python: 'from nexus import NexusClient' replaces 'import nexus'."
        ),
    }

    @tool
    def get_customer_details(customer_id: str) -> dict:
        """
        WHAT: Retrieves billing status, subscription tier, last payment date,
        outstanding balance, and recent transaction history for a customer.

        WHEN: Call for any billing, payment, invoice, subscription, or
        account standing question. Always call before answering billing queries.

        FORMAT: customer_id must be 'C-XXXX' e.g. 'C-1001'.
        If not in the message, ask the user. Never guess or fabricate.

        RETURN: Dict with name, billing_status, subscription_tier,
        last_payment_date, last_payment_amount, outstanding_balance,
        recent_transactions. On failure: dict with single 'error' key.
        """
        if not customer_id or not isinstance(customer_id, str):
            return {"error": "customer_id must be a non-empty string."}
        cid = customer_id.strip().upper()
        if not cid.startswith("C-"):
            return {"error": f"Invalid format: '{customer_id}'. Expected 'C-XXXX'."}
        try:
            raw = MOCK_CRM.get(cid)
            if raw is None:
                return {"error": f"Customer '{cid}' not found. Verify the ID."}
        except Exception as e:
            return {"error": f"CRM lookup failed: {type(e).__name__}."}
        NEEDED = {
            "name", "billing_status", "subscription_tier",
            "last_payment_date", "last_payment_amount",
            "outstanding_balance", "recent_transactions",
        }
        filtered = {k: v for k, v in raw.items() if k in NEEDED}
        filtered["recent_transactions"] = filtered.get("recent_transactions", [])[:3]
        return filtered

    @tool
    def search_knowledge_base(query: str) -> dict:
        """
        WHAT: Searches the internal technical knowledge base for
        troubleshooting articles matching the described issue.

        WHEN: Call for any technical issue before responding to the customer.
        Always search before saying you cannot help.

        FORMAT: Natural language query with specific keywords or error codes.
        Example: 'API authentication 401 error after SDK update'

        RETURN: Dict with matched (bool), results (list), count (int).
        If no match: matched=False with fallback guidance.
        On failure: dict with single 'error' key.
        """
        try:
            if not query or not query.strip():
                return {"error": "Search query cannot be empty."}
            query_lower = query.lower()
            results = [article for kw, article in MOCK_KB.items() if kw in query_lower]
            if not results:
                return {
                    "matched": False, "results": [], "count": 0,
                    "fallback": (
                        "No specific article found. General guidance: "
                        "check account status, clear browser cache, verify "
                        "recent configuration changes, review changelog."
                    ),
                }
            return {"matched": True, "results": results, "count": len(results)}
        except Exception as e:
            return {"error": f"KB search failed: {type(e).__name__}"}

    TOOLS = [get_customer_details, search_knowledge_base]
    llm_with_tools = llm.bind_tools(TOOLS)

    # ── Nodes ──────────────────────────────────────────────────────────────
    def classify_node(state):
        system_prompt = (
            "You are a support ticket classifier. Classify into EXACTLY ONE of: "
            "technical, billing, fraud, general. "
            "Respond with EXACTLY ONE WORD. No punctuation. No explanation."
        )
        response = llm.invoke([
            SystemMessage(content=system_prompt),
            HumanMessage(content=state["raw_input"]),
        ])
        raw = response.content.strip().lower().rstrip(".,!?")
        if raw not in {"technical", "billing", "fraud", "general"}:
            raw = "general"
        return {
            "category": raw, "sanitized_input": state["raw_input"],
            "iteration_count": 0, "delegation_count": 0,
            "is_safe": True, "pii_detected": False, "injection_detected": False,
        }

    def route_by_category(state):
        return {
            "technical": "agent_node", "billing": "agent_node",
            "fraud": "fraud_handler", "general": "general_handler",
        }.get(state.get("category", ""), "general_handler")

    def agent_node(state):
        system_prompt = (
            "You are a senior customer support specialist with access to the CRM "
            "and internal knowledge base. Use your tools to provide accurate answers.\n\n"
            "TOOL: get_customer_details — call for ANY billing or account query. "
            "If no customer_id in message, ask for it. Never guess.\n\n"
            "TOOL: search_knowledge_base — call for ANY technical issue before responding. "
            "Use specific technical keywords.\n\n"
            "Base all answers on tool output. Reference specific data points."
        )
        messages_to_send = [SystemMessage(content=system_prompt), *state.get("messages", [])]
        response = llm_with_tools.invoke(messages_to_send)
        return {"messages": [response]}

    def route_after_agent(state):
        messages = state.get("messages", [])
        if not messages:
            return "respond_node"
        last = messages[-1]
        has_tools = hasattr(last, "tool_calls") and bool(last.tool_calls)
        return "tool_node" if has_tools else "respond_node"

    def respond_node(state):
        messages = state.get("messages", [])
        final = ""
        for msg in reversed(messages):
            if isinstance(msg, AIMessage) and msg.content:
                content = msg.content
                if isinstance(content, list):
                    parts = [
                        block["text"] if isinstance(block, dict) and "text" in block else str(block)
                        for block in content
                    ]
                    final = " ".join(parts).strip()
                else:
                    final = str(content)
                if final:
                    break
        return {"final_response": final}

    def fraud_handler(state):
        return {"final_response": (
            "Your report has been flagged for immediate review by our Security team. "
            "We will contact you within 1 hour."
        )}

    def general_handler(state):
        return {"final_response": (
            "Thank you for reaching out. Your inquiry has been received "
            "and our support team will respond within 24 hours."
        )}

    tool_node_instance = ToolNode(tools=TOOLS)

    # ── Graph ──────────────────────────────────────────────────────────────
    builder = StateGraph(SupportState)
    builder.add_node("classify_node", classify_node)
    builder.add_node("agent_node", agent_node)
    builder.add_node("tool_node", tool_node_instance)
    builder.add_node("respond_node", respond_node)
    builder.add_node("fraud_handler", fraud_handler)
    builder.add_node("general_handler", general_handler)
    builder.add_node("technical_handler", lambda s: {"final_response": "Routed to Engineering."})
    builder.add_node("billing_handler",   lambda s: {"final_response": "Routed to Finance."})

    builder.set_entry_point("classify_node")
    builder.add_conditional_edges("classify_node", route_by_category, {
        "agent_node": "agent_node",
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
    builder.add_edge("technical_handler", END)
    builder.add_edge("billing_handler", END)

    compiled = builder.compile()

    def build_initial_state(ticket: str) -> dict:
        return {
            "raw_input": ticket, "sanitized_input": "", "category": "",
            "messages": [HumanMessage(content=ticket)],
            "customer_data": {}, "tool_results": [],
            "pii_detected": False, "injection_detected": False, "is_safe": True,
            "system_summary": "", "iteration_count": 0,
            "internal_notes": [], "delegation_count": 0, "next_worker": "",
            "github_draft": {}, "github_issue_url": "", "final_response": "",
        }

    pass  # disabled


SCENARIOS = {
    "1 — Billing with ID: Past Due (C-1002)": {
        "ticket": "My account C-1002 shows past due. Check it.",
        "description": "Agent classifies as billing, calls `get_customer_details`, observes CRM data, writes grounded response.",
        "steps": [
            {
                "node": "classify_node",
                "tool_calls": [],
                "category": "billing",
                "label": "Classified as billing",
            },
            {
                "node": "agent_node",
                "tool_calls": [{"name": "get_customer_details", "args": {"customer_id": "C-1002"}}],
                "category": "billing",
                "label": "Agent decides to call get_customer_details",
            },
            {
                "node": "tool_node",
                "tool_calls": [],
                "tool_results": [
                    {
                        "name": "get_customer_details",
                        "args": {"customer_id": "C-1002"},
                        "result": {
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
                            ],
                        },
                    }
                ],
                "category": "billing",
                "label": "Tool executes, returns CRM data",
            },
            {
                "node": "respond_node",
                "tool_calls": [],
                "category": "billing",
                "label": "No further tool calls → respond_node",
                "final_response": "I've reviewed account C-1002 for Arjun Mehta. The account is currently **Past Due** with an outstanding balance of **$998.00**. Two consecutive payments were missed — April and May 2026 (each $499.00). To restore your account, please visit your billing portal to settle the balance. Failed payments retry automatically for 3 days — you can also update your payment method under **Billing > Payment Methods**.",
            },
        ],
    },

    "2 — Technical: API 401 Error": {
        "ticket": "Getting 401 auth errors on every API call after SDK v3 update.",
        "description": "Agent classifies as technical, calls `search_knowledge_base`, returns grounded troubleshooting steps.",
        "steps": [
            {
                "node": "classify_node",
                "tool_calls": [],
                "category": "technical",
                "label": "Classified as technical",
            },
            {
                "node": "agent_node",
                "tool_calls": [{"name": "search_knowledge_base", "args": {"query": "API 401 authentication error SDK update"}}],
                "category": "technical",
                "label": "Agent searches the knowledge base",
            },
            {
                "node": "tool_node",
                "tool_calls": [],
                "tool_results": [
                    {
                        "name": "search_knowledge_base",
                        "args": {"query": "API 401 authentication error SDK update"},
                        "result": {
                            "matched": True,
                            "count": 2,
                            "results": [
                                "API troubleshooting: (1) Auth header must be 'Authorization: Bearer <key>' — never basic auth. (2) On 401 errors, regenerate your API key in Account > API Keys. (3) SDK v3+ requires client.initialize() before first call.",
                                "SDK compatibility: (1) SDK v3.x requires Node 18+ or Python 3.10+. (2) Migration: replace client.get() with client.fetch(). (3) Breaking changes: callback-style API removed, promises only.",
                            ],
                        },
                    }
                ],
                "category": "technical",
                "label": "Tool executes, returns matching KB articles",
            },
            {
                "node": "respond_node",
                "tool_calls": [],
                "category": "technical",
                "label": "Agent has KB data → respond_node",
                "final_response": "The 401 errors after your SDK v3 update are likely caused by a missing `client.initialize()` call. Steps to fix:\n\n1. **Add initialize call** — SDK v3+ requires `client.initialize({apiKey: 'your-key'})` before the first API call\n2. **Verify auth header** — must be `Authorization: Bearer <your-key>` (not Basic auth)\n3. **Regenerate API key** if the existing key may have expired — Account > API Keys\n4. **Migration checklist** — `client.get()` is replaced by `client.fetch()`, callbacks removed (promises only)\n\nFull migration guide: docs.nexus.io/sdk/v3-migration",
            },
        ],
    },

    "3 — Billing without customer ID": {
        "ticket": "I want to check my billing status.",
        "description": "No customer ID provided. Agent asks for it instead of calling the tool blindly — no tool call made.",
        "steps": [
            {
                "node": "classify_node",
                "tool_calls": [],
                "category": "billing",
                "label": "Classified as billing",
            },
            {
                "node": "agent_node",
                "tool_calls": [],
                "category": "billing",
                "label": "Agent has no customer ID — does not call tool blindly",
            },
            {
                "node": "respond_node",
                "tool_calls": [],
                "category": "billing",
                "label": "No tool calls → respond_node immediately",
                "final_response": "I'd be happy to check your billing status! To look up your account, I'll need your **customer ID** — it's in the format `C-XXXX` (for example, `C-1001`). You can find it in your welcome email or under Account Settings > Profile. Could you please provide it?",
            },
        ],
    },

    "4 — Invalid customer ID (C-9999)": {
        "ticket": "Can you check account C-9999 please?",
        "description": "Tool returns an error dict. Agent handles it gracefully — no crash, professional response.",
        "steps": [
            {
                "node": "classify_node",
                "tool_calls": [],
                "category": "billing",
                "label": "Classified as billing",
            },
            {
                "node": "agent_node",
                "tool_calls": [{"name": "get_customer_details", "args": {"customer_id": "C-9999"}}],
                "category": "billing",
                "label": "Agent calls get_customer_details with the provided ID",
            },
            {
                "node": "tool_node",
                "tool_calls": [],
                "tool_results": [
                    {
                        "name": "get_customer_details",
                        "args": {"customer_id": "C-9999"},
                        "result": {
                            "error": "Customer 'C-9999' not found. Please verify the ID with the customer."
                        },
                    }
                ],
                "category": "billing",
                "label": "Tool returns error dict — Layer 2 error handling",
            },
            {
                "node": "respond_node",
                "tool_calls": [],
                "category": "billing",
                "label": "Agent receives error, routes to respond_node",
                "final_response": "I wasn't able to find an account with the ID **C-9999** in our system. This could mean the ID was entered incorrectly. Could you double-check the customer ID? It should be in the format `C-XXXX` (for example, `C-1001`). You can find it in your original welcome email or under Account Settings > Profile.",
            },
        ],
    },

    "5 — Fraud report (stub handler)": {
        "ticket": "Unauthorized transactions on my account. Possible compromise.",
        "description": "Classified as fraud — routes directly to fraud_handler stub. No agent-tool loop needed.",
        "steps": [
            {
                "node": "classify_node",
                "tool_calls": [],
                "category": "fraud",
                "label": "Classified as fraud",
            },
            {
                "node": "fraud_handler",
                "tool_calls": [],
                "category": "fraud",
                "label": "Routes to fraud_handler (stub — no agent loop)",
                "final_response": "Your report of suspicious activity has been flagged for immediate review by our Security team. We will contact you within 1 hour. In the meantime, please change your password and enable 2FA if you haven't already.",
            },
        ],
    },

    "6 — General inquiry (no tools)": {
        "ticket": "How do I invite a teammate to my workspace?",
        "description": "Classified as general — routes to general_handler. No LLM reasoning, no tools.",
        "steps": [
            {
                "node": "classify_node",
                "tool_calls": [],
                "category": "general",
                "label": "Classified as general",
            },
            {
                "node": "general_handler",
                "tool_calls": [],
                "category": "general",
                "label": "Routes to general_handler — no agent loop needed",
                "final_response": "Thank you for reaching out! Your inquiry has been received and our support team will respond within 24 hours. For quick help with workspace invitations, you can also check our documentation at docs.nexus.io/workspaces.",
            },
        ],
    },

    "7 — Active account full lookup (C-1001)": {
        "ticket": "What is my current plan and last payment? Account C-1001.",
        "description": "Billing with a valid, active customer. Full CRM data returned and summarised.",
        "steps": [
            {
                "node": "classify_node",
                "tool_calls": [],
                "category": "billing",
                "label": "Classified as billing",
            },
            {
                "node": "agent_node",
                "tool_calls": [{"name": "get_customer_details", "args": {"customer_id": "C-1001"}}],
                "category": "billing",
                "label": "Agent calls get_customer_details for C-1001",
            },
            {
                "node": "tool_node",
                "tool_calls": [],
                "tool_results": [
                    {
                        "name": "get_customer_details",
                        "args": {"customer_id": "C-1001"},
                        "result": {
                            "name": "Priya Sharma",
                            "billing_status": "Active",
                            "subscription_tier": "Enterprise",
                            "last_payment_date": "2026-04-01",
                            "last_payment_amount": 4999.00,
                            "outstanding_balance": 0.00,
                            "recent_transactions": [
                                {"date": "2026-04-01", "description": "Enterprise Plan — April", "amount": 4999.00, "status": "paid"},
                                {"date": "2026-03-01", "description": "Enterprise Plan — March", "amount": 4999.00, "status": "paid"},
                            ],
                        },
                    }
                ],
                "category": "billing",
                "label": "Tool returns full CRM record",
            },
            {
                "node": "respond_node",
                "tool_calls": [],
                "category": "billing",
                "label": "Data retrieved → respond_node",
                "final_response": "Here's the account summary for **Priya Sharma** (C-1001):\n\n- **Plan:** Enterprise\n- **Status:** Active ✓\n- **Last payment:** $4,999.00 on April 1, 2026\n- **Outstanding balance:** $0.00\n\nAll payments are up to date. Your Enterprise plan renews on the 1st of each month.",
            },
        ],
    },
}


# ─────────────────────────────────────────────────────────────────────────────
# SIDEBAR
# ─────────────────────────────────────────────────────────────────────────────

with st.sidebar:
    st.markdown("## 🔧 Session 2")
    st.markdown("**Tool Binding & Execution**")
    st.divider()

    page = st.radio(
        "Navigate",
        ["🚀 Live Demo", "📚 Code Explainer"],
        label_visibility="collapsed",
    )

    st.divider()
    st.markdown('<p class="section-header">What Session 2 Adds</p>', unsafe_allow_html=True)
    st.markdown("""
<div style="font-size:13px;color:#c9d1d9;line-height:2.0;">
🗄️ <b>MOCK_CRM</b> — 3 customer records<br>
📚 <b>MOCK_KB</b> — 6 KB articles<br>
🔧 <b>@tool decorator</b> — 2 tools<br>
🔗 <b>bind_tools()</b> — LLM + tools<br>
⚙️ <b>ToolNode</b> — executes calls<br>
🔄 <b>Agent loop</b> — tool↔agent
</div>
""", unsafe_allow_html=True)

    st.divider()
    st.markdown(
        '<div style="background:#0d2137;border:1px solid #58a6ff;border-radius:6px;'
        'padding:8px 12px;font-size:12px;color:#58a6ff;">'
        '✅ Fully hardcoded — no API key required'
        '</div>',
        unsafe_allow_html=True,
    )

# ─────────────────────────────────────────────────────────────────────────────
# PAGE 1: LIVE DEMO
# ─────────────────────────────────────────────────────────────────────────────

if page == "🚀 Live Demo":
    st.markdown("## Enterprise AI Support Platform")
    st.markdown(
        "Session 2 — **Tool Binding & Execution**. "
        "Pick a scenario and watch the agent classify the ticket, decide which tools to call, "
        "execute them, and compose a data-backed response. Fully hardcoded — no API key needed."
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

    run_btn = st.button("▶  Run Agent", type="primary")

    NODE_COLORS = {
        "classify_node":  "#e3b341",
        "agent_node":     "#58a6ff",
        "tool_node":      "#3fb950",
        "respond_node":   "#a371f7",
        "fraud_handler":  "#f85149",
        "general_handler":"#8b949e",
    }

    if run_btn:
        steps = scenario["steps"]
        col_left, col_right = st.columns([3, 2], gap="large")

        # ── collect all tool calls and results across steps ──────────────
        all_tool_calls: list[dict] = []
        all_tool_results: list[dict] = []
        final_response = ""
        category = "general"

        for step in steps:
            all_tool_calls.extend(step.get("tool_calls", []))
            all_tool_results.extend(step.get("tool_results", []))
            if step.get("final_response"):
                final_response = step["final_response"]
            if step.get("category"):
                category = step["category"]

        with col_left:
            st.markdown("### Execution Trace")

            # ── render each step ─────────────────────────────────────────
            for step in steps:
                node = step["node"]
                color = NODE_COLORS.get(node, "#8b949e")
                tool_pills = "".join(
                    f'<span class="node-chip" style="background:#1a3a5c;color:#58a6ff;">🔧 {tc["name"]}</span> '
                    for tc in step.get("tool_calls", [])
                )
                st.markdown(
                    f'<div class="timeline-item">'
                    f'<div class="timeline-dot" style="background:{color};margin-top:4px;"></div>'
                    f'<div style="flex:1;">'
                    f'<code style="color:{color};font-size:13px;">{node}</code>'
                    f'{"&nbsp;" + tool_pills if tool_pills else ""}'
                    f'<div style="color:#8b949e;font-size:12px;margin-top:2px;">{step["label"]}</div>'
                    f'</div>'
                    f'</div>',
                    unsafe_allow_html=True,
                )
                if step.get("tool_results"):
                    for tr in step["tool_results"]:
                        with st.expander(f"  ↳ Result: `{tr['name']}`", expanded=False):
                            st.json(tr["result"])

            st.divider()

            # ── category badge + final response ──────────────────────────
            badge_class = f"badge-{category}" if category in ("billing", "technical", "fraud", "general") else "badge-general"
            st.markdown(f'<span class="badge {badge_class}">{category}</span>', unsafe_allow_html=True)

            if final_response:
                st.markdown("### Response")
                st.markdown(
                    f'<div style="background:#161b22;border:1px solid #30363d;'
                    f'border-radius:8px;padding:16px;color:#c9d1d9;line-height:1.7;">'
                    f'{final_response}'
                    f'</div>',
                    unsafe_allow_html=True,
                )

        with col_right:
            st.markdown("### Tool Calls")
            if not all_tool_calls:
                st.markdown(
                    '<div class="callout callout-amber">No tools called. '
                    'Expected for general/fraud tickets or billing tickets with no customer ID — '
                    'the agent asked for the ID instead of guessing.</div>',
                    unsafe_allow_html=True,
                )
            else:
                for i, tc in enumerate(all_tool_calls):
                    with st.expander(f"🔧 {tc['name']} (call {i+1})", expanded=True):
                        st.markdown("**Arguments**")
                        st.json(tc["args"])
                        result = next(
                            (r["result"] for r in all_tool_results if r["name"] == tc["name"]),
                            None,
                        )
                        if result is not None:
                            st.markdown("**Result**")
                            st.json(result)

            st.markdown("### State Snapshot")
            st.json({
                "category": category,
                "tool_calls_made": len(all_tool_calls),
                "tools_called": [tc["name"] for tc in all_tool_calls],
                "pii_detected": False,
                "is_safe": True,
                "iteration_count": 0,
            })

        # ── summary metrics ───────────────────────────────────────────────
        st.divider()
        scols = st.columns(4)
        scols[0].metric("Graph Nodes Fired", len(steps))
        scols[1].metric("Tool Calls", len(all_tool_calls))
        scols[2].metric("Category", category.title())
        scols[3].metric("Tools Used", ", ".join(set(tc["name"] for tc in all_tool_calls)) or "None")


# ─────────────────────────────────────────────────────────────────────────────
# PAGE 2: CODE EXPLAINER
# ─────────────────────────────────────────────────────────────────────────────

else:
    st.markdown("## 📚 Code Explainer — Session 2: Tool Binding")
    st.markdown(
        "Every major code element from `support_agent.py` explained side-by-side with "
        "annotated snippets, the *why*, and class takeaways."
    )

    tabs = st.tabs([
        "① Architecture",
        "② State Schema",
        "③ Mock Data",
        "④ @tool Decorator",
        "⑤ bind_tools()",
        "⑥ ToolNode",
        "⑦ Graph Nodes",
        "⑧ Graph Assembly",
        "⑨ The Loop",
        "⑩ Production Gotchas",
    ])

    # ─────────────────────────────────────────────────────────────────────
    # TAB 1 — ARCHITECTURE
    # ─────────────────────────────────────────────────────────────────────
    with tabs[0]:
        st.markdown("### The Big Picture")
        st.markdown(
            "Session 2 replaces the stub `billing_handler` and `technical_handler` from "
            "Session 1 with a real **agent-tool loop**. The graph now has 8 nodes instead of 5."
        )

        col1, col2 = st.columns(2)
        with col1:
            st.markdown("**Session 1 — Stubs**")
            st.code(
                """\
classify_node
    ├── billing   → billing_handler   (stub)
    ├── technical → technical_handler (stub)
    ├── fraud     → fraud_handler     (stub)
    └── general   → general_handler
""",
                language="text",
            )

        with col2:
            st.markdown("**Session 2 — Real Tool Loop**")
            st.code(
                """\
classify_node
    ├── billing   ─┐
    ├── technical ─┼→ agent_node ←──────────┐
    ├── fraud     → fraud_handler            │
    └── general   → general_handler          │
                                             │
         agent_node                          │
              │                              │
              ├── tool_calls? → tool_node ───┘
              └── no tools   → respond_node → END
""",
                language="text",
            )

        st.markdown(
            '<div class="callout callout-blue">'
            '<strong>Key insight:</strong> The loop between <code>agent_node</code> and '
            '<code>tool_node</code> is what makes this a <em>ReAct agent</em> (Reason + Act). '
            'The agent reasons about what tool to call, the tool executes, the result is added '
            'to state, and the agent reasons again — until no more tool calls are needed.'
            '</div>',
            unsafe_allow_html=True,
        )

        st.markdown("### Node Roles")
        node_data = {
            "classify_node": ("🟡", "Calls Gemini to classify the ticket into 4 categories", "Session 1"),
            "agent_node":     ("🔵", "Calls Gemini with tools bound — decides what to do next", "Session 2 ★"),
            "tool_node":      ("🟢", "Executes tool calls returned by agent_node", "Session 2 ★"),
            "respond_node":   ("🟣", "Extracts final AIMessage text → final_response", "Session 2 ★"),
            "fraud_handler":  ("🔴", "Stub fraud response (replaced in Session 9)", "Session 1"),
            "general_handler":("⚪", "Simple catch-all — no LLM needed", "Session 1"),
        }
        for node, (emoji, desc, session) in node_data.items():
            cols = st.columns([1, 3, 1])
            cols[0].markdown(f"{emoji} `{node}`")
            cols[1].markdown(desc)
            cols[2].markdown(f"<small style='color:#8b949e;'>{session}</small>", unsafe_allow_html=True)

        st.divider()
        st.markdown("### Why LLMs Need Tools — The Read-Only Problem")
        st.markdown(
            "An LLM is, at its core, a **text transformation function**. Token in → token out. "
            "Every capability it appears to have is an emergent property of that architecture — "
            "and that architecture has hard limits that tools are designed to close."
        )

        limitations = [
            ("🗄️ No database access", "callout-blue",
             "An LLM cannot issue a SQL query, call a Mongo <code>find()</code>, or read a Redis key. "
             "If your system needs to answer <em>\"What is this customer's current subscription tier?\"</em>, "
             "the answer must come from a database call made by external code — not the model. "
             "Any workaround that embeds customer data in the prompt will hit the token limit as the dataset grows."),
            ("🌐 No API access", "callout-green",
             "An LLM cannot make an HTTP request. It cannot call Stripe to check a payment status, "
             "Salesforce to update a lead, SendGrid to send an email, or any other external service. "
             "Every action that involves an external API must be delegated to a tool that the LLM <em>requests</em> rather than performs."),
            ("⏱️ No real-time data", "callout-amber",
             "LLM knowledge is a frozen snapshot from training. Stock prices, inventory levels, incident status, "
             "system health metrics — none of these are available at inference time. A support agent asked whether "
             "a known outage is currently affecting a customer cannot answer correctly from training data."),
            ("🧮 No deterministic execution", "callout-red",
             "LLMs are not reliable calculators — they are probabilistic text generators. Arithmetic, financial "
             "calculations, ID lookups, and database writes must be performed by code, not by the model's text generation. "
             "A model that says <em>\"your refund is $47.83\"</em> without calling a tool has hallucinated that number. "
             "Only the architecture distinguishes a computed result from a fabricated one."),
        ]
        for title, color, body in limitations:
            st.markdown(
                f'<div class="callout {color}" style="margin:6px 0;">'
                f'<strong>{title}</strong><br><span style="font-size:13px;">{body}</span>'
                f'</div>',
                unsafe_allow_html=True,
            )

        st.markdown("### The Three-Party Contract")
        st.markdown(
            "Tool calling is not a feature — it is a **three-party contract** between "
            "the Python function, the LLM, and the agent framework. If any party fails, the whole system breaks."
        )
        contract_rows = [
            ("Python Function", "Executes the actual work: queries the DB, calls the API, does the calculation. Returns a Python value.", "No real-world data reaches the agent. LLM hallucinates answers."),
            ("LLM (Gemini)", "Decides when to call a tool, which tool to call, and what arguments to pass. Reasons about the result.", "Tool is never called, or called with wrong args. Result is ignored."),
            ("Agent Framework (ToolNode)", "Intercepts LLM tool call requests, executes the Python function, captures the result, returns a ToolMessage.", "Tool calls are requested but never executed. Errors crash the graph."),
        ]
        colors3 = ["#3fb950", "#58a6ff", "#e3b341"]
        for (party, resp, failure), color in zip(contract_rows, colors3):
            st.markdown(
                f'<div style="display:flex;gap:12px;margin:5px 0;padding:10px;'
                f'background:#161b22;border-radius:6px;border-left:3px solid {color};">'
                f'<div style="min-width:200px;font-weight:700;color:{color};font-size:13px;">{party}</div>'
                f'<div>'
                f'<div style="color:#c9d1d9;font-size:13px;">{resp}</div>'
                f'<div style="color:#f85149;font-size:12px;margin-top:4px;">Without this: {failure}</div>'
                f'</div>'
                f'</div>',
                unsafe_allow_html=True,
            )

        st.markdown(
            '<div class="callout callout-amber">'
            '<strong>The LLM is always the passenger — never the driver.</strong> '
            'It requests actions. The framework executes them. The result comes back. '
            'The LLM never touches the external system directly.'
            '</div>',
            unsafe_allow_html=True,
        )

    # ─────────────────────────────────────────────────────────────────────
    # TAB 2 — STATE SCHEMA
    # ─────────────────────────────────────────────────────────────────────
    with tabs[1]:
        st.markdown("### `SupportState` — The TypedDict")
        st.markdown(
            "Every node reads from and writes to a single shared state object. "
            "LangGraph merges node return dicts into this state automatically."
        )

        st.code(
            """\
from typing import TypedDict, Annotated
import operator
from langgraph.graph.message import add_messages

class SupportState(TypedDict):

    # ── Core Input (Session 1) ───────────────────────────
    raw_input: str          # Original user message — NEVER modified
    sanitized_input: str    # PII-cleaned version (added in Session 6)

    # ── Classification (Session 1) ───────────────────────
    category: str           # technical | billing | fraud | general

    # ── Conversation History (Session 2) ★ ───────────────
    messages: Annotated[list, add_messages]   # special reducer!
    customer_data: dict                        # populated by CRM tool
    tool_results: Annotated[list, operator.add]  # append-safe list

    # ── Safety Controls (Session 6) ──────────────────────
    pii_detected: bool
    injection_detected: bool
    is_safe: bool

    # ── Memory (Sessions 3, 5) ────────────────────────────
    system_summary: str     # compressed history
    iteration_count: int    # ReAct circuit breaker counter

    # ── Multi-Agent (Sessions 8, 9) ───────────────────────
    internal_notes: Annotated[list, operator.add]
    delegation_count: int
    next_worker: str

    # ── Write Access (Sessions 10, 11) ───────────────────
    github_draft: dict
    github_issue_url: str

    # ── Output (Session 1) ───────────────────────────────
    final_response: str
""",
            language="python",
        )

        st.markdown("### The Two Special Reducers")

        c1, c2 = st.columns(2)
        with c1:
            st.markdown("**`add_messages`**")
            st.markdown(
                '<div class="callout callout-blue">'
                'Used for the <code>messages</code> field. Instead of replacing the list on '
                'each update, it <em>appends</em> new messages. This is how the full '
                'conversation history accumulates across agent ↔ tool loop iterations.'
                '</div>',
                unsafe_allow_html=True,
            )
            st.code(
                """\
# Without reducer — would OVERWRITE the list:
messages: list  # ❌ loses history

# With add_messages — APPENDS new messages:
messages: Annotated[list, add_messages]  # ✅
""",
                language="python",
            )

        with c2:
            st.markdown("**`operator.add`**")
            st.markdown(
                '<div class="callout callout-green">'
                'Used for <code>tool_results</code> and <code>internal_notes</code>. '
                'Works like Python\'s <code>+</code> on lists — each node can append '
                'items safely without overwriting results from parallel branches.'
                '</div>',
                unsafe_allow_html=True,
            )
            st.code(
                """\
import operator

# Append-safe list — concurrent nodes both write safely:
tool_results: Annotated[list, operator.add]  # ✅

# ── How it works internally ──
# existing = [result_A]
# node returns {"tool_results": [result_B]}
# LangGraph calls operator.add(existing, [result_B])
# → [result_A, result_B]   ← never overwrites
""",
                language="python",
            )

        st.markdown(
            '<div class="callout callout-amber">'
            '<strong>Class takeaway:</strong> The schema is defined once and spans ALL 12 sessions. '
            'New sessions only ADD fields — nothing is ever removed. '
            'This is intentional: it lets you see the full roadmap in the type definition '
            'and ensures backward compatibility as the agent grows.'
            '</div>',
            unsafe_allow_html=True,
        )

    # ─────────────────────────────────────────────────────────────────────
    # TAB 3 — MOCK DATA
    # ─────────────────────────────────────────────────────────────────────
    with tabs[2]:
        st.markdown("### Mock Data — CRM and Knowledge Base")
        st.markdown(
            "Real agents connect to databases and APIs. For this class we use "
            "in-memory Python dicts that simulate a CRM and a knowledge base."
        )

        st.markdown("#### `MOCK_CRM` — Customer Records")
        st.code(
            """\
MOCK_CRM = {
    'C-1001': {
        # ── NEEDED FIELDS (returned to LLM) ──────────────────────────
        'name':                 'Priya Sharma',
        'billing_status':       'Active',
        'subscription_tier':    'Enterprise',
        'last_payment_date':    '2026-04-01',
        'last_payment_amount':  4999.00,
        'outstanding_balance':  0.00,
        'recent_transactions':  [...],

        # ── NOISY FIELDS (filtered OUT before returning to LLM) ──────
        'internal_crm_id':        'CRM-88123',   # internal — irrelevant
        'sales_rep_code':         'SR-042',       # internal
        'geo_region_tag':         'APAC',         # irrelevant to user
        'last_login_ip':          '192.168.10.5', # PII risk
        'feature_flag_cohort':    'beta-v2',      # internal
        'data_warehouse_sync_ts': '2026-05-14...', # internal
    },
    'C-1002': { ... },   # Arjun Mehta — Past Due
    'C-1003': { ... },   # Kavya Nair  — Starter
}
""",
            language="python",
        )
        st.markdown(
            '<div class="callout callout-red">'
            '<strong>Why separate needed vs noisy fields?</strong> The tool\'s Layer 3 '
            'filter strips noisy fields before returning data to the LLM. This prevents '
            'the agent from leaking internal IDs, IP addresses, or feature flags into '
            'customer responses. It also reduces token count and hallucination risk.'
            '</div>',
            unsafe_allow_html=True,
        )

        st.markdown("#### `MOCK_KB` — Knowledge Base Articles")
        st.code(
            """\
MOCK_KB = {
    'api':    'API troubleshooting: check rate limits, auth header format...',
    'login':  'Login troubleshooting: clear cache, MFA codes, password reset...',
    'billing':'Billing help: invoice portal, payment methods, refund policy...',
    'update': 'Post-update issues: clear cache, rollback procedure, changelog...',
    '2fa':    '2FA help: backup codes, lost device, TOTP apps supported...',
    'sdk':    'SDK guide: v3 migration, Node/Python requirements...',
}
""",
            language="python",
        )
        st.markdown(
            '<div class="callout callout-blue">'
            'The KB search is intentionally simple — keyword matching against dict keys. '
            'In production this would be a vector similarity search (embeddings). '
            'The agent doesn\'t know or care how the search works internally; '
            'it only sees the docstring schema and the returned dict.'
            '</div>',
            unsafe_allow_html=True,
        )

    # ─────────────────────────────────────────────────────────────────────
    # TAB 4 — @tool DECORATOR
    # ─────────────────────────────────────────────────────────────────────
    with tabs[3]:
        st.markdown("### The `@tool` Decorator")
        st.markdown(
            "The `@tool` decorator from `langchain_core.tools` wraps a Python function "
            "and makes it callable by an LLM. The **docstring becomes the schema** "
            "that the model reads to decide when and how to call the tool."
        )

        st.code(
            """\
from langchain_core.tools import tool

@tool
def get_customer_details(customer_id: str) -> dict:
    \"\"\"
    WHAT:
        Retrieves billing status, subscription tier, last payment date,
        outstanding balance, and recent transaction history.

    WHEN:
        Call this tool when the query involves billing, payment status,
        invoice disputes, or account standing. Always call BEFORE answering
        any billing question.

    FORMAT:
        customer_id must be 'C-XXXX' e.g. 'C-1001', 'C-1042'.
        Extract from the user message.
        If not present, ask the user BEFORE calling.
        Never guess or fabricate a customer_id.

    RETURN:
        Dict with: name, billing_status, subscription_tier,
        last_payment_date, last_payment_amount, outstanding_balance,
        recent_transactions.
        On any failure: dict with single 'error' key.
    \"\"\"
    # ── Layer 1: Argument validation ──────────────────────────────────
    if not customer_id or not isinstance(customer_id, str):
        return {'error': "customer_id must be a non-empty string."}
    cid = customer_id.strip().upper()
    if not cid.startswith('C-'):
        return {'error': f"Invalid format: '{customer_id}'. Expected 'C-XXXX'."}

    # ── Layer 2: Database lookup with error handling ───────────────────
    try:
        raw = MOCK_CRM.get(cid)
        if raw is None:
            return {'error': f"Customer '{cid}' not found."}
    except Exception as e:
        return {'error': f"CRM lookup failed: {type(e).__name__}."}

    # ── Layer 3: Data filtering ────────────────────────────────────────
    NEEDED = {'name', 'billing_status', 'subscription_tier',
              'last_payment_date', 'last_payment_amount',
              'outstanding_balance', 'recent_transactions'}
    filtered = {k: v for k, v in raw.items() if k in NEEDED}
    filtered['recent_transactions'] = filtered.get('recent_transactions', [])[:3]
    return filtered
""",
            language="python",
        )

        st.markdown("### The 3-Layer Defense Pattern")

        for i, (title, color, detail) in enumerate([
            ("Layer 1 — Argument Validation", "callout-amber",
             "Check types, formats, and required fields <em>before</em> touching any data source. "
             "Return an error dict immediately if validation fails. This prevents bad data from "
             "propagating into downstream layers."),
            ("Layer 2 — Database Lookup with Error Handling", "callout-blue",
             "Wrap every external call in a try/except. Return a structured error dict on failure "
             "rather than raising an exception. This keeps the agent graph from crashing — the LLM "
             "receives the error and can respond gracefully to the user."),
            ("Layer 3 — Data Filtering", "callout-green",
             "Strip internal, noisy, or sensitive fields before returning data to the LLM. "
             "This prevents PII leakage, reduces token count, and stops the model from "
             "mentioning internal IDs or system details in its response."),
        ], 1):
            st.markdown(
                f'<div class="callout {color}">'
                f'<strong>Layer {i}: {title}</strong><br>{detail}'
                f'</div>',
                unsafe_allow_html=True,
            )

        st.markdown("### Why the Docstring Is the Schema")
        st.markdown(
            "When you call `llm.bind_tools(TOOLS)`, LangGraph serialises each tool's "
            "signature and docstring into a JSON tool-spec that gets sent to the model "
            "in every request. The model literally reads your docstring to decide:"
        )
        col1, col2, col3 = st.columns(3)
        col1.markdown(
            '<div class="callout callout-blue" style="text-align:center;">'
            '📋<br><strong>WHAT</strong><br>What does this tool return?'
            '</div>',
            unsafe_allow_html=True,
        )
        col2.markdown(
            '<div class="callout callout-green" style="text-align:center;">'
            '⏰<br><strong>WHEN</strong><br>Should I call it for this ticket?'
            '</div>',
            unsafe_allow_html=True,
        )
        col3.markdown(
            '<div class="callout callout-amber" style="text-align:center;">'
            '✏️<br><strong>FORMAT</strong><br>What arguments should I pass?'
            '</div>',
            unsafe_allow_html=True,
        )

        st.markdown("### The 4 Questions Every Docstring Must Answer")
        st.markdown(
            "The LLM has **no access to the Python source code** of your function. "
            "Its entire understanding of the tool comes from the docstring and parameter types. "
            "A production docstring must answer these four questions — in this order:"
        )
        questions = [
            ("1. What does this tool do?",
             "Describe the action, not the implementation.",
             '✅ <code>"Retrieves a customer\'s billing information from the CRM database"</code>',
             '❌ <code>"Queries the PostgreSQL customers table"</code> — leaks DB internals'),
            ("2. When should the LLM call it?",
             "Be explicit about triggering conditions.",
             '✅ <code>"Call when the query involves billing, invoices, payment status, or subscriptions"</code>',
             '❌ <code>"Use for customer data"</code> — too vague, model will guess wrong'),
            ("3. What does each parameter mean?",
             "Describe semantic meaning and expected format.",
             '✅ <code>"customer_id: Unique identifier in format \'C-XXXX\', e.g. \'C-1001\'"</code>',
             '❌ <code>"customer_id: customer id"</code> — model will pass wrong formats'),
            ("4. What does it return?",
             "The LLM needs to know what it will receive to reason about it correctly.",
             '✅ <code>"Returns dict with billing_status, last_payment_date, outstanding_balance"</code>',
             '❌ (silence) — model has to guess the structure and may misread fields'),
        ]
        for q, rule, good, bad in questions:
            st.markdown(
                f'<div style="background:#161b22;border:1px solid #30363d;border-radius:6px;'
                f'padding:12px;margin:6px 0;">'
                f'<strong style="color:#c9d1d9;">{q}</strong> '
                f'<span style="color:#8b949e;font-size:13px;">— {rule}</span><br>'
                f'<div style="margin-top:6px;font-size:13px;">{good}</div>'
                f'<div style="margin-top:4px;font-size:13px;color:#8b949e;">{bad}</div>'
                f'</div>',
                unsafe_allow_html=True,
            )

        st.markdown("### Good vs Bad Docstrings — Impact on LLM Behaviour")
        docstring_rows = [
            ("Missing", "(no docstring)", "callout-red", "LLM never knows when to call the tool. Calls it randomly or never."),
            ("Too Vague", '"Gets customer info."', "callout-red", "LLM may call for unrelated queries. Wrong arguments likely."),
            ("Implementation-leaking", '"Queries the PostgreSQL customers table by joining on customer_id FK."', "callout-amber", "LLM reasons about DB schema instead of tool contract. Fragile when schema changes."),
            ("Production-Grade", '"Retrieves billing status... Call when query involves billing. customer_id must be C-XXXX."', "callout-green", "LLM calls at correct time, passes correct args, reasons correctly about result."),
        ]
        for quality, example, color, behaviour in docstring_rows:
            st.markdown(
                f'<div class="callout {color}" style="margin:4px 0;display:flex;gap:12px;">'
                f'<div style="min-width:160px;font-weight:700;">{quality}</div>'
                f'<div>'
                f'<code style="font-size:12px;">{example}</code><br>'
                f'<span style="font-size:13px;">{behaviour}</span>'
                f'</div>'
                f'</div>',
                unsafe_allow_html=True,
            )

    # ─────────────────────────────────────────────────────────────────────
    # TAB 5 — bind_tools()
    # ─────────────────────────────────────────────────────────────────────
    with tabs[4]:
        st.markdown("### `llm.bind_tools()` — Connecting Tools to the LLM")

        st.code(
            """\
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.tools import tool

llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=0)

# Define your tools
TOOLS = [get_customer_details, search_knowledge_base]

# Bind the tools to the LLM
llm_with_tools = llm.bind_tools(TOOLS)
#                    ^^^^^^^^^
# This returns a new LLM instance that will include the tool
# specifications in every API request automatically.
""",
            language="python",
        )

        st.markdown("### What Happens Under the Hood")

        steps_html = ""
        for step_num, (title, body) in enumerate([
            ("bind_tools() serialises each tool",
             "Converts the Python function signature + docstring into a JSON tool spec "
             "in the format the model API expects (e.g., OpenAI function_call schema, "
             "Gemini tool_config)."),
            ("Every llm_with_tools.invoke() includes the specs",
             "The serialised tool specs are appended to the API request automatically — "
             "you don't have to include them manually each time."),
            ("Model decides whether to call a tool",
             "The model either generates a text response OR returns a structured "
             "<code>tool_calls</code> list with the tool name and arguments it wants to use."),
            ("LangGraph routes based on tool_calls",
             "The <code>route_after_agent</code> function checks if the last message has "
             "<code>tool_calls</code>. If yes → <code>tool_node</code>. If no → "
             "<code>respond_node</code>."),
        ], 1):
            steps_html += (
                f'<div style="display:flex;gap:12px;margin:8px 0;">'
                f'<div style="min-width:28px;height:28px;border-radius:50%;'
                f'background:#58a6ff;color:#000;display:flex;align-items:center;'
                f'justify-content:center;font-weight:700;font-size:13px;flex-shrink:0;">'
                f'{step_num}</div>'
                f'<div style="padding-top:4px;">'
                f'<strong style="color:#c9d1d9;">{title}</strong><br>'
                f'<span style="color:#8b949e;font-size:14px;">{body}</span>'
                f'</div></div>'
            )
        st.markdown(steps_html, unsafe_allow_html=True)

        st.markdown("### Plain LLM vs Tool-Bound LLM")
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("**Plain `llm`**")
            st.code(
                """\
# classify_node uses the plain LLM
# — no tools, just text generation
response = llm.invoke([
    SystemMessage(content="Classify into..."),
    HumanMessage(content=state["raw_input"]),
])

# response.content → "billing"  (just text)
# response.tool_calls → None
""",
                language="python",
            )
        with c2:
            st.markdown("**`llm_with_tools`**")
            st.code(
                """\
# agent_node uses the tool-bound LLM
response = llm_with_tools.invoke(messages_to_send)

# Two possible outcomes:

# Outcome A — wants to call a tool:
# response.content → ""  (no text yet)
# response.tool_calls → [
#   {"name": "get_customer_details",
#    "args": {"customer_id": "C-1002"},
#    "id": "call_xyz"}
# ]

# Outcome B — has enough info to answer:
# response.content → "Your account C-1002..."
# response.tool_calls → []
""",
                language="python",
            )

        st.markdown("### LLM Output Structure — The 4 Response Types")
        st.markdown(
            "When a tool-bound LLM is invoked, it can produce **four distinct output types**. "
            "Your `route_after_agent` function only needs to check one thing: is `tool_calls` non-empty?"
        )
        response_types = [
            ("Pure Text", '`"Your subscription renews on..."` ', "[] (empty)", "LLM can answer from context. No tool needed."),
            ("Pure Tool Call", '`""` or `None`', '[`{name: "get_customer_details", args: {...}, id: "call_abc"}`]', "LLM determines a tool call is necessary. No answer possible without data."),
            ("Text + Tool Call", '`"Let me look that up…"`', "[{...}]", "LLM narrates its action. Common with chain-of-thought prompting."),
            ("Multiple Tool Calls", '`""` or `None`', "[{...}, {...}]", "LLM needs multiple data sources simultaneously. ToolNode handles all of them."),
        ]
        header_cols = st.columns([2, 3, 3, 3])
        for col, header in zip(header_cols, ["Response Type", "AIMessage.content", "AIMessage.tool_calls", "When This Happens"]):
            col.markdown(f"<small style='color:#8b949e;font-weight:700;text-transform:uppercase;'>{header}</small>", unsafe_allow_html=True)
        colors_rt = ["#8b949e", "#58a6ff", "#a371f7", "#e3b341"]
        for (rtype, content, tool_calls, when), color in zip(response_types, colors_rt):
            row = st.columns([2, 3, 3, 3])
            row[0].markdown(f"<span style='color:{color};font-weight:600;'>{rtype}</span>", unsafe_allow_html=True)
            row[1].markdown(f"<code style='font-size:12px;'>{content}</code>", unsafe_allow_html=True)
            row[2].markdown(f"<code style='font-size:11px;'>{tool_calls}</code>", unsafe_allow_html=True)
            row[3].markdown(f"<span style='font-size:13px;color:#8b949e;'>{when}</span>", unsafe_allow_html=True)

        st.divider()
        st.markdown(
            '<div class="callout callout-amber">'
            '<strong>Class takeaway:</strong> <code>bind_tools()</code> is a one-liner, but it '
            'fundamentally changes the model\'s behaviour. The same Gemini model now returns '
            'structured tool call objects instead of free text — LangGraph uses these objects '
            'to drive the next routing decision. At <code>temperature=0</code>, this decision '
            'is deterministic: the same ticket will always produce the same tool call.'
            '</div>',
            unsafe_allow_html=True,
        )

    # ─────────────────────────────────────────────────────────────────────
    # TAB 6 — ToolNode
    # ─────────────────────────────────────────────────────────────────────
    with tabs[5]:
        st.markdown("### `ToolNode` — Executing Tool Calls")

        st.code(
            """\
from langgraph.prebuilt import ToolNode

# One line: create an executor for your tools
tool_node = ToolNode(tools=TOOLS)
# TOOLS = [get_customer_details, search_knowledge_base]

# Add it to the graph as a regular node
builder.add_node("tool_node", tool_node)
""",
            language="python",
        )

        st.markdown(
            '<div class="callout callout-blue">'
            '<code>ToolNode</code> is a prebuilt LangGraph component. You give it your list of '
            'tool functions and it handles everything: parsing the tool call arguments from the '
            'AIMessage, routing to the right function, executing it, and packaging the result '
            'as a <code>ToolMessage</code> that gets added back to <code>state.messages</code>.'
            '</div>',
            unsafe_allow_html=True,
        )

        st.markdown("### What ToolNode Does Internally")
        st.code(
            """\
# Pseudo-code showing what ToolNode does on each invocation:

def tool_node(state):
    last_message = state["messages"][-1]   # the AIMessage with tool_calls

    tool_messages = []
    for tool_call in last_message.tool_calls:
        # Find the matching function
        fn = {t.name: t for t in TOOLS}[tool_call["name"]]

        # Execute it with the provided args
        result = fn.invoke(tool_call["args"])

        # Package result as a ToolMessage
        tool_messages.append(
            ToolMessage(
                content=json.dumps(result),
                tool_call_id=tool_call["id"],   # links back to the call
            )
        )

    # Return ToolMessages — add_messages reducer appends them to history
    return {"messages": tool_messages}
""",
            language="python",
        )

        st.markdown("### The Message Flow")
        flow_steps = [
            ("HumanMessage", "#3fb950",
             '"My account C-1002 shows past due"  ← from the user'),
            ("AIMessage (with tool_calls)", "#58a6ff",
             'tool_calls=[{"name": "get_customer_details", "args": {"customer_id": "C-1002"}}]'),
            ("ToolMessage", "#e3b341",
             'content=\'{"name": "Arjun Mehta", "billing_status": "Past Due", "outstanding_balance": 998.0, ...}\''),
            ("AIMessage (final)", "#a371f7",
             '"Your account C-1002 is Past Due with an outstanding balance of $998..."'),
        ]
        for label, color, desc in flow_steps:
            st.markdown(
                f'<div style="display:flex;align-items:start;gap:10px;margin:6px 0;">'
                f'<span style="background:{color};color:#000;padding:2px 8px;border-radius:4px;'
                f'font-size:11px;font-weight:700;white-space:nowrap;margin-top:2px;">{label}</span>'
                f'<code style="color:#8b949e;font-size:12px;">{desc}</code>'
                f'</div>',
                unsafe_allow_html=True,
            )

        st.divider()
        st.markdown("### Error Handling — The Three Patterns")
        st.markdown(
            "Every tool function is a **boundary** between your Python runtime and the LLM's "
            "reasoning environment. At that boundary you must translate between two error systems: "
            "Python exceptions (for your runtime) and structured error dicts (for the LLM). "
            "**Never let raw Python exceptions cross this boundary.**"
        )
        st.code(
            """\
# ❌ WRONG — "Silent Swallow": error is hidden, LLM receives empty dict
def get_customer_details(customer_id: str) -> dict:
    try:
        return db.query(customer_id)
    except Exception:
        return {}   # LLM gets {} and has NO idea what happened
                    # It may hallucinate data to fill the gap


# ❌ WRONG — Exception propagates: crashes the entire graph
def get_customer_details(customer_id: str) -> dict:
    return db.query(customer_id)   # any DB error = graph crash


# ✅ CORRECT — Error is caught and communicated to the LLM
def get_customer_details(customer_id: str) -> dict:
    try:
        return db.query(customer_id)
    except CustomerNotFoundError:
        return {"error": f"Customer {customer_id} not found in CRM."}
    except Exception as e:
        return {"error": f"CRM lookup failed: {type(e).__name__}. Escalate to support."}
""",
            language="python",
        )
        st.markdown(
            '<div class="callout callout-red">'
            '<strong>Why empty dict is worse than an error dict:</strong> '
            'The LLM receives <code>{}</code> and interprets it as "the tool succeeded but '
            'returned no data." It then fabricates plausible-sounding account details to fill '
            'the gap — a confident hallucination that is harder to detect than an obvious error. '
            'Always return <code>{"error": "..."}</code> on failure. The LLM can reason about '
            'an explicit error. It cannot detect an empty dict as a failure signal.'
            '</div>',
            unsafe_allow_html=True,
        )

        st.markdown("### Failure Scenarios & Resilience Patterns")
        failures = [
            ("Database connection timeout", "Exception propagates, graph crashes, user gets 500 error",
             '<code>try/except</code> with timeout; return <code>{"error": "CRM temporarily unavailable"}</code>'),
            ("Customer ID not found", "KeyError propagates or empty dict returned; LLM hallucinates data",
             'Explicit not-found check; return <code>{"error": "Customer ID not found"}</code>'),
            ("Invalid argument format", "ValueError or TypeError inside tool; graph crash",
             'Validate args at tool entry; return <code>{"error": "Invalid customer_id format"}</code>'),
            ("LLM hallucinates argument", "Tool called with nonsense value; unexpected exception",
             'Strict arg validation in tool + informative error ToolMessage returned to LLM'),
            ("Tool takes too long", "Graph hangs indefinitely waiting for tool response",
             'Wrap DB/API calls with timeout; return timeout error message'),
        ]
        for scenario, wrong, fix in failures:
            st.markdown(
                f'<div style="display:flex;gap:10px;margin:4px 0;padding:10px;'
                f'background:#161b22;border-radius:6px;border-left:3px solid #30363d;">'
                f'<div style="min-width:200px;font-weight:600;color:#c9d1d9;font-size:13px;">{scenario}</div>'
                f'<div style="flex:1;">'
                f'<div style="color:#f85149;font-size:12px;">Without handling: {wrong}</div>'
                f'<div style="color:#3fb950;font-size:12px;margin-top:4px;">Fix: {fix}</div>'
                f'</div>'
                f'</div>',
                unsafe_allow_html=True,
            )

    # ─────────────────────────────────────────────────────────────────────
    # TAB 7 — GRAPH NODES
    # ─────────────────────────────────────────────────────────────────────
    with tabs[6]:
        st.markdown("### The Four Session-2 Nodes")

        with st.expander("**`classify_node`** — Ticket Classifier (Session 1, permanent)", expanded=True):
            st.code(
                """\
def classify_node(state: SupportState) -> dict:
    system_prompt = (
        "Classify into EXACTLY ONE of: technical, billing, fraud, general. "
        "Respond with EXACTLY ONE WORD. No punctuation. No explanation."
    )

    response = llm.invoke([                    # plain LLM — no tools
        SystemMessage(content=system_prompt),
        HumanMessage(content=state["raw_input"]),
    ])

    # Layer 1 — normalize whitespace and punctuation
    raw = response.content.strip().lower().rstrip(".,!?")

    # Layer 2 — validate against known categories, default to "general"
    VALID = {"technical", "billing", "fraud", "general"}
    if raw not in VALID:
        raw = "general"

    return {
        "category": raw,
        "sanitized_input": state["raw_input"],  # pass-through until Session 6
        "iteration_count": 0,                   # reset for every new ticket
        "is_safe": True,                         # overridden in Session 6
    }
""",
                language="python",
            )
            st.markdown(
                '<div class="callout callout-amber">This node uses the <strong>plain</strong> '
                '<code>llm</code>, not <code>llm_with_tools</code>. Classification is a pure '
                'generation task — no tools needed, and binding them would waste tokens and '
                'introduce the risk of the model trying to call a tool mid-classification.</div>',
                unsafe_allow_html=True,
            )

        with st.expander("**`agent_node`** — The Reasoning Core (Session 2 ★)", expanded=True):
            st.code(
                """\
def agent_node(state: SupportState) -> dict:
    system_prompt = (
        "You are a senior customer support specialist...\\n\\n"
        "TOOL: get_customer_details\\n"
        "  - Call for ANY billing or account query.\\n"
        "  - ALWAYS call before answering billing questions.\\n"
        "  - If customer_id is not in the message: ask the user for it.\\n\\n"
        "TOOL: search_knowledge_base\\n"
        "  - Call for ANY technical issue before responding.\\n"
        "  - Use specific technical keywords."
    )

    messages_to_send = [
        SystemMessage(content=system_prompt),
        *state.get('messages', []),        # full conversation history
    ]

    response = llm_with_tools.invoke(messages_to_send)
    # ↑ Uses the tool-bound LLM — may return tool_calls or final text

    return {'messages': [response]}
    # ↑ add_messages reducer APPENDS the AIMessage to state.messages
""",
                language="python",
            )

        with st.expander("**`route_after_agent`** — The Loop Controller (Session 2 ★)", expanded=True):
            st.code(
                """\
def route_after_agent(state: SupportState) -> str:
    \"\"\"
    Pure Python. Zero LLM calls. Zero business logic.
    Reads the last message and routes based on tool_calls presence.
    \"\"\"
    messages = state.get('messages', [])
    if not messages:
        return 'respond_node'

    last = messages[-1]
    has_tools = hasattr(last, 'tool_calls') and bool(last.tool_calls)

    destination = 'tool_node' if has_tools else 'respond_node'
    return destination
""",
                language="python",
            )
            st.markdown(
                '<div class="callout callout-green">'
                'This is the heart of the loop. It costs nothing (no LLM call), '
                'runs in microseconds, and is completely deterministic. '
                'The entire ReAct pattern reduces to: <em>"did the model ask for a tool? route there. '
                'otherwise, we\'re done."</em>'
                '</div>',
                unsafe_allow_html=True,
            )

        with st.expander("**`respond_node`** — Final Response Extractor (Session 2 ★)"):
            st.code(
                """\
def respond_node(state: SupportState) -> dict:
    \"\"\"
    Walks messages in reverse to find the last AIMessage with content.
    Gemini may return a list of content blocks — we extract the text parts.
    \"\"\"
    messages = state.get('messages', [])
    final = ''

    for msg in reversed(messages):
        if isinstance(msg, AIMessage) and msg.content:
            content = msg.content

            # Gemini-specific: content may be a list of blocks
            if isinstance(content, list):
                parts = []
                for block in content:
                    if isinstance(block, dict) and 'text' in block:
                        parts.append(block['text'])
                    elif isinstance(block, str):
                        parts.append(block)
                final = ' '.join(parts).strip()
            else:
                final = str(content)

            if final:
                break

    return {'final_response': final}
""",
                language="python",
            )

    # ─────────────────────────────────────────────────────────────────────
    # TAB 8 — GRAPH ASSEMBLY
    # ─────────────────────────────────────────────────────────────────────
    with tabs[7]:
        st.markdown("### Graph Assembly — Wiring It All Together")

        st.code(
            """\
from langgraph.graph import StateGraph, END

def build_graph():
    builder = StateGraph(SupportState)

    # ── 1. Register nodes ────────────────────────────────────────────
    builder.add_node("classify_node",    classify_node)
    builder.add_node("agent_node",       agent_node)
    builder.add_node("tool_node",        tool_node)
    builder.add_node("respond_node",     respond_node)
    builder.add_node("fraud_handler",    fraud_handler)
    builder.add_node("general_handler",  general_handler)
    # Session 1 stubs (never reached, but registered to avoid orphan errors)
    builder.add_node("technical_handler", technical_handler)
    builder.add_node("billing_handler",   billing_handler)

    # ── 2. Set entry point ───────────────────────────────────────────
    builder.set_entry_point("classify_node")

    # ── 3. Conditional edge from classifier ─────────────────────────
    builder.add_conditional_edges(
        "classify_node",         # source node
        route_by_category,       # routing function → returns a string
        {                        # map return value → destination node
            "technical_handler": "agent_node",   # ← both go to agent
            "billing_handler":   "agent_node",
            "fraud_handler":     "fraud_handler",
            "general_handler":   "general_handler",
        }
    )

    # ── 4. The agent-tool loop ───────────────────────────────────────
    builder.add_conditional_edges(
        "agent_node",
        route_after_agent,
        {
            "tool_node":    "tool_node",
            "respond_node": "respond_node",
        }
    )
    builder.add_edge("tool_node", "agent_node")  # ← loop back!

    # ── 5. Terminal edges ────────────────────────────────────────────
    builder.add_edge("respond_node",     END)
    builder.add_edge("fraud_handler",    END)
    builder.add_edge("general_handler",  END)
    builder.add_edge("technical_handler", END)
    builder.add_edge("billing_handler",   END)

    return builder.compile()

graph = build_graph()
""",
            language="python",
        )

        st.markdown("### Key Concepts in This Function")

        concepts = [
            ("add_node(name, fn)", "callout-blue",
             "Registers a function as a node. The name is the string used in edges. "
             "Any function that takes a state dict and returns a partial state dict can be a node."),
            ("set_entry_point(name)", "callout-green",
             "Tells LangGraph which node to run first. Equivalent to adding an edge from the "
             "implicit START node. There is exactly one entry point per graph."),
            ("add_conditional_edges(source, fn, map)", "callout-amber",
             "The routing function <code>fn</code> is called with the current state and returns a "
             "string. The map tells LangGraph which node to go to for each returned string. "
             "This is how all branching logic is expressed in LangGraph."),
            ("add_edge(source, target)", "callout-blue",
             "Deterministic edge — always routes from source to target. No conditional logic. "
             "Used for the tool→agent loop and all terminal edges to END."),
            ("builder.compile()", "callout-green",
             "Validates the graph (no orphan nodes, entry point set, no dead ends) and returns "
             "a compiled <code>CompiledStateGraph</code> that you can call .invoke() or "
             ".stream() on."),
        ]
        for name, color, desc in concepts:
            st.markdown(
                f'<div class="callout {color}" style="margin:6px 0;">'
                f'<code style="font-size:13px;">{name}</code><br>'
                f'<span style="font-size:13px;">{desc}</span>'
                f'</div>',
                unsafe_allow_html=True,
            )

    # ─────────────────────────────────────────────────────────────────────
    # TAB 9 — THE LOOP
    # ─────────────────────────────────────────────────────────────────────
    with tabs[8]:
        st.markdown("### The Agent-Tool Loop End-to-End")
        st.markdown(
            "This is the core Session 2 insight: how a single request flows "
            "through multiple nodes until the agent has everything it needs."
        )

        st.markdown("#### Example: `\"My account C-1002 shows past due. Check it.\"`")

        iterations = [
            {
                "step": "① Classify",
                "node": "classify_node",
                "color": "#e3b341",
                "action": "Gemini reads the ticket → returns `billing`",
                "state_change": '`category = "billing"`',
            },
            {
                "step": "② Route",
                "node": "route_by_category",
                "color": "#8b949e",
                "action": '`"billing"` → maps to `agent_node`',
                "state_change": "(no state change — pure routing function)",
            },
            {
                "step": "③ Agent (turn 1)",
                "node": "agent_node",
                "color": "#58a6ff",
                "action": "Gemini sees billing ticket + `C-1002` → decides to call `get_customer_details`",
                "state_change": '`messages` gets AIMessage with `tool_calls=[{"name":"get_customer_details","args":{"customer_id":"C-1002"}}]`',
            },
            {
                "step": "④ Route after agent",
                "node": "route_after_agent",
                "color": "#8b949e",
                "action": "`tool_calls` present → routes to `tool_node`",
                "state_change": "(no state change — pure routing function)",
            },
            {
                "step": "⑤ Tool execution",
                "node": "tool_node",
                "color": "#3fb950",
                "action": 'Calls `get_customer_details("C-1002")` → returns `{"name":"Arjun Mehta","billing_status":"Past Due","outstanding_balance":998.0,...}`',
                "state_change": '`messages` gets ToolMessage with the CRM result',
            },
            {
                "step": "⑥ Agent (turn 2)",
                "node": "agent_node",
                "color": "#58a6ff",
                "action": "Gemini sees CRM data → has enough info → generates final response text",
                "state_change": '`messages` gets AIMessage with content (no tool_calls this time)',
            },
            {
                "step": "⑦ Route after agent",
                "node": "route_after_agent",
                "color": "#8b949e",
                "action": "No `tool_calls` → routes to `respond_node`",
                "state_change": "(no state change)",
            },
            {
                "step": "⑧ Respond",
                "node": "respond_node",
                "color": "#a371f7",
                "action": "Extracts text from last AIMessage",
                "state_change": '`final_response = "Your account C-1002 is Past Due..."` → END',
            },
        ]

        for item in iterations:
            st.markdown(
                f'<div style="display:flex;gap:14px;margin:4px 0;padding:10px;'
                f'background:#161b22;border-radius:6px;border-left:3px solid {item["color"]};">'
                f'<div style="min-width:130px;font-weight:700;color:{item["color"]};font-size:13px;">'
                f'{item["step"]}<br>'
                f'<code style="font-size:10px;color:#8b949e;font-weight:400;">{item["node"]}</code>'
                f'</div>'
                f'<div>'
                f'<div style="color:#c9d1d9;font-size:13px;">{item["action"]}</div>'
                f'<div style="color:#8b949e;font-size:12px;margin-top:4px;">'
                f'State: <code>{item["state_change"]}</code></div>'
                f'</div>'
                f'</div>',
                unsafe_allow_html=True,
            )

        st.markdown("#### What Makes This Powerful")

        points = [
            ("🔄 Variable-length reasoning",
             "The loop runs as many iterations as needed. For complex tickets it might call 3 "
             "tools. For simple ones it might call none. The graph handles both identically."),
            ("🧠 Stateful context",
             "Every tool result is appended to <code>messages</code> via <code>add_messages</code>. "
             "When agent_node runs again it sees the full history — its own previous thoughts "
             "AND the tool results — so it can reason across multiple steps."),
            ("🛡️ Error resilience",
             "Tools return error dicts (not exceptions). The ToolMessage carries the error back "
             "to the agent. The agent can then apologise or ask for corrected input — "
             "the graph never crashes."),
            ("📦 Separation of concerns",
             "The LLM decides <em>what</em> to do. The tools decide <em>how</em> to do it. "
             "LangGraph decides <em>where</em> to route next. Each layer is independently "
             "testable and replaceable."),
        ]
        for icon_title, desc in points:
            st.markdown(
                f'<div class="callout callout-blue" style="margin:6px 0;">'
                f'<strong>{icon_title}</strong><br>'
                f'<span style="font-size:13px;">{desc}</span>'
                f'</div>',
                unsafe_allow_html=True,
            )

        st.markdown("#### Session 3 Preview")
        st.markdown(
            '<div class="callout callout-amber">'
            'The loop as built here has no safety limits — it can run forever if the agent '
            'keeps calling tools in a loop. Session 3 adds three safety layers on top of '
            '<code>agent_node</code>: (1) a circuit breaker that fires at MAX_ITERATIONS=5, '
            '(2) a context trimmer that prevents token explosion, and (3) duplicate tool call '
            'detection that catches infinite loops. The core loop logic stays unchanged.'
            '</div>',
            unsafe_allow_html=True,
        )

    # ─────────────────────────────────────────────────────────────────────
    # TAB 10 — PRODUCTION GOTCHAS
    # ─────────────────────────────────────────────────────────────────────
    with tabs[9]:
        st.markdown("### Production Gotchas & Critical Failure Modes")
        st.markdown(
            "These failure modes are **not theoretical** — they are patterns observed repeatedly "
            "in deployed LLM-based agent systems. Know them before you ship."
        )

        gotchas = [
            {
                "title": "Tool never called despite correct intent",
                "color": "#f85149",
                "cause": "Docstring is too vague. The LLM doesn't know when to call the tool and answers from its own (possibly outdated) knowledge instead.",
                "fix": 'Rewrite docstring to explicitly state trigger conditions: <code>"Call this tool when the user\'s query involves billing, payments, or invoices."</code>',
                "label": "Schema Ambiguity",
            },
            {
                "title": "Tool called with wrong argument format",
                "color": "#e3b341",
                "cause": 'Docstring doesn\'t specify the format. LLM passes <code>"customer 1042"</code> or <code>"1042"</code> instead of <code>"C-1042"</code>.',
                "fix": 'Add format example to docstring: <code>"customer_id must be C-XXXX, e.g. C-1042"</code>. Add validation inside the tool with a clear error return.',
                "label": "Docstring Ambiguity",
            },
            {
                "title": "ToolNode crashes the graph on DB timeout",
                "color": "#f85149",
                "cause": "Tool function doesn't catch exceptions. Timeout propagates as an uncaught exception through ToolNode and crashes the graph.",
                "fix": 'Wrap all tool logic in <code>try/except</code>. Return <code>{"error": "..."}</code> for all failure cases. Never let raw exceptions cross the tool boundary.',
                "label": "Silent Crash",
            },
            {
                "title": "LLM hallucinates data after tool error",
                "color": "#f85149",
                "cause": 'Tool returns <code>{}</code> on error. LLM receives an empty result and fabricates plausible-sounding data to fill the gap.',
                "fix": 'Always return <code>{"error": "..."}</code> — never return empty dict. The LLM can reason about an explicit error. It cannot detect <code>{}</code> as a failure signal.',
                "label": "Silent Swallow",
            },
            {
                "title": "Infinite loop: agent → tool → agent → tool",
                "color": "#e3b341",
                "cause": "Tool always returns the same result. Agent always issues another tool call. No terminal condition. No loop counter. Graph runs until timeout or OOM.",
                "fix": "Add a <code>max_tool_calls</code> counter to State (Session 3). Router after <code>agent_node</code> checks counter and routes to <code>respond_node</code> if limit is reached.",
                "label": "No Circuit Breaker",
            },
            {
                "title": "Token explosion from tool return value",
                "color": "#e3b341",
                "cause": "Tool returns entire database row including hundreds of noisy fields. Result ToolMessage consumes most of the context window, leaving little room for reasoning.",
                "fix": "Filter data inside the tool before returning. Return only the fields the LLM needs. Keep tool return values under ~500 tokens as a production discipline.",
                "label": "Token Explosion",
            },
            {
                "title": "Schema drift: tool updated but LLM not",
                "color": "#8b949e",
                "cause": "Tool function signature is changed (new parameter added) but the LLM's bound tools are not updated. LLM passes old argument structure. Tool fails with TypeError.",
                "fix": 'Treat <code>bind_tools()</code> as part of the schema contract. Any change to a tool\'s signature requires a full retest of all prompts that can trigger that tool.',
                "label": "Schema Drift",
            },
            {
                "title": "Parallel tool calls silently dropped",
                "color": "#8b949e",
                "cause": "LLM issues two tool calls in one response (Gemini supports this). Custom tool execution code only handles the first entry in <code>tool_calls</code>. Second call is dropped.",
                "fix": "Always use LangGraph's <code>ToolNode</code> — it handles parallel tool calls natively. If writing custom execution, iterate over ALL entries in <code>message.tool_calls</code>.",
                "label": "Parallel Call Drop",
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
                f'<span style="color:#8b949e;font-weight:600;">Root cause: </span>'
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
        st.markdown("### Token Budget Discipline")
        st.markdown(
            '<div class="callout callout-amber">'
            '<strong>Your tool\'s return value is injected directly into the LLM\'s context window.</strong><br><br>'
            'A tool that returns an entire customer record — every field in the database row — will consume '
            'hundreds of tokens just to deliver three facts the LLM actually needs. '
            'Every token wasted on irrelevant data is a token stolen from the reasoning the LLM needs to do.<br><br>'
            'Production discipline: <strong>filter inside the tool, before returning</strong>. '
            'The data filtering in Layer 3 of <code>get_customer_details</code> is not optional housekeeping — '
            'it is a hard architectural requirement for keeping the agent fast, cheap, and accurate.'
            '</div>',
            unsafe_allow_html=True,
        )

        st.markdown("### The Key Architectural Principle")
        st.markdown(
            '<div class="callout callout-blue" style="font-size:14px;line-height:1.8;">'
            '<strong>The LLM should reason about the world. Python functions should operate on it.</strong><br><br>'
            'The <code>@tool</code> decorator is the door between these two worlds. '
            '<code>bind_tools()</code> is the announcement posted on the door. '
            '<code>ToolNode</code> is the executor who runs the task and brings the result back.<br><br>'
            'The LLM still does all the thinking. The tools do all the work. '
            'That separation is not an accident — it is the architecture that separates '
            'a chatbot that guesses from an agent that knows.'
            '</div>',
            unsafe_allow_html=True,
        )
