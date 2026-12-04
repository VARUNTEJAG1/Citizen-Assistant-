from dataclasses import asdict

from app.agents.common import db_of, trace
from app.agents.messages import t
from app.rag.answer import build_answer
from app.rag.retriever import Hit, RetrievalResult, retrieve


def rag_retrieval(state, config):
    """RAG Retrieval Agent: searches verified documents only, scoped to the service when one is known."""
    db = db_of(config)
    res = retrieve(db, state["input"], language=state.get("language"), service_code=state.get("active_service_code"))
    trace(db, state, "rag_retrieval", "retrieval", details={"status": res.status, "hits": len(res.hits),
                                                              "scope": res.service_scope})
    return {"tool_results": {**state.get("tool_results", {}), "retrieval": asdict(res)}}


def government_info(state, config):
    """Government Information Agent: turns retrieved text into a cited answer, or the strict fallback."""
    from app.agents.application import reask  # local import avoids a cycle
    db = db_of(config)
    r = state["tool_results"]["retrieval"]
    res = RetrievalResult(r["status"], r["language"], [Hit(**h) for h in r["hits"]], r["embedding_provider"],
                          r["service_scope"])
    ans = build_answer(state["input"], res)
    text = ans.text
    if ans.citations:
        srcs = "; ".join(f"[{c['n']}] {c['title']} ({c['department']})" for c in ans.citations)
        text += f"\n{t('sources', state['language'])}: {srcs}"
    if state.get("flow") == "apply" and state.get("awaiting_field"):
        again = reask(db, state)
        if again:
            text += f"\n\n{t('back_to', state['language'])}{again}"
    trace(db, state, "government_info", "answer_generated", details={"status": ans.status, "mode": ans.mode})
    return {"reply": text, "tool_results": {**state["tool_results"],
                                            "rag": {"status": ans.status, "citations": len(ans.citations)}}}
