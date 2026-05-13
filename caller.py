"""
caller.py — Trigger outbound calls to all pending candidates via Twilio.

Run after starting app.py + ngrok:
    python caller.py            # real calls
    python caller.py --dry-run  # test without calling
"""

import sys
import time
import logging
from twilio.rest import Client
from config import (
    TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN,
    TWILIO_PHONE_NUMBER, NGROK_URL, CALL_DELAY_SEC
)
from sheets import get_pending_candidates, mark_call_status

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger(__name__)

DRY_RUN = "--dry-run" in sys.argv
client  = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)


def normalise_phone(phone: str) -> str:
    """Convert any Indian number format to E.164 (+91XXXXXXXXXX) for Twilio."""
    digits = "".join(c for c in str(phone) if c.isdigit())
    if len(digits) == 10:                               # 9876543210
        return "+91" + digits
    if len(digits) == 11 and digits.startswith("0"):   # 09876543210
        return "+91" + digits[1:]
    if len(digits) == 12 and digits.startswith("91"):  # 919876543210
        return "+" + digits
    return "+" + digits                                 # already E.164


def place_call(candidate: dict) -> str | None:
    """Place a single outbound call via Twilio."""
    phone = str(candidate.get("Phone", "")).strip()
    name  = candidate.get("Name", "Unknown")

    if not phone:
        log.warning(f"Skipping {name} — no phone number")
        return None

    phone = normalise_phone(phone)

    call = client.calls.create(
        to=phone,
        from_=TWILIO_PHONE_NUMBER,
        url=f"{NGROK_URL}/call/start",
        status_callback=f"{NGROK_URL}/call/status",
        status_callback_method="POST",
        status_callback_event=["answered", "completed", "no-answer", "busy", "failed"],
        timeout=30,
        machine_detection="Enable"   # skip voicemails automatically
    )
    log.info(f"Call placed → {name} ({phone}) | SID={call.sid}")
    return call.sid


def run():
    candidates = get_pending_candidates()

    if not candidates:
        log.info("No pending candidates found. Check that Status column is blank in your sheet.")
        return

    log.info(f"Found {len(candidates)} pending candidates.")
    if DRY_RUN:
        log.info("=== DRY RUN — no real calls will be placed ===")

    for i, candidate in enumerate(candidates, 1):
        name = candidate.get("Name", "Unknown")
        row  = candidate.get("row")
        log.info(f"[{i}/{len(candidates)}] Processing: {name}")

        if DRY_RUN:
            log.info(f"  Would call {name} at {candidate.get('Phone')}")
            continue

        try:
            sid = place_call(candidate)
            if sid:
                mark_call_status(row, "Calling")
            else:
                mark_call_status(row, "Error")
        except Exception as e:
            log.error(f"Failed to call {name}: {e}")
            if "unverified" in str(e).lower() or "21219" in str(e):
                log.error(
                    f"  → Number not verified! Go to:\n"
                    f"     twilio.com/console/phone-numbers/verified\n"
                    f"     and add {candidate.get('Phone')}"
                )
                mark_call_status(row, "Unverified Number")
            else:
                mark_call_status(row, "Error")

        if i < len(candidates):
            log.info(f"Waiting {CALL_DELAY_SEC}s before next call...")
            time.sleep(CALL_DELAY_SEC)

    log.info("All calls initiated. Monitor logs/agent.log for live updates.")


if __name__ == "__main__":
    run()
