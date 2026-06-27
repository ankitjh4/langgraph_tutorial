"""
AI Engineering Masters Program — Session 11.1: High-Throughput Inference
Streamlit app — fully hardcoded, no Gemini calls required.

Pages:
  Lesson Brief        — API illusion, self-hosting economics, Chronicle context
  Serving Trap        — sequential queueing, thundering herd, OOM math
  KV Cache Lab        — KV cache memory growth and fragmentation
  PagedAttention      — OS paging analogy and throughput multiplier
  Batching & Metrics  — continuous batching, TTFT, TPOT, SLA targets
  Benchmark Harness   — Colab/Gemini async load-testing walkthrough
  Chronicle Code      — repo-specific five-agent concurrent inference build
  Tasks & Verification — exercises, gotchas, final summary
"""

from __future__ import annotations

import math
import statistics
from dataclasses import dataclass

import streamlit as st


st.set_page_config(
    page_title="Session 11.1 — High-Throughput Inference",
    page_icon="S11",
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
.badge-kv { background:#0d2137; color:#58a6ff; border:1px solid #58a6ff; }
.badge-vram { background:#2b1e0d; color:#e3b341; border:1px solid #e3b341; }
.badge-batch { background:#0d2b1e; color:#3fb950; border:1px solid #3fb950; }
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


CHRONICLE_AGENTS = {
    "ingestion": {"role": "Parse and normalise raw data from all 5 sources", "tier": "utility"},
    "pattern": {"role": "Find cross-source correlations between data signals", "tier": "utility"},
    "timeline": {"role": "Sequence life events from data across all sources", "tier": "utility"},
    "brutality": {"role": "Deliver honest cross-source analysis, no softening", "tier": "frontier"},
    "synthesis": {"role": "Produce the final structured analyst brief", "tier": "frontier"},
}

BYTES_PER_PARAM = {"fp32": 4.0, "fp16": 2.0, "int8": 1.0, "int4": 0.5}
KV_CACHE_GB_PER_AGENT_4K = 2.0
CUDA_OVERHEAD_GB = 2.0
SAFETY_HEADROOM_GB = 8.0


@dataclass
class MetricRow:
    metric: str
    definition: str
    target: str
    lever: str


def calculate_chronicle_vram_budget(precision: str = "fp16", agents: int = 5) -> dict[str, object]:
    bytes_per_param = BYTES_PER_PARAM.get(precision, 2.0)
    weight_gb = (7_000_000_000 * bytes_per_param) / (1024 ** 3)
    kv_total = agents * KV_CACHE_GB_PER_AGENT_4K
    total = weight_gb + kv_total + CUDA_OVERHEAD_GB + SAFETY_HEADROOM_GB
    return {
        "precision": precision,
        "weight_gb": round(weight_gb, 1),
        "kv_cache_total_gb": round(kv_total, 1),
        "agents": agents,
        "kv_per_agent_gb": KV_CACHE_GB_PER_AGENT_4K,
        "cuda_overhead_gb": CUDA_OVERHEAD_GB,
        "safety_buffer_gb": SAFETY_HEADROOM_GB,
        "total_required_gb": round(total, 1),
        "recommended_gpu": "A100-40GB" if total <= 40 else "A100-80GB",
    }


def kv_cache_gb(tokens: int, kb_per_token: int = 512) -> float:
    return round(tokens * kb_per_token / (1024 * 1024), 2)


def sequential_waits(num_requests: int, seconds_per_request: float) -> list[dict[str, object]]:
    rows = []
    for idx in range(num_requests):
        rows.append({
            "Request": idx + 1,
            "Starts At": f"{idx * seconds_per_request:.1f}s",
            "Completes At": f"{(idx + 1) * seconds_per_request:.1f}s",
            "User Wait": f"{(idx + 1) * seconds_per_request:.1f}s",
        })
    return rows


def herd_queue_depth(arrival_rps: float, service_seconds: float, duration_seconds: int) -> dict[str, float]:
    service_rps = 1 / service_seconds
    growth_per_second = max(arrival_rps - service_rps, 0)
    queue_depth = growth_per_second * duration_seconds
    last_wait = queue_depth * service_seconds
    return {
        "service_rps": round(service_rps, 2),
        "growth_per_second": round(growth_per_second, 2),
        "queue_depth": round(queue_depth, 1),
        "last_wait_seconds": round(last_wait, 1),
    }


def paged_attention_capacity(
    vram_available_gb: float,
    max_tokens: int,
    average_tokens: int,
    kb_per_token: int = 512,
    block_tokens: int = 16,
) -> dict[str, object]:
    naive_per_request_gb = max_tokens * kb_per_token / (1024 * 1024)
    actual_per_request_gb = average_tokens * kb_per_token / (1024 * 1024)
    block_gb = block_tokens * kb_per_token / (1024 * 1024)
    naive_capacity = math.floor(vram_available_gb / naive_per_request_gb)
    paged_capacity = math.floor(vram_available_gb / actual_per_request_gb)
    total_blocks = math.floor(vram_available_gb / block_gb)
    blocks_per_avg_request = math.ceil(average_tokens / block_tokens)
    return {
        "Naive per request": f"{naive_per_request_gb:.2f} GB",
        "Paged avg request": f"{actual_per_request_gb:.2f} GB",
        "Block size": f"{block_gb * 1024:.1f} MB",
        "Total blocks": total_blocks,
        "Blocks per avg request": blocks_per_avg_request,
        "Naive capacity": naive_capacity,
        "Paged capacity": paged_capacity,
        "Improvement": f"{paged_capacity / max(naive_capacity, 1):.1f}x",
    }


def percentile(values: list[float], p: int) -> float:
    if not values:
        return 0.0
    sorted_values = sorted(values)
    k = (len(sorted_values) - 1) * p / 100
    lo = int(k)
    hi = min(lo + 1, len(sorted_values) - 1)
    return sorted_values[lo] + (sorted_values[hi] - sorted_values[lo]) * (k - lo)


def synthetic_metrics(concurrency: int) -> dict[str, float]:
    ttft = [0.28 + 0.018 * concurrency + (i % 5) * 0.025 for i in range(max(concurrency, 1))]
    latency = [t + 1.1 + (i % 4) * 0.35 for i, t in enumerate(ttft)]
    tokens = [70 + (i % 6) * 45 for i in range(max(concurrency, 1))]
    wall = max(latency)
    return {
        "mean_ttft": round(statistics.mean(ttft), 3),
        "p95_ttft": round(percentile(ttft, 95), 3),
        "p99_ttft": round(percentile(ttft, 99), 3),
        "mean_latency": round(statistics.mean(latency), 3),
        "throughput_rps": round(concurrency / wall, 2),
        "throughput_tps": round(sum(tokens) / wall, 1),
    }


def page_lesson_brief() -> None:
    st.markdown("## Session 11.1 — High-Throughput Inference")
    st.markdown("### Serving LLMs at scale: KV cache, PagedAttention, batching, TTFT, and TPOT")
    st.markdown(
        "The first ten sessions focused on agent architecture. Session 11.1 drops below the agent graph and studies the serving layer: "
        "what happens when many users or many agents hit an inference backend at the same time."
    )

    st.markdown(
        '<div class="callout-blue"><strong>The illusion:</strong> calling a managed API makes inference look easy. '
        'Self-hosting reveals the hidden work: queueing, scheduling, KV cache allocation, batching, fragmentation, autoscaling, and tail latency control.</div>',
        unsafe_allow_html=True,
    )

    col1, col2 = st.columns(2, gap="large")
    with col1:
        st.markdown("#### API caller view")
        st.code(
            """POST /generate
  |
Managed API
  |
Response text""",
            language="text",
        )
        st.caption("Batching, memory, and scheduling are someone else's problem.")
    with col2:
        st.markdown("#### Infrastructure architect view")
        st.code(
            """Request queue
  |
Scheduler + continuous batching
  |
PagedAttention KV cache pool
  |
GPU memory bandwidth
  |
Streamed tokens""",
            language="text",
        )
        st.caption("Every hidden decision becomes your design decision when self-hosting.")

    st.markdown("#### Chronicle repo context")
    st.markdown(
        "The linked Phase 4 repo builds **Chronicle**, a five-agent personal AI analyst. In Session 11.1 it still uses Gemini, "
        "but it fires five agent calls concurrently with `asyncio.gather()` and records latency metrics. Later sessions replace Gemini with local vLLM."
    )
    st.dataframe(
        [{"Agent": name, "Role": meta["role"], "Tier": meta["tier"]} for name, meta in CHRONICLE_AGENTS.items()],
        use_container_width=True,
        hide_index=True,
    )


def page_serving_trap() -> None:
    st.markdown("## The Naive Serving Trap")
    st.markdown(
        "A synchronous FastAPI endpoint that calls `model.generate()` is correct for one user and broken for production load."
    )

    col1, col2 = st.columns(2)
    requests = col1.slider("Concurrent users", 2, 30, 10)
    seconds = col2.slider("Seconds per generation", 1.0, 10.0, 5.0, 0.5)
    st.dataframe(sequential_waits(requests, seconds), use_container_width=True, hide_index=True)

    total = requests * seconds
    st.markdown(
        f'<div class="callout-red"><strong>Sequential queue:</strong> {requests} users at {seconds:.1f}s/request means the last user waits about {total:.1f}s. '
        'The server is functioning, but the user experience is failing.</div>',
        unsafe_allow_html=True,
    )

    st.markdown("### Thundering Herd Spiral")
    c1, c2, c3 = st.columns(3)
    arrival = c1.slider("Arrival rate (req/s)", 1.0, 20.0, 10.0, 0.5)
    service = c2.slider("Service time (s/request)", 1.0, 10.0, 5.0, 0.5)
    duration = c3.slider("Spike duration (seconds)", 10, 120, 60, 10)
    herd = herd_queue_depth(arrival, service, duration)
    st.dataframe([herd], use_container_width=True, hide_index=True)
    st.markdown(
        f"If arrivals continue for {duration}s, the queue grows to about **{herd['queue_depth']}** pending requests. "
        f"The last request waits about **{herd['last_wait_seconds']}s** before generation even begins."
    )

    st.markdown("### False fixes")
    st.dataframe(
        [
            {"Attempt": "Process one at a time", "Failure": "Queue time grows linearly with users."},
            {"Attempt": "Launch unbounded concurrent generate calls", "Failure": "Every request allocates its own KV cache; CUDA OOM follows."},
            {"Attempt": "Buy more VRAM", "Failure": "Masks the allocation bug and multiplies infrastructure cost."},
            {"Attempt": "Production serving stack", "Failure": "Requires PagedAttention, batching, queue limits, and metrics."},
        ],
        use_container_width=True,
        hide_index=True,
    )


def page_kv_cache_lab() -> None:
    st.markdown("## KV Cache Lab")
    st.markdown(
        "Autoregressive generation needs Key and Value tensors for every previous token. The KV cache avoids recomputation, but it grows linearly with active context length."
    )

    col1, col2, col3 = st.columns(3)
    tokens = col1.slider("Tokens in active context", 256, 32768, 4096, 256)
    concurrent = col2.slider("Concurrent requests", 1, 100, 20)
    kb_per_token = col3.selectbox("KV size per token", [512, 800, 1536, 2560], index=0)

    per_request = kv_cache_gb(tokens, kb_per_token)
    total = round(per_request * concurrent, 1)
    col_a, col_b = st.columns(2)
    col_a.metric("KV cache per request", f"{per_request} GB")
    col_b.metric("KV cache total", f"{total} GB")

    st.markdown("#### Why this matters")
    st.code(
        """KV per token = 2 (K,V) * layers * heads * head_dim * bytes_per_value

Llama-3 style 8B:
2 * 32 layers * 32 heads * 128 dim * 2 bytes ~= 512 KB/token

4096 tokens ~= 2 GB KV cache per active request""",
        language="text",
    )

    st.markdown("### Fragmentation")
    st.markdown(
        "Naive serving systems often allocate one contiguous KV cache block per request. After mixed-length requests finish, total free VRAM can be high while no single large contiguous region exists."
    )
    st.code(
        """VRAM address space:
[ used A ][ free 1.5GB ][ used B ][ free 1.8GB ][ used C ][ free 1.2GB ]

Total free: 4.5GB
New request needs: 2.0GB contiguous
Result: OOM despite enough total free memory""",
        language="text",
    )

    st.markdown(
        '<div class="callout-amber"><strong>Mental model shift:</strong> inference is usually memory-bandwidth-bound, not FLOPS-bound. '
        'Optimizing serving means optimizing memory movement and allocation, not only buying more compute.</div>',
        unsafe_allow_html=True,
    )


def page_paged_attention() -> None:
    st.markdown("## PagedAttention")
    st.markdown(
        "PagedAttention applies the operating-system paging idea to KV cache. The request sees a logical sequence of tokens; the serving system stores those KV blocks anywhere in VRAM."
    )

    col1, col2 = st.columns(2, gap="large")
    with col1:
        st.markdown("#### Naive contiguous allocation")
        st.code(
            """Request A: [ A A A A A A A A ]
Request B: [ B B B B B B B B ]
Request C: needs 8 contiguous blocks

Free space may exist, but not contiguously.""",
            language="text",
        )
    with col2:
        st.markdown("#### PagedAttention blocks")
        st.code(
            """Logical tokens:
1 2 3 4 5 6 7 8

Block table:
logical block 0 -> physical block 17
logical block 1 -> physical block 03
logical block 2 -> physical block 41

No contiguity required.""",
            language="text",
        )

    st.markdown("### Capacity calculator")
    c1, c2, c3 = st.columns(3)
    available = c1.slider("KV VRAM available (GB)", 8.0, 80.0, 66.0, 1.0)
    max_tokens = c2.slider("Naive max preallocation tokens", 1024, 8192, 4096, 512)
    avg_tokens = c3.slider("Average actual response tokens", 128, 2048, 500, 64)
    capacity = paged_attention_capacity(available, max_tokens, avg_tokens)
    st.dataframe([capacity], use_container_width=True, hide_index=True)

    st.markdown(
        '<div class="callout-green"><strong>Production meaning:</strong> PagedAttention turns unused over-allocation into real capacity. '
        'That can be the difference between one A100 and eight A100s for the same workload.</div>',
        unsafe_allow_html=True,
    )


def page_batching_metrics() -> None:
    st.markdown("## Continuous Batching & Metrics")
    st.markdown(
        "Static batching waits for the whole batch. Continuous batching schedules at the generation-step level: when a request finishes, a waiting request enters immediately."
    )

    col1, col2 = st.columns(2, gap="large")
    with col1:
        st.markdown("#### Static batching")
        st.code(
            """Batch: A=5 tokens, B=50, C=200, D=500

All slots stay occupied until D reaches 500.
Short requests become padding waste.""",
            language="text",
        )
    with col2:
        st.markdown("#### Continuous batching")
        st.code(
            """Iteration 5: A completes -> E enters
Iteration 50: B completes -> F enters
Iteration 200: C completes -> G enters

GPU slots are reused immediately.""",
            language="text",
        )

    st.markdown("### TTFT and TPOT")
    rows = [
        MetricRow("TTFT", "Request dispatch to first token", "P50 < 500ms, P99 < 1500ms", "Queue wait + prefill scheduling"),
        MetricRow("TPOT", "Average time per output token after first token", "< 50ms/token", "Batch size + memory bandwidth"),
        MetricRow("Throughput", "Completed requests or tokens per second", "Workload-specific", "Continuous batching + KV utilization"),
        MetricRow("Total latency", "TTFT + TPOT * output tokens", "< 5s for short chat", "Both queueing and decode speed"),
    ]
    st.dataframe([row.__dict__ for row in rows], use_container_width=True, hide_index=True)

    st.markdown("### Synthetic load table")
    levels = [1, 5, 10, 20, 40]
    st.dataframe(
        [{"Concurrency": level, **synthetic_metrics(level)} for level in levels],
        use_container_width=True,
        hide_index=True,
    )
    st.caption("These are illustrative local calculations for the lesson. The Colab harness measures real Gemini responses.")


def page_benchmark_harness() -> None:
    st.markdown("## Benchmark Harness")
    st.markdown(
        "The instructor guide uses Google Colab and Gemini REST calls to measure real concurrency behavior without local GPUs. "
        "The important engineering choice is `aiohttp` plus `asyncio.gather()` for true concurrent dispatch."
    )

    tab1, tab2, tab3, tab4 = st.tabs(["Single Request", "Concurrent Test", "Metrics", "Thundering Herd"])
    with tab1:
        st.code(
            """GEMINI_REST_URL = (
    f"https://generativelanguage.googleapis.com/v1beta/models/"
    f"{MODEL}:generateContent"
)

async def benchmark_single_request(session, prompt_dict, request_id):
    request_start_time = time.monotonic()
    async with session.post(
        GEMINI_REST_URL,
        json=payload,
        params={"key": GEMINI_API_KEY},
        timeout=aiohttp.ClientTimeout(total=120),
    ) as response:
        first_token_time = time.monotonic()
        response_body = await response.json()
        response_complete_time = time.monotonic()

    ttft = first_token_time - request_start_time
    total_latency = response_complete_time - request_start_time
    tpot = (total_latency - ttft) / approximate_tokens""",
            language="python",
        )
        st.markdown("REST `generateContent` returns the full body, so TTFT is approximated by header arrival. Streaming TTFT comes later with SSE.")
    with tab2:
        st.code(
            """async def run_concurrent_test(prompts: list, num_concurrent: int):
    selected = random.choices(prompts, k=num_concurrent)
    connector = aiohttp.TCPConnector(limit=num_concurrent)

    async with aiohttp.ClientSession(connector=connector) as session:
        tasks = [
            asyncio.create_task(benchmark_single_request(session, p, i + 1))
            for i, p in enumerate(selected)
        ]
        raw_results = await asyncio.gather(*tasks, return_exceptions=True)

    return results, wall_clock""",
            language="python",
        )
    with tab3:
        st.code(
            """def calculate_metrics(results, test_name, total_wall_clock_seconds):
    successful = [r for r in results if r["status"] == "success"]
    ttft_values = [r["ttft_seconds"] for r in successful]
    latency_values = [r["total_latency_seconds"] for r in successful]

    return {
        "mean_ttft_seconds": statistics.mean(ttft_values),
        "p50_ttft_seconds": statistics.median(ttft_values),
        "p95_ttft_seconds": pct(ttft_values, 95),
        "p99_ttft_seconds": pct(ttft_values, 99),
        "throughput_requests_per_second": len(successful) / total_wall_clock_seconds,
    }""",
            language="python",
        )
    with tab4:
        st.code(
            """CONCURRENCY_LEVELS = [1, 5, 10, 20]

for level in CONCURRENCY_LEVELS:
    results, wall = await run_concurrent_test(PROMPT_DATASET, level)
    metrics = calculate_metrics(results, f"Concurrency={level}", wall)
    herd_results[level] = metrics

# Watch P95/P99 TTFT for the knee where queueing begins.""",
            language="python",
        )

    st.markdown("### Prompt length impact")
    st.markdown(
        "Long input prompts increase prefill cost, which raises TTFT. TPOT should remain closer to stable when output length is controlled."
    )


def page_chronicle_code() -> None:
    st.markdown("## Chronicle Code Walkthrough")
    st.markdown("The repo builds a small FastAPI app that runs five Gemini-backed Chronicle agents concurrently and returns live metrics.")

    tab1, tab2, tab3, tab4 = st.tabs(["Agents", "VRAM Budget", "Concurrent Runner", "API"])
    with tab1:
        st.code(
            """CHRONICLE_AGENTS = {
    "ingestion": {"role": "Parse and normalise raw data from all 5 sources", "tier": "utility"},
    "pattern": {"role": "Find cross-source correlations between data signals", "tier": "utility"},
    "timeline": {"role": "Sequence life events from data across all sources", "tier": "utility"},
    "brutality": {"role": "Deliver honest cross-source analysis, no softening", "tier": "frontier"},
    "synthesis": {"role": "Produce the final structured analyst brief", "tier": "frontier"},
}""",
            language="python",
        )
    with tab2:
        st.code(
            """def calculate_chronicle_vram_budget(precision: str = "fp16") -> dict:
    bytes_per_param = VRAM_BYTES_PER_PARAM.get(precision, 2)
    weight_gb_per_model = (7_000_000_000 * bytes_per_param) / (1024 ** 3)
    num_agents = len(CHRONICLE_AGENTS)
    kv_cache_total_gb = num_agents * KV_CACHE_GB_PER_AGENT_4K

    total_gb = (
        weight_gb_per_model
        + kv_cache_total_gb
        + CUDA_OVERHEAD_GB
        + SAFETY_HEADROOM_GB
    )
    return {"total_required_gb": round(total_gb, 1)}""",
            language="python",
        )
        precision = st.selectbox("Precision", ["fp32", "fp16", "int8", "int4"], index=1)
        st.json(calculate_chronicle_vram_budget(precision))
    with tab3:
        st.code(
            """async def run_concurrent_analysis(question: str) -> dict:
    ssl_ctx = ssl.create_default_context(cafile=certifi.where())
    connector = aiohttp.TCPConnector(limit=len(CHRONICLE_AGENTS), ssl=ssl_ctx)
    agent_names = list(CHRONICLE_AGENTS.keys())

    async with aiohttp.ClientSession(connector=connector) as session:
        tasks = [
            asyncio.create_task(chronicle_infer(session, question, agent_name, idx + 1))
            for idx, agent_name in enumerate(agent_names)
        ]
        wall_start = time.monotonic()
        raw_results = await asyncio.gather(*tasks, return_exceptions=True)
        wall_elapsed = time.monotonic() - wall_start""",
            language="python",
        )
    with tab4:
        st.code(
            """@app.post("/analyze")
async def analyze(request: AnalysisRequest):
    if not request.question.strip():
        raise HTTPException(status_code=422, detail="Question cannot be empty.")
    result = await run_concurrent_analysis(request.question)
    return {
        "question": request.question,
        "agent_results": result["agent_results"],
        "metrics": result["metrics"],
        "session": "11.1",
    }

@app.get("/vram-budget")
async def vram_budget(precision: str = "fp16"):
    return calculate_chronicle_vram_budget(precision)""",
            language="python",
        )


def page_tasks() -> None:
    st.markdown("## Tasks & Verification")

    st.markdown("### Session 11.1 verification checks")
    checks = [
        {"Check": "GEMINI_API_KEY present", "What it proves": "Chronicle can call Gemini.", "Expected": "Pass before running API"},
        {"Check": "All 5 Chronicle agents defined", "What it proves": "Concurrent swarm shape is correct.", "Expected": "ingestion/pattern/timeline/brutality/synthesis"},
        {"Check": "FP16 VRAM budget calculates", "What it proves": "Serving memory model is wired.", "Expected": "About 33 GB"},
        {"Check": "INT4 budget < FP16 budget", "What it proves": "Quantization reduces model-weight memory.", "Expected": "INT4 lower"},
        {"Check": "Concurrent analysis returns >=1 success", "What it proves": "Async dispatch path works.", "Expected": "At least one agent success"},
    ]
    st.dataframe(checks, use_container_width=True, hide_index=True)

    st.markdown("### Exercise 1 — Retry and backoff")
    st.code(
        """async def benchmark_with_retry(session, prompt_dict, request_id, max_retries=3):
    backoff_delay = 1.0
    attempt = 0
    request_start_time = time.monotonic()
    backoff_time_seconds = 0.0

    while attempt <= max_retries:
        async with session.post(GEMINI_REST_URL, json=payload, params={"key": GEMINI_API_KEY}) as response:
            first_token_time = time.monotonic()
            response_body = await response.json()

        if response.status == 429:
            if attempt >= max_retries:
                return {"status": "error", "error_message": "Rate limited after max retries"}
            await asyncio.sleep(backoff_delay)
            backoff_time_seconds += backoff_delay
            backoff_delay *= 2
            attempt += 1
            continue

        net_ttft = (first_token_time - request_start_time) - backoff_time_seconds
        return {"status": "success", "ttft_seconds": net_ttft}""",
        language="python",
    )

    st.markdown("### Exercise 2 — Long-context legal analysis")
    st.markdown(
        "A 25,000-token legal brief plus 2,000-token output creates about 27,000 active tokens. "
        "At 512 KB/token, that is about 13.5 GB KV cache per request. Twenty simultaneous lawyers need roughly 270 GB of KV cache before model weights."
    )
    st.code(
        """27000 tokens * 512 KB/token ~= 13.5 GB/request
20 concurrent requests ~= 270 GB KV cache

Practical direction:
- Multiple A100-80GB GPUs
- PagedAttention mandatory
- Continuous batching still useful, but KV capacity is the binding constraint
- SLA can be looser than chat: TTFT under 10s may be acceptable""",
        language="text",
    )

    st.markdown("### Production gotchas")
    st.dataframe(
        [
            {"Gotcha": "CUDA OOM at low concurrency", "Root Cause": "KV cache preallocated per request", "Fix": "Use PagedAttention / vLLM-style block pool"},
            {"Gotcha": "TTFT grows linearly", "Root Cause": "Sequential queue or static batch barrier", "Fix": "Continuous batching and queue-depth limits"},
            {"Gotcha": "OOM with free VRAM visible", "Root Cause": "External fragmentation", "Fix": "Non-contiguous KV blocks"},
            {"Gotcha": "TPOT worsens at huge batches", "Root Cause": "HBM bandwidth saturation", "Fix": "Find batch-size knee with load tests"},
            {"Gotcha": "429s from managed API", "Root Cause": "Quota saturation", "Fix": "Backoff with jitter and track retry time separately"},
            {"Gotcha": "REST TPOT is approximate", "Root Cause": "Full response arrives at once", "Fix": "Use streaming endpoint for true token timing"},
        ],
        use_container_width=True,
        hide_index=True,
    )

    st.markdown("### Final summary")
    st.dataframe(
        [
            {"Concept": "Naive serving trap", "Production Meaning": "Sequential serving violates SLA; unbounded concurrency crashes memory."},
            {"Concept": "KV cache", "Production Meaning": "Avoids recomputation but dominates VRAM at high context and concurrency."},
            {"Concept": "Memory-bound inference", "Production Meaning": "Optimization targets memory movement and allocation, not just FLOPS."},
            {"Concept": "PagedAttention", "Production Meaning": "Non-contiguous KV block allocation improves capacity by 4x-8x."},
            {"Concept": "Continuous batching", "Production Meaning": "Iteration-level scheduling keeps GPU slots full and lowers queue wait."},
            {"Concept": "TTFT", "Production Meaning": "Primary perceived responsiveness metric; queue + prefill."},
            {"Concept": "TPOT", "Production Meaning": "Streaming speed metric; decode memory bandwidth."},
            {"Concept": "Load testing", "Production Meaning": "Validate P95/P99 behavior under peak concurrency before deploy."},
        ],
        use_container_width=True,
        hide_index=True,
    )


PAGES = {
    "Lesson Brief": page_lesson_brief,
    "Serving Trap": page_serving_trap,
    "KV Cache Lab": page_kv_cache_lab,
    "PagedAttention": page_paged_attention,
    "Batching & Metrics": page_batching_metrics,
    "Benchmark Harness": page_benchmark_harness,
    "Chronicle Code": page_chronicle_code,
    "Tasks & Verification": page_tasks,
}


with st.sidebar:
    st.markdown("### Session 11.1")
    st.markdown("High-Throughput Inference")
    selected = st.radio("Navigate", list(PAGES.keys()), index=0)
    st.markdown("---")
    st.markdown('<span class="badge badge-kv">KV Cache</span>', unsafe_allow_html=True)
    st.markdown('<span class="badge badge-vram">PagedAttention</span>', unsafe_allow_html=True)
    st.markdown('<span class="badge badge-batch">Batching</span>', unsafe_allow_html=True)

PAGES[selected]()
