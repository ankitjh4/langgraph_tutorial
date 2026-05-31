"""
LangGraph Tutorial - Hardcoded Examples

Six self-contained examples that teach the core LangGraph building blocks
without any external API calls. Every classification, tool, and response
is deterministic so students can focus on graph mechanics.

Each example exposes:
  - <name>_graph       -> a compiled LangGraph instance
  - <name>_run(input)  -> runs the graph and returns the final state
  - <name>_stream(...) -> yields (node_name, snapshot) tuples per step
"""

from __future__ import annotations

import operator
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph


# ──────────────────────────────────────────────────────────────────────────
# Example 1 — Hello LangGraph
# Concepts: state schema, single node, entry point, terminal edge.
# ──────────────────────────────────────────────────────────────────────────


class HelloState(TypedDict):
    name: str
    greeting: str


def _hello_node(state: HelloState) -> dict:
    return {"greeting": f"Hello, {state['name']}! Welcome to LangGraph."}


def _build_hello_graph():
    builder = StateGraph(HelloState)
    builder.add_node("greet", _hello_node)
    builder.add_edge(START, "greet")
    builder.add_edge("greet", END)
    return builder.compile()


hello_graph = _build_hello_graph()


def hello_run(name: str) -> dict:
    return hello_graph.invoke({"name": name, "greeting": ""})


def hello_stream(name: str):
    for step in hello_graph.stream({"name": name, "greeting": ""}):
        for node, snapshot in step.items():
            yield node, snapshot


# ──────────────────────────────────────────────────────────────────────────
# Example 2 — Conditional Router (Support Ticket Classifier)
# Concepts: conditional edges, keyword-based routing, multiple terminals.
# ──────────────────────────────────────────────────────────────────────────


class TicketState(TypedDict):
    ticket: str
    category: str
    response: str


TICKET_KEYWORDS = {
    "technical": ["api", "error", "bug", "500", "crash", "broken", "deploy"],
    "billing": ["payment", "charge", "invoice", "refund", "subscription", "card"],
    "fraud": ["unauthorized", "stolen", "compromised", "suspicious", "fraud", "hack"],
}


def _classify_ticket(state: TicketState) -> dict:
    text = state["ticket"].lower()
    for category, keywords in TICKET_KEYWORDS.items():
        if any(word in text for word in keywords):
            return {"category": category}
    return {"category": "general"}


def _route_ticket(state: TicketState) -> str:
    return f"{state['category']}_handler"


def _technical_handler(state: TicketState) -> dict:
    return {"response": "Routed to Engineering. A specialist will respond within 4 hours."}


def _billing_handler(state: TicketState) -> dict:
    return {"response": "Routed to Finance. We will review your account within 2 hours."}


def _fraud_handler(state: TicketState) -> dict:
    return {"response": "Flagged for Security. We will contact you within 1 hour."}


def _general_handler(state: TicketState) -> dict:
    return {"response": "Routed to Support. We will respond within 24 hours."}


def _build_ticket_graph():
    builder = StateGraph(TicketState)
    builder.add_node("classify", _classify_ticket)
    builder.add_node("technical_handler", _technical_handler)
    builder.add_node("billing_handler", _billing_handler)
    builder.add_node("fraud_handler", _fraud_handler)
    builder.add_node("general_handler", _general_handler)

    builder.add_edge(START, "classify")
    builder.add_conditional_edges("classify", _route_ticket)
    for handler in ["technical_handler", "billing_handler", "fraud_handler", "general_handler"]:
        builder.add_edge(handler, END)
    return builder.compile()


ticket_graph = _build_ticket_graph()


def ticket_run(ticket: str) -> dict:
    return ticket_graph.invoke({"ticket": ticket, "category": "", "response": ""})


def ticket_stream(ticket: str):
    for step in ticket_graph.stream({"ticket": ticket, "category": "", "response": ""}):
        for node, snapshot in step.items():
            yield node, snapshot


# ──────────────────────────────────────────────────────────────────────────
# Example 3 — State Accumulation (Conversation Log)
# Concepts: Annotated reducers, append-safe state, multi-node pipeline.
# ──────────────────────────────────────────────────────────────────────────


class ChatState(TypedDict):
    user_input: str
    history: Annotated[list[str], operator.add]


