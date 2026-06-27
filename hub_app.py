"""
Enterprise AI Engineering Programme — Session Hub
A landing page that links to all three session apps.
"""

from __future__ import annotations
import streamlit as st

st.set_page_config(
    page_title="AI Engineering Hub",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown("""
<style>
[data-testid="stAppViewContainer"] { background: #0d1117; }
[data-testid="stSidebar"]          { background: #161b22; }
.block-container { padding-top: 2rem !important; max-width: 1100px; }

/* Session card */
.session-card {
    background: #161b22;
    border: 1px solid #30363d;
    border-radius: 12px;
    padding: 28px 28px 20px 28px;
    height: 100%;
    position: relative;
    transition: border-color 0.2s;
}
.session-card:hover { border-color: #58a6ff; }

/* Status pill */
.status-pill {
    display: inline-block;
    padding: 3px 12px;
    border-radius: 20px;
    font-size: 11px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.8px;
    margin-bottom: 14px;
}
.status-complete { background: #1f4d3a; color: #3fb950; border: 1px solid #3fb950; }
.status-locked   { background: #21262d; color: #8b949e; border: 1px solid #30363d; }

/* Session number */
.session-num {
    font-size: 11px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 2px;
    color: #8b949e;
    margin-bottom: 4px;
}

/* Session title */
.session-title {
    font-size: 22px;
    font-weight: 700;
    color: #e6edf3;
    margin-bottom: 10px;
    line-height: 1.3;
}

/* Session subtitle */
.session-sub {
    font-size: 13px;
    color: #8b949e;
    line-height: 1.6;
    margin-bottom: 18px;
}

/* Concept chip */
.chip {
    display: inline-block;
    background: #21262d;
    border: 1px solid #30363d;
    border-radius: 4px;
    padding: 2px 8px;
    font-size: 11px;
    color: #c9d1d9;
    margin: 2px 2px 2px 0;
    font-family: monospace;
}

/* Port badge */
.port-badge {
    display: inline-block;
    background: #0d2137;
    border: 1px solid #58a6ff;
    border-radius: 4px;
    padding: 2px 10px;
    font-size: 12px;
    color: #58a6ff;
    font-family: monospace;
    float: right;
}

/* Divider line between sections */
.divider-label {
    font-size: 11px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 2px;
    color: #8b949e;
    text-align: center;
    margin: 32px 0 24px 0;
}

/* Hero gradient text */
.hero-title {
    font-size: 42px;
    font-weight: 800;
    background: linear-gradient(90deg, #58a6ff 0%, #a371f7 50%, #3fb950 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    line-height: 1.2;
    margin-bottom: 8px;
}

/* Roadmap row */
.roadmap-row {
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 10px 14px;
    border-radius: 6px;
    margin: 4px 0;
    font-size: 13px;
}
.roadmap-done   { background: #0d2b1e; color: #3fb950; }
.roadmap-locked { background: #161b22; color: #8b949e; border: 1px solid #21262d; }
</style>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
# HERO
# ─────────────────────────────────────────────────────────────────────────────

st.markdown('<div class="hero-title">Agentic AI Engineering</div>', unsafe_allow_html=True)
st.markdown(
    '<p style="color:#8b949e;font-size:17px;margin-bottom:4px;">'
    'Enterprise AI Support Platform · 12-Session Programme · LangGraph + Gemini 2.5 Flash'
    '</p>',
    unsafe_allow_html=True,
)
st.markdown(
    '<p style="color:#58a6ff;font-size:13px;margin-bottom:32px;">'
    '✅ Sessions 1–12 complete and running below'
    '</p>',
    unsafe_allow_html=True,
)

# ─────────────────────────────────────────────────────────────────────────────
# PROGRESS BAR
# ─────────────────────────────────────────────────────────────────────────────

prog_html = '<div style="display:flex;gap:4px;margin-bottom:32px;">'
for i in range(1, 13):
    if i <= 12:
        color = ["#e3b341","#58a6ff","#3fb950","#22d3a0","#a371f7","#f85149","#58a6ff","#a371f7","#3fb950","#e3b341","#58a6ff","#a371f7"][i-1]
        prog_html += f'<div style="flex:1;height:6px;background:{color};border-radius:3px;" title="Session {i}"></div>'
    else:
        prog_html += f'<div style="flex:1;height:6px;background:#21262d;border-radius:3px;" title="Session {i}"></div>'
prog_html += '</div>'
st.markdown(prog_html, unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
# SESSION CARDS
# ─────────────────────────────────────────────────────────────────────────────

SESSIONS = [
    {
        "num": "Session 1 of 12",
        "title": "The Blueprint",
        "subtitle": "Build the foundational LangGraph skeleton. State schema, conditional routing, graph compilation — eight self-contained examples from Hello World to subgraphs.",
        "page": "pages/01_Session_1_Blueprint.py",
        "color": "#e3b341",
        "status": "complete",
        "concepts": ["StateGraph", "TypedDict", "add_edge", "conditional_edges", "START / END", "operator.add", "fan-out", "subgraph"],
        "built": [
            "8 runnable LangGraph examples",
            "Hello World → Conditional Router → Accumulation",
            "Cyclic graphs, parallel branches, subgraphs",
            "Interactive playground with live execution traces",
        ],
    },
    {
        "num": "Session 2 of 12",
        "title": "Tool Binding & Execution",
        "subtitle": "Give the agent hands. Mock CRM + Knowledge Base, @tool decorator, bind_tools(), ToolNode, and the agent-tool loop that powers every production agent.",
        "page": "pages/02_Session_2_Tool_Binding.py",
        "color": "#58a6ff",
        "status": "complete",
        "concepts": ["@tool", "bind_tools()", "ToolNode", "tool_calls", "ToolMessage", "add_messages", "agent loop", "data filtering"],
        "built": [
            "MOCK_CRM with 3 customers + noisy field filtering",
            "MOCK_KB with 6 knowledge base articles",
            "get_customer_details (3-layer: validate→lookup→filter)",
            "search_knowledge_base (keyword matching)",
            "Full agent-tool loop: classify→agent→tool→respond",
        ],
    },
    {
        "num": "Session 3 of 12",
        "title": "The ReAct Architecture",
        "subtitle": "Teach the agent to Reason, Act, and Observe in a loop. Three production safety layers prevent infinite loops, context explosions, and stuck-loop failures.",
        "page": "pages/03_Session_3_ReAct.py",
        "color": "#3fb950",
        "status": "complete",
        "concepts": ["ReAct loop", "iteration_count", "circuit breaker", "context trim", "fingerprinting", "CONTEXT_THRESHOLD", "MAX_ITERATIONS", "escalation"],
        "built": [
            "Circuit breaker at MAX_ITERATIONS=5",
            "Rolling window context trim at CONTEXT_THRESHOLD=12",
            "Tool call fingerprinting (duplicate detection)",
            "Graceful escalation with reference ID",
            "check_fraud_signals tool + real fraud_handler",
        ],
    },
    {
        "num": "Session 4 of 12",
        "title": "Persistence & Threading",
        "subtitle": "Make the agent stateful. SQLite-style checkpoints, thread IDs, follow-up turns, history inspection, and double-execution prevention.",
        "page": "pages/04_Session_4_Persistence.py",
        "color": "#22d3a0",
        "status": "complete",
        "concepts": ["SqliteSaver", "thread_id", "checkpoint", "history API", "follow-up turns", "state resume", "support.db", "no double-run"],
        "built": [
            "Thread selector with isolated conversations",
            "Checkpoint ledger for every graph node",
            "Follow-up turns that reuse prior CRM context",
            "History and active-thread inspection",
            "Five Session 4 verification checks",
        ],
    },
    {
        "num": "Session 5 of 12",
        "title": "Context Management & Summarization",
        "subtitle": "Keep long-running agents reliable and affordable. Context economics, summarization nodes, custom reducers, and bounded memory.",
        "page": "pages/05_Session_5_Context_Management.py",
        "color": "#a371f7",
        "status": "complete",
        "concepts": ["system_summary", "summarization_node", "custom reducer", "KEEP_RECENT_N", "token economics", "attention dilution", "stress test"],
        "built": [
            "Context-window cost and attention dilution lab",
            "Sliding-window vs summarization comparison",
            "Dedicated summarization maintenance node",
            "Dedup-safe custom message reducer",
            "Router tests and token-reduction benchmark",
        ],
    },
    {
        "num": "Session 6 of 12",
        "title": "Guardrails & Execution Bounding",
        "subtitle": "Secure the agent with a security sandwich: PII masking, injection detection, safe refusal routing, egress checks, and red-team tests.",
        "page": "pages/06_Session_6_Guardrails.py",
        "color": "#f85149",
        "status": "complete",
        "concepts": ["ingress_node", "Presidio", "PII masking", "prompt injection", "blocked_response_node", "egress_node", "OWASP LLM", "red team"],
        "built": [
            "Threat model for gullibility and prompt injection",
            "PII masking and injection detection simulator",
            "Security sandwich graph architecture",
            "Repo code walkthrough for ingress, blocked response, egress",
            "Red-team verification matrix",
        ],
    },
    {
        "num": "Session 7 of 12",
        "title": "Multi-Agent Topologies",
        "subtitle": "Reshape the monolith into compiled subgraphs coordinated by a master graph. Triage owns the front door; tech support owns the ReAct loop.",
        "page": "pages/07_Session_7_Topologies.py",
        "color": "#58a6ff",
        "status": "complete",
        "concepts": ["topology", "compiled subgraph", "master graph", "SharedState", "operator.add", "triage", "tech_support", "silent overwrite"],
        "built": [
            "Topology primer with monolith, hierarchy, supervisor, and swarm diagrams",
            "Triage subgraph and tech-support subgraph walkthrough",
            "Master graph routing simulator",
            "SharedState and reducer contract",
            "Silent-overwrite bug demonstration",
        ],
    },
    {
        "num": "Session 8 of 12",
        "title": "The Supervisor Orchestrator",
        "subtitle": "Replace static subgraph handoffs with a Supervisor hub that routes every worker using structured outputs, delegation limits, and FINISH control.",
        "page": "pages/08_Session_8_Supervisor.py",
        "color": "#a371f7",
        "status": "complete",
        "concepts": ["SupervisorDecision", "Pydantic", "next_worker", "delegation_count", "hub-and-spoke", "FINISH", "structured output"],
        "built": [
            "Supervisor primer and hub-and-spoke diagrams",
            "Deterministic vs semantic routing lab",
            "Delegation trace simulator",
            "Pydantic structured output walkthrough",
            "MAX_DELEGATIONS and FINISH condition exercises",
        ],
    },
    {
        "num": "Session 9 of 12",
        "title": "Shared Scratchpads & Consensus",
        "subtitle": "Run independent specialists in parallel with Send API fan-out, preserve findings in an append-only scratchpad, and synthesize one final answer.",
        "page": "pages/09_Session_9_Shared_Scratchpads.py",
        "color": "#3fb950",
        "status": "complete",
        "concepts": ["Send", "fan-out", "fan-in", "operator.add", "internal_notes", "Superstep", "Synthesizer", "consensus"],
        "built": [
            "Sequential vs parallel latency lab",
            "Silent-overwrite and reducer demonstration",
            "Dispatcher Send API simulator",
            "Global Scratchpad and consensus synthesis walkthrough",
            "Session 9 repo code and production gotchas",
        ],
    },
    {
        "num": "Session 10 of 12",
        "title": "System API Integration: Write Access",
        "subtitle": "Give the agent its first safe write tool: GitHub issue creation with idempotency keys, state guards, structured metadata, and graceful degradation.",
        "page": "pages/10_Session_10_Write_Access.py",
        "color": "#e3b341",
        "status": "complete",
        "concepts": ["write access", "idempotency", "Zero-Trust auth", "github_draft", "github_tool_node", "PyGithub", "metadata", "graceful degradation"],
        "built": [
            "Read vs write asymmetry and risk taxonomy",
            "Stuttering-agent idempotency simulator",
            "Zero-Trust tool authentication walkthrough",
            "GitHub issue write path with state guard",
            "Failure taxonomy and production-safe wrapper exercise",
        ],
    },
    {
        "num": "Session 11 of 12",
        "title": "High-Throughput Inference",
        "subtitle": "Move below the agent graph into the serving layer: KV cache, PagedAttention, continuous batching, TTFT/TPOT, and async Gemini load testing.",
        "page": "pages/11_Session_11_High_Throughput_Inference.py",
        "color": "#58a6ff",
        "status": "complete",
        "concepts": ["KV cache", "PagedAttention", "continuous batching", "TTFT", "TPOT", "aiohttp", "asyncio.gather", "VRAM"],
        "built": [
            "Naive serving and thundering herd simulators",
            "KV cache and fragmentation calculators",
            "PagedAttention capacity lab",
            "Continuous batching and SLA metrics walkthrough",
            "Chronicle five-agent concurrent inference code tour",
        ],
    },
    {
        "num": "Session 12 of 12",
        "title": "Model Quantization Formats",
        "subtitle": "Compress production inference safely with FP16-to-INT4 math, AWQ/GPTQ/GGUF trade-offs, calibration datasets, and tiered Chronicle deployment.",
        "page": "pages/12_Session_12_Model_Quantization.py",
        "color": "#a371f7",
        "status": "complete",
        "concepts": ["INT4", "FP16", "AWQ", "GPTQ", "GGUF", "calibration", "survivability matrix", "tiered GPU cost"],
        "built": [
            "VRAM and GPU tier calculator",
            "Compression math and bandwidth speedup walkthrough",
            "AWQ vs GPTQ vs GGUF deployment guide",
            "Task survivability and calibration labs",
            "Chronicle tiered VRAM and cost model walkthrough",
        ],
    },
]

for row_start in range(0, len(SESSIONS), 3):
    cols = st.columns(3, gap="large")
    for col, s in zip(cols, SESSIONS[row_start:row_start + 3]):
        with col:
            status_html = (
                '<span class="status-pill status-complete">✅ Complete</span>'
                if s["status"] == "complete"
                else '<span class="status-pill status-locked">🔒 Locked</span>'
            )
            chips = " ".join(f'<span class="chip">{c}</span>' for c in s["concepts"])
            built_items = "".join(f'<li style="color:#8b949e;font-size:12px;margin:3px 0;">{b}</li>' for b in s["built"])

            st.markdown(
                f'<div class="session-card">'
                f'<div style="display:flex;justify-content:space-between;align-items:flex-start;">'
                f'<div class="session-num">{s["num"]}</div>'
                f'<span class="port-badge">same server</span>'
                f'</div>'
                f'{status_html}'
                f'<div class="session-title" style="color:{s["color"]};">{s["title"]}</div>'
                f'<div class="session-sub">{s["subtitle"]}</div>'
                f'<div style="margin-bottom:16px;">{chips}</div>'
                f'<div style="margin-bottom:16px;">'
                f'<div style="font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:1px;color:#8b949e;margin-bottom:6px;">What was built</div>'
                f'<ul style="margin:0;padding-left:16px;">{built_items}</ul>'
                f'</div>'
                f'</div>',
                unsafe_allow_html=True,
            )
            st.page_link(
                s["page"],
                label=f"Open Session {s['num'].split()[1]} →",
                use_container_width=True,
            )

# ─────────────────────────────────────────────────────────────────────────────
# QUICK REFERENCE TABLE
# ─────────────────────────────────────────────────────────────────────────────

st.markdown('<div class="divider-label">── 12-Session Roadmap ──</div>', unsafe_allow_html=True)

roadmap = [
    (1,  "The Blueprint",                   "State schema, graph compilation, conditional routing",      "complete"),
    (2,  "Tool Binding & Execution",         "@tool, bind_tools(), ToolNode, agent-tool loop",            "complete"),
    (3,  "The ReAct Architecture",           "Circuit breaker, context trim, duplicate detection",        "complete"),
    (4,  "Persistence & Threading",          "SqliteSaver checkpointer, thread_id, multi-turn memory",   "complete"),
    (5,  "Memory Compression",               "system_summary field, summarisation node, long-context",    "complete"),
    (6,  "The Shield (Safety)",              "PII detection, injection classifier, is_safe gate",         "complete"),
    (7,  "Multi-Agent Topologies",           "Compiled subgraphs, SharedState, master graph routing",     "complete"),
    (8,  "The Supervisor",                   "Structured routing, hub-and-spoke, delegation limits",       "complete"),
    (9,  "Shared Scratchpads",               "Send() API fan-out, operator.add scratchpad, synthesis",     "complete"),
    (10, "Write Access",                     "GitHub issue creation, idempotency, state guards",          "complete"),
    (11, "High-Throughput Inference",        "KV cache, PagedAttention, batching, TTFT/TPOT",             "complete"),
    (12, "Model Quantization",              "INT4/AWQ, calibration, survivability, cost tiers",           "complete"),
]

col_r1, col_r2 = st.columns(2, gap="large")
for i, (num, title, concepts, status) in enumerate(roadmap):
    target_col = col_r1 if i < 6 else col_r2
    with target_col:
        if status == "complete":
            colors = ["#e3b341", "#58a6ff", "#3fb950", "#22d3a0", "#a371f7", "#f85149", "#58a6ff", "#a371f7", "#3fb950", "#e3b341", "#58a6ff", "#a371f7"]
            c = colors[num - 1]
            row_class = "roadmap-done"
            icon = f'<span style="color:{c};font-weight:800;">S{num:02d}</span>'
        else:
            row_class = "roadmap-locked"
            icon = f'<span style="color:#30363d;">S{num:02d}</span>'

        st.markdown(
            f'<div class="roadmap-row {row_class}">'
            f'{icon}'
            f'<div style="flex:1;">'
            f'<strong>{title}</strong>'
            f'<div style="font-size:11px;opacity:0.7;margin-top:2px;">{concepts}</div>'
            f'</div>'
            f'{"🔒" if status == "locked" else ""}'
            f'</div>',
            unsafe_allow_html=True,
        )

# ─────────────────────────────────────────────────────────────────────────────
# FOOTER — architecture overview
# ─────────────────────────────────────────────────────────────────────────────

st.markdown('<div class="divider-label">── Architecture Arc ──</div>', unsafe_allow_html=True)

arc_cols = st.columns(3, gap="large")
arc_data = [
    ("Sessions 1–3", "#e3b341", "Foundation", [
        "Session 1 — State machine skeleton",
        "Session 2 — Tool calling infrastructure",
        "Session 3 — ReAct reasoning loop",
    ]),
    ("Sessions 4–6", "#58a6ff", "Production Hardening", [
        "Session 4 — Persistent memory (SQLite)",
        "Session 5 — Long-context compression",
        "Session 6 — PII + injection safety",
    ]),
    ("Sessions 7–12", "#3fb950", "Enterprise Scale", [
        "Session 7 — Multi-agent topologies",
        "Session 8 — Supervisor orchestration",
        "Session 9 — Shared scratchpads + consensus",
        "Session 10 — Safe write access",
        "Session 11 — High-throughput inference",
        "Session 12 — Model quantization formats",
    ]),
]

for col, (title, color, subtitle, items) in zip(arc_cols, arc_data):
    with col:
        items_html = "".join(
            f'<div style="font-size:12px;color:#8b949e;padding:4px 0;border-bottom:1px solid #21262d;">{item}</div>'
            for item in items
        )
        st.markdown(
            f'<div style="background:#161b22;border:1px solid #30363d;border-top:3px solid {color};'
            f'border-radius:8px;padding:16px;">'
            f'<div style="font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:1px;'
            f'color:{color};margin-bottom:4px;">{title}</div>'
            f'<div style="font-size:15px;font-weight:700;color:#c9d1d9;margin-bottom:12px;">{subtitle}</div>'
            f'{items_html}'
            f'</div>',
            unsafe_allow_html=True,
        )

st.markdown(
    '<div style="text-align:center;color:#30363d;font-size:12px;margin-top:40px;">'
    'Enterprise AI Engineering Programme · LangGraph + Gemini 2.5 Flash · 12 Sessions'
    '</div>',
    unsafe_allow_html=True,
)
