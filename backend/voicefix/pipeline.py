from time import perf_counter

from .config import settings as cfg
from .providers import OpenAIProvider, Provider
from .router import question, reconcile, route, speech_checks
from .schemas import Candidate, Result
from .validator import issues


def decide(r: Result, t: Candidate, c: dict) -> None:
    r.transaction = t
    r.ambiguities = (
        issues(t, c)
        + t.ambiguities
        + speech_checks(r.alternative or r.transcript, t, c)
    )
    if t.intent == "unsupported":
        r.status = "handoff"
    elif r.ambiguities:
        r.status = "clarification_required"
        r.clarification_question = question(r.ambiguities)
    elif t.intent == "track_order":
        r.status = "ready_for_read"
        r.order_status = next(
            o["status"] for o in c["orders"] if o["order_id"] == t.order_id
        )
    else:
        r.status = "requires_confirmation"


def infer(provider: Provider, file: tuple, c: dict, r: Result, focus: str = "") -> None:
    if (
        isinstance(provider, OpenAIProvider)
        and not cfg.openai_api_key.get_secret_value()
    ):
        raise RuntimeError("Missing key")
    r.calls.append({"model": cfg.transcription_model})
    text, usage = provider.transcribe(file, c, focus)
    r.calls[-1]["usage"] = usage
    if not text.strip():
        raise ValueError("Empty audio")
    if focus:
        r.alternative = text
    else:
        r.transcript = text
    r.calls.append({"model": cfg.secondary_model if focus else cfg.primary_model})
    candidate, usage = provider.extract(text, c, bool(focus))
    r.calls[-1]["usage"] = usage
    decide(r, candidate, c)


def run(provider: Provider, file: tuple, c: dict) -> dict:
    start = perf_counter()
    r = Result()
    try:
        infer(provider, file, c, r)
    except Exception:
        r.status = "error"
        r.routing_reason = "Provider unavailable or invalid response"
    r.latency_ms = round((perf_counter() - start) * 1000, 3)
    e = r.model_copy(deep=True)
    focus = route(r)
    if focus:
        e.routing_reason = focus
        e.clarification_question = None
        try:
            review = dict(**c, review=focus)
            if "items" in focus:
                focus += ". Options: " + ", ".join(
                    sorted(
                        {m for p in c["products"] for m in p["available_modifications"]}
                    )
                )
            infer(provider, file, review, e, focus)
            reconcile(r, e, c)
        except Exception:
            e.status = "error"
            e.routing_reason = "Secondary processing failed"
    e.latency_ms = round((perf_counter() - start) * 1000, 3)
    return {"baseline": r, "enhanced": e}
