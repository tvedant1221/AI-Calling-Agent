"""
config.py — All settings loaded securely from .env file.
No sensitive values are hardcoded here — safe to upload to GitHub.
"""

import os
from dotenv import load_dotenv

load_dotenv()   # reads .env file automatically

# ─── TWILIO ───────────────────────────────────────────────────────────────────
TWILIO_ACCOUNT_SID  = os.getenv("TWILIO_ACCOUNT_SID")
TWILIO_AUTH_TOKEN   = os.getenv("TWILIO_AUTH_TOKEN")
TWILIO_PHONE_NUMBER = os.getenv("TWILIO_PHONE_NUMBER")

# ─── GROQ ─────────────────────────────────────────────────────────────────────
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

# ─── GOOGLE SHEETS ────────────────────────────────────────────────────────────
GOOGLE_SHEET_ID   = os.getenv("GOOGLE_SHEET_ID")
GOOGLE_CREDS_FILE = "credentials/oauth_client.json"

# Column positions (1-indexed)
COL_NAME   = 1
COL_PHONE  = 2
COL_STATUS = 3
COL_Q1     = 4
COL_Q2     = 5
COL_Q3     = 6
COL_Q4     = 7
COL_Q5     = 8
COL_TIME   = 9

# ─── COMPANY & AGENT ──────────────────────────────────────────────────────────
COMPANY_NAME = os.getenv("COMPANY_NAME", "Your Company")
AGENT_NAME   = os.getenv("AGENT_NAME", "Priya")

# ─── INTERVIEW QUESTIONS ──────────────────────────────────────────────────────
# These are NOT sensitive — safe to keep in code
QUESTIONS = [
    "Can you briefly tell me about yourself and your most recent work experience?",
    "Why are you interested in this position, and what attracted you to our company?",
    "What is your current notice period and your expected salary?",
    "Can you describe a challenge you faced at work and how you resolved it?",
    "Do you have any questions for us about the role or the next steps?",
]

# ─── TTS & MODEL SETTINGS ─────────────────────────────────────────────────────
TTS_VOICE = "en-US-JennyNeural"
LLM_MODEL = "llama-3.3-70b-versatile"
STT_MODEL = "whisper-large-v3-turbo"

# ─── BEHAVIOUR ────────────────────────────────────────────────────────────────
MAX_RETRIES    = 2
CALL_DELAY_SEC = 8
NGROK_URL      = os.getenv("NGROK_URL")
