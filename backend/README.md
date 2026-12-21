# CitationPro - Backend (FastAPI + LangGraph + Gemini + Playwright + SQLite)

## Setup & Run Locally
```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
playwright install chromium
copy .env.example .env
```

Add your `GEMINI_API_KEY` inside `.env`.
- Keep `DEMO_MODE=true` for smooth, crash-free client demos (includes a simulated Captcha pause on site #4).
- Set `DEMO_MODE=false` to launch real visible Chromium windows via Playwright.

## Start Server
```bash
uvicorn main:app --reload --port 8000
```
API docs available at `http://localhost:8000/docs`.
