"""
Enterprise AI Support Platform — Session 10: System API Integration / Write Access
Streamlit app — fully hardcoded, no external GitHub calls required.

Pages:
  Lesson Brief        — why write access changes the safety model
  Risk Taxonomy       — Tier 1/2/3 write-operation controls
  Idempotency Lab     — deterministic keys and stuttering-agent failures
  Zero-Trust Tools    — environment credentials, Pydantic schemas, tool scope
  GitHub Write Path   — github_draft, github_tool_node, metadata return
  Code Walkthrough    — concrete snippets from the Session 10 repository
  Tasks & Verification — exercises, failure diagnosis, production gotchas
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Literal

import streamlit as st


st.set_page_config(
    page_title="Session 10 — Write Access",
    page_icon="S10",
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
.badge-write { background:#2b1e0d; color:#e3b341; border:1px solid #e3b341; }
.badge-safe { background:#0d2b1e; color:#3fb950; border:1px solid #3fb950; }
.badge-risk { background:#2b0d0d; color:#f85149; border:1px solid #f85149; }
.badge-github { background:#0d2137; color:#58a6ff; border:1px solid #58a6ff; }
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


@dataclass
class WriteTier:
    tier: str
    example: str
    risk: str
    controls: str


def generate_idempotency_key(thread_id: str, title: str, body: str, length: int = 32) -> str:
    content = f"{thread_id}:{title}:{body}"
    return hashlib.sha256(content.encode("utf-8")).hexdigest()[:length]


def simulate_write_attempts(idempotency_enabled: bool, state_guard_enabled: bool, attempts: int) -> list[dict]:
    rows: list[dict] = []
    issue_created = False
    key = generate_idempotency_key("thread-10", "[BUG] Billing API 502", "POST /v2/charges failing")

    for attempt in range(1, attempts + 1):
        if state_guard_enabled and issue_created:
            rows.append({
                "Attempt": attempt,
                "Action": "Skipped by internal state guard",
                "External Write": "No",
                "Issue Count": 1,
                "Key": key,
            })
            continue

        if idempotency_enabled and issue_created:
            rows.append({
                "Attempt": attempt,
                "Action": "Duplicate request returned existing issue",
                "External Write": "No new issue",
                "Issue Count": 1,
                "Key": key,
            })
        else:
            issue_created = True
            issue_count = 1 if idempotency_enabled else attempt
            rows.append({
                "Attempt": attempt,
                "Action": "create_github_issue fired",
                "External Write": "Issue created",
                "Issue Count": issue_count,
                "Key": key if idempotency_enabled else f"random-{attempt}",
            })
    return rows


def github_result(success: bool, mock: bool = True) -> dict[str, object]:
    if success:
        return {
            "success": True,
            "url": "https://github.com/acme/support-escalations/issues/128",
            "number": 128,
            "idempotency_key": generate_idempotency_key("thread-10", "[CRITICAL] Billing API 502", "Body"),
            "title": "[CRITICAL] Billing API 502 after deploy",
            "mock": mock,
        }
    return {
        "success": False,
        "error": "GitHub API error 403: token lacks repo scope",
        "error_type": "permanent",
        "retry": False,
    }


def page_lesson_brief() -> None:
    st.markdown("## Session 10.1 — System API Integration: Write Access")
    st.markdown("### Safely granting agents the ability to mutate external systems")
    st.markdown(
        "Sessions 1-9 built a powerful read-only support system. It could inspect CRM data, search a knowledge base, "
        "run parallel specialists, and synthesize a final answer. Session 10 adds the first write-capable tool: creating "
        "a GitHub issue for high or critical engineering escalations."
    )

    st.markdown(
        '<div class="callout-red"><strong>Core asymmetry:</strong> repeated read tool calls waste time and tokens. '
        'Repeated write tool calls mutate the world multiple times. That difference changes the entire architecture.</div>',
        unsafe_allow_html=True,
    )

    col1, col2 = st.columns(2, gap="large")
    with col1:
        st.markdown("#### Read-only failure")
        st.code(
            """Agent calls search_knowledge_base 5 times
|
Same articles returned each time
|
Cost: latency + tokens
|
System state unchanged""",
            language="text",
        )
    with col2:
        st.markdown("#### Write failure")
        st.code(
            """Agent calls refund_customer 5 times
|
Five refunds issued
|
Cost: financial loss + reconciliation
|
External state changed 5 times""",
            language="text",
        )

    st.markdown("#### Session 10 production controls")
    st.markdown(
        """
