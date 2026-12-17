import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.templating import Jinja2Templates

from app.config import APP_NAME, STATIC_DIR, TEMPLATES_DIR
from app.database import get_all_settings, init_db, log_activity
from app.routers import admin, bot_api, public


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    log_activity("startup", "system", "Application started")
    yield


app = FastAPI(title=APP_NAME, version="2.0.0", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
app.state.templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

# CORS: public read endpoints can be used by frontend; bot uses server-to-server token auth.
# Keep permissive for GET/public usage but protected endpoints still require auth.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)


class MaintenanceMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        path = request.url.path
        # Always allow static, health, admin, bot API, and auth endpoints.
        allow_prefixes = ("/static", "/admin", "/api/bot", "/api/admin", "/health")
        if path.startswith(allow_prefixes) or path in ("/api/admin/login",):
            return await call_next(request)

        # Allow public API reads? During maintenance, block public site pages and public content APIs
        # except minimal config/health. Admin/bot can still operate.
        settings = get_all_settings()
        maintenance = settings.get("maintenance_mode") == "1"
        if maintenance:
            # allow login page assets already handled; block public pages and public APIs
            if path.startswith("/api/"):
                return JSONResponse({"detail": settings.get("maintenance_message") or "Maintenance mode is enabled."}, status_code=503)
            # return maintenance page
            templates = request.app.state.templates
            return templates.TemplateResponse("maintenance.html", {
                "request": request,
                "settings": {
                    "website_name": settings.get("website_name") or "Xenon Scripts",
                    "website_description": settings.get("website_description") or "",
                    "discord_invite": settings.get("discord_invite") or "",
                    "maintenance_message": settings.get("maintenance_message") or "We?ll be back soon.",
                    "announcement_banner": settings.get("announcement_banner") or "",
                },
            }, status_code=503)
        return await call_next(request)


app.add_middleware(MaintenanceMiddleware)

app.include_router(public.router)
app.include_router(admin.router)
app.include_router(bot_api.router)


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    # Return JSON for API calls, HTML for pages.
    if request.url.path.startswith("/api/"):
        return JSONResponse({"detail": exc.detail}, status_code=exc.status_code)
    if exc.status_code == 404:
        templates = request.app.state.templates
        settings = get_all_settings()
        return templates.TemplateResponse("404.html", {"request": request, "settings": settings, "path": request.url.path}, status_code=404)
    return JSONResponse({"detail": exc.detail}, status_code=exc.status_code)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    # Don't leak internals
    if request.url.path.startswith("/api/"):
        return JSONResponse({"detail": "Internal server error."}, status_code=500)
    templates = request.app.state.templates
    settings = get_all_settings()
    return templates.TemplateResponse("error.html", {"request": request, "settings": settings}, status_code=500)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=int(os.getenv("PORT", "8080")), reload=False)
