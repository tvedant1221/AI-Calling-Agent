"""
app.py — AI Voice Agent (India-compatible Free Stack)

Stack:
  Calling : Exotel (India-native, 7-day free trial + ₹500 credit)
  LLM     : Groq Llama 3.3 (free tier)
  STT     : Exotel built-in speech recognition (free with trial)
  TTS     : edge-tts Microsoft neural voices (free, no API key)
  Sheets  : Google Sheets API (free)

Exotel uses the same TwiML/XML webhook format as Twilio,
so VoiceResponse/Gather work identically here.
"""

import os
import logging
from flask import Flask, request, Response
from twilio.twiml.voice_response import VoiceResponse, Gather

from config import (
    NGROK_URL, QUESTIONS, COMPANY_NAME, AGENT_NAME, MAX_RETRIES
)
from tts import text_to_speech, pregenerate_audio
from llm import clean_answer
from sheets import get_candidate_by_phone, update_candidate_answers, mark_call_status

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler("logs/agent.log"),
        logging.StreamHandler()
    ]
)
log = logging.getLogger(__name__)

app = Flask(__name__, static_folder="audio", static_url_path="/audio")

# In-memory call state
call_state = {}

# Pre-generate all static audio at startup to remove latency on live calls
log.info("Pre-generating audio files...")
STATIC_TEXTS = {
    "ack_0": "Thank you.",
    "ack_1": "Got it, thank you.",
    "ack_2": "Understood.",
    "ack_3": "Great, appreciate that.",
    "retry" : "Sorry, I didn't quite catch that. Let me repeat the question.",
    "no_resp": "I'll move on to the next question.",
}
# Add questions to pre-generate
for i, q in enumerate(QUESTIONS):
    STATIC_TEXTS[f"q{i}"] = f"Question {i + 1}. {q}"

AUDIO_PATHS = pregenerate_audio(STATIC_TEXTS)
log.info(f"Audio pre-generation complete: {len(AUDIO_PATHS)} files ready.")


def audio_url(key: str) -> str:
    """Return the public URL for a pre-generated audio file."""
    filename = os.path.basename(AUDIO_PATHS[key])
    return f"{NGROK_URL}/audio/{filename}"


def play_and_gather(audio_key: str, action: str, timeout: int = 8) -> str:
    """Play a pre-generated audio file then gather speech from candidate."""
    r = VoiceResponse()
    gather = Gather(
        input="speech",
        action=action,
        timeout=timeout,
        speech_timeout="auto",
        language="en-US"
    )
    gather.play(audio_url(audio_key))
    r.append(gather)
    r.redirect(action + "?silence=1")
    return str(r)


def get_state(call_sid: str) -> dict:
    if call_sid not in call_state:
        call_state[call_sid] = {
            "question_index": 0,
            "answers": {},
            "retries": 0,
            "candidate": None
        }
    return call_state[call_sid]


def clear_state(call_sid: str):
    call_state.pop(call_sid, None)


# ─── ROUTES ───────────────────────────────────────────────────────────────────

@app.route("/call/start", methods=["POST"])
def call_start():
    """Twilio hits this when the candidate picks up."""
    call_sid = request.form.get("CallSid")
    to_num   = request.form.get("To")
    log.info(f"Call answered | SID={call_sid} | To={to_num}")

    state     = get_state(call_sid)
    candidate = get_candidate_by_phone(to_num)

    if candidate:
        state["candidate"] = candidate
        name = candidate.get("Name", "there")
        mark_call_status(candidate["row"], "In Progress")
    else:
        name = "there"
        log.warning(f"No candidate found for {to_num}")

    # Generate personalised greeting (dynamic — can't pre-generate with name)
    greeting_text = (
        f"Hello, am I speaking with {name}? "
        f"I'm {AGENT_NAME} calling from {COMPANY_NAME} for a brief interview. "
        f"This will take about 5 minutes. "
        f"I'll ask you {len(QUESTIONS)} questions. Let's get started."
    )
    greeting_path = text_to_speech(greeting_text, f"greeting_{call_sid}.mp3")
    greeting_url  = f"{NGROK_URL}/audio/{os.path.basename(greeting_path)}"

    r = VoiceResponse()
    r.play(greeting_url)
    r.redirect("/call/question")
    return Response(str(r), mimetype="text/xml")


