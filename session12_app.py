"""
AI Engineering Bootcamp — Session 11.2: Model Quantization Formats
Streamlit app — fully hardcoded, no Gemini calls required.

Pages:
  Lesson Brief        — why quantization is a production architecture decision
  VRAM Economics      — model-size, precision, GPU tier, and cost calculators
  Compression Math    — FP16/INT8/INT4, bandwidth, quality trade-offs
  Format Wars         — GGUF vs GPTQ vs AWQ deployment choices
  Calibration Lab     — domain calibration and task survivability
  Chronicle Tiers     — repo-specific per-agent quantization plan
  Code Walkthrough    — Session 11.2 source snippets and endpoints
  Tasks & Verification — exercises, gotchas, final summary
"""

from __future__ import annotations

from dataclasses import dataclass

import streamlit as st


st.set_page_config(
    page_title="Session 11.2 — Model Quantization",
    page_icon="S12",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
[data-testid="stAppViewContainer"] { background: #0d1117; }
[data-testid="stSidebar"] { background: #161b22; }
.block-container { padding-top: 1.5rem !important; }
.badge { display:inline-block; padding:3px 10px; border-radius:20px; font-size:11px; font-weight:800; text-transform:uppercase; letter-spacing:1px; font-family:monospace; }
.badge-int4 { background:#0d2b1e; color:#3fb950; border:1px solid #3fb950; }
.badge-fp16 { background:#1c1033; color:#a371f7; border:1px solid #a371f7; }
.badge-vram { background:#2b1e0d; color:#e3b341; border:1px solid #e3b341; }
.badge-risk { background:#2b0d0d; color:#f85149; border:1px solid #f85149; }
.callout { padding:12px 16px; border-radius:6px; margin:8px 0; font-size:14px; line-height:1.6; }
.callout-blue { background:#0d2137; border-left:3px solid #58a6ff; color:#c9d1d9; }
.callout-green { background:#0d2b1e; border-left:3px solid #3fb950; color:#c9d1d9; }
.callout-amber { background:#2b1e0d; border-left:3px solid #e3b341; color:#c9d1d9; }
.callout-red { background:#2b0d0d; border-left:3px solid #f85149; color:#c9d1d9; }
</style>
""", unsafe_allow_html=True)


BYTES_PER_PARAM = {"FP32": 4.0, "FP16": 2.0, "INT8": 1.0, "INT4": 0.5}
GPU_TIERS = {"T4": 16, "L4": 24, "A10G": 24, "A100-40": 40, "A100-80": 80, "H100-80": 80}
GPU_COSTS = {"T4": 200, "L4": 450, "A10G": 550, "A100-40": 1500, "A100-80": 1875, "H100-80": 2800}


CHRONICLE_AGENTS = {
    "ingestion": {"role": "Parse and normalise raw data", "tier": "utility", "precision": "INT4", "model_size_b": 7, "gpu": "L4", "cost": 450},
    "pattern": {"role": "Find cross-source correlations", "tier": "utility", "precision": "INT4", "model_size_b": 7, "gpu": "L4", "cost": 450},
    "timeline": {"role": "Sequence life events", "tier": "utility", "precision": "INT4", "model_size_b": 7, "gpu": "L4", "cost": 450},
    "brutality": {"role": "Honest multi-constraint analysis", "tier": "frontier", "precision": "FP16", "model_size_b": 13, "gpu": "A100-40", "cost": 1500},
    "synthesis": {"role": "Final structured brief", "tier": "frontier", "precision": "FP16", "model_size_b": 13, "gpu": "A100-40", "cost": 1500},
}


TASK_SURVIVABILITY = [
    ("intent_classification", 98, True, "INT4"),
    ("sentiment_analysis", 97, True, "INT4"),
    ("named_entity_extraction", 95, True, "INT4"),
    ("temporal_sequencing", 94, True, "INT4"),
    ("summarisation", 93, True, "INT4"),
    ("structured_data_parsing", 93, True, "INT4"),
    ("cross_source_correlation", 91, True, "INT4"),
    ("structured_generation", 88, False, "FP16"),
    ("long_context_coherence", 85, False, "FP16"),
    ("multi_constraint_reasoning", 83, False, "FP16"),
    ("code_generation", 81, False, "FP16"),
]


@dataclass
class FormatRow:
    format: str
    runtime: str
    strength: str
    caution: str
    recommendation: str


def model_weight_gb(params_b: float, precision: str) -> float:
    return round(params_b * BYTES_PER_PARAM[precision], 1)


def total_vram_gb(params_b: float, precision: str, kv_gb: float = 2.0, overhead_gb: float = 3.0) -> float:
    return round(model_weight_gb(params_b, precision) + kv_gb + overhead_gb, 1)


def smallest_gpu(vram_gb: float) -> str:
    for gpu, capacity in GPU_TIERS.items():
        if vram_gb <= capacity:
            return gpu
    return "Multi-GPU"


def tiered_vram_budget() -> dict[str, object]:
    rows = []
    total_weights = 0.0
    for name, info in CHRONICLE_AGENTS.items():
        weight = model_weight_gb(info["model_size_b"], info["precision"])
        total_weights += weight
        rows.append({
            "Agent": name,
            "Tier": info["tier"],
            "Precision": info["precision"],
            "Model": f"{info['model_size_b']}B",
            "GPU": info["gpu"],
            "Weights": weight,
            "KV Cache": 2.0,
            "Agent Total": round(weight + 2.0, 1),
        })
    tiered_total = round(total_weights + 10.0 + 2.0 + 4.0, 1)
    baseline = 90.0
    return {"rows": rows, "tiered_total": tiered_total, "baseline": baseline, "saved": round(baseline - tiered_total, 1)}


def page_lesson_brief() -> None:
    st.markdown("## Session 11.2 — Model Quantization Formats")
    st.markdown("### Compressing intelligence for production")
    st.markdown(
        "Session 11.1 showed that serving is constrained by KV cache, memory bandwidth, and batching. "
        "Session 11.2 moves one layer earlier: before PagedAttention can pack requests efficiently, the model weights themselves must fit in VRAM."
    )
    st.markdown(
        '<div class="callout-amber"><strong>The $34,000 question:</strong> are you using expensive full-precision hardware for tasks that would survive INT4 without quality loss? '
        'Quantization is a production architecture and finance decision, not just a model-compression trick.</div>',
        unsafe_allow_html=True,
    )
    col1, col2 = st.columns(2, gap="large")
    with col1:
        st.markdown("#### Uniform deployment")
        st.code("All agents -> A100-80 / FP16\nHigh quality everywhere\nHigh cost everywhere", language="text")
    with col2:
        st.markdown("#### Tiered deployment")
        st.code("Utility agents -> INT4 / L4\nFrontier agents -> FP16 / A100\nQuality where needed, savings where safe", language="text")
    st.markdown("#### Session outcomes")
    st.markdown(
        """
- Calculate VRAM by model size and precision.
- Explain why INT4 improves memory-bandwidth-bound inference.
- Compare GGUF, GPTQ, and AWQ for deployment.
- Build domain calibration datasets and survivability matrices.
- Apply Chronicle's per-agent quantization tiers and cost model.
"""
    )


def page_vram_economics() -> None:
    st.markdown("## VRAM Economics")
    params = st.slider("Model parameters (billions)", 3, 80, 13)
    kv_cache = st.slider("KV cache + concurrency budget (GB)", 0.0, 32.0, 2.0, 0.5)
    overhead = st.slider("Runtime overhead (GB)", 1.0, 8.0, 3.0, 0.5)
    rows = []
    for precision in ["FP32", "FP16", "INT8", "INT4"]:
        total = total_vram_gb(params, precision, kv_cache, overhead)
        rows.append({
            "Precision": precision,
            "Weights GB": model_weight_gb(params, precision),
            "Total GB": total,
            "Smallest GPU": smallest_gpu(total),
        })
    st.dataframe(rows, use_container_width=True, hide_index=True)

    st.markdown("### 70B annual cost comparison")
    fp16_monthly = 2 * GPU_COSTS["A100-80"]
    int4_monthly = 2 * GPU_COSTS["L4"]
    st.dataframe(
        [
            {"Scenario": "70B FP16", "GPU Config": "2x A100-80", "Monthly": fp16_monthly, "Annual": fp16_monthly * 12},
            {"Scenario": "70B INT4 AWQ", "GPU Config": "2x L4", "Monthly": int4_monthly, "Annual": int4_monthly * 12},
            {"Scenario": "Savings", "GPU Config": "Same model class, compressed", "Monthly": fp16_monthly - int4_monthly, "Annual": (fp16_monthly - int4_monthly) * 12},
        ],
        use_container_width=True,
        hide_index=True,
    )
    st.markdown(
        '<div class="callout-blue"><strong>Rule:</strong> always add KV cache and overhead. A 13B FP16 model is 26 GB in weights, but it still cannot safely fit on a 24 GB GPU.</div>',
        unsafe_allow_html=True,
    )


def page_compression_math() -> None:
    st.markdown("## Compression Math")
    st.markdown("A precision choice is a byte-per-parameter choice. Fewer bytes means lower VRAM and less data crossing the memory bus per decode step.")
    st.code(
        """VRAM_GB = parameter_billions * bytes_per_parameter + KV_cache_GB + overhead_GB

FP32 = 4.0 bytes/parameter
FP16 = 2.0 bytes/parameter
INT8 = 1.0 byte/parameter
INT4 = 0.5 bytes/parameter""",
        language="text",
    )
    st.markdown("### Bandwidth speedup intuition")
    st.dataframe(
        [
            {"Precision": "FP16", "Bytes / weight": 2.0, "Relative bus traffic": "1.0x", "Expected TPOT": "Baseline"},
            {"Precision": "INT8", "Bytes / weight": 1.0, "Relative bus traffic": "0.5x", "Expected TPOT": "~1.5x-2x faster"},
            {"Precision": "INT4", "Bytes / weight": 0.5, "Relative bus traffic": "0.25x", "Expected TPOT": "~2x-3x practical, 4x theoretical"},
        ],
        use_container_width=True,
        hide_index=True,
    )
    st.markdown("### What gets lost")
    st.markdown(
        "INT4 has only 16 buckets. Most weights near zero survive this well, but the high-activation outlier weights matter disproportionately. "
        "AWQ protects those outliers with activation-aware scaling."
    )


def page_format_wars() -> None:
    st.markdown("## Format Wars: GGUF vs GPTQ vs AWQ")
    rows = [
        FormatRow("GGUF", "llama.cpp / CPU / Apple Silicon", "Single portable local-dev file", "Not designed for production vLLM GPU throughput", "Use for local prototyping"),
        FormatRow("GPTQ", "Transformers / AutoGPTQ / vLLM compatibility", "Early GPU quantization standard with many Hub models", "Lower vLLM throughput and weaker small-model INT4 quality than AWQ", "Use for legacy deployments"),
        FormatRow("AWQ", "vLLM native CUDA kernels", "Protects high-activation weights; strong INT4 quality", "Requires calibration and AWQ-format availability", "Default for new vLLM production deployments"),
    ]
    st.dataframe([row.__dict__ for row in rows], use_container_width=True, hide_index=True)
    st.markdown(
        '<div class="callout-green"><strong>Production default:</strong> AWQ for GPU serving with vLLM. GGUF is excellent for local development, but it is not the production-serving target.</div>',
        unsafe_allow_html=True,
    )


def page_calibration_lab() -> None:
    st.markdown("## Calibration & Survivability")
    st.markdown(
        "Calibration is not a generic benchmark. It is the data used during quantization to decide which channels and weights deserve protection for your workload."
    )
    st.markdown("### Task survivability matrix")
    st.dataframe(
        [
            {"Task": task, "INT4 Retention": f"{retention}%", "Passes 90%": passes, "Tier": tier}
            for task, retention, passes, tier in TASK_SURVIVABILITY
        ],
        use_container_width=True,
        hide_index=True,
    )
    st.markdown("### Calibration dataset design")
    st.dataframe(
        [
            {"Profile": "Generic Wikipedia", "Risk": "Protects prose channels, not product/support channels", "Use": "Never enough for production"},
            {"Profile": "Mixed generic + support", "Risk": "Moderate domain coverage", "Use": "Acceptable for early staging"},
            {"Profile": "Domain production logs", "Risk": "Needs privacy review", "Use": "Best for AWQ calibration"},
            {"Profile": "Synthetic domain edge cases", "Risk": "May be unrealistic", "Use": "Useful when production logs do not exist"},
        ],
        use_container_width=True,
        hide_index=True,
    )
    st.markdown(
        '<div class="callout-amber"><strong>Operational trigger:</strong> when new ticket categories or data sources appear, re-calibrate. Otherwise INT4 models degrade on inputs that were never represented during calibration.</div>',
        unsafe_allow_html=True,
    )


def page_chronicle_tiers() -> None:
    st.markdown("## Chronicle Tier Assignments")
    st.markdown("The Phase 4 Session 2 repo extends Chronicle's five agents with locked precision, model size, GPU tier, and monthly cost.")
    st.dataframe(
        [
            {
                "Agent": name,
                "Role": info["role"],
                "Tier": info["tier"],
                "Precision": info["precision"],
                "Model": f"{info['model_size_b']}B",
                "GPU": info["gpu"],
                "Monthly Cost": f"${info['cost']}",
            }
            for name, info in CHRONICLE_AGENTS.items()
        ],
        use_container_width=True,
        hide_index=True,
    )
    budget = tiered_vram_budget()
    st.markdown("### Tiered VRAM budget")
    st.dataframe(budget["rows"], use_container_width=True, hide_index=True)
    c1, c2, c3 = st.columns(3)
    c1.metric("Session 11.1 baseline", f"{budget['baseline']} GB")
    c2.metric("Session 11.2 tiered", f"{budget['tiered_total']} GB")
    c3.metric("VRAM saved", f"{budget['saved']} GB")
    st.markdown("### Cost model")
    scenarios = [
        {"Scenario": "A — All A100-80, no tiering", "Monthly": 9375, "Annual": 112500, "Savings / yr": 0},
        {"Scenario": "B — L4 utility + A100-40 frontier", "Monthly": 4350, "Annual": 52200, "Savings / yr": 60300},
        {"Scenario": "C — A10G utility + A100-40 frontier", "Monthly": 4650, "Annual": 55800, "Savings / yr": 56700},
    ]
    st.dataframe(scenarios, use_container_width=True, hide_index=True)


def page_code_walkthrough() -> None:
    st.markdown("## Code Walkthrough")
    tab1, tab2, tab3, tab4 = st.tabs(["Agents", "VRAM", "Cost", "Endpoints"])
    with tab1:
        st.code(
            """CHRONICLE_AGENTS = {
    "ingestion": {"tier": "utility", "precision": "int4", "model_size_b": 7, "gpu_tier": "L4"},
    "pattern":   {"tier": "utility", "precision": "int4", "model_size_b": 7, "gpu_tier": "L4"},
    "timeline":  {"tier": "utility", "precision": "int4", "model_size_b": 7, "gpu_tier": "L4"},
    "brutality": {"tier": "frontier", "precision": "fp16", "model_size_b": 13, "gpu_tier": "A100-40"},
    "synthesis": {"tier": "frontier", "precision": "fp16", "model_size_b": 13, "gpu_tier": "A100-40"},
}""",
            language="python",
        )
    with tab2:
        st.code(
            """def calculate_tiered_vram_budget():
    per_agent = {}
    total_weights_gb = 0.0
    for name, info in CHRONICLE_AGENTS.items():
        bytes_pp = VRAM_BYTES_PER_PARAM[info["precision"]]
        weight_gb = (info["model_size_b"] * 1_000_000_000 * bytes_pp) / (1024 ** 3)
        kv_gb = KV_CACHE_GB_PER_AGENT_4K
        per_agent[name] = {"weight_gb": round(weight_gb, 1), "kv_cache_gb": kv_gb}
    return {"per_agent": per_agent, "tiered_total_gb": 74.2}""",
            language="python",
        )
    with tab3:
        st.code(
            """def calculate_monthly_gpu_cost():
    scenario_a_monthly = len(CHRONICLE_AGENTS) * GPU_TIER_COSTS["A100-80"]
    scenario_b_monthly = sum(info["monthly_gpu_cost_usd"] for info in CHRONICLE_AGENTS.values())
    scenario_c_monthly = 3 * GPU_TIER_COSTS["A10G"] + 2 * GPU_TIER_COSTS["A100-40"]
    return {"recommended_scenario": "B_tiered_l4_a100"}""",
            language="python",
        )
    with tab4:
        st.code(
            """@app.get("/vram-budget/tiered")
async def vram_budget_tiered():
    return calculate_tiered_vram_budget()

@app.get("/cost-model")
async def cost_model():
    return calculate_monthly_gpu_cost()

@app.get("/survivability")
async def survivability(task_type: str = None):
    return task_survivability_matrix(task_type)

@app.get("/calibration-stats")
async def calibration_stats():
    return {"total_samples": len(CHRONICLE_CALIBRATION_DATASET)}""",
            language="python",
        )


def page_tasks() -> None:
    st.markdown("## Tasks & Verification")
    st.markdown("### Session 11.2 verification")
    st.dataframe(
        [
            {"Check": "All 5 agents have precision/model/GPU tier", "Expected": "ingestion/pattern/timeline INT4, brutality/synthesis FP16"},
            {"Check": "Tiered VRAM < uniform FP16", "Expected": "74.2 GB < 90 GB"},
            {"Check": "Survivability matrix works", "Expected": "summarisation INT4 safe, code_generation FP16"},
            {"Check": "Cost model returns 3 scenarios", "Expected": "Scenario B saves $60,300/year"},
            {"Check": "Calibration dataset has 30 samples", "Expected": "5 Chronicle sources represented"},
        ],
        use_container_width=True,
        hide_index=True,
    )
    st.markdown("### Production gotchas")
    st.dataframe(
        [
            {"Gotcha": "Model passes benchmarks but fails production", "Fix": "Calibrate on production-domain examples, not Wikipedia."},
            {"Gotcha": "13B FP16 fails on 24GB GPU", "Fix": "Add KV cache and overhead before choosing hardware."},
            {"Gotcha": "GGUF on NVIDIA server is slow", "Fix": "Use AWQ for vLLM production; GGUF for local dev."},
            {"Gotcha": "New category misclassified", "Fix": "Route to FP16 until recalibrated with new examples."},
            {"Gotcha": "INT4 used for code/math", "Fix": "Use survivability matrix; route to specialist FP16/INT8."},
        ],
        use_container_width=True,
        hide_index=True,
    )
    st.markdown("### Final summary")
    st.dataframe(
        [
            {"Concept": "VRAM wall", "Production Meaning": "Deployment starts with weight bytes + KV cache + overhead."},
            {"Concept": "Quantization", "Production Meaning": "Shrinks weights and reduces memory bus traffic."},
            {"Concept": "AWQ", "Production Meaning": "Enterprise default for vLLM INT4 serving."},
            {"Concept": "Calibration", "Production Meaning": "Domain data decides which weights are protected."},
            {"Concept": "Survivability matrix", "Production Meaning": "Determines which agents can run INT4 safely."},
            {"Concept": "Tiered deployment", "Production Meaning": "Cheap utility tier plus full-precision frontier tier."},
            {"Concept": "Shadow monitoring", "Production Meaning": "Compare INT4 outputs against FP16 reference and recalibrate on drift."},
        ],
        use_container_width=True,
        hide_index=True,
    )


PAGES = {
    "Lesson Brief": page_lesson_brief,
    "VRAM Economics": page_vram_economics,
    "Compression Math": page_compression_math,
    "Format Wars": page_format_wars,
    "Calibration Lab": page_calibration_lab,
    "Chronicle Tiers": page_chronicle_tiers,
    "Code Walkthrough": page_code_walkthrough,
    "Tasks & Verification": page_tasks,
}


with st.sidebar:
    st.markdown("### Session 11.2")
    st.markdown("Model Quantization Formats")
    selected = st.radio("Navigate", list(PAGES.keys()), index=0)
    st.markdown("---")
    st.markdown('<span class="badge badge-int4">INT4</span>', unsafe_allow_html=True)
    st.markdown('<span class="badge badge-fp16">FP16</span>', unsafe_allow_html=True)
    st.markdown('<span class="badge badge-vram">AWQ</span>', unsafe_allow_html=True)

PAGES[selected]()
