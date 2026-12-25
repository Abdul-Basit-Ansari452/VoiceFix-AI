"""Validate real SDK serialization and parsing with no network access."""

import json
from uuid import uuid4

import httpx
from openai import OpenAI

from voicefix.providers import OpenAIProvider
from voicefix.schemas import Candidate


def test_sdk_transport(monkeypatch):
    seen = []

    def reply(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/audio/transcriptions"):
            assert b"gpt-transcribe" in request.content and b"Urdu" in request.content
            seen.append("audio")
            return httpx.Response(
                200,
                json={
                    "text": "track QB-1005",
                    "usage": {"type": "duration", "seconds": 1},
                },
            )
        body = json.loads(request.content)
        assert body["store"] is False and body["text"]["format"]["strict"]
        seen.append(body["model"])
        tx = Candidate(intent="track_order", order_id="QB-1005")
        return httpx.Response(
            200,
            json={
                "id": "resp_demo",
                "object": "response",
                "status": "completed",
                "model": body["model"],
                "output": [
                    {
                        "id": "msg_demo",
                        "type": "message",
                        "role": "assistant",
                        "status": "completed",
                        "content": [
                            {
                                "type": "output_text",
                                "text": tx.model_dump_json(),
                                "annotations": [],
                            }
                        ],
                    }
                ],
            },
        )

    def client(self) -> OpenAI:
        return OpenAI(
            api_key=uuid4().hex,
            http_client=httpx.Client(transport=httpx.MockTransport(reply)),
            max_retries=0,
        )

    monkeypatch.setattr(OpenAIProvider, "client", property(client))
    p = OpenAIProvider()
    ctx = {"orders": [], "products": []}
    text, u = p.transcribe(("voice.wav", b"test", "audio/wav"), ctx, "")
    assert u["seconds"] == 1
    for secondary in [False, True]:
        assert p.extract(text, ctx, secondary)[0].order_id == "QB-1005"
    assert seen == ["audio", "gpt-4o-mini", "gpt-5-mini"]
