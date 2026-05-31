"""LangGraph tutorial - interactive Streamlit playground."""

from __future__ import annotations

from typing import Callable, Iterator

import streamlit as st

import examples

st.set_page_config(page_title="LangGraph Tutorial", page_icon="", layout="wide")


HELLO_CODE = '''from typing import TypedDict
from langgraph.graph import StateGraph, START, END


class HelloState(TypedDict):
    name: str
    greeting: str


def greet(state: HelloState) -> dict:
    return {"greeting": f"Hello, {state['name']}! Welcome to LangGraph."}


builder = StateGraph(HelloState)
builder.add_node("greet", greet)
builder.add_edge(START, "greet")
builder.add_edge("greet", END)

graph = builder.compile()


if __name__ == "__main__":
    result = graph.invoke({"name": "Ankit", "greeting": ""})
    print(result)
'''


TICKET_CODE = '''from typing import TypedDict
from langgraph.graph import StateGraph, START, END


class TicketState(TypedDict):
    ticket: str
    category: str
    response: str


KEYWORDS = {
    "technical": ["api", "error", "bug", "500", "crash", "broken", "deploy"],
    "billing":   ["payment", "charge", "invoice", "refund", "subscription", "card"],
    "fraud":     ["unauthorized", "stolen", "compromised", "suspicious", "fraud", "hack"],
}


def classify(state: TicketState) -> dict:
    text = state["ticket"].lower()
    for category, words in KEYWORDS.items():
        if any(word in text for word in words):
            return {"category": category}
    return {"category": "general"}


def route(state: TicketState) -> str:
    return f"{state['category']}_handler"


def technical_handler(state):
    return {"response": "Routed to Engineering. A specialist will respond within 4 hours."}


def billing_handler(state):
    return {"response": "Routed to Finance. We will review your account within 2 hours."}


def fraud_handler(state):
    return {"response": "Flagged for Security. We will contact you within 1 hour."}


def general_handler(state):
    return {"response": "Routed to Support. We will respond within 24 hours."}


builder = StateGraph(TicketState)
builder.add_node("classify", classify)
builder.add_node("technical_handler", technical_handler)
builder.add_node("billing_handler", billing_handler)
builder.add_node("fraud_handler", fraud_handler)
builder.add_node("general_handler", general_handler)

builder.add_edge(START, "classify")
builder.add_conditional_edges("classify", route)
for handler in ["technical_handler", "billing_handler", "fraud_handler", "general_handler"]:
    builder.add_edge(handler, END)

graph = builder.compile()


if __name__ == "__main__":
    result = graph.invoke({
        "ticket": "My payment was charged twice this month.",
        "category": "",
        "response": "",
    })
    print(result)
'''


CHAT_CODE = '''import operator
from typing import Annotated, TypedDict
from langgraph.graph import StateGraph, START, END


class ChatState(TypedDict):
    user_input: str
    # operator.add is the reducer: every dict update with `history`
    # gets concatenated to the existing list instead of replacing it.
    history: Annotated[list[str], operator.add]


def user_turn(state: ChatState) -> dict:
    return {"history": [f"USER: {state['user_input']}"]}


def assistant_turn(state: ChatState) -> dict:
    reply = f"I heard: '{state['user_input']}'. How else can I help?"
    return {"history": [f"ASSISTANT: {reply}"]}


def log_turn(state: ChatState) -> dict:
    return {"history": [f"SYSTEM: conversation has {len(state['history'])} messages"]}


builder = StateGraph(ChatState)
builder.add_node("user_turn", user_turn)
builder.add_node("assistant_turn", assistant_turn)
builder.add_node("log_turn", log_turn)

builder.add_edge(START, "user_turn")
builder.add_edge("user_turn", "assistant_turn")
builder.add_edge("assistant_turn", "log_turn")
builder.add_edge("log_turn", END)

graph = builder.compile()


if __name__ == "__main__":
    result = graph.invoke({"user_input": "How do I add a teammate?", "history": []})
    for line in result["history"]:
        print(line)
'''