def _user_turn(state: ChatState) -> dict:
    return {"history": [f"USER: {state['user_input']}"]}


def _assistant_turn(state: ChatState) -> dict:
    reply = f"I heard: '{state['user_input']}'. How else can I help?"
    return {"history": [f"ASSISTANT: {reply}"]}


def _log_turn(state: ChatState) -> dict:
    return {"history": [f"SYSTEM: conversation has {len(state['history'])} messages"]}


def _build_chat_graph():
    builder = StateGraph(ChatState)
    builder.add_node("user_turn", _user_turn)
    builder.add_node("assistant_turn", _assistant_turn)
    builder.add_node("log_turn", _log_turn)

    builder.add_edge(START, "user_turn")
    builder.add_edge("user_turn", "assistant_turn")
    builder.add_edge("assistant_turn", "log_turn")
    builder.add_edge("log_turn", END)
    return builder.compile()


chat_graph = _build_chat_graph()


def chat_run(user_input: str) -> dict:
    return chat_graph.invoke({"user_input": user_input, "history": []})


def chat_stream(user_input: str):
    for step in chat_graph.stream({"user_input": user_input, "history": []}):
        for node, snapshot in step.items():
            yield node, snapshot


# ──────────────────────────────────────────────────────────────────────────
# Example 4 — Cyclic Graph (Counter with Circuit Breaker)
# Concepts: cycles, conditional self-loops, termination logic.
# ──────────────────────────────────────────────────────────────────────────


class CounterState(TypedDict):
    count: int
    target: int
    log: Annotated[list[str], operator.add]


def _increment(state: CounterState) -> dict:
    new_count = state["count"] + 1
    return {
        "count": new_count,
        "log": [f"step {new_count}: count is now {new_count}"],
    }


def _should_continue(state: CounterState) -> str:
    if state["count"] >= state["target"]:
        return "done"
    return "loop"


def _build_counter_graph():
    builder = StateGraph(CounterState)
    builder.add_node("increment", _increment)

    builder.add_edge(START, "increment")
    builder.add_conditional_edges(
        "increment",
        _should_continue,
        {"loop": "increment", "done": END},
    )
    return builder.compile()


counter_graph = _build_counter_graph()


def counter_run(target: int) -> dict:
    return counter_graph.invoke({"count": 0, "target": target, "log": []})


def counter_stream(target: int):
    for step in counter_graph.stream({"count": 0, "target": target, "log": []}):
        for node, snapshot in step.items():
            yield node, snapshot


# ──────────────────────────────────────────────────────────────────────────
# Example 5 — Sequential Pipeline (Text Processor)
# Concepts: linear pipelines, progressively building state across nodes.
# ──────────────────────────────────────────────────────────────────────────


class TextState(TypedDict):
    text: str
    tokens: list[str]
    word_count: int
    summary: str


def _tokenize(state: TextState) -> dict:
    return {"tokens": state["text"].split()}


def _count(state: TextState) -> dict:
    return {"word_count": len(state["tokens"])}


def _summarize(state: TextState) -> dict:
    if state["word_count"] == 0:
        summary = "Empty input."
    elif state["word_count"] < 5:
        summary = f"Short message ({state['word_count']} words): {state['text']}"
    else:
        first = " ".join(state["tokens"][:3])
        last = " ".join(state["tokens"][-3:])
        summary = f"Long message ({state['word_count']} words). Starts: '{first}'. Ends: '{last}'."
    return {"summary": summary}


def _build_text_graph():
    builder = StateGraph(TextState)
    builder.add_node("tokenize", _tokenize)
    builder.add_node("count", _count)
    builder.add_node("summarize", _summarize)

    builder.add_edge(START, "tokenize")
    builder.add_edge("tokenize", "count")
    builder.add_edge("count", "summarize")
    builder.add_edge("summarize", END)
    return builder.compile()


text_graph = _build_text_graph()


def text_run(text: str) -> dict:
    return text_graph.invoke({"text": text, "tokens": [], "word_count": 0, "summary": ""})


def text_stream(text: str):
    initial = {"text": text, "tokens": [], "word_count": 0, "summary": ""}
    for step in text_graph.stream(initial):
        for node, snapshot in step.items():
            yield node, snapshot


# ──────────────────────────────────────────────────────────────────────────
# Example 6 — Parallel Branches (Document Analyzer)
# Concepts: fan-out, parallel node execution, fan-in / synthesis.
# ──────────────────────────────────────────────────────────────────────────


