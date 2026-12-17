from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from ..config import SESSION_COOKIE
from ..database import (
    count_announcements,
    count_scripts,
    create_announcement,
    create_script,
    delete_announcement,
    delete_script,
    get_all_settings,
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
from ..models import AnnouncementCreate, AnnouncementUpdate, ScriptCreate, ScriptUpdate, SettingsUpdate
from ..security import admin_password_is_configured, get_admin_from_request, require_admin, sign_session, verify_admin_credentials

router = APIRouter()


def _templates(request: Request):
    return request.app.state.templates


def _ctx(request: Request, **extra):
    base = {"request": request, "settings": get_all_settings(), "path": request.url.path}
    base.update(extra)
    return base


@router.get("/admin/login", response_class=HTMLResponse)
def admin_login_page(request: Request, error: str = ""):
    if get_admin_from_request(request):
        return RedirectResponse(url="/admin", status_code=303)
    return _templates(request).TemplateResponse("admin-login.html", _ctx(request, error=error, configured=admin_password_is_configured()))


@router.post("/admin/login")
def admin_login(request: Request, username: str = Form(...), password: str = Form(...)):
    if not admin_password_is_configured():
        return _templates(request).TemplateResponse("admin-login.html", _ctx(request, error="Admin credentials are not configured in the server environment.", configured=False), status_code=503)
    if not verify_admin_credentials(username.strip(), password):
        log_activity("admin_login_failed", username.strip() or "unknown", "Failed admin login attempt")
        return _templates(request).TemplateResponse("admin-login.html", _ctx(request, error="Invalid username or password.", configured=True), status_code=401)
    token = sign_session({"role": "admin", "username": username.strip()})
    resp = RedirectResponse(url="/admin", status_code=303)
    resp.set_cookie(SESSION_COOKIE, token, httponly=True, samesite="lax", secure=False, max_age=60*60*12, path="/")
    log_activity("admin_login", username.strip(), "Admin signed in")
    return resp


@router.post("/admin/logout")
def admin_logout(request: Request):
    admin = get_admin_from_request(request)
    if admin:
        log_activity("admin_logout", admin.get("username", "admin"), "Admin signed out")
    resp = RedirectResponse(url="/admin/login", status_code=303)
    resp.delete_cookie(SESSION_COOKIE, path="/")
    return resp


@router.get("/admin", response_class=HTMLResponse)
def admin_dashboard(request: Request):
    admin = get_admin_from_request(request)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=303)
    scripts = list_scripts(published_only=False, sort='updated', limit=500)
    announcements = list_announcements(published_only=False, limit=200)
    return _templates(request).TemplateResponse("admin-dashboard.html", _ctx(
        request,
        admin=admin,
        stats=get_stats(),
        scripts=scripts,
        announcements=announcements,
        activity=get_recent_activity(25),
    ))


# --- JSON admin API (used by dashboard JS) ---

@router.get("/api/admin/me")
def admin_me(admin=Depends(require_admin)):
    return {"ok": True, "admin": {"username": admin.get("username", "admin")}}


@router.get("/api/admin/stats")
def admin_stats(admin=Depends(require_admin)):
    return {"stats": get_stats(), "recent_activity": get_recent_activity(20)}


@router.get("/api/admin/scripts")
def admin_list_scripts(admin=Depends(require_admin)):
    return {"scripts": list_scripts(published_only=False, sort='updated', limit=500)}


@router.post("/api/admin/scripts")
def admin_create_script(payload: ScriptCreate, admin=Depends(require_admin)):
    item = create_script(payload.model_dump())
    log_activity("script_create", admin.get("username","admin"), f"Created script #{item['id']}: {item['title']}")
    return {"script": item}


@router.put("/api/admin/scripts/{script_id}")
def admin_update_script(script_id: int, payload: ScriptUpdate, admin=Depends(require_admin)):
    item = update_script(script_id, {k:v for k,v in payload.model_dump().items() if v is not None})
    if not item:
        raise HTTPException(status_code=404, detail="Script not found.")
    log_activity("script_update", admin.get("username","admin"), f"Updated script #{script_id}: {item['title']}")
    return {"script": item}


@router.delete("/api/admin/scripts/{script_id}")
def admin_delete_script(script_id: int, admin=Depends(require_admin)):
    existing = get_script(script_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Script not found.")
    delete_script(script_id)
    log_activity("script_delete", admin.get("username","admin"), f"Deleted script #{script_id}: {existing['title']}")
    return {"ok": True}


@router.get("/api/admin/announcements")
def admin_list_announcements(admin=Depends(require_admin)):
    return {"announcements": list_announcements(published_only=False, limit=200)}


@router.post("/api/admin/announcements")
def admin_create_announcement(payload: AnnouncementCreate, admin=Depends(require_admin)):
    item = create_announcement(payload.model_dump())
    log_activity("announcement_create", admin.get("username","admin"), f"Created announcement #{item['id']}: {item['title']}")
    return {"announcement": item}


@router.put("/api/admin/announcements/{announcement_id}")
def admin_update_announcement(announcement_id: int, payload: AnnouncementUpdate, admin=Depends(require_admin)):
    item = update_announcement(announcement_id, {k:v for k,v in payload.model_dump().items() if v is not None})
    if not item:
        raise HTTPException(status_code=404, detail="Announcement not found.")
    log_activity("announcement_update", admin.get("username","admin"), f"Updated announcement #{announcement_id}: {item['title']}")
    return {"announcement": item}


@router.delete("/api/admin/announcements/{announcement_id}")
def admin_delete_announcement(announcement_id: int, admin=Depends(require_admin)):
    existing = get_announcement(announcement_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Announcement not found.")
    delete_announcement(announcement_id)
    log_activity("announcement_delete", admin.get("username","admin"), f"Deleted announcement #{announcement_id}: {existing['title']}")
    return {"ok": True}


@router.get("/api/admin/settings")
def admin_get_settings(admin=Depends(require_admin)):
    return {"settings": get_all_settings()}


@router.put("/api/admin/settings")
def admin_update_settings(payload: SettingsUpdate, admin=Depends(require_admin)):
    data = {}
    for k, v in payload.model_dump().items():
        if v is None:
            continue
        if isinstance(v, bool):
            data[k] = '1' if v else '0'
        else:
            data[k] = str(v)
    if data:
        set_settings(data)
        log_activity("settings_update", admin.get("username","admin"), "Updated website settings: " + ", ".join(sorted(data.keys())))
    return {"settings": get_all_settings()}
