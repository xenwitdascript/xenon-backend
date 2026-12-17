import hmac
import os
import secrets
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import httpx
from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
DB_PATH = Path(os.getenv("DATABASE_PATH", str(BASE_DIR / "data" / "xenon.db")))
DB_PATH.parent.mkdir(parents=True, exist_ok=True)

ADMIN_KEYWORD = os.getenv("ADMIN_KEYWORD", "")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "")
DISCORD_WEBHOOK_URL = os.getenv("DISCORD_WEBHOOK_URL", "")
DISCORD_INVITE = os.getenv("DISCORD_INVITE", "https://discord.com/invite/gY5xgQy5hf")

app = FastAPI(title="Xenon Scripts", version="1.0.0")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

# In-memory bearer tokens are intentionally short-lived: a server restart signs admins out.
TOKENS: set[str] = set()


@contextmanager
def db():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    try:
        yield connection
        connection.commit()
    finally:
        connection.close()


def init_db():
    with db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS scripts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                game TEXT NOT NULL DEFAULT '',
                description TEXT NOT NULL DEFAULT '',
                content TEXT NOT NULL,
                author TEXT NOT NULL DEFAULT 'Admin',
                created_at TEXT NOT NULL
            )
        """)


@app.on_event("startup")
def startup():
    init_db()


class LoginRequest(BaseModel):
    keyword: str = Field(min_length=1, max_length=120)
    password: str = Field(min_length=1, max_length=200)


class ScriptCreate(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    game: str = Field(default="", max_length=60)
    description: str = Field(default="", max_length=160)
    content: str = Field(min_length=1, max_length=50000)


class SuggestionCreate(BaseModel):
    name: str = Field(default="Anonymous", max_length=60)
    type: str = Field(default="Suggestion", max_length=40)
    text: str = Field(min_length=5, max_length=1500)


def require_admin(authorization: Optional[str] = Header(default=None)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Admin sign-in required.")
    token = authorization[7:].strip()
    if token not in TOKENS:
        raise HTTPException(status_code=401, detail="Your admin session expired. Sign in again.")
    return token


@app.get("/")
def home():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/api/config")
def config():
    return {"discord_invite": DISCORD_INVITE}


@app.post("/api/admin/login")
def admin_login(payload: LoginRequest):
    if not ADMIN_KEYWORD or not ADMIN_PASSWORD:
        raise HTTPException(status_code=503, detail="Admin credentials are not configured in the hosting environment.")
    valid_keyword = hmac.compare_digest(payload.keyword, ADMIN_KEYWORD)
    valid_password = hmac.compare_digest(payload.password, ADMIN_PASSWORD)
    if not (valid_keyword and valid_password):
        raise HTTPException(status_code=401, detail="Incorrect keyword or password.")
    token = secrets.token_urlsafe(32)
    TOKENS.add(token)
    return {"access_token": token, "token_type": "bearer"}


@app.get("/api/scripts")
def get_scripts():
    with db() as conn:
        rows = conn.execute("SELECT * FROM scripts ORDER BY created_at DESC, id DESC").fetchall()
    return {"scripts": [dict(row) for row in rows]}


@app.post("/api/scripts")
def create_script(payload: ScriptCreate, _admin=Depends(require_admin)):
    created_at = datetime.now(timezone.utc).isoformat()
    with db() as conn:
        cursor = conn.execute(
            "INSERT INTO scripts (name, game, description, content, author, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (payload.name.strip(), payload.game.strip(), payload.description.strip(),
             payload.content.strip(), "Admin", created_at)
        )
        script_id = cursor.lastrowid
        row = conn.execute("SELECT * FROM scripts WHERE id = ?", (script_id,)).fetchone()
    return {"script": dict(row)}


@app.delete("/api/scripts/{script_id}")
def delete_script(script_id: int, _admin=Depends(require_admin)):
    with db() as conn:
        cursor = conn.execute("DELETE FROM scripts WHERE id = ?", (script_id,))
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Script not found.")
    return {"ok": True}


@app.post("/api/suggestions")
async def send_suggestion(payload: SuggestionCreate):
    if not DISCORD_WEBHOOK_URL:
        raise HTTPException(status_code=503, detail="Suggestions are not configured yet. Please use the Discord community link.")
    text = payload.text.strip()
    fields = [
        {"name": "Type", "value": payload.type.strip() or "Suggestion", "inline": True},
        {"name": "From", "value": payload.name.strip() or "Anonymous", "inline": True},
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
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }],
    }
    try:
        async with httpx.AsyncClient(timeout=12) as client:
            response = await client.post(DISCORD_WEBHOOK_URL, json=body)
            response.raise_for_status()
    except httpx.HTTPError:
        raise HTTPException(status_code=502, detail="Could not deliver the suggestion to Discord.")
    return {"ok": True}
