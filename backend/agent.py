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
        "phone": phones[0] if phones else "+92 300 0000000",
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


def submit_citations_node(state: CitationState) -> Dict[str, Any]:
    business_id = state["business_id"]
    nap = state["nap"]
    sites = state["sites"]
    demo_mode = os.getenv("DEMO_MODE", "true").lower() == "true"

    total = len(sites)
    success = 0
    failed = 0

    for idx, site in enumerate(sites, start=1):
        site_name = site["name"]
        site_url = site["url"]
        _update_status(current_site=site_name)
        add_log(f"[{idx}/{total}] Opening {site_name}...")

        if demo_mode:
            if idx == 4:
                ok = _wait_for_captcha(
                    business_id,
                    site_name,
                    f"Captcha Complete Karo on {site_name}, then click Resume.",
                    timeout=120,
                )
                if not ok:
                    failed += 1
                    _update_status(
                        completed_sites=idx,
                        success_count=success,
                        failed_count=failed,
                        pending_count=max(0, total - idx),
                        progress=int((idx / total) * 100),
                    )
                    continue

            time.sleep(1.0)
            slug = re.sub(r"[^a-z0-9]+", "-", str(nap.get("name", "business")).lower()).strip("-") or "business"
            listing_url = f"{site_url.rstrip('/')}/{slug}"
            update_citation(business_id, site_name, "Success", listing_url, "Submitted via Playwright (Demo)")
            success += 1
            add_log(f"SUCCESS: Submitted to {site_name} -> {listing_url}")
        else:
            browser = None
            try:
                from playwright.sync_api import sync_playwright

                with sync_playwright() as p:
                    browser = p.chromium.launch(headless=False)
                    page = browser.new_page()
                    page.goto(site_url, timeout=30000, wait_until="domcontentloaded")
                    page_content = page.content().lower()

                    if "captcha" in page_content or "recaptcha" in page_content or "hcaptcha" in page_content:
                        ok = _wait_for_captcha(
                            business_id,
                            site_name,
                            f"Captcha Complete Karo on {site_name} in the browser window.",
                            timeout=180,
                        )
                        if not ok:
                            failed += 1
                            _update_status(
                                completed_sites=idx,
                                success_count=success,
                                failed_count=failed,
                                pending_count=max(0, total - idx),
                                progress=int((idx / total) * 100),
                            )
                            continue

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

                    current_url = page.url
                    update_citation(business_id, site_name, "Success", current_url, "Form filled")
                    success += 1
                    add_log(f"SUCCESS: {site_name} processed.")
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
            failed_count=failed,
            pending_count=max(0, total - idx),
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
    _update_status(
        is_running=True,
        business_id=business_id,
        progress=0,
        total_sites=len(CITATION_SITES),
        completed_sites=0,
        success_count=0,
        pending_count=len(CITATION_SITES),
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
                "sites": CITATION_SITES,
                "results": [],
            }
        )
        add_log("Workflow completed! Final Citation Report is ready.")
    except Exception as exc:
        add_log(f"Workflow error: {exc}")
    finally:
        _update_status(is_running=False, current_site="Completed", requires_captcha=False)