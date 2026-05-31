# LangGraph Tutorial

Eight hardcoded LangGraph examples for the classroom. Every example is deterministic so students can focus on the graph mechanics without API keys, network access, or LLM costs.

## Examples

1. **Hello LangGraph** — the smallest graph: state + one node.
2. **Conditional Router (Support Tickets)** — `add_conditional_edges` with keyword-based routing.
3. **State Accumulation (Conversation Log)** — `Annotated` state with `operator.add` reducer.
4. **Cyclic Graph (Counter)** — loops with a circuit-breaker conditional edge.
5. **Sequential Pipeline (Text Processor)** — linear chains and progressive state building.
6. **Parallel Branches (Document Analyzer)** — fan-out / fan-in execution.
7. **Subgraph (Shared State)** — compose a compiled subgraph as a node in the parent graph.
8. **Subgraph Wrapper (Different State)** — wrap a subgraph with different schema inside a node that translates state across the boundary.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run the playground

```bash
streamlit run streamlit_app.py
```

Open `http://localhost:8501`.

## Run examples from the CLI

```bash
python examples.py
```

## Files

- `examples.py` — six standalone LangGraph examples, each ~40 lines.
- `streamlit_app.py` — interactive UI that renders each example, its mermaid graph, and a live execution trace.
- `requirements.txt` — only `langgraph` and `streamlit`.
