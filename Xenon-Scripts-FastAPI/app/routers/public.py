from datetime import datetime

import httpx
from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import HTMLResponse

from ..config import DEFAULT_DISCORD_INVITE, DISCORD_WEBHOOK_URL, TEMPLATES_DIR
from ..database import (
    get_all_settings,
    get_announcement,
    get_script,
    get_setting,
    get_stats,
    list_announcements,
    list_categories,
    list_scripts,
)
from ..models import SuggestionCreate

router = APIRouter()


def _templates(request: Request):
    return request.app.state.templates


def _public_settings():
    s = get_all_settings()
    # never expose secrets
    return {
        "website_name": s.get("website_name") or "Xenon Scripts",
        "website_description": s.get("website_description") or "",
        "discord_invite": s.get("discord_invite") or DEFAULT_DISCORD_INVITE,
        "maintenance_mode": s.get("maintenance_mode") == "1",
        "maintenance_message": s.get("maintenance_message") or "We?ll be back soon.",
        "announcement_banner": s.get("announcement_banner") or "",
        "featured_script_id": s.get("featured_script_id") or "",
    }


def _ctx(request: Request, **extra):
    settings = _public_settings()
    base = {
        "request": request,
        "settings": settings,
        "now_year": datetime.utcnow().year,
        "path": request.url.path,
    }
    base.update(extra)
    return base


@router.get("/health")
def health():
    return {"status": "ok"}


@router.get("/api/config")
def config():
    s = _public_settings()
    return {"discord_invite": s["discord_invite"], "website_name": s["website_name"]}


@router.get("/api/settings")
def public_settings():
    return {"settings": _public_settings()}


@router.get("/api/stats")
def stats():
    return {"stats": get_stats()}


@router.get("/api/scripts")
def api_scripts(
    q: str = "",
    category: str = "",
    sort: str = Query("newest", pattern="^(newest|oldest|alpha|updated)$"),
    featured: bool = False,
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
):
    items = list_scripts(published_only=True, q=q, category=category, featured_only=featured, sort=sort, limit=limit, offset=offset)
    return {"scripts": items, "count": len(items)}


@router.get("/api/scripts/{script_id}")
def api_script(script_id: int):
    item = get_script(script_id)
    if not item or not item.get("published"):
        raise HTTPException(status_code=404, detail="Script not found.")
    return {"script": item}


@router.get("/api/categories")
def api_categories():
    return {"categories": list_categories(published_only=True)}


@router.get("/api/announcements")
def api_announcements(limit: int = Query(20, ge=1, le=100)):
    return {"announcements": list_announcements(published_only=True, limit=limit)}


@router.get("/api/announcements/{announcement_id}")
def api_announcement(announcement_id: int):
    item = get_announcement(announcement_id)
    if not item or not item.get("published"):
        raise HTTPException(status_code=404, detail="Announcement not found.")
    return {"announcement": item}


@router.post("/api/suggestions")
async def send_suggestion(payload: SuggestionCreate):
    # Preserve existing feature: forward suggestions to Discord webhook if configured.
    if not DISCORD_WEBHOOK_URL:
        raise HTTPException(status_code=503, detail="Suggestions are not configured yet. Please use the Discord community link.")
    text = payload.text.strip()
    fields = [
        {"name": "Type", "value": (payload.type or "Suggestion").strip()[:40] or "Suggestion", "inline": True},
        {"name": "From", "value": (payload.name or "Anonymous").strip()[:60] or "Anonymous", "inline": True},
        {"name": "Suggestion", "value": text[:1024], "inline": False},
    ]
    remainder = text[1024:]
    while remainder and len(fields) < 6:
        fields.append({"name": "Continued", "value": remainder[:1024], "inline": False})
        remainder = remainder[1024:]
    body = {
        "username": "Xenon Scripts",
        "embeds": [{
            "title": "New Suggestion",
            "color": 12124154,
            "fields": fields,
            "footer": {"text": "Xenon Scripts Suggestions"},
        }],
    }
    try:
        async with httpx.AsyncClient(timeout=12) as client:
            response = await client.post(DISCORD_WEBHOOK_URL, json=body)
            response.raise_for_status()
    except httpx.HTTPError:
        raise HTTPException(status_code=502, detail="Could not deliver the suggestion to Discord.")
    return {"ok": True}


# ---------- Pages ----------

@router.get("/", response_class=HTMLResponse)
def home(request: Request):
    settings = _public_settings()
    featured = list_scripts(published_only=True, featured_only=True, sort='updated', limit=6)
    latest_scripts = list_scripts(published_only=True, sort='newest', limit=6)
    updates = list_announcements(published_only=True, limit=3)
    return _templates(request).TemplateResponse("index.html", _ctx(
        request,
        featured_scripts=featured,
        latest_scripts=latest_scripts,
        announcements=updates,
        stats=get_stats(),
    ))


@router.get("/scripts", response_class=HTMLResponse)
def scripts_page(request: Request, q: str = "", category: str = "", sort: str = "newest"):
    scripts = list_scripts(published_only=True, q=q, category=category, sort=sort, limit=200)
    categories = list_categories(published_only=True)
    return _templates(request).TemplateResponse("scripts.html", _ctx(
        request,
        scripts=scripts,
        categories=categories,
        q=q,
        selected_category=category,
        sort=sort,
    ))


@router.get("/scripts/{script_id}", response_class=HTMLResponse)
def script_detail_page(request: Request, script_id: int):
    item = get_script(script_id)
    if not item or not item.get("published"):
        raise HTTPException(status_code=404, detail="Script not found")
    return _templates(request).TemplateResponse("script-details.html", _ctx(request, script=item))


@router.get("/updates", response_class=HTMLResponse)
def updates_page(request: Request):
    items = list_announcements(published_only=True, limit=100)
    return _templates(request).TemplateResponse("updates.html", _ctx(request, announcements=items))


@router.get("/suggestions", response_class=HTMLResponse)
def suggestions_page(request: Request):
    # keep suggestions accessible (existing feature) as its own page/section
    return _templates(request).TemplateResponse("suggestions.html", _ctx(request))
