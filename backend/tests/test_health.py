from fastapi.testclient import TestClient

from voicefix.main import app


def test_health():
    r = TestClient(app).get("/health")
    assert r.status_code == 200 and r.json()["status"] == "ok"
    assert "api_key" not in r.text
