"""
tts.py — Text-to-Speech using edge-tts (Microsoft neural voices, completely free).

edge-tts uses Microsoft Edge's online TTS service — no API key, no account needed.
Voice quality is excellent, close to ElevenLabs for free.
"""

import asyncio
import os
import logging
import edge_tts
from config import TTS_VOICE

log = logging.getLogger(__name__)

AUDIO_DIR = "audio"
os.makedirs(AUDIO_DIR, exist_ok=True)


async def _synthesize(text: str, output_path: str, voice: str):
    """Async helper to generate speech file."""
    communicate = edge_tts.Communicate(text, voice)
    await communicate.save(output_path)


def text_to_speech(text: str, filename: str, voice: str = TTS_VOICE) -> str:
    """
    Convert text to an MP3 file using edge-tts.
    Returns the file path.
    """
    output_path = os.path.join(AUDIO_DIR, filename)
    try:
        asyncio.run(_synthesize(text, output_path, voice))
        log.info(f"TTS generated: {output_path}")
    except Exception as e:
        log.error(f"TTS error: {e}")
        raise
    return output_path


def pregenerate_audio(texts: dict) -> dict:
    """
    Pre-generate all static audio files at startup to avoid latency during calls.
    texts = {"greeting": "Hello...", "q1": "Question 1...", ...}
    Returns dict of {key: filepath}
    """
    paths = {}
    for key, text in texts.items():
        filepath = text_to_speech(text, f"{key}.mp3")
        paths[key] = filepath
        log.info(f"Pre-generated audio: {key} → {filepath}")
    return paths
