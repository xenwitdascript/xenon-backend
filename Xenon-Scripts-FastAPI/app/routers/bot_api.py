from fastapi import APIRouter, Depends, HTTPException, Query

from ..database import (
    create_announcement,
    create_script,
    delete_announcement,
    delete_script,
    get_all_settings,
    get_announcement,
    get_recent_activity,
    get_script,
    get_setting,
    get_stats,
    list_announcements,
    list_scripts,
    log_activity,
    set_setting,
    set_settings,
    update_announcement,
    update_script,
)
from ..models import AnnouncementCreate, AnnouncementUpdate, MaintenanceRequest, ScriptCreate, ScriptUpdate, SettingsUpdate
from ..security import require_bot_api

router = APIRouter(prefix="/api/bot", dependencies=[Depends(require_bot_api)], tags=["bot-api"])


# ---------- Scripts ----------

@router.get("/scripts")
def bot_list_scripts(
    q: str = "",
    category: str = "",
    sort: str = Query("newest", pattern="^(newest|oldest|alpha|updated)$"),
    published: str = "all",  # all|true|false
    limit: int = Query(100, ge=1, le=500),
):
    published_only = False
    if published.lower() in ("true", "1", "published"):
        items = list_scripts(published_only=True, q=q, category=category, sort=sort, limit=limit)
    elif published.lower() in ("false", "0", "draft", "drafts"):
        items = [s for s in list_scripts(published_only=False, q=q, category=category, sort=sort, limit=limit) if not s.get("published")]
    else:
        items = list_scripts(published_only=False, q=q, category=category, sort=sort, limit=limit)
    return {"ok": True, "scripts": items, "count": len(items)}


@router.post("/scripts")
def bot_create_script(payload: ScriptCreate):
    item = create_script(payload.model_dump())
    log_activity("script_create", "discord-bot", f"Bot created script #{item['id']}: {item['title']}")
    return {"ok": True, "script": item}


@router.get("/scripts/{script_id}")
def bot_get_script(script_id: int):
    item = get_script(script_id)
    if not item:
        raise HTTPException(status_code=404, detail="Script not found.")
    return {"ok": True, "script": item}


@router.put("/scripts/{script_id}")
def bot_update_script(script_id: int, payload: ScriptUpdate):
    data = {k: v for k, v in payload.model_dump().items() if v is not None}
    item = update_script(script_id, data)
    if not item:
        raise HTTPException(status_code=404, detail="Script not found.")
    log_activity("script_update", "discord-bot", f"Bot updated script #{script_id}: {item['title']}")
    return {"ok": True, "script": item}