COUNTER_CODE = '''import operator
from typing import Annotated, TypedDict
from langgraph.graph import StateGraph, START, END


class CounterState(TypedDict):
    count: int
    target: int
    log: Annotated[list[str], operator.add]


def increment(state: CounterState) -> dict:
    new_count = state["count"] + 1
    return {
        "count": new_count,
        "log": [f"step {new_count}: count is now {new_count}"],
    }


def should_continue(state: CounterState) -> str:
    if state["count"] >= state["target"]:
        return "done"
    return "loop"


builder = StateGraph(CounterState)
builder.add_node("increment", increment)
builder.add_edge(START, "increment")

# Conditional edge that returns the same node's name creates a self-loop.
builder.add_conditional_edges(
    "increment",
    should_continue,
    {"loop": "increment", "done": END},
)

graph = builder.compile()


if __name__ == "__main__":
    result = graph.invoke({"count": 0, "target": 5, "log": []})
    for line in result["log"]:
        print(line)
'''


TEXT_CODE = '''from typing import TypedDict
from langgraph.graph import StateGraph, START, END


class TextState(TypedDict):
    text: str
    tokens: list[str]
    word_count: int
    summary: str


def tokenize(state: TextState) -> dict:
    return {"tokens": state["text"].split()}


def count(state: TextState) -> dict:
    return {"word_count": len(state["tokens"])}


def summarize(state: TextState) -> dict:
    if state["word_count"] == 0:
        summary = "Empty input."
    elif state["word_count"] < 5:
        summary = f"Short message ({state['word_count']} words): {state['text']}"
    else:
        first = " ".join(state["tokens"][:3])
        last = " ".join(state["tokens"][-3:])
        summary = (
            f"Long message ({state['word_count']} words). "
            f"Starts: '{first}'. Ends: '{last}'."
        )
    return {"summary": summary}


builder = StateGraph(TextState)
builder.add_node("tokenize", tokenize)
builder.add_node("count", count)
builder.add_node("summarize", summarize)

builder.add_edge(START, "tokenize")
builder.add_edge("tokenize", "count")
builder.add_edge("count", "summarize")
builder.add_edge("summarize", END)

graph = builder.compile()


if __name__ == "__main__":
    result = graph.invoke({
        "text": "LangGraph makes stateful agent workflows easy to reason about.",
        "tokens": [],
        "word_count": 0,
        "summary": "",
    })
    print(result["summary"])
'''


DOC_CODE = '''from typing import TypedDict
from langgraph.graph import StateGraph, START, END


class DocState(TypedDict):
    text: str
    sentiment: str
    keywords: list[str]
    length_class: str
    report: str


POSITIVE_WORDS = {"great", "love", "amazing", "good", "excellent", "happy", "perfect"}
NEGATIVE_WORDS = {"bad", "terrible", "hate", "awful", "broken", "angry", "worst"}


def analyze_sentiment(state: DocState) -> dict:
    text = state["text"].lower()
    positives = sum(word in text for word in POSITIVE_WORDS)
    negatives = sum(word in text for word in NEGATIVE_WORDS)
    if positives > negatives:
        return {"sentiment": "positive"}
    if negatives > positives:
        return {"sentiment": "negative"}
    return {"sentiment": "neutral"}


def extract_keywords(state: DocState) -> dict:
    words = [w.strip(".,!?").lower() for w in state["text"].split()]
    keywords = sorted({w for w in words if len(w) > 5})[:5]
    return {"keywords": keywords}


def analyze_length(state: DocState) -> dict:
    word_count = len(state["text"].split())
    if word_count < 10:
        length_class = "short"
    elif word_count < 50:
        length_class = "medium"
    else:
        length_class = "long"
    return {"length_class": length_class}


def synthesize(state: DocState) -> dict:
    report = (
        f"Sentiment: {state['sentiment']} | "
        f"Length: {state['length_class']} | "
        f"Top keywords: {', '.join(state['keywords']) or 'none'}"
    )
    return {"report": report}


builder = StateGraph(DocState)
builder.add_node("sentiment", analyze_sentiment)
builder.add_node("keywords", extract_keywords)
builder.add_node("length", analyze_length)
builder.add_node("synthesize", synthesize)

# Fan-out: three branches start in parallel from START.
builder.add_edge(START, "sentiment")
builder.add_edge(START, "keywords")
builder.add_edge(START, "length")

# Fan-in: all three feed the synthesize node, which only runs once
# every parent has completed.
builder.add_edge("sentiment", "synthesize")
builder.add_edge("keywords", "synthesize")
builder.add_edge("length", "synthesize")
builder.add_edge("synthesize", END)

graph = builder.compile()


if __name__ == "__main__":
    result = graph.invoke({
        "text": "I love this product. It is amazing and works perfectly every day.",
        "sentiment": "",
        "keywords": [],
        "length_class": "",
        "report": "",
    })
    print(result["report"])
'''


