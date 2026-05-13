# AI Voice Agent — India Setup Guide (100% Free Stack)

Calls Indian candidates (+91 numbers), asks interview questions,
logs answers to Google Sheets. Built for India using Exotel.

---

## Full tech stack (all free)

| Component   | Service         | Free limit                        |
|-------------|-----------------|-----------------------------------|
| Phone calls | Exotel          | 7-day trial + ₹500 free credit    |
| LLM (brain) | Groq Llama 3.3  | 14,400 requests/day               |
| STT         | Exotel built-in | Included in call minutes          |
| TTS (voice) | edge-tts        | Unlimited (Microsoft neural)      |
| Spreadsheet | Google Sheets   | Free forever                      |

---

## Project files

```
ai_voice_agent_free/
├── app.py              ← Flask server — all call/interview logic
├── caller.py           ← Run this to start bulk outbound calls
├── config.py           ← ALL YOUR SETTINGS GO HERE
├── tts.py              ← Text-to-speech (edge-tts, free)
├── llm.py              ← Groq LLM answer cleanup (free)
├── sheets.py           ← Google Sheets read/write (free)
├── requirements.txt    ← Python packages
├── audio/              ← Auto-created, stores MP3 files
├── credentials/
│   └── google_service_account.json   ← you add this
└── logs/
    └── agent.log       ← live call logs
```

---

## STEP 1 — Install Python packages

```bash
pip install -r requirements.txt
```

---

## STEP 2 — Sign up on Exotel (India calling)

1. Go to **https://exotel.com** → click **Free Trial**
2. Sign up with your Indian mobile number and business email
3. You get **₹500 free credits** (7-day trial) — enough to test 50–80 calls
4. After signup, go to **Dashboard → Settings → API Settings**
5. Copy these three values into `config.py`:
   - **API Key** → `EXOTEL_API_KEY`
   - **API Token** → `EXOTEL_API_TOKEN`
   - **Account SID** → `EXOTEL_SID`
6. Go to **Dashboard → Phone Numbers (ExoPhone)**
   - You'll see a virtual Indian number assigned to your account
   - Copy it (format: `08XXXXXXXX`) → paste as `EXOTEL_PHONE_NUMBER` in `config.py`

> ⚠️ **DND Note**: Exotel can only call numbers NOT on the TRAI DND registry.
> For recruitment calls, register your use case as "transactional" in Exotel dashboard.

---

## STEP 3 — Sign up on Groq (free AI brain)

1. Go to **https://console.groq.com** — sign in with Google
2. Go to **API Keys → Create API Key**
3. Copy the key → paste as `GROQ_API_KEY` in `config.py`

Free limits: 14,400 LLM requests/day + 2,000 Whisper requests/day.
More than enough for hundreds of interviews.

---

## STEP 4 — Set up Google Sheets

### A. Create your candidate sheet
Make a new Google Sheet with these exact headers in Row 1:

| A    | B     | C      | D         | E         | F         | G         | H         | I         |
|------|-------|--------|-----------|-----------|-----------|-----------|-----------|-----------|
| Name | Phone | Status | Q1_Answer | Q2_Answer | Q3_Answer | Q4_Answer | Q5_Answer | Call_Time |

- **Phone column**: use Indian format → `+919876543210` or `09876543210`
- **Status column**: leave blank — the agent fills it automatically

### B. Create a Google Service Account (free)
1. Go to **https://console.cloud.google.com**
2. Create a new project (name it anything)
3. Go to **APIs & Services → Enable APIs**:
   - Enable **Google Sheets API**
   - Enable **Google Drive API**
4. Go to **IAM & Admin → Service Accounts → Create Service Account**
   - Give it any name, click Done
5. Click the service account → **Keys → Add Key → JSON**
   - Download the JSON file
   - Save it as `credentials/google_service_account.json` in your project folder
6. Open your Google Sheet → click **Share**
   - Paste the service account email (looks like `name@project.iam.gserviceaccount.com`)
   - Give it **Editor** access
7. Copy your Sheet ID from the URL:
   `docs.google.com/spreadsheets/d/`**`COPY_THIS_PART`**`/edit`
   Paste it as `GOOGLE_SHEET_ID` in `config.py`

---

## STEP 5 — Customize your questions

Open `config.py` and edit the `QUESTIONS` list:

```python
QUESTIONS = [
    "Can you briefly introduce yourself and describe your current role?",
    "Why are you interested in this position?",
    "What is your current notice period and expected CTC?",
    "Describe a challenging situation at work and how you handled it.",
    "Do you have any questions for us?",
]
```

Also update `COMPANY_NAME` and `AGENT_NAME` in `config.py`.

---

## STEP 6 — Install and run ngrok

ngrok creates a public URL for your laptop so Exotel can send webhooks to it.

1. Download ngrok from **https://ngrok.com/download** (free account)
2. Run:
   ```bash
   ngrok http 5000
   ```
3. Copy the `https://xxxx.ngrok-free.app` URL
4. Paste it as `NGROK_URL` in `config.py`

> Keep ngrok running the entire time you're making calls.

---

## STEP 7 — Run the agent

Open **two terminal windows**:

**Terminal 1 — Start the Flask server**
```bash
python app.py
```
Wait until you see: `Audio pre-generation complete` — then it's ready.

**Terminal 2 — Trigger the calls**
```bash
# Always test first — no real calls made
python caller.py --dry-run

# When ready, go live
python caller.py
```

**Watch live logs:**
```bash
tail -f logs/agent.log
```

---

## What happens during a call

1. `caller.py` reads all candidates with blank Status from Google Sheets
2. Exotel dials each candidate's Indian mobile number
3. Candidate picks up → Flask (`app.py`) handles the conversation
4. AI (edge-tts voice) greets the candidate and asks questions one by one
5. Exotel transcribes candidate's spoken answers
6. Groq LLM cleans and summarises each answer
7. Answers are written to Google Sheets in real time
8. Status updates automatically: `Calling` → `Completed` / `No Answer` / `Busy`

---

## Cost estimate

| Scenario       | Calls | Duration | Exotel cost  | Groq/TTS |
|----------------|-------|----------|--------------|----------|
| Test run       | 5     | 5 min    | ~₹15         | ₹0       |
| Small batch    | 30    | 5 min    | ~₹90         | ₹0       |
| Full trial     | ~150  | 5 min    | ₹500 credit  | ₹0       |

---

## Troubleshooting

**Exotel says "DND number"**
→ That candidate's number is on TRAI DND list. Skip them or call manually.

**Exotel can't reach your server**
→ Make sure ngrok is running and `NGROK_URL` in `config.py` matches the current ngrok URL.
→ ngrok URL changes every restart — always update `config.py` after restarting ngrok.

**Google Sheets permission error**
→ Make sure you shared the sheet with your service account email with Editor access.

**Audio not playing on call**
→ Open `https://your-ngrok-url/audio/q0.mp3` in your browser — if it loads, audio is fine.
→ If not, check that `python app.py` is running and ngrok is active.

**Groq 429 error (rate limit)**
→ You've hit the free daily limit. Wait until midnight UTC or spread calls over 2 days.
