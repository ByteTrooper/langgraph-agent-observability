"""A three-node support-bot graph traced with Tracer. Uses LangGraph when installed,
otherwise a plain sequential runner so the demo and tests run anywhere."""
import time
from tracing import Tracer

tracer = Tracer()


@tracer.traced("classify")
def classify(state):
    text = state["input"].lower()
    intent = "refund" if "refund" in text else "faq"
    return {"intent": intent, "output": intent}


@tracer.traced("retrieve")
def retrieve(state):
    time.sleep(0.002)  # stands in for a vector lookup
    docs = {"refund": "Refunds are processed within 5 working days.",
            "faq": "Our support desk is open 9 to 6 on weekdays."}
    return {"context": docs[state["intent"]], "output": docs[state["intent"]]}


@tracer.traced("respond", in_key="context")
def respond(state):
    return {"output": f"Here is what I found: {state['context']}"}


def run(question):
    state = {"input": question}
    try:
        from langgraph.graph import StateGraph, END
        from typing import TypedDict

        class S(TypedDict, total=False):
            input: str
            intent: str
            context: str
            output: str

        g = StateGraph(S)
        g.add_node("classify", classify)
        g.add_node("retrieve", retrieve)
        g.add_node("respond", respond)
        g.set_entry_point("classify")
        g.add_edge("classify", "retrieve")
        g.add_edge("retrieve", "respond")
        g.add_edge("respond", END)
        return g.compile().invoke(state)
    except ImportError:
        for node in (classify, retrieve, respond):
            state.update(node(state))
        return state


if __name__ == "__main__":
    for q in ["I want a refund", "When are you open?"] * 5:
        run(q)
    import json
    print(json.dumps(tracer.summary(), indent=2))
