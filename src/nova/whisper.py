"""Turns recorded speech into text with a local whisper.cpp server (whisper-server).

Audio goes in as raw 16-bit mono samples; it is wrapped as a WAV file and
posted to the server's /inference endpoint using only the standard library.
"""

import io
import json
import urllib.request
import uuid
import wave

SAMPLE_RATE = 16000
TIMEOUT_SECONDS = 30


def to_wav(pcm: bytes, rate: int = SAMPLE_RATE) -> bytes:
    """Wrap raw 16-bit mono samples in a WAV header."""
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(rate)
        wav.writeframes(pcm)
    return buffer.getvalue()


def _multipart(fields: dict[str, str], wav: bytes) -> tuple[bytes, str]:
    boundary = uuid.uuid4().hex
    parts = [
        f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode()
        for name, value in fields.items()
    ]
    parts.append(
        f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="speech.wav"\r\n'
        "Content-Type: audio/wav\r\n\r\n".encode() + wav + b"\r\n"
    )
    parts.append(f"--{boundary}--\r\n".encode())
    return b"".join(parts), f"multipart/form-data; boundary={boundary}"


def transcribe(pcm: bytes, url: str, rate: int = SAMPLE_RATE) -> str:
    """Send speech to the server and return what was said, trimmed."""
    body, content_type = _multipart(
        {"response_format": "json", "temperature": "0.0"}, to_wav(pcm, rate)
    )
    request = urllib.request.Request(
        f"{url.rstrip('/')}/inference",
        data=body,
        headers={"Content-Type": content_type},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
        return json.load(response).get("text", "").strip()
