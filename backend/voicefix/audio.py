import io
import wave
from pathlib import Path

from fastapi import HTTPException, UploadFile

from .config import settings


def read_audio(audio: UploadFile) -> tuple:
    try:
        data = audio.file.read(settings.max_audio_bytes + 1)
    finally:
        audio.file.close()
    if len(data) > settings.max_audio_bytes:
        raise HTTPException(413, "Audio exceeds configured limit")
    ext = Path(audio.filename or "").suffix.lower()
    mime = (audio.content_type or "").split(";")[0]
    valid = False
    if ext == ".wav" and mime in ("audio/wav", "audio/x-wav", "audio/wave"):
        try:
            with wave.open(io.BytesIO(data)) as w:
                valid = w.getnframes() > 0 and bool(w.readframes(1))
        except (wave.Error, EOFError, ValueError):
            pass
    if ext == ".webm" and mime in ("audio/webm", "video/webm"):
        valid = (
            data.startswith(bytes.fromhex("1a45dfa3"))
            and b"webm" in data[:256]
            and any(x in data for x in (b"A_OPUS", b"A_VORBIS"))
        )
    if ext == ".mp3" and mime in ("audio/mp3", "audio/mpeg"):
        start = 0
        if data.startswith(b"ID3") and len(data) >= 10:
            for byte in data[6:10]:
                start = (start << 7) + byte
            start += 10
        valid = (
            len(data) > start + 24
            and data[start] == 255
            and data[start + 1] & 230 == 226
        )
    if not valid:
        raise HTTPException(415, "Expected valid WAV, MP3 or WebM audio")
    return ("voice" + ext, data, mime)
