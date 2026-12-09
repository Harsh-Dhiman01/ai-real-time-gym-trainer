import asyncio
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
import edge_tts
from gtts import gTTS


VOICE_MAP = {
    ("English", "Male Coach"): "en-US-GuyNeural",
    ("English", "Female Coach"): "en-US-AriaNeural",
    ("English", "Indian Accent"): "en-IN-PrabhatNeural",
    ("Hinglish", "Male Coach"): "hi-IN-MadhurNeural",
    ("Hinglish", "Female Coach"): "hi-IN-SwaraNeural",
    ("Hinglish", "Indian Accent"): "en-IN-PrabhatNeural",
}


async def _synthesize_edge_tts(text: str, voice: str) -> bytes:
    communicate = edge_tts.Communicate(text=text, voice=voice)
    buffer = BytesIO()
    async for chunk in communicate.stream():
        if chunk.get("type") == "audio":
            buffer.write(chunk["data"])
    return buffer.getvalue()


def _run_edge_tts_sync(text: str, voice: str) -> bytes:
    with ThreadPoolExecutor(max_workers=1) as executor:
        future = executor.submit(asyncio.run, _synthesize_edge_tts(text, voice))
        return future.result(timeout=10)


class TextToSpeech:
    """Synthesizes speech using Neural edge-tts with automatic gTTS fallback."""

    def speak(self, text, lang="en", language="English", voice_style="Male Coach"):
        cleaned = (text or "").strip()
        if not cleaned:
            return None

        voice_name = VOICE_MAP.get((language, voice_style), "en-US-GuyNeural")

        try:
            audio_bytes = _run_edge_tts_sync(cleaned, voice_name)
            if audio_bytes:
                return audio_bytes
        except Exception:
            pass

        fallback_lang = "hi" if language == "Hinglish" else lang
        try:
            buffer = BytesIO()
            gTTS(text=cleaned, lang=fallback_lang).write_to_fp(buffer)
            buffer.seek(0)
            return buffer.read()
        except Exception:
            return None
