from fastapi import FastAPI, Form, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from .audio import read_audio
from .config import settings as cfg
from .context import customers
from .db import initialize
from .evaluation import evaluate, summary
from .providers import OpenAIProvider
from .schemas import Clarification, Confirmation
from .sessions import clarify, confirm, process, scoped

app = FastAPI(title="VoiceFix AI")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[cfg.frontend_origin],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


@app.get("/health")
def health() -> dict:
    return {
        "status": "ok",
        "configured": bool(cfg.openai_api_key.get_secret_value()),
        "models": [cfg.transcription_model, cfg.primary_model, cfg.secondary_model],
        "max_bytes": cfg.max_audio_bytes,
    }


initialize()
app.state.provider = OpenAIProvider()


@app.get("/api/demo/context")
def demo(customer_id: str = "C01", session_id: str | None = None) -> dict:
    return dict(**scoped(customer_id, session_id), customers=customers())


@app.post("/api/compare")
def compare(
    audio: UploadFile, customer_id: str = Form(), session_id: str | None = Form(None)
) -> dict:
    return process(app.state.provider, read_audio(audio), customer_id, session_id)


@app.post("/api/confirm")
def confirm_action(body: Confirmation) -> dict:
    return confirm(body)


@app.post("/api/clarify")
def correction(body: Clarification) -> dict:
    return clarify(app.state.provider, body)


app.post("/api/evaluations")(evaluate)
app.get("/api/evaluations/summary")(summary)
