"""Per-node tracing for agent graphs: latency, token estimates and cost to JSONL.

Works on any plain callable node `state -> dict`, so it wraps LangGraph nodes
without importing LangGraph.
"""
import functools
import json
import time

# Illustrative prices per 1K tokens, not tied to a real provider. Edit to match yours.
PRICE_PER_1K = {"input": 0.0005, "output": 0.0015}


def est_tokens(text):
    """Rough estimate: about 4 characters per token."""
    return max(1, len(str(text)) // 4) if text else 0


class Tracer:
    def __init__(self, path=None):
        self.path = path
        self.events = []

    def record(self, event):
        self.events.append(event)
        if self.path:
            with open(self.path, "a") as f:
                f.write(json.dumps(event) + "\n")

    def traced(self, name, in_key="input", out_key="output"):
        def deco(fn):
            @functools.wraps(fn)
            def wrapper(state):
                t0 = time.perf_counter()
                err = None
                try:
                    result = fn(state)
                except Exception as e:  # recorded, then re-raised
                    err = repr(e)
                    raise
                finally:
                    ms = (time.perf_counter() - t0) * 1000
                    tin = est_tokens(state.get(in_key, ""))
                    tout = est_tokens((result or {}).get(out_key, "")) if err is None else 0
                    cost = tin / 1000 * PRICE_PER_1K["input"] + tout / 1000 * PRICE_PER_1K["output"]
                    self.record({"node": name, "ms": round(ms, 3), "tokens_in": tin,
                                 "tokens_out": tout, "cost_usd": round(cost, 8), "error": err})
                return result
            return wrapper
        return deco

    def summary(self):
        nodes = {}
        for e in self.events:
            n = nodes.setdefault(e["node"], {"calls": 0, "errors": 0, "ms": [], "cost_usd": 0.0})
            n["calls"] += 1
            n["errors"] += 1 if e["error"] else 0
            n["ms"].append(e["ms"])
            n["cost_usd"] += e["cost_usd"]
        out = {}
        for name, n in nodes.items():
            ms = sorted(n["ms"])
            out[name] = {
                "calls": n["calls"], "errors": n["errors"],
                "p50_ms": ms[len(ms) // 2], "p95_ms": ms[min(len(ms) - 1, int(len(ms) * 0.95))],
                "cost_usd": round(n["cost_usd"], 8),
            }
        return out
