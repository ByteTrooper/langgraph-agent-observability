# langgraph-agent-observability

A small tracer for agent graphs. Wrap each node and get per-node latency, estimated tokens, estimated cost and errors as JSONL, plus a p50/p95 summary.

- `tracing.py`: the `Tracer` class and `@tracer.traced("node")` decorator. Plain Python, so it wraps LangGraph nodes without importing LangGraph.
- `demo_graph.py`: a three-node support-bot graph (classify, retrieve, respond). Uses LangGraph when installed, falls back to a simple runner otherwise.

## Run

```bash
pip install -r requirements.txt
python demo_graph.py     # prints a per-node summary after 10 runs
python -m pytest -q
```

Pass `Tracer(path="trace.jsonl")` to also append each event to a file.

## Limits

- Token counts are a rough estimate (about 4 characters per token) and prices in `PRICE_PER_1K` are placeholders. For real cost tracking, read usage from your model provider's response.
- The demo nodes are stubs, no model calls and no real data.