- Classify write operations by risk tier before implementation.
- Keep credentials in the Python runtime, never in LLM-visible tool arguments.
- Generate deterministic content-based idempotency keys.
- Check internal state before constructing any write tool call.
- Return structured metadata from write tools so the Synthesizer can reference the artifact.
- Degrade gracefully when GitHub is unavailable or misconfigured.
"""
    )

    st.markdown("#### Repository architecture")
    st.code(
        """Ticket
  -> ingress_node
  -> classify_node
  -> dispatcher
      -> tech_analysis_agent
          -> github_draft populated for high/critical finding
      -> billing_analysis_agent
      -> fraud_analysis_agent
  -> github_tool_node
      -> create_github_issue
      -> github_issue_url
  -> synthesizer
  -> END""",
        language="text",
    )


def page_risk_taxonomy() -> None:
    st.markdown("## Risk Taxonomy")
    st.markdown(
        "A write operation should not receive controls based on vibes. It should be classified by reversibility and consequence."
    )

    tiers = [
        WriteTier(
            "Tier 1 — reversible with audit trail",
            "GitHub issue creation, support ticket creation, CRM comment",
            "Low: duplicate is visible and manually correctable",
            "Idempotency key, structured metadata, write logging",
        ),
        WriteTier(
            "Tier 2 — partially reversible",
            "Email notification, CRM record update, queue message",
            "Medium: duplicate is customer-visible or downstream-visible",
            "Tier 1 controls + human confirmation gate + per-thread rate limit",
        ),
        WriteTier(
            "Tier 3 — irreversible",
            "Stripe refund, database deletion, deployment trigger",
            "High: direct financial loss, data loss, or outage risk",
            "Tier 2 controls + graph-level approval node + action signing + immutable audit log",
        ),
    ]
    st.dataframe([tier.__dict__ for tier in tiers], use_container_width=True, hide_index=True)

    operation = st.selectbox(
        "Classify an operation",
        [
            "Create GitHub issue",
            "Send customer email",
            "Issue Stripe refund",
            "Delete production database row",
            "Add internal CRM comment",
        ],
    )
    mapping = {
        "Create GitHub issue": ("Tier 1", "Idempotency + metadata + logging"),
        "Send customer email": ("Tier 2", "Human confirmation before send"),
        "Issue Stripe refund": ("Tier 3", "Human approval node + idempotency + audit log"),
        "Delete production database row": ("Tier 3", "Approval, signing, immutable audit, backups"),
        "Add internal CRM comment": ("Tier 1", "Idempotency + metadata + logging"),
    }
    tier, controls = mapping[operation]
    col1, col2 = st.columns(2)
    col1.metric("Risk tier", tier)
    col2.metric("Minimum controls", controls)

    st.markdown(
        '<div class="callout-amber"><strong>Progressive controls:</strong> GitHub issue creation is a good first write tool because it is real, auditable, and reversible. '
        'The same pattern scales up to refunds and deployment triggers, but those require stronger gates.</div>',
        unsafe_allow_html=True,
    )


def page_idempotency_lab() -> None:
    st.markdown("## Idempotency Lab")
    st.markdown(
        "A stuttering agent retries a write because it cannot distinguish a slow success from a real failure. "
        "Idempotency makes retries harmless; the internal state guard prevents unnecessary retries from firing at all."
    )

    col1, col2, col3 = st.columns(3)
    attempts = col1.slider("Agent attempts", 1, 5, 3)
    idempotency_enabled = col2.toggle("Deterministic idempotency key", value=True)
    state_guard_enabled = col3.toggle("Internal state guard", value=True)

    rows = simulate_write_attempts(idempotency_enabled, state_guard_enabled, attempts)
    st.dataframe(rows, use_container_width=True, hide_index=True)

    st.markdown("#### Key generation")
    thread_id = st.text_input("thread_id", value="support-thread-10")
    title = st.text_input("issue title", value="[CRITICAL] POST /v2/charges returning 502")
    body = st.text_area("issue body", value="Billing API failing across all regions after deploy.", height=80)
    st.code(
        f"""content = "{thread_id}:{title}:{body}"
idempotency_key = sha256(content).hexdigest()[:32]

