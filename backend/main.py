import threading
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from agent import (
    add_log,
    agent_status,
    captcha_event,
    extract_nap_from_url,
    run_citation_workflow,
)
from database import get_citations, init_db, save_business

app = FastAPI(title="CitationPro - Local SEO Citation Agent API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup_event():
    init_db()


class ExtractRequest(BaseModel):
    url: str
    country: str = "Pakistan"


class NapRequest(BaseModel):
    business_id: Optional[int] = None
    url: str
    country: str = "Pakistan"
    name: str
    address: str = ""
    phone: str = ""
    email: str = ""
    category: str = ""
    description: str = ""
    hours: str = "Mon-Sat: 9:00 AM - 6:00 PM"


@app.get("/")
def root():
    return {"status": "ok", "service": "CitationPro Local SEO Agent Backend"}


@app.post("/extract-nap")
def extract_nap(payload: ExtractRequest):
    if not payload.url.strip():
        raise HTTPException(status_code=400, detail="Website URL is required.")
    nap = extract_nap_from_url(payload.url.strip(), payload.country)
    business_id = save_business(nap)
    nap["business_id"] = business_id
    add_log(f"Extracted & saved NAP for '{nap['name']}' (ID: {business_id}).")
    return nap


@app.post("/start-citation")
def start_citation(payload: NapRequest):
    if agent_status["is_running"]:
        raise HTTPException(status_code=409, detail="Agent is already running.")

    nap_dict = payload.model_dump()
    business_id = payload.business_id or save_business(nap_dict)

    thread = threading.Thread(
        target=run_citation_workflow,
        args=(business_id, nap_dict),
        daemon=True,
    )
    thread.start()

    return {
        "message": "Citation agent started.",
        "business_id": business_id,
    }


@app.post("/resume-captcha")
def resume_captcha():
    captcha_event.set()
    return {"message": "Agent resumed after Captcha verification."}


@app.get("/status")
def status():
    return agent_status


@app.get("/report")
def report(business_id: Optional[int] = None):
    return get_citations(business_id)
