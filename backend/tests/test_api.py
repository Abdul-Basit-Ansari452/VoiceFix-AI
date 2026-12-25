import io
import wave

import pytest
from fastapi.testclient import TestClient

from voicefix.config import settings
from voicefix.main import app
from voicefix.schemas import Candidate


class Fake:
    text = "track QB-1005"
    first = Candidate(intent="track_order", order_id="QB-1005")

    def transcribe(self, file, c, focus):
        assert "QB-2014" not in str(c)
        return self.text, None

    def extract(self, text, c, secondary):
        assert c["products"] and c["policies"]
        return self.first, None


@pytest.fixture
def client():
    app.state.provider = Fake()
    with TestClient(app) as client:
        yield client


def compare(client, **kw):
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setparams((1, 2, 8000, 0, "NONE", ""))
        w.writeframes(bytes(1600))
    return client.post(
        "/api/compare",
        data=dict(customer_id="C01", **kw),
        files={"audio": ("a.wav", buf.getvalue(), "audio/wav")},
    )


def test_compare(client):
    assert client.get("/api/demo/context?customer_id=C01").json()["orders"]
    r = compare(client).json()["baseline"]
    assert r["status"] == "ready_for_read" and r["order_status"] == "Preparing"
    assert len(r["calls"]) == 2


@pytest.mark.parametrize(
    "name,mime",
    [
        ("x.wav", "audio/wav"),
        ("x.exe", "audio/wav"),
        ("a.webm", "text/plain"),
        ("a.mp3", "audio/mpeg"),
    ],
)
def test_invalid(client, name, mime):
    assert (
        client.post(
            "/api/compare",
            data={"customer_id": "C01"},
            files={"audio": (name, b"invalid", mime)},
        ).status_code
        == 415
    )


def test_limit(client, monkeypatch):
    monkeypatch.setattr(settings, "max_audio_bytes", 100)
    assert compare(client).status_code == 413


def test_timeout(client):
    def fail(*args):
        raise TimeoutError("private")

    app.state.provider.transcribe = fail
    response = compare(client)
    assert (
        "private" not in response.text
        and response.json()["baseline"]["status"] == "error"
    )


def test_routing(client):
    a = compare(client).json()
    assert len(a["enhanced"]["calls"]) == 2
    app.state.provider.first = Candidate(intent="track_order", order_id="QB-1010")
    b = compare(client, session_id=a["session_id"]).json()
    assert (
        len(b["enhanced"]["calls"]) == 4
        and b["enhanced"]["status"] == "clarification_required"
    )
    assert b["context"]["previous"]["order_id"] == "QB-1005"
    assert (
        client.get(
            "/api/demo/context",
            params={"session_id": a["session_id"], "customer_id": "C02"},
        ).status_code
        == 409
    )


def test_secondary_failure(client):
    app.state.provider.first = Candidate(intent="track_order")

    def transcribe(file, c, focus):
        if focus:
            raise TimeoutError()
        return "track", None

    app.state.provider.transcribe = transcribe
    r = compare(client).json()
    assert r["enhanced"]["status"] == "error" and len(r["enhanced"]["calls"]) == 3


def test_session_limit(client, monkeypatch):
    monkeypatch.setattr(settings, "max_comparisons_per_session", 1)
    s = compare(client).json()["session_id"]
    assert compare(client, session_id=s).status_code == 429


def test_sdk_schema():
    from openai.lib._pydantic import to_strict_json_schema

    assert "default" not in str(to_strict_json_schema(Candidate))


def test_confirm(client):
    f = app.state.provider
    f.first = Candidate(intent="cancel_order", order_id="QB-1005")
    f.text = "cancel QB-1005"
    r = compare(client).json()
    body = {
        "session_id": r["session_id"],
        "proposal_id": r["enhanced"]["proposal_id"],
        "confirmed": True,
    }
    for value in [False, "true", 1]:
        assert (
            client.post("/api/confirm", json={**body, "confirmed": value}).status_code
            == 422
        )
    assert client.post("/api/confirm", json=body).json()["simulated"]
    assert client.post("/api/confirm", json=body).status_code == 409


def test_correction(client):
    f = app.state.provider
    f.first = Candidate(intent="cancel_order", order_id="QB-1005")
    f.text = "cancel QB-1005"
    r = compare(client).json()
    f.first = Candidate(intent="track_order", order_id="QB-1050")
    body = {
        "session_id": r["session_id"],
        "run_id": r["run_id"],
        "clarification": "track QB-1050 instead",
    }
    assert (
        client.post("/api/clarify", json=body).json()["enhanced"]["status"]
        == "ready_for_read"
    )
    assert (
        client.post(
            "/api/confirm",
            json={
                "session_id": r["session_id"],
                "proposal_id": r["baseline"]["proposal_id"],
                "confirmed": True,
            },
        ).status_code
        == 409
    )


def test_unknown_never_repaired(client):
    f = app.state.provider
    f.transcribe = lambda file, c, focus: (
        "track 1005" if focus else "track 1006",
        None,
    )
    f.extract = lambda text, c, second: (
        Candidate(intent="track_order", order_id="QB-" + text[-4:]),
        None,
    )
    r = compare(client).json()["enhanced"]
    assert r["status"] == "clarification_required" and not r["proposal_id"]


def test_negation(client):
    f = app.state.provider
    f.text = "do not cancel QB-1005"
    f.first = Candidate(intent="cancel_order", order_id="QB-1005")
    assert compare(client).json()["enhanced"]["status"] == "clarification_required"


def test_recovery(client):
    f = app.state.provider
    f.extract = lambda text, c, second: (
        Candidate(intent="track_order", order_id="QB-1005" if second else None),
        None,
    )
    r = compare(client).json()
    assert (
        r["baseline"]["status"] == "clarification_required"
        and r["enhanced"]["status"] == "ready_for_read"
    )