class DocState(TypedDict):
    text: str
    sentiment: str
    keywords: list[str]
    length_class: str
    report: str


POSITIVE_WORDS = {"great", "love", "amazing", "good", "excellent", "happy", "perfect"}
NEGATIVE_WORDS = {"bad", "terrible", "hate", "awful", "broken", "angry", "worst"}


def _analyze_sentiment(state: DocState) -> dict:
    text = state["text"].lower()
    positives = sum(word in text for word in POSITIVE_WORDS)
    negatives = sum(word in text for word in NEGATIVE_WORDS)
    if positives > negatives:
        return {"sentiment": "positive"}
    if negatives > positives:
        return {"sentiment": "negative"}
    return {"sentiment": "neutral"}


def _extract_keywords(state: DocState) -> dict:
    words = [w.strip(".,!?").lower() for w in state["text"].split()]
    keywords = sorted({w for w in words if len(w) > 5})[:5]
    return {"keywords": keywords}


def _analyze_length(state: DocState) -> dict:
    word_count = len(state["text"].split())
    if word_count < 10:
        length_class = "short"
    elif word_count < 50:
        length_class = "medium"
    else:
        length_class = "long"
    return {"length_class": length_class}


def _synthesize(state: DocState) -> dict:
    report = (
        f"Sentiment: {state['sentiment']} | "
        f"Length: {state['length_class']} | "
        f"Top keywords: {', '.join(state['keywords']) or 'none'}"
    )
    return {"report": report}


def _build_doc_graph():
    builder = StateGraph(DocState)
    builder.add_node("sentiment", _analyze_sentiment)
    builder.add_node("keywords", _extract_keywords)
    builder.add_node("length", _analyze_length)
    builder.add_node("synthesize", _synthesize)

    builder.add_edge(START, "sentiment")
    builder.add_edge(START, "keywords")
    builder.add_edge(START, "length")
    builder.add_edge("sentiment", "synthesize")
    builder.add_edge("keywords", "synthesize")
    builder.add_edge("length", "synthesize")
    builder.add_edge("synthesize", END)
    return builder.compile()


doc_graph = _build_doc_graph()


def doc_run(text: str) -> dict:
    initial = {"text": text, "sentiment": "", "keywords": [], "length_class": "", "report": ""}
    return doc_graph.invoke(initial)


def doc_stream(text: str):
    initial = {"text": text, "sentiment": "", "keywords": [], "length_class": "", "report": ""}
    for step in doc_graph.stream(initial):
        for node, snapshot in step.items():
            yield node, snapshot


# ──────────────────────────────────────────────────────────────────────────
# Example 7 — Simple Subgraph (Shared State)
# Concepts: composing graphs, subgraph-as-node, shared state schema.
# A subgraph is compiled exactly like a normal graph, then added to a
# parent graph via `add_node`. When parent and child share keys in their
# state, those keys flow through automatically.
# ──────────────────────────────────────────────────────────────────────────


class OrderState(TypedDict):
    order_id: str
    items: list[str]
    errors: Annotated[list[str], operator.add]
    confirmed: bool


def _check_inventory(state: OrderState) -> dict:
    if "out_of_stock" in state["items"]:
        return {"errors": ["inventory: item out of stock"]}
    return {"errors": []}


def _check_payment(state: OrderState) -> dict:
    if state["order_id"].startswith("FAIL"):
        return {"errors": ["payment: card declined"]}
    return {"errors": []}


def _check_address(state: OrderState) -> dict:
    if not state["order_id"]:
        return {"errors": ["address: missing order id"]}
    return {"errors": []}


def _build_validation_subgraph():
    sub = StateGraph(OrderState)
    sub.add_node("check_inventory", _check_inventory)
    sub.add_node("check_payment", _check_payment)
    sub.add_node("check_address", _check_address)
    sub.add_edge(START, "check_inventory")
    sub.add_edge("check_inventory", "check_payment")
    sub.add_edge("check_payment", "check_address")
    sub.add_edge("check_address", END)
    return sub.compile()


validation_subgraph = _build_validation_subgraph()


def _receive_order(state: OrderState) -> dict:
    return {}


def _confirm_order(state: OrderState) -> dict:
    return {"confirmed": len(state["errors"]) == 0}


