import json
import os
import re
import threading
import time
from typing import Any, Dict, List, TypedDict

import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import END, StateGraph
from pydantic import SecretStr

from database import seed_citations, update_citation
from sites import CITATION_SITES

load_dotenv()

status_lock = threading.Lock()

agent_status: Dict[str, Any] = {
    "is_running": False,
    "business_id": None,
    "progress": 0,
    "total_sites": len(CITATION_SITES),
    "completed_sites": 0,
    "success_count": 0,
    "pending_count": len(CITATION_SITES),
    "failed_count": 0,
    "current_site": "",
    "requires_captcha": False,
    "captcha_message": "",
    "logs": ["System ready. Enter a website URL and click 'Start Agent'."],
}

captcha_event = threading.Event()
captcha_event.set()


def _update_status(**kwargs: Any) -> None:
    with status_lock:
        agent_status.update(kwargs)


def _get_status_snapshot() -> Dict[str, Any]:
    with status_lock:
        snap = dict(agent_status)
        snap["logs"] = list(agent_status["logs"])
        return snap


def add_log(message: str) -> None:
    timestamp = time.strftime("%H:%M:%S")
    line = f"[{timestamp}] {message}"
    with status_lock:
        agent_status["logs"].append(line)
        if len(agent_status["logs"]) > 100:
            agent_status["logs"] = agent_status["logs"][-100:]
    print(f"[AGENT] {message}")


def _content_to_text(content: Any) -> str:
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, list):
        parts: List[str] = []
        for item in content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict):
                text = item.get("text")
                if isinstance(text, str):
                    parts.append(text)
            else:
                text = getattr(item, "text", None)
                if isinstance(text, str):
                    parts.append(text)
        return "\n".join(parts).strip()
    return str(content or "").strip()


def _parse_json_object(raw_text: str) -> Dict[str, Any]:
    cleaned = re.sub(r"```(?:json)?|```", "", raw_text, flags=re.IGNORECASE).strip()
    try:
        parsed = json.loads(cleaned)
        return parsed if isinstance(parsed, dict) else {}
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
        if not match:
            return {}
        try:
            parsed = json.loads(match.group(0))
            return parsed if isinstance(parsed, dict) else {}
        except json.JSONDecodeError:
            return {}


def _default_phone_for_country(country: str) -> str:
    c = (country or "").strip().lower()
    if c in {"uk", "united kingdom", "gb"}:
        return "+44 20 7946 0000"
    if c in {"usa", "us", "united states"}:
        return "+1 202 555 0140"
    return "+92 300 0000000"


def _filter_sites_by_country(country: str) -> List[Dict[str, str]]:
    target = (country or "").strip().lower()
    if not target:
        return list(CITATION_SITES)
    aliases = {
        "uk": {"uk", "united kingdom", "gb"},
        "united kingdom": {"uk", "united kingdom", "gb"},
        "usa": {"usa", "us", "united states"},
        "pakistan": {"pakistan", "pk"},
    }
    allowed = aliases.get(target, {target})
    matched = [s for s in CITATION_SITES if str(s.get("country", "")).strip().lower() in allowed]
    return matched if matched else list(CITATION_SITES)


