from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .config import settings
from .db import engine
from .models import Comparison, EvaluationResult
from .schemas import Label, Result, Transaction

keys = ("baseline", "enhanced")


def cost(calls: list[dict]) -> float | None:
    total = 0.0
    for call in calls:
        u = call.get("usage")
        model = call["model"]
        if not u:
            return None
        if model == "gpt-transcribe":
            if not settings.usd_per_audio_minute or u.get("seconds") is None:
                return None
            total += settings.usd_per_audio_minute * u["seconds"] / 60
        elif (
            model in settings.usd_per_million
            and u.get("input_tokens") is not None
            and u.get("output_tokens") is not None
        ):
            base, discount, out = settings.usd_per_million[model]
            cached = (u.get("input_tokens_details") or {}).get("cached_tokens") or 0
            total += (
                (u["input_tokens"] - cached) * base
                + cached * discount
                + u["output_tokens"] * out
            ) / 1e6
        else:
            return None
    return total if calls else None


def record(run_id: str, sid: str, results: dict[str, Result]) -> None:
    row = Comparison(run_id=run_id, session_id=sid)
    for key, r in results.items():
        r.cost = cost(r.calls)
        tx = (
            Transaction.model_validate(
                r.transaction.model_dump(include=set(Transaction.model_fields))
            ).model_dump()
            if r.transaction
            else None
        )
        setattr(
            row,
            key + "_result",
            {"transaction": tx, "status": r.status, "calls": len(r.calls)},
        )
        setattr(row, key + "_latency", r.latency_ms)
        setattr(row, key + "_estimated_cost", r.cost)
    with Session(engine) as db:
        db.add(row)
        db.commit()


def score(result: dict, expected: dict) -> str:
    if result["status"] == "clarification_required":
        return "clarifications"
    if result["status"] not in ("ready_for_read", "requires_confirmation"):
        return "failed"
    return "correct" if result["transaction"] == expected else "incorrect"


def evaluate(body: Label) -> dict:
    with Session(engine) as db:
        run = db.get(Comparison, body.run_id)
        if not run or run.session_id != body.session_id:
            raise HTTPException(404, "Comparison not found")
        expected = body.expected.model_dump()
        status = {k: score(getattr(run, k + "_result"), expected) for k in keys}
        db.add(
            EvaluationResult(
                run_id=run.run_id, expected_result=expected, evaluation_status=status
            )
        )
        try:
            db.commit()
        except IntegrityError:
            raise HTTPException(409, "Already evaluated")
        return status


def summary() -> dict:
    rows = []
    with Session(engine) as db:
        for label, run in db.execute(
            select(EvaluationResult, Comparison).join(Comparison)
        ):
            row = {"run_id": run.run_id, "expected": label.expected_result}
            for k in keys:
                row[k] = dict(
                    **getattr(run, k + "_result"),
                    score=label.evaluation_status[k],
                    latency=getattr(run, k + "_latency"),
                    cost=getattr(run, k + "_estimated_cost"),
                )
            rows.append(row)
    n = len(rows)
    output = {"count": n, "rows": rows}
    for k in keys:
        values = [r[k] for r in rows]
        counts = {
            s: sum(x["score"] == s for x in values)
            for s in ("correct", "incorrect", "clarifications", "failed")
        }
        output[k] = dict(
            **counts,
            accuracy=counts["correct"] / n if n else None,
            clarification_rate=counts["clarifications"] / n if n else None,
            calls=sum(x["calls"] for x in values),
            latency=sum(x["latency"] for x in values) / n if n else None,
            cost=sum(x["cost"] for x in values)
            if n and all(x["cost"] is not None for x in values)
            else None,
        )
    return output