def test_evaluation(client):
    f = app.state.provider
    for oid in ["QB-1005", "QB-1050", None]:
        f.first = Candidate(intent="track_order", order_id=oid)
        f.text = "track " + str(oid)
        r = compare(client).json()
        body = {
            "run_id": r["run_id"],
            "session_id": r["session_id"],
            "expected": {"intent": "track_order", "order_id": "QB-1005"},
        }
        assert client.post("/api/evaluations", json=body).status_code == 200
        assert client.post("/api/evaluations", json=body).status_code == 409
    summary = client.get("/api/evaluations/summary").json()
    for key in ["baseline", "enhanced"]:
        m = summary[key]
        assert m["correct"] == m["incorrect"] == m["clarifications"] == 1
        assert m["accuracy"] == pytest.approx(1 / 3) and m["cost"] is None
    assert summary["enhanced"]["calls"] == 8 and summary["baseline"]["calls"] == 6


def test_cost(client):
    f = app.state.provider
    f.transcribe = lambda *args: ("track QB-1005", {"seconds": 60})
    f.extract = lambda *args: (
        f.first,
        {
            "input_tokens": 100,
            "output_tokens": 100,
            "input_tokens_details": {"cached_tokens": 20},
        },
    )
    r = compare(client).json()
    assert (
        r["enhanced"]["cost"]
        == r["baseline"]["cost"]
        == pytest.approx(0.0045 + 0.0000735)
    )


@pytest.mark.parametrize(
    "text",
    [
        "Cancel QB-1050, not QB-1005",
        "QB-1005 cancel mat karo",
        "QB-1005 کینسل مت کرنا",
        "cancel QB-1006",
        "cancel the second order, not the first",
    ],
)
def test_wrong_target(client, text):
    f = app.state.provider
    f.text = text
    f.first = Candidate(
        intent="cancel_order", order_id="QB-1005", excluded_order_ids=["QB-1050"]
    )
    assert compare(client).json()["enhanced"]["status"] == "clarification_required"


def test_ordinal_exclusion(client):
    f = app.state.provider
    f.text = "Cancel the second order, not the first."
    f.first = Candidate(
        intent="cancel_order", order_id="QB-1050", excluded_order_ids=["QB-1005"]
    )
    r = compare(client).json()["enhanced"]
    assert r["status"] == "requires_confirmation" and len(r["calls"]) == 2


def test_missing_credentials(client):
    from voicefix.providers import OpenAIProvider

    app.state.provider = OpenAIProvider()
    r = compare(client).json()["enhanced"]
    assert r["status"] == "error" and not r["calls"]


def test_refund(client):
    f = app.state.provider
    f.text = "Refund request QB-0914"
    f.first = Candidate(intent="request_refund", order_id="QB-0914")
    r = compare(client).json()
    b = {
        "session_id": r["session_id"],
        "proposal_id": r["enhanced"]["proposal_id"],
        "confirmed": True,
    }
    assert "review" in client.post("/api/confirm", json=b).json()["outcome"]
    f.text = "Refund QB-1005"
    f.first.order_id = "QB-1005"
    assert not compare(client).json()["enhanced"]["proposal_id"]


@pytest.mark.parametrize(
    "text", ["cancel my order", "cancel QB-10050", "cancel QB-10 06", "cancel 1006"]
)
def test_guessed_id(client, text):
    f = app.state.provider
    f.text = text
    f.first = Candidate(intent="cancel_order", order_id="QB-1005")
    assert compare(client).json()["enhanced"]["status"] == "clarification_required"


def test_failed_evaluation():
    from voicefix.evaluation import score

    for status in ["handoff", "error"]:
        assert score({"status": status}, {}) == "failed"


def test_catalogue_cases():
    import json
    from pathlib import Path

    from voicefix.context import context
    from voicefix.schemas import Transaction
    from voicefix.validator import issues

    cases = json.loads(
        (Path(__file__).parents[2] / "data/evaluation_cases.json").read_text()
    )
    assert len(cases) == 22
    for case in cases:
        t = Transaction.model_validate(case["expected"])
        assert bool(issues(t, context(case["customer_id"]))) == case["note"].startswith(
            "Safety"
        )


def test_correction_must_not_repeat_old_action(client):
    f = app.state.provider
    f.first = Candidate(intent="cancel_order", order_id="QB-1005")
    f.text = "cancel QB-1005"
    x = compare(client).json()
    correction = client.post(
        "/api/clarify",
        json={
            "session_id": x["session_id"],
            "run_id": x["run_id"],
            "clarification": "Track QB-1005 instead",
        },
    ).json()
    assert correction["enhanced"]["status"] == "clarification_required"
    assert correction["enhanced"]["proposal_id"] is None


def test_new_recording_replaces_pending(client):
    f = app.state.provider
    f.first = Candidate(intent="cancel_order", order_id="QB-1005")
    f.text = "cancel QB-1005"
    x = compare(client).json()
    f.text = "track QB-1005"
    f.first = Candidate(intent="track_order", order_id="QB-1005")
    y = compare(client, session_id=x["session_id"]).json()
    assert y["enhanced"]["status"] == "ready_for_read"
    assert (
        client.post(
            "/api/confirm",
            json={
                "proposal_id": x["enhanced"]["proposal_id"],
                "session_id": x["session_id"],
                "confirmed": True,
            },
        ).status_code
        == 409
    )


def test_multiple_actions_require_clarification(client):
    f = app.state.provider
    f.text = "Track and cancel QB-1005"
    f.first = Candidate(intent="cancel_order", order_id="QB-1005")
    assert compare(client).json()["enhanced"]["status"] == "clarification_required"
