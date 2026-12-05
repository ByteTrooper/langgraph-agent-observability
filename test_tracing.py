import pytest
from tracing import Tracer, est_tokens


def test_records_latency_tokens_cost():
    t = Tracer()

    @t.traced("echo")
    def echo(state):
        return {"output": state["input"] * 2}

    echo({"input": "hello world"})
    e = t.events[0]
    assert e["node"] == "echo" and e["error"] is None
    assert e["tokens_in"] == est_tokens("hello world")
    assert e["cost_usd"] > 0 and e["ms"] >= 0


def test_errors_are_recorded_and_reraised():
    t = Tracer()

    @t.traced("boom")
    def boom(state):
        raise ValueError("bad")

    with pytest.raises(ValueError):
        boom({"input": "x"})
    assert "ValueError" in t.events[0]["error"]
    assert t.summary()["boom"]["errors"] == 1


def test_demo_graph_runs_and_traces_all_nodes():
    import demo_graph
    out = demo_graph.run("I want a refund")
    assert "5 working days" in out["output"]
    assert {"classify", "retrieve", "respond"} <= set(demo_graph.tracer.summary())
