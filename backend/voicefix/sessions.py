from threading import RLock
from time import perf_counter
from uuid import uuid4

from fastapi import HTTPException

from .config import settings
from .context import context
from .evaluation import cost, record
from .pipeline import decide, run
from .providers import OpenAIProvider, Provider
from .schemas import Clarification, Confirmation, Result
from .validator import issues

sessions = {}
lock = RLock()


def state(cid: str, sid: str | None) -> dict:
    if not sid:
        return {}
    s = sessions.get(sid)
    if not s or s["cid"] != cid:
        raise HTTPException(409, "Invalid customer session")
    return s


def scoped(cid: str, sid: str | None) -> dict:
    s = state(cid, sid)
    return dict(
        **context(cid),
        previous=s.get("previous"),
        conversation=s.get("conversation", []),
        pending=s.get("pending"),
    )


def process(provider: Provider, file: tuple, cid: str, sid: str | None) -> dict:
    with lock:
        c = scoped(cid, sid)
        sid = sid or uuid4().hex
        s = sessions.setdefault(sid, {"cid": cid, "count": 0})
        if s["count"] >= settings.max_comparisons_per_session:
            raise HTTPException(429, "Session limit reached")
        s.update(
            closed=False,
            count=s["count"] + 1,
            run_id=uuid4().hex,
            pending=None,
            proposals={},
        )
        result = run(provider, file, c)
        record(s["run_id"], sid, result)
        return save(s, sid, c, result)


def save(s: dict, sid: str, c: dict, result: dict) -> dict:
    r = result["enhanced"]
    previous = r.transaction.model_dump() if r.transaction else None
    s["proposals"] = {}
    for item in result.values():
        if item.status == "requires_confirmation":
            item.proposal_id = uuid4().hex
            s["proposals"][item.proposal_id] = item.transaction
    s.update(
        previous=previous,
        conversation=(
            c["conversation"]
            + [{"utterance": r.transcript, "question": r.clarification_question}]
        )[-3:],
        pending=previous if r.status == "requires_confirmation" else None,
    )
    return dict(**result, context=c, session_id=sid, run_id=s["run_id"])


def clarify(provider: Provider, body: Clarification) -> dict:
    with lock:
        s = sessions.get(body.session_id)
        if not s or s["run_id"] != body.run_id or s.get("closed"):
            raise HTTPException(409, "Stale transaction")
        c = scoped(s["cid"], body.session_id)
        s.update(proposals={}, pending=None, run_id=uuid4().hex, count=s["count"] + 1)
        if s["count"] > settings.max_comparisons_per_session:
            raise HTTPException(429, "Session limit reached")
        start = perf_counter()
        r = Result(
            transcript=body.clarification,
            calls=[{"model": settings.primary_model}],
            routing_reason="Customer correction",
        )
        try:
            if (
                isinstance(provider, OpenAIProvider)
                and not settings.openai_api_key.get_secret_value()
            ):
                r.calls.clear()
                raise RuntimeError("Missing key")
            t, usage = provider.extract(body.clarification, c, False)
            r.calls[0]["usage"] = usage
            old = c.get("previous") or {}
            t.excluded_order_ids = sorted(
                set(t.excluded_order_ids + old.get("excluded_order_ids", []))
            )
            decide(r, t, c)
        except Exception:
            r.status = "error"
        r.cost = cost(r.calls)
        r.latency_ms = round((perf_counter() - start) * 1000, 3)
        return save(
            s, body.session_id, c, {"enhanced": r, "baseline": r.model_copy(deep=True)}
        )


def confirm(body: Confirmation) -> dict:
    with lock:
        if not body.confirmed:
            raise HTTPException(422, "Explicit confirmation required")
        s = sessions.get(body.session_id)
        t = s and s["proposals"].get(body.proposal_id)
        if not t or issues(t, context(s["cid"])):
            raise HTTPException(409, "Invalid or stale proposal")
        s.update(proposals={}, pending=None, closed=True)
        return {
            "simulated": True,
            "receipt_id": uuid4().hex,
            "transaction": t,
            "outcome": "Simulated refund review request only"
            if t.intent == "request_refund"
            else "Simulation complete. No real order changed.",
        }