@router.delete("/scripts/{script_id}")
def bot_delete_script(script_id: int):
    existing = get_script(script_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Script not found.")
    delete_script(script_id)
    log_activity("script_delete", "discord-bot", f"Bot deleted script #{script_id}: {existing['title']}")
    return {"ok": True, "deleted_id": script_id}


@router.post("/scripts/{script_id}/publish")
def bot_publish_script(script_id: int):
    item = update_script(script_id, {"published": True})
    if not item:
        raise HTTPException(status_code=404, detail="Script not found.")
    log_activity("script_publish", "discord-bot", f"Bot published script #{script_id}: {item['title']}")
    return {"ok": True, "script": item}


@router.post("/scripts/{script_id}/unpublish")
def bot_unpublish_script(script_id: int):
    item = update_script(script_id, {"published": False})
    if not item:
        raise HTTPException(status_code=404, detail="Script not found.")
    log_activity("script_unpublish", "discord-bot", f"Bot unpublished script #{script_id}: {item['title']}")
    return {"ok": True, "script": item}


@router.post("/scripts/{script_id}/feature")
def bot_feature_script(script_id: int, featured: bool = True):
    item = update_script(script_id, {"featured": featured})
    if not item:
        raise HTTPException(status_code=404, detail="Script not found.")
    log_activity("script_feature", "discord-bot", f"Bot set featured={featured} for script #{script_id}: {item['title']}")
    return {"ok": True, "script": item}


# ---------- Announcements ----------

@router.get("/announcements")
def bot_list_announcements(limit: int = Query(100, ge=1, le=200), published: str = "all"):
    if published.lower() in ("true", "1", "published"):
        items = list_announcements(published_only=True, limit=limit)
    elif published.lower() in ("false", "0", "draft", "drafts"):
        items = [a for a in list_announcements(published_only=False, limit=limit) if not a.get("published")]
    else:
        items = list_announcements(published_only=False, limit=limit)
    return {"ok": True, "announcements": items, "count": len(items)}


@router.post("/announcements")
def bot_create_announcement(payload: AnnouncementCreate):
    item = create_announcement(payload.model_dump())
    log_activity("announcement_create", "discord-bot", f"Bot created announcement #{item['id']}: {item['title']}")
    return {"ok": True, "announcement": item}


@router.get("/announcements/{announcement_id}")
def bot_get_announcement(announcement_id: int):
    item = get_announcement(announcement_id)
    if not item:
        raise HTTPException(status_code=404, detail="Announcement not found.")
    return {"ok": True, "announcement": item}


@router.put("/announcements/{announcement_id}")
def bot_update_announcement(announcement_id: int, payload: AnnouncementUpdate):
    data = {k: v for k, v in payload.model_dump().items() if v is not None}
    item = update_announcement(announcement_id, data)
    if not item:
        raise HTTPException(status_code=404, detail="Announcement not found.")
    log_activity("announcement_update", "discord-bot", f"Bot updated announcement #{announcement_id}: {item['title']}")
    return {"ok": True, "announcement": item}


@router.delete("/announcements/{announcement_id}")
def bot_delete_announcement(announcement_id: int):
    existing = get_announcement(announcement_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Announcement not found.")
    delete_announcement(announcement_id)
    log_activity("announcement_delete", "discord-bot", f"Bot deleted announcement #{announcement_id}: {existing['title']}")
    return {"ok": True, "deleted_id": announcement_id}


@router.post("/announcements/{announcement_id}/publish")
def bot_publish_announcement(announcement_id: int):
    item = update_announcement(announcement_id, {"published": True})
    if not item:
        raise HTTPException(status_code=404, detail="Announcement not found.")
    log_activity("announcement_publish", "discord-bot", f"Bot published announcement #{announcement_id}")
    return {"ok": True, "announcement": item}


@router.post("/announcements/{announcement_id}/unpublish")
def bot_unpublish_announcement(announcement_id: int):
    item = update_announcement(announcement_id, {"published": False})
    if not item:
        raise HTTPException(status_code=404, detail="Announcement not found.")
    log_activity("announcement_unpublish", "discord-bot", f"Bot unpublished announcement #{announcement_id}")
    return {"ok": True, "announcement": item}


# ---------- Settings / Maintenance / Stats ----------

@router.get("/settings")
def bot_get_settings():
    return {"ok": True, "settings": get_all_settings()}


@router.put("/settings")
def bot_update_settings(payload: SettingsUpdate):
    data = {}
    for k, v in payload.model_dump().items():
        if v is None:
            continue
        data[k] = ('1' if v else '0') if isinstance(v, bool) else str(v)
    if data:
        set_settings(data)
        log_activity("settings_update", "discord-bot", "Bot updated settings: " + ", ".join(sorted(data.keys())))
    return {"ok": True, "settings": get_all_settings()}


@router.post("/maintenance")
def bot_set_maintenance(payload: MaintenanceRequest):
    set_setting('maintenance_mode', '1' if payload.enabled else '0')
    if payload.message is not None:
        set_setting('maintenance_message', payload.message.strip())
    log_activity("maintenance", "discord-bot", f"Bot set maintenance_mode={'on' if payload.enabled else 'off'}")
    return {"ok": True, "settings": get_all_settings()}


@router.get("/stats")
def bot_stats():
    return {"ok": True, "stats": get_stats()}


@router.get("/activity")
def bot_activity(limit: int = Query(20, ge=1, le=100)):
    return {"ok": True, "activity": get_recent_activity(limit)}