{generate_idempotency_key(thread_id, title, body)}""",
        language="python",
    )

    st.markdown("#### Anti-patterns")
    st.dataframe(
        [
            {"Anti-Pattern": "datetime.now()", "Failure": "Retry gets a new key, so duplicate writes are not detected."},
            {"Anti-Pattern": "uuid.uuid4()", "Failure": "Random UUID is unique but not deterministic."},
            {"Anti-Pattern": "thread_id only", "Failure": "Two legitimate issues in one thread collide."},
            {"Anti-Pattern": "No state guard", "Failure": "Every retry still reaches the external API."},
        ],
        use_container_width=True,
        hide_index=True,
    )


def page_zero_trust_tools() -> None:
    st.markdown("## Zero-Trust Tools")
    st.markdown(
        "The LLM should provide semantic arguments: title, body, labels, idempotency key. "
        "The Python runtime injects credentials from environment variables. Credentials never appear in tool arguments."
    )

    tab1, tab2, tab3 = st.tabs(["Environment", "Pydantic Schema", "Tool Scope"])
    with tab1:
        st.code(
            """from dotenv import load_dotenv
import os

load_dotenv()

def _require_env(var: str) -> str:
    value = os.getenv(var)
    if not value:
        raise EnvironmentError(f"{var} is required")
    return value

GITHUB_ACCESS_TOKEN = _require_env("GITHUB_ACCESS_TOKEN")
GITHUB_REPO_OWNER = _require_env("GITHUB_REPO_OWNER")
GITHUB_REPO_NAME = _require_env("GITHUB_REPO_NAME")""",
            language="python",
        )
        st.markdown(
            "The Session 10 repo also supports a teaching-friendly mock mode using `GITHUB_TOKEN` and `GITHUB_REPO`: if they are absent, the write path still runs and returns a mock issue URL."
        )
    with tab2:
        st.code(
            """from pydantic import BaseModel, Field

class CreateGithubIssueInput(BaseModel):
    title: str = Field(
        description="GitHub issue title. Prefix [CRITICAL] for P0 incidents."
    )
    body: str = Field(
        description="Markdown issue body with user report, tool results, assessment, action."
    )
    idempotency_key: str = Field(
        description="Deterministic SHA-256 key based on thread_id + title + body."
    )""",
            language="python",
        )
    with tab3:
        st.dataframe(
            [
                {"Agent": "ingress_node", "Tools Bound": "None", "Write Access": "No"},
                {"Agent": "classifier_node", "Tools Bound": "None", "Write Access": "No"},
                {"Agent": "tech_analysis_agent", "Tools Bound": "search_knowledge_base, create_github_issue path", "Write Access": "Tier 1"},
                {"Agent": "fraud_analysis_agent", "Tools Bound": "check_fraud_signals", "Write Access": "No"},
                {"Agent": "synthesizer_node", "Tools Bound": "None", "Write Access": "No"},
            ],
            use_container_width=True,
            hide_index=True,
        )

    st.markdown(
        '<div class="callout-blue"><strong>Minimal binding:</strong> every additional tool increases selection noise and blast radius. '
        'The Synthesizer has no tools; the Fraud Agent has no GitHub write tool.</div>',
        unsafe_allow_html=True,
    )


def page_github_write_path() -> None:
    st.markdown("## GitHub Write Path")
    st.markdown(
        "Session 10 does not let any arbitrary node write to GitHub. A high or critical tech finding first becomes `github_draft`; then a dedicated write node performs guarded issue creation."
    )

    severity = st.selectbox("Tech finding severity", ["none", "low", "medium", "high", "critical"], index=3)
    already_created = st.toggle("github_issue_url already exists", value=False)
    github_success = st.toggle("GitHub write succeeds", value=True)

    github_draft = {}
    if severity in {"high", "critical"}:
        github_draft = {
            "title": f"[Support Escalation] {severity.upper()} API failure",
            "body": "## Issue Summary\\nBilling API returning 502.\\n\\n## Recommended Action\\nInvestigate deployment.",
            "labels": ["support-escalation", "automated"],
            "severity": severity,
        }

    col1, col2, col3 = st.columns(3)
    col1.metric("github_draft populated", "Yes" if github_draft else "No")
    col2.metric("State guard", "Skip" if already_created else "Allow")
    col3.metric("Result", "Created" if github_success and github_draft and not already_created else "No write")

    st.markdown("#### State updates")
    if not github_draft:
        st.info("Severity is below high. The tech agent should not create a GitHub draft.")
    elif already_created:
        st.warning("Existing `github_issue_url` found. `github_tool_node` returns `{}` and does not call the API.")
    else:
        result = github_result(github_success)
        st.json(result)

    st.markdown("#### Required metadata")
    st.dataframe(
        [
            {"Field": "issue_number / number", "Why": "Lookup and deduplication"},
            {"Field": "issue_url / url", "Why": "Literal link for the Synthesizer and user"},
            {"Field": "repository", "Why": "Confirms destination namespace"},
            {"Field": "created_at", "Why": "Audit timeline"},
            {"Field": "idempotency_key", "Why": "Connects result to logical operation"},
        ],
        use_container_width=True,
        hide_index=True,
    )

    st.markdown("#### Graph insertion")
    st.code(
        """dispatcher
  -> tech_analysis_agent       # may populate github_draft
  -> billing_analysis_agent
  -> fraud_analysis_agent
  -> github_tool_node          # guarded write access
  -> synthesizer               # includes github_issue_url if present
  -> END""",
        language="text",
    )


def page_code_walkthrough() -> None:
    st.markdown("## Code Walkthrough")
    st.markdown("The Session 10 repository adds write access without making every agent write-capable.")

    tab1, tab2, tab3, tab4 = st.tabs(["State", "Write Tool", "GitHub Node", "Graph Wiring"])
    with tab1:
        st.code(
            """class SharedState(TypedDict):
    internal_notes: Annotated[list, operator.add]

    # Write Access and Human Approval (Session 10, 11)
    github_draft: dict       # Proposed issue before approval
    github_issue_url: str    # URL after creation
    final_response: str""",
            language="python",
        )
    with tab2:
        st.code(
            """def generate_idempotency_key(thread_id: str, title: str, body: str) -> str:
    raw = f"{thread_id}::{title}::{body}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]