ORDER_CODE = '''import operator
from typing import Annotated, TypedDict
from langgraph.graph import StateGraph, START, END


class OrderState(TypedDict):
    order_id: str
    items: list[str]
    errors: Annotated[list[str], operator.add]
    confirmed: bool


# ----- subgraph nodes --------------------------------------------------------

def check_inventory(state: OrderState) -> dict:
    if "out_of_stock" in state["items"]:
        return {"errors": ["inventory: item out of stock"]}
    return {"errors": []}


def check_payment(state: OrderState) -> dict:
    if state["order_id"].startswith("FAIL"):
        return {"errors": ["payment: card declined"]}
    return {"errors": []}


def check_address(state: OrderState) -> dict:
    if not state["order_id"]:
        return {"errors": ["address: missing order id"]}
    return {"errors": []}


# Build the subgraph just like any other graph, then compile it.
sub = StateGraph(OrderState)
sub.add_node("check_inventory", check_inventory)
sub.add_node("check_payment", check_payment)
sub.add_node("check_address", check_address)
sub.add_edge(START, "check_inventory")
sub.add_edge("check_inventory", "check_payment")
sub.add_edge("check_payment", "check_address")
sub.add_edge("check_address", END)
validation_subgraph = sub.compile()


# ----- parent nodes ----------------------------------------------------------

def receive_order(state: OrderState) -> dict:
    return {}


def confirm_order(state: OrderState) -> dict:
    return {"confirmed": len(state["errors"]) == 0}


# Build the parent and add the compiled subgraph as a node.
# Because parent and child share the SAME state schema, all keys flow
# through automatically -- no translation needed.
parent = StateGraph(OrderState)
parent.add_node("receive_order", receive_order)
parent.add_node("validate", validation_subgraph)   # <-- subgraph as a node
parent.add_node("confirm_order", confirm_order)

parent.add_edge(START, "receive_order")
parent.add_edge("receive_order", "validate")
parent.add_edge("validate", "confirm_order")
parent.add_edge("confirm_order", END)

graph = parent.compile()


if __name__ == "__main__":
    # subgraphs=True yields events from inside the subgraph too.
    initial = {"order_id": "ORD-1", "items": ["book"], "errors": [], "confirmed": False}
    for namespace, update in graph.stream(initial, subgraphs=True):
        print(namespace, update)
'''


BLOG_CODE = '''from typing import TypedDict
from langgraph.graph import StateGraph, START, END


# Parent and child have DIFFERENT state schemas.
# When this happens you cannot add the subgraph as a node directly --
# you wrap it inside a regular node that translates state across the
# boundary.

class ResearchState(TypedDict):
    query: str
    facts: list[str]
    summary: str


class BlogState(TypedDict):
    topic: str
    research_summary: str
    post: str


CANNED_FACTS = {
    "langgraph": [
        "LangGraph is a graph-based framework from LangChain.",
        "Nodes are functions, edges are control flow.",
        "Supports cycles, parallelism, and subgraphs.",
    ],
    "python": [
        "Python was created by Guido van Rossum in 1991.",
        "It is dynamically typed and interpreted.",
        "Wildly popular for AI and data science.",
    ],
}


# ----- child (research) subgraph --------------------------------------------

def find_facts(state: ResearchState) -> dict:
    facts = CANNED_FACTS.get(
        state["query"].lower(),
        [f"No canned facts for '{state['query']}'"],
    )
    return {"facts": facts}


def summarize_facts(state: ResearchState) -> dict:
    return {"summary": " | ".join(state["facts"])}


sub = StateGraph(ResearchState)
sub.add_node("find_facts", find_facts)
sub.add_node("summarize_facts", summarize_facts)
sub.add_edge(START, "find_facts")
sub.add_edge("find_facts", "summarize_facts")
sub.add_edge("summarize_facts", END)
research_subgraph = sub.compile()


# ----- wrapper node ---------------------------------------------------------
# This is the "inheritance / wrapper" pattern: a regular parent node that
# adapts state in and out for a subgraph it owns.

def research_node(state: BlogState) -> dict:
    # 1. Map parent fields -> subgraph input
    sub_input = {"query": state["topic"], "facts": [], "summary": ""}

    # 2. Run the subgraph
    sub_output = research_subgraph.invoke(sub_input)

    # 3. Map subgraph output -> parent fields
    return {"research_summary": sub_output["summary"]}


# ----- parent ---------------------------------------------------------------

def write_post(state: BlogState) -> dict:
    post = (
        f"Blog post about {state['topic']}\\n"
        f"================================\\n"
        f"{state['research_summary']}"
    )
    return {"post": post}


parent = StateGraph(BlogState)
parent.add_node("research", research_node)   # the wrapper, NOT the subgraph
parent.add_node("write_post", write_post)

parent.add_edge(START, "research")
parent.add_edge("research", "write_post")
parent.add_edge("write_post", END)

graph = parent.compile()


if __name__ == "__main__":
    result = graph.invoke({"topic": "LangGraph", "research_summary": "", "post": ""})
    print(result["post"])
'''