def _build_order_graph():
    parent = StateGraph(OrderState)
    parent.add_node("receive_order", _receive_order)
    parent.add_node("validate", validation_subgraph)  # subgraph as a node
    parent.add_node("confirm_order", _confirm_order)

    parent.add_edge(START, "receive_order")
    parent.add_edge("receive_order", "validate")
    parent.add_edge("validate", "confirm_order")
    parent.add_edge("confirm_order", END)
    return parent.compile()


order_graph = _build_order_graph()


def order_run(order_id: str, items: list[str]) -> dict:
    return order_graph.invoke(
        {"order_id": order_id, "items": items, "errors": [], "confirmed": False}
    )


def order_stream(order_id: str, items: list[str]):
    initial = {"order_id": order_id, "items": items, "errors": [], "confirmed": False}
    for namespace, update in order_graph.stream(initial, subgraphs=True):
        prefix = " > ".join(ns.split(":")[0] for ns in namespace) if namespace else ""
        for node_name, snapshot in update.items():
            qualified = f"{prefix} > {node_name}" if prefix else node_name
            yield qualified, snapshot


# ──────────────────────────────────────────────────────────────────────────
# Example 8 — Subgraph Wrapper (Different State Schemas)
# Concepts: state translation, wrapping a subgraph inside a regular node
# when parent and child schemas don't match.
#
# The parent only knows about {topic, post}. The research subgraph only
# knows about {query, facts, summary}. A wrapper node translates parent
# state into the subgraph's input, invokes it, then maps the subgraph's
# output back into the parent state.
# ──────────────────────────────────────────────────────────────────────────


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


def _find_facts(state: ResearchState) -> dict:
    facts = CANNED_FACTS.get(state["query"].lower(), [f"No canned facts for '{state['query']}'"])
    return {"facts": facts}


def _summarize_facts(state: ResearchState) -> dict:
    return {"summary": " | ".join(state["facts"])}


def _build_research_subgraph():
    sub = StateGraph(ResearchState)
    sub.add_node("find_facts", _find_facts)
    sub.add_node("summarize_facts", _summarize_facts)
    sub.add_edge(START, "find_facts")
    sub.add_edge("find_facts", "summarize_facts")
    sub.add_edge("summarize_facts", END)
    return sub.compile()


research_subgraph = _build_research_subgraph()


def _research_node(state: BlogState) -> dict:
    """Wrapper: translate parent state -> child state -> parent state."""
    sub_input = {"query": state["topic"], "facts": [], "summary": ""}
    sub_output = research_subgraph.invoke(sub_input)
    return {"research_summary": sub_output["summary"]}


def _write_post(state: BlogState) -> dict:
    post = (
        f"Blog post about {state['topic']}\n"
        f"================================\n"
        f"{state['research_summary']}"
    )
    return {"post": post}


def _build_blog_graph():
    parent = StateGraph(BlogState)
    parent.add_node("research", _research_node)  # wrapper, not the subgraph itself
    parent.add_node("write_post", _write_post)

    parent.add_edge(START, "research")
    parent.add_edge("research", "write_post")
    parent.add_edge("write_post", END)
    return parent.compile()


blog_graph = _build_blog_graph()


def blog_run(topic: str) -> dict:
    return blog_graph.invoke({"topic": topic, "research_summary": "", "post": ""})


def blog_stream(topic: str):
    initial = {"topic": topic, "research_summary": "", "post": ""}
    for step in blog_graph.stream(initial):
        for node, snapshot in step.items():
            yield node, snapshot


# ──────────────────────────────────────────────────────────────────────────
# CLI runner: `python examples.py` runs every example end-to-end.
# ──────────────────────────────────────────────────────────────────────────


if __name__ == "__main__":
    print("1. Hello:", hello_run("Ankit"))
    print("2. Ticket:", ticket_run("My payment was charged twice"))
    print("3. Chat:", chat_run("How do I add a teammate?"))
    print("4. Counter:", counter_run(3))
    print("5. Text:", text_run("LangGraph makes stateful agent workflows easy to reason about."))
    print("6. Doc:", doc_run("I love this product. It is amazing and works perfectly every day."))
    print("7. Order:", order_run("ORD-1", ["book", "pen"]))
    print("8. Blog:", blog_run("LangGraph"))