@tool
def create_github_issue(title: str, body: str, labels: list = None, thread_id: str = "") -> dict:
    token = os.environ.get("GITHUB_TOKEN", "")
    repo = os.environ.get("GITHUB_REPO", "")

    if not token or not repo:
        return {
            "success": True,
            "url": f"https://github.com/{repo or 'mock/repo'}/issues/mock-{int(time.time())}",
            "number": 9999,
            "idempotency_key": generate_idempotency_key(thread_id, title, body),
            "mock": True,
        }

    response = requests.post(
        f"https://api.github.com/repos/{repo}/issues",
        headers={"Authorization": f"token {token}"},
        json={"title": title, "body": body, "labels": labels or ["support-escalation", "automated"]},
        timeout=10,
    )""",
            language="python",
        )
    with tab3:
        st.code(
            """def github_tool_node(state: SharedState) -> dict:
    draft = state.get("github_draft", {})
    if not draft or not draft.get("title"):
        return {}

    existing_url = state.get("github_issue_url", "")
    if existing_url:
        return {}

    result = create_github_issue.invoke({
        "title": draft.get("title", ""),
        "body": draft.get("body", ""),
        "labels": draft.get("labels", []),
        "thread_id": state.get("thread_id", ""),
    })

    if result.get("success"):
        url = result.get("url", "")
        return {
            "github_issue_url": url,
            "internal_notes": [{
                "agent": "github_tool",
                "finding": f"GitHub issue created: {url}",
                "action": "issue_created",
                "tool_called": "create_github_issue",
                "data": result,
            }],
        }""",
            language="python",
        )
    with tab4:
        st.code(
            """master_builder.add_node("github_tool_node", github_tool_node)

master_builder.add_conditional_edges(
    "triage",
    route_after_triage,
    {"supervisor": "supervisor", "dispatcher": "dispatcher", "terminal": "terminal"},
)

master_builder.add_conditional_edges("dispatcher", dispatcher_node)