EXAMPLES: dict[str, dict] = {
    "1. Hello LangGraph": {
        "concepts": ["state schema", "single node", "entry / END edges"],
        "description": (
            "The smallest possible LangGraph. A `HelloState` carries a name in and a greeting out. "
            "One node, one edge in, one edge out. Use this to anchor the mental model: "
            "**a graph is a state machine where nodes are functions that update the state**."
        ),
        "graph": examples.hello_graph,
        "stream": examples.hello_stream,
        "run": examples.hello_run,
        "inputs": {"name": ("Your name", "Ankit")},
        "build_kwargs": lambda v: (v["name"],),
        "code": HELLO_CODE,
    },
    "2. Conditional Router (Support Tickets)": {
        "concepts": ["conditional edges", "keyword routing", "multiple terminals"],
        "description": (
            "A classifier node decides which handler runs next. `add_conditional_edges` is the "
            "LangGraph primitive for branching. Classification is keyword-based here, but in a "
            "real app this is where you would call an LLM."
        ),
        "graph": examples.ticket_graph,
        "stream": examples.ticket_stream,
        "run": examples.ticket_run,
        "inputs": {"ticket": ("Support ticket", "My payment was charged twice this month.")},
        "build_kwargs": lambda v: (v["ticket"],),
        "code": TICKET_CODE,
    },
    "3. State Accumulation (Conversation Log)": {
        "concepts": ["Annotated state", "operator.add reducer", "append-safe updates"],
        "description": (
            "Each node returns a single-item list; the `operator.add` reducer concatenates them "
            "across the run. This is the same pattern LangChain uses for `messages` in chat agents."
        ),
        "graph": examples.chat_graph,
        "stream": examples.chat_stream,
        "run": examples.chat_run,
        "inputs": {"user_input": ("What should the user say?", "How do I add a teammate?")},
        "build_kwargs": lambda v: (v["user_input"],),
        "code": CHAT_CODE,
    },
    "4. Cyclic Graph (Counter)": {
        "concepts": ["cycles", "self-loops", "circuit breaker via conditional edge"],
        "description": (
            "LangGraph supports cycles. A conditional edge returning the same node's name creates "
            "a loop. This is the foundation of the ReAct pattern: keep calling the tool node until "
            "a stop condition is hit."
        ),
        "graph": examples.counter_graph,
        "stream": examples.counter_stream,
        "run": examples.counter_run,
        "inputs": {"target": ("How many iterations?", "5")},
        "build_kwargs": lambda v: (int(v["target"]),),
        "code": COUNTER_CODE,
    },
    "5. Sequential Pipeline (Text Processor)": {
        "concepts": ["linear pipelines", "progressive state building"],
        "description": (
            "Three nodes wired in series: tokenize -> count -> summarize. Each node only fills in "
            "the field it owns; LangGraph merges everything into the final state."
        ),
        "graph": examples.text_graph,
        "stream": examples.text_stream,
        "run": examples.text_run,
        "inputs": {
            "text": (
                "Input text",
                "LangGraph makes stateful agent workflows easy to reason about and to test.",
            )
        },
        "build_kwargs": lambda v: (v["text"],),
        "code": TEXT_CODE,
    },
    "6. Parallel Branches (Document Analyzer)": {
        "concepts": ["fan-out", "parallel execution", "fan-in / synthesis"],
        "description": (
            "Three analyzers run in parallel from `START`, then a single `synthesize` node merges "
            "their outputs. LangGraph schedules independent branches concurrently for you."
        ),
        "graph": examples.doc_graph,
        "stream": examples.doc_stream,
        "run": examples.doc_run,
        "inputs": {
            "text": (
                "Document",
                "I love this product. It is amazing and works perfectly every single day.",
            )
        },
        "build_kwargs": lambda v: (v["text"],),
        "code": DOC_CODE,
    },
    "7. Subgraph (Shared State)": {
        "concepts": [
            "subgraph as a node",
            "shared state schema",
            "subgraph event streaming",
        ],
        "description": (
            "A compiled graph can be added to another graph with `add_node`. When the parent and "
            "the subgraph share the same state schema, all keys flow through automatically. "
            "Streaming with `subgraphs=True` reveals the inner steps so students can see the "
            "child graph executing inside the parent."
        ),
        "graph": examples.order_graph,
        "stream": examples.order_stream,
        "run": examples.order_run,
        "inputs": {
            "order_id": ("Order ID (prefix with FAIL to fail payment)", "ORD-1"),
            "items": ("Items (comma separated; include 'out_of_stock' to fail inventory)", "book, pen"),
        },
        "build_kwargs": lambda v: (
            v["order_id"],
            [i.strip() for i in v["items"].split(",") if i.strip()],
        ),
        "code": ORDER_CODE,
    },
    "8. Subgraph Wrapper (Different State)": {
        "concepts": [
            "different parent/child schemas",
            "state translation in a wrapper node",
            "subgraph reuse across systems",
        ],
        "description": (
            "When parent and subgraph have different state schemas, you wrap the subgraph inside "
            "a normal node. That wrapper maps parent state -> child input, invokes the subgraph, "
            "and maps the child output back. This is how you reuse a subgraph across systems "
            "without forcing every parent to adopt the child's schema."
        ),
        "graph": examples.blog_graph,
        "stream": examples.blog_stream,
        "run": examples.blog_run,
        "inputs": {"topic": ("Blog topic", "LangGraph")},
        "build_kwargs": lambda v: (v["topic"],),
        "code": BLOG_CODE,
    },
}


