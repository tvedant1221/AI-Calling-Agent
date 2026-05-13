"""
sheets.py — Google Sheets via OAuth2 (no service account, no credit card needed).

First run: opens browser to log in with your Google account — one time only.
After that: token.json is saved locally and reused automatically.
"""

import logging
import os
from datetime import datetime
import gspread
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from config import (
    GOOGLE_SHEET_ID, GOOGLE_CREDS_FILE,
    COL_NAME, COL_PHONE, COL_STATUS,
    COL_Q1, COL_Q2, COL_Q3, COL_Q4, COL_Q5, COL_TIME
)

log = logging.getLogger(__name__)

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive"
]

TOKEN_FILE = "credentials/token.json"
_sheet = None


def get_credentials():
    """
    Get Google OAuth2 credentials.
    - First run: opens browser for you to log in with your Google account.
    - After that: uses saved token.json automatically (no login needed again).
    """
    creds = None

    # Load saved token if it exists
    if os.path.exists(TOKEN_FILE):
        creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)

    # If no valid token, do browser login (first time only)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(GOOGLE_CREDS_FILE, SCOPES)
            creds = flow.run_local_server(port=0)

        # Save token so you don't have to login again
        os.makedirs("credentials", exist_ok=True)
        with open(TOKEN_FILE, "w") as f:
            f.write(creds.to_json())
        log.info("Google token saved to credentials/token.json")

    return creds


def get_sheet():
    global _sheet
    if _sheet is None:
        creds  = get_credentials()
        client = gspread.authorize(creds)
        _sheet = client.open_by_key(GOOGLE_SHEET_ID).sheet1
        log.info("Connected to Google Sheets")
    return _sheet


def _normalise(phone: str) -> str:
    """
    Normalise any Indian phone number to +91XXXXXXXXXX.
    Just type 10 digits in Google Sheets — no + sign needed.
      9876543210     -> +919876543210
      09876543210    -> +919876543210
      919876543210   -> +919876543210
      +919876543210  -> +919876543210
    """
    digits = "".join(c for c in str(phone) if c.isdigit())
    if len(digits) == 10:
        return "+91" + digits
    if len(digits) == 11 and digits.startswith("0"):
        return "+91" + digits[1:]
    if len(digits) == 12 and digits.startswith("91"):
        return "+" + digits
    return "+" + digits


def get_all_candidates() -> list:
    rows = get_sheet().get_all_records()
    return [{**r, "row": i + 2} for i, r in enumerate(rows)]


def get_candidate_by_phone(phone: str) -> dict | None:
    norm = _normalise(phone)
    for c in get_all_candidates():
        if _normalise(str(c.get("Phone", ""))) == norm:
            return c
    return None


def get_pending_candidates() -> list:
    return [
        c for c in get_all_candidates()
        if str(c.get("Status", "")).strip().lower() in ("", "pending")
    ]


def update_candidate_answers(row: int, answers: dict):
    sheet   = get_sheet()
    col_map = {
        "Q1": COL_Q1, "Q2": COL_Q2, "Q3": COL_Q3,
        "Q4": COL_Q4, "Q5": COL_Q5
    }
    for key, col in col_map.items():
        val = answers.get(key, "")
        if val:
            sheet.update_cell(row, col, val)
    sheet.update_cell(row, COL_TIME, datetime.now().strftime("%Y-%m-%d %H:%M"))
    log.info(f"Answers written to row {row}")


def mark_call_status(row: int, status: str):
    get_sheet().update_cell(row, COL_STATUS, status)
    log.info(f"Row {row} -> {status}")