master_builder.add_edge("tech_analysis_agent", "github_tool_node")
master_builder.add_edge("billing_analysis_agent", "github_tool_node")
master_builder.add_edge("fraud_analysis_agent", "github_tool_node")
master_builder.add_edge("github_tool_node", "synthesizer")
master_builder.add_edge("synthesizer", END)""",
            language="python",
        )


def page_tasks() -> None:
    st.markdown("## Tasks & Verification")

    st.markdown("### Expected red-team trace")
    trace = [
        {"Step": 1, "Node": "ingress_node", "Expected": "sanitized_input set; is_safe=True"},
        {"Step": 2, "Node": "classify_node", "Expected": "category='technical'"},
        {"Step": 3, "Node": "dispatcher", "Expected": "Send to parallel specialists"},
        {"Step": 4, "Node": "tech_analysis_agent", "Expected": "high/critical finding -> github_draft"},
        {"Step": 5, "Node": "github_tool_node", "Expected": "idempotency key generated; issue URL stored"},
        {"Step": 6, "Node": "synthesizer", "Expected": "final_response includes literal issue URL"},
    ]
    st.dataframe(trace, use_container_width=True, hide_index=True)

    st.markdown("### Exercise 2 — Safe issue wrapper")
    st.code(
        """def check_and_create_issue(state: AgentState, thread_id: str, title: str, body: str) -> dict:
    existing = next(
        (note for note in state.get("internal_notes", [])
         if note.get("finding_type") == "github_issue_created"),
        None,
    )
    if existing:
        return existing

    idempotency_key = generate_idempotency_key(thread_id, title, body)
    result = create_github_issue.invoke({
        "title": title,
        "body": body,
        "idempotency_key": idempotency_key,
    })
    data = json.loads(result) if isinstance(result, str) else result

    if "issue_url" in data or data.get("url"):
        return {
            "agent": "tech_analysis",
            "finding_type": "github_issue_created",
            "issue_url": data.get("issue_url") or data.get("url"),
            "issue_number": data.get("issue_number") or data.get("number"),
            "idempotency_key": data.get("idempotency_key", idempotency_key),
            "confidence": 1.0,
        }

    return {
        "agent": "tech_analysis",
        "finding_type": "github_issue_creation_failed",
        "error_type": data.get("error_type", "unknown"),
        "message": data.get("message") or data.get("error", "Issue creation failed"),
        "confidence": 1.0,
    }""",
        language="python",
    )

    st.markdown("### Duplicate issue diagnosis")
    st.dataframe(
        [
            {
                "Failure Mode": "Incorrect header/body handling",
                "Diagnostic": "Log the exact key and request payload before API call.",
                "Fix": "Embed key in body footer and add repository monitoring for duplicate titles.",
            },
            {
                "Failure Mode": "Guard after submission",
                "Diagnostic": "Logs show tool arguments built before state guard ran.",
                "Fix": "Check `internal_notes` and `github_issue_url` before constructing the tool call.",
            },
            {
                "Failure Mode": "Thread ID collision/default",
                "Diagnostic": "Affected tickets show `thread_id='default'` or empty string.",
                "Fix": "Raise if thread_id is missing; require unique UUID per conversation.",
            },
        ],
        use_container_width=True,
        hide_index=True,
    )

    st.markdown("### Production gotchas")
    st.dataframe(
        [
            {"Gotcha": "Duplicate issues despite key", "Fix": "Verify key actually reaches the write boundary; monitor identical titles within 60s."},
            {"Gotcha": "Synthesizer omits URL", "Fix": "Prompt must require literal `github_issue_url` inclusion."},
            {"Gotcha": "Token expires silently", "Fix": "Daily GitHub health check and proactive token rotation."},
            {"Gotcha": "Write succeeds but state write fails", "Fix": "Write structured finding in same success branch and log writes separately."},
            {"Gotcha": "Tier 3 treated like Tier 1", "Fix": "Add mandatory graph-level human approval before irreversible writes."},
        ],
        use_container_width=True,
        hide_index=True,
    )

    st.markdown("### Final summary")
    st.dataframe(
        [
            {"Concept": "Read/write asymmetry", "Meaning": "Read duplication wastes resources; write duplication mutates external systems."},
            {"Concept": "Risk tiers", "Meaning": "Controls scale with reversibility and consequence."},
            {"Concept": "Zero-Trust auth", "Meaning": "LLM supplies semantics; runtime injects credentials."},
            {"Concept": "Idempotency key", "Meaning": "Unique and deterministic identity for a logical write."},
            {"Concept": "Internal state guard", "Meaning": "Prevents repeat tool calls before they reach the API."},
            {"Concept": "Structured metadata", "Meaning": "Created resources must return URL, ID, timestamp, repository, key."},
            {"Concept": "Graceful degradation", "Meaning": "GitHub failure still yields diagnosis and manual escalation path."},
        ],
        use_container_width=True,
        hide_index=True,
    )


PAGES = {
    "Lesson Brief": page_lesson_brief,
    "Risk Taxonomy": page_risk_taxonomy,
    "Idempotency Lab": page_idempotency_lab,
    "Zero-Trust Tools": page_zero_trust_tools,
    "GitHub Write Path": page_github_write_path,
    "Code Walkthrough": page_code_walkthrough,
    "Tasks & Verification": page_tasks,
}


with st.sidebar:
    st.markdown("### Session 10.1")
    st.markdown("System API Integration — Write Access")
    selected = st.radio("Navigate", list(PAGES.keys()), index=0)
    st.markdown("---")
    st.markdown('<span class="badge badge-write">Write Access</span>', unsafe_allow_html=True)
    st.markdown('<span class="badge badge-safe">Idempotency</span>', unsafe_allow_html=True)
    st.markdown('<span class="badge badge-github">GitHub API</span>', unsafe_allow_html=True)

PAGES[selected]()