def render_example(name: str, spec: dict) -> None:
    st.header(name)
    st.write(spec["description"])

    with st.expander("Concepts taught", expanded=True):
        for concept in spec["concepts"]:
            st.markdown(f"- **{concept}**")

    st.subheader("Full graph definition")
    st.caption("This is the complete, self-contained program for this example.")
    st.code(spec["code"], language="python")

    st.subheader("Compiled graph (mermaid)")
    try:
        mermaid = spec["graph"].get_graph().draw_mermaid()
        st.code(mermaid, language="mermaid")
    except Exception:
        st.info("Mermaid rendering unavailable.")

    st.subheader("Try it")
    values: dict[str, str] = {}
    for key, (label, default) in spec["inputs"].items():
        values[key] = st.text_input(label, value=default, key=f"{name}-{key}")

    if st.button("Run graph", type="primary", key=f"run-{name}"):
        st.subheader("Execution trace")
        args = spec["build_kwargs"](values)
        stream: Callable[..., Iterator] = spec["stream"]
        run: Callable[..., dict] = spec["run"]
        try:
            for node, snapshot in stream(*args):
                with st.container(border=True):
                    st.markdown(f"**Node:** `{node}`")
                    st.json(snapshot if snapshot is not None else {"_update": "no changes"})
            st.success("Graph finished.")
            st.subheader("Final state")
            st.json(run(*args))
        except Exception as exc:
            st.error("Run failed.")
            st.exception(exc)


def main() -> None:
    st.title("LangGraph Tutorial")
    st.caption("Six self-contained examples covering the core LangGraph primitives.")

    with st.sidebar:
        st.header("Examples")
        choice = st.radio("Pick an example", list(EXAMPLES), label_visibility="collapsed")
        st.divider()
        st.markdown(
            "Each example is fully hardcoded -- no API keys required. "
            "Open `examples.py` to read or modify the graphs."
        )

    render_example(choice, EXAMPLES[choice])


main()
