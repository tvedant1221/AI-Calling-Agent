"""
llm.py — LLM and STT using Groq's free tier.

Groq free tier (no credit card needed):
  - LLM : Llama 3.3-70b, 14,400 requests/day
  - STT : Whisper large-v3-turbo, 2,000 requests/day, 7,200 audio-seconds/hour
"""

import logging
from groq import Groq
from config import GROQ_API_KEY, LLM_MODEL, STT_MODEL, COMPANY_NAME, QUESTIONS

log = logging.getLogger(__name__)
client = Groq(api_key=GROQ_API_KEY)


def transcribe_audio(audio_file_path: str) -> str:
    """
    Transcribe an audio file using Groq Whisper (free).
    Used when recording candidate speech directly instead of Twilio STT.
    """
    try:
        with open(audio_file_path, "rb") as f:
            result = client.audio.transcriptions.create(
                file=f,
                model=STT_MODEL,
                language="en",
                response_format="text"
            )
        transcript = result.strip()
        log.info(f"Whisper transcript: {transcript}")
        return transcript
    except Exception as e:
        log.error(f"STT error: {e}")
        return ""


def clean_answer(question: str, raw_answer: str, candidate_name: str) -> str:
    """
    Use Groq Llama 3.3 (free) to clean and summarise the candidate's spoken answer.
    Removes filler words, fixes transcription errors, keeps key facts.
    """
    if not raw_answer or raw_answer.strip() == "":
        return "[No response]"

    try:
        response = client.chat.completions.create(
            model=LLM_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": (
                        f"You are a recruitment assistant at {COMPANY_NAME}. "
                        "Your job is to clean up a candidate's spoken interview answer. "
                        "Remove filler words (um, uh, like), fix obvious transcription errors, "
                        "and write a clear 1-2 sentence summary. "
                        "Preserve key facts: numbers, dates, skills, company names, salary figures. "
                        "If the answer is irrelevant or unclear, write: [Unclear response]"
                    )
                },
                {
                    "role": "user",
                    "content": (
                        f"Interview question: {question}\n"
                        f"Candidate ({candidate_name}) said: {raw_answer}"
                    )
                }
            ],
            max_tokens=150,
            temperature=0.2
        )
        cleaned = response.choices[0].message.content.strip()
        log.info(f"Cleaned answer for '{question[:40]}...': {cleaned}")
        return cleaned
    except Exception as e:
        log.error(f"LLM error: {e}")
        return raw_answer  # fallback to raw answer


def generate_dynamic_response(situation: str) -> str:
    """
    Generate a contextual spoken response for edge cases during the call.
    e.g. candidate gives a very long answer, goes off-topic, etc.
    """
    try:
        response = client.chat.completions.create(
            model=LLM_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a professional AI interviewer on a phone call. "
                        "Generate a very short, natural spoken response (1 sentence max). "
                        "Be polite and professional. No emojis. No markdown."
                    )
                },
                {"role": "user", "content": situation}
            ],
            max_tokens=60,
            temperature=0.4
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        log.error(f"Dynamic response error: {e}")
        return "Thank you, let's move on to the next question."