def extract_nap_from_url(url: str, country: str = "Pakistan") -> Dict[str, str]:
    """Scrape website HTML and use Gemini to extract structured NAP details."""
    normalized_url = url.strip()
    if not normalized_url.startswith(("http://", "https://")):
        normalized_url = "https://" + normalized_url

    raw_text = ""
    title = ""
    try:
        headers = {"User-Agent": "Mozilla/5.0 (CitationPro SEO Agent)"}
        resp = requests.get(normalized_url, headers=headers, timeout=15)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")
        title = soup.title.string.strip() if soup.title and soup.title.string else ""
        for tag in soup(["script", "style", "noscript"]):
            tag.decompose()
        raw_text = " ".join(soup.get_text(" ").split())[:4000]
    except Exception as exc:
        add_log(f"Scrape fallback for {normalized_url}: {exc}")

    domain = normalized_url.replace("https://", "").replace("http://", "").split("/")[0]
    emails = re.findall(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", raw_text)
    phones = [p.strip() for p in re.findall(r"\+?\d[\d\s\-()]{7,}\d", raw_text) if len(re.sub(r"\D", "", p)) >= 8]

    fallback = {
        "url": normalized_url,
        "country": country,
        "name": title.split("-")[0].strip() if title else domain,
        "address": f"Main Business District, {country}",
        "phone": phones[0] if phones else _default_phone_for_country(country),
        "email": emails[0] if emails else f"info@{domain}",
        "category": "Business Services",
        "description": raw_text[:240] if raw_text else f"Official website of {normalized_url}.",
        "hours": "Mon-Sat: 9:00 AM - 6:00 PM",
    }

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key or not raw_text:
        return fallback

    try:
        model_name = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip()
        llm = ChatGoogleGenerativeAI(
            model=model_name,
            temperature=0.1,
            api_key=SecretStr(api_key),
        )
        prompt = f"""
Extract business NAP details from the following website text and return ONLY valid JSON with keys:
name, address, phone, email, category, description, hours.
If a field is missing, infer a clean placeholder appropriate for {country}.

Website URL: {normalized_url}
Text:
{raw_text[:3000]}
"""
        res = llm.invoke(prompt)
        parsed = _parse_json_object(_content_to_text(res.content))
        if not parsed:
            return fallback
        return {
            "url": normalized_url,
            "country": country,
            "name": str(parsed.get("name") or fallback["name"]).strip(),
            "address": str(parsed.get("address") or fallback["address"]).strip(),
            "phone": str(parsed.get("phone") or fallback["phone"]).strip(),
            "email": str(parsed.get("email") or fallback["email"]).strip(),
            "category": str(parsed.get("category") or fallback["category"]).strip(),
            "description": str(parsed.get("description") or fallback["description"]).strip(),
            "hours": str(parsed.get("hours") or fallback["hours"]).strip(),
        }
    except Exception as exc:
        add_log(f"Gemini NAP fallback: {exc}")
        return fallback


class CitationState(TypedDict):
    business_id: int
    nap: Dict[str, Any]
    sites: List[Dict[str, str]]
    results: List[Dict[str, Any]]


def prepare_node(state: CitationState) -> Dict[str, Any]:
    business_id = state["business_id"]
    sites = state["sites"]
    seed_citations(business_id, sites)
    add_log(f"Saved {len(sites)} citation directories to SQLite (Business ID: {business_id}).")
    return {"results": []}


def _wait_for_captcha(business_id: int, site_name: str, message: str, timeout: int = 120) -> bool:
    _update_status(requires_captcha=True, captcha_message=message)
    update_citation(business_id, site_name, "Action Required", "", "Captcha detected")
    add_log(f"PAUSED: {message}")
    captcha_event.clear()
    resolved = captcha_event.wait(timeout=timeout)
    _update_status(requires_captcha=False, captcha_message="")
    if not resolved:
        captcha_event.set()
        update_citation(business_id, site_name, "Failed", "", "Captcha verification timed out")
        add_log(f"TIMEOUT: Captcha not completed on {site_name}.")
        return False
    add_log(f"Resumed {site_name} after Captcha completion.")
    return True


def _is_verification_or_login_page(html_lower: str) -> bool:
    signals = [
        "captcha",
        "recaptcha",
        "hcaptcha",
        "sign in",
        "log in",
        "create an account",
        "verify your email",
    ]
    return any(sig in html_lower for sig in signals)


def submit_citations_node(state: CitationState) -> Dict[str, Any]:
    business_id = state["business_id"]
    nap = state["nap"]
    sites = state["sites"]
    demo_mode = os.getenv("DEMO_MODE", "false").lower() == "true"
    headless = os.getenv("PLAYWRIGHT_HEADLESS", "true").lower() == "true"

    total = len(sites)
    success = 0
    pending = 0
    failed = 0

    for idx, site in enumerate(sites, start=1):
        site_name = site["name"]
        site_url = site["url"].rstrip("/")
        _update_status(current_site=site_name)
        add_log(f"[{idx}/{total}] Opening {site_name} ({site_url})...")

        if demo_mode:
            time.sleep(0.5)
            update_citation(business_id, site_name, "Pending Verification", site_url, "Demo mode (no live submission)")
            pending += 1
            add_log(f"PENDING: {site_name} queued in demo mode (no fake URL generated).")
        else:
            browser = None
            try:
                from playwright.sync_api import sync_playwright

                with sync_playwright() as p:
                    browser = p.chromium.launch(headless=headless)
                    page = browser.new_page()
                    resp = page.goto(site_url, timeout=30000, wait_until="domcontentloaded")
                    status_code = resp.status if resp is not None else 0

                    if status_code >= 400 or status_code == 0:
                        update_citation(business_id, site_name, "Failed", "", f"HTTP {status_code}")
                        failed += 1
                        add_log(f"FAILED: {site_name} returned HTTP {status_code}.")
                    else:
                        page_content = page.content().lower()
                        if _is_verification_or_login_page(page_content):
                            ok = _wait_for_captcha(
                                business_id,
                                site_name,
                                f"Login/Captcha/Verification required on {site_name}.",
                                timeout=120,
                            )
                            if not ok:
                                failed += 1
                            else:
                                update_citation(
                                    business_id,
                                    site_name,
                                    "Pending Verification",
                                    page.url,
                                    "Manual verification/approval required",
                                )
                                pending += 1
                        else:
                            for selector, value in [
                                ('input[name*="name" i]', str(nap.get("name", ""))),
                                ('input[type="email"], input[name*="email" i]', str(nap.get("email", ""))),
                                ('input[type="tel"], input[name*="phone" i]', str(nap.get("phone", ""))),
                                ('input[name*="address" i]', str(nap.get("address", ""))),
                                ("textarea", str(nap.get("description", ""))),
                            ]:
                                if not value:
                                    continue
                                loc = page.locator(selector).first
                                if loc.count() > 0:
                                    loc.fill(value)

                            # Do not claim live public URL until submission/moderation is confirmed
                            update_citation(
                                business_id,
                                site_name,
                                "Pending Verification",
                                page.url,
                                "Form filled; review/submit & approval required for live URL",
                            )
                            pending += 1
                            add_log(f"PENDING: {site_name} filled (awaiting confirmation/live URL).")
            except Exception as exc:
                update_citation(business_id, site_name, "Failed", "", str(exc)[:120])
                failed += 1
                add_log(f"FAILED: {site_name} -> {str(exc)[:80]}")
            finally:
                if browser is not None:
                    try:
                        browser.close()
                    except Exception:
                        pass

        _update_status(
            completed_sites=idx,
            success_count=success,
            pending_count=pending,
            failed_count=failed,
            progress=int((idx / total) * 100),
        )

    return {}


def build_citation_graph():
    graph = StateGraph(CitationState)
    graph.add_node("prepare", prepare_node)
    graph.add_node("submit", submit_citations_node)
    graph.set_entry_point("prepare")
    graph.add_edge("prepare", "submit")
    graph.add_edge("submit", END)
    return graph.compile()


def run_citation_workflow(business_id: int, nap: Dict[str, Any]) -> None:
    sites = _filter_sites_by_country(str(nap.get("country", "")))
    _update_status(
        is_running=True,
        business_id=business_id,
        progress=0,
        total_sites=len(sites),
        completed_sites=0,
        success_count=0,
        pending_count=len(sites),
        failed_count=0,
        current_site="Initializing LangGraph workflow...",
        requires_captcha=False,
        captcha_message="",
        logs=[f"Started CitationPro Agent for {nap.get('name', 'Business')} ({nap.get('country')})."],
    )

    try:
        workflow = build_citation_graph()
        workflow.invoke(
            {
                "business_id": business_id,
                "nap": nap,
                "sites": sites,
                "results": [],
            }
        )
        add_log("Workflow completed! Final Citation Report is ready.")
    except Exception as exc:
        add_log(f"Workflow error: {exc}")
    finally:
        _update_status(is_running=False, current_site="Completed", requires_captcha=False)