@app.route("/call/question", methods=["POST"])
def call_question():
    """Ask the current question."""
    call_sid = request.form.get("CallSid")
    state    = get_state(call_sid)
    idx      = state["question_index"]

    if idx >= len(QUESTIONS):
        return _end_call(call_sid)

    log.info(f"Asking Q{idx + 1} | SID={call_sid}")
    twiml = play_and_gather(
        audio_key=f"q{idx}",
        action="/call/answer",
        timeout=10
    )
    return Response(twiml, mimetype="text/xml")


@app.route("/call/answer", methods=["POST"])
def call_answer():
    """Receive, clean, and store candidate's answer, then move to next question."""
    call_sid      = request.form.get("CallSid")
    speech_result = request.form.get("SpeechResult", "").strip()
    silence       = request.args.get("silence")
    state         = get_state(call_sid)
    idx           = state["question_index"]

    # Handle silence / no response
    if not speech_result or silence:
        state["retries"] += 1
        if state["retries"] >= MAX_RETRIES:
            log.warning(f"Max retries on Q{idx + 1} | SID={call_sid}")
            state["answers"][f"Q{idx + 1}"] = "[No response]"
            state["question_index"] += 1
            state["retries"] = 0
            r = VoiceResponse()
            r.play(audio_url("no_resp"))
            r.redirect("/call/question")
            return Response(str(r), mimetype="text/xml")

        # Replay the question
        r = VoiceResponse()
        r.play(audio_url("retry"))
        r.redirect("/call/question")
        return Response(str(r), mimetype="text/xml")

    # Good answer received — clean with Groq LLM
    state["retries"] = 0
    candidate = state.get("candidate") or {}
    name      = candidate.get("Name", "Candidate")
    question  = QUESTIONS[idx]

    clean = clean_answer(question, speech_result, name)
    state["answers"][f"Q{idx + 1}"] = clean
    log.info(f"Q{idx + 1} answered by {name}: {clean}")

    state["question_index"] += 1

    # Brief acknowledgement before next question
    ack_key = f"ack_{idx % 4}"
    r = VoiceResponse()
    r.play(audio_url(ack_key))
    r.redirect("/call/question")
    return Response(str(r), mimetype="text/xml")


def _end_call(call_sid: str) -> Response:
    """Thank candidate, write answers to Google Sheets, hang up."""
    state     = get_state(call_sid)
    candidate = state.get("candidate") or {}
    name      = candidate.get("Name", "")
    answers   = state["answers"]

    farewell_text = (
        f"That's all the questions{', ' + name if name else ''}. "
        f"Thank you so much for your time today. "
        f"Our team will review your responses and reach out within 2 business days. "
        f"Have a wonderful day. Goodbye!"
    )
    farewell_path = text_to_speech(farewell_text, f"farewell_{call_sid}.mp3")
    farewell_url  = f"{NGROK_URL}/audio/{os.path.basename(farewell_path)}"

    if candidate.get("row"):
        update_candidate_answers(candidate["row"], answers)
        mark_call_status(candidate["row"], "Completed")
        log.info(f"Sheet updated for {name} | row={candidate['row']}")

    clear_state(call_sid)

    r = VoiceResponse()
    r.play(farewell_url)
    r.hangup()
    return Response(str(r), mimetype="text/xml")


@app.route("/call/status", methods=["POST"])
def call_status():
    """Handle terminal call events: no-answer, busy, failed."""
    call_sid    = request.form.get("CallSid")
    status      = request.form.get("CallStatus")
    to_num      = request.form.get("To")
    log.info(f"Call status: {status} | SID={call_sid}")

    if status in {"no-answer", "busy", "failed", "canceled"}:
        candidate = get_candidate_by_phone(to_num)
        if candidate:
            mark_call_status(candidate["row"], status.replace("-", " ").title())
        clear_state(call_sid)

    return Response("", status=204)


@app.route("/health")
def health():
    return {"status": "ok", "questions": len(QUESTIONS), "audio_files": len(AUDIO_PATHS)}


if __name__ == "__main__":
    log.info("Starting Free AI Voice Agent on port 5000")
    app.run(debug=False, port=5000)
