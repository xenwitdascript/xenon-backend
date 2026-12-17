# Xenon Scripts (FastAPI)

A complete, deployable FastAPI website for **Xenon Scripts** with:

- Public homepage, script library, script details, updates, and suggestions pages
- Admin dashboard (session login) for scripts/announcements/settings/maintenance
- SQLite database (auto-initialized, with migration from the original simple schema)
- Secure Discord bot API (token-authenticated) so your **existing** Pella-hosted bot can manage the site
- Pella-ready deployment files (`Procfile`, `requirements.txt`, `runtime.txt`)

> This project is designed for **legitimate Roblox development/educational scripts**. It does not include exploit/cheat bypass functionality.

## Project structure

```text
Xenon-Scripts-FastAPI/
??? main.py
??? requirements.txt
??? Procfile
??? runtime.txt
??? .env.example
??? README.md
??? app/
?   ??? __init__.py
?   ??? config.py
?   ??? database.py
?   ??? models.py
?   ??? security.py
?   ??? routers/
?       ??? __init__.py
?       ??? public.py
?       ??? admin.py
?       ??? bot_api.py
??? static/
?   ??? css/style.css
?   ??? js/app.js
?   ??? js/home.js
?   ??? js/suggestions.js
?   ??? js/admin.js
?   ??? images/
??? templates/
?   ??? base.html
?   ??? index.html
?   ??? scripts.html
?   ??? script-details.html
?   ??? updates.html
?   ??? suggestions.html
?   ??? admin-login.html
?   ??? admin-dashboard.html
?   ??? maintenance.html
?   ??? 404.html
?   ??? error.html
??? data/
?   ??? .gitkeep
??? tests/
    ??? test_app.py
```

## What was preserved/improved from the original upload

Preserved:
- Xenon Scripts branding/name and dark aesthetic
- Script library with copy buttons
- Admin-managed scripts (add/delete) ? now full CRUD + publish/feature
- Discord invite link
- Suggestions form that forwards to a Discord webhook (if configured)

Improved/fixed:
- Replaced fragile in-memory token-only admin flow with proper admin login (username/password) + signed session cookie
- Added real database models for scripts, announcements, settings, and activity log
- Added script details page, updates page, search/filter/sort, featured scripts, stats
- Added maintenance mode, settings management, and announcement management
- Added secure bot API for the existing Discord bot (no second bot)
- Removed hardcoded secrets from frontend; all secrets via environment variables
- Added deployment files and documentation

## Environment variables

Copy `.env.example` to `.env` for local dev (never commit real secrets).

- `ADMIN_USERNAME` ? admin login username
- `ADMIN_PASSWORD` ? admin login password (simple setup). For stronger setup use `ADMIN_PASSWORD_HASH`.
- `ADMIN_PASSWORD_HASH` ? optional pbkdf2 hash (`pbkdf2_sha256$...`) instead of plain password
- `BOT_API_TOKEN` ? secret token for your existing Discord bot to call `/api/bot/*`
- `SECRET_KEY` ? long random string for session signing
- `DISCORD_INVITE` ? default Discord invite URL
- `DISCORD_WEBHOOK_URL` ? optional webhook for suggestions form
- `DATABASE_PATH` ? SQLite path (default `./data/xenon.db`)
- `APP_NAME` / `APP_ENV`

## Local run

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt

# set env vars (or create .env and load them in your shell)
# minimum for admin:
set ADMIN_USERNAME=admin
set ADMIN_PASSWORD=change-me
set BOT_API_TOKEN=change-me-too
set SECRET_KEY=long-random-secret

uvicorn main:app --reload --host 0.0.0.0 --port 8080
```

Open: `http://localhost:8080`

## Deploy on Pella (FastAPI hosting)

1. Create a new Pella FastAPI app (or use your existing web app project).
2. Upload this project files (or connect the repo/folder).
3. Ensure these files are present:
   - `requirements.txt`
   - `Procfile`
   - `runtime.txt` (optional but included)
   - `main.py`
4. Set environment variables in Pella:
   - `ADMIN_USERNAME`
   - `ADMIN_PASSWORD` (or `ADMIN_PASSWORD_HASH`)
   - `BOT_API_TOKEN`
   - `SECRET_KEY`
   - `DISCORD_INVITE`
   - `DISCORD_WEBHOOK_URL` (optional)
   - `DATABASE_PATH` (optional; default `./data/xenon.db`)
5. Start command / Procfile:
   ```text
   web: uvicorn main:app --host 0.0.0.0 --port ${PORT:-8080}
   ```
   Use the `uvicorn` command above (recommended). Avoid `fastapi run` unless your platform/runtime includes FastAPI CLI standard extras; on some Pella runtimes `fastapi run` fails with a `fastapi[standard]` error.
6. Deploy and open the app URL.

### Important: SQLite persistence on Pella free hosting

This project uses **SQLite** by default for simple deployment. On some free hosting environments, local disk storage may be **ephemeral** (data can be lost on restart/redeploy). If Pella does not guarantee persistent disk for your app, you should use a persistent external database.

Recommended persistent option:
- Use a managed Postgres/Turso/other persistent DB.
- Adapt `app/database.py` to use that DB (or swap to SQLAlchemy/SQLModel).
- Keep the same API/routes.

The code is structured so the DB layer is isolated in `app/database.py`.

## Admin dashboard

- Login page: `/admin/login`
- Dashboard: `/admin`
- Uses server-side session cookie after login.
- Can manage scripts, announcements, settings, maintenance mode.

## Public API endpoints (read-only)

- `GET /api/config`
- `GET /api/settings`
- `GET /api/stats`
- `GET /api/scripts?q=&category=&sort=newest|oldest|alpha|updated&featured=false`
- `GET /api/scripts/{id}`
- `GET /api/categories`
- `GET /api/announcements`
- `GET /api/announcements/{id}`
- `POST /api/suggestions`

## Bot API (for your existing Discord bot)

The bot API is protected by a token. **Do not expose this token in frontend code.**

Send either:
- `Authorization: Bearer <BOT_API_TOKEN>` (recommended)
- or `X-API-Key: <BOT_API_TOKEN>`

Base path: `/api/bot`

### Script endpoints

- `POST /api/bot/scripts` ? create script
- `GET /api/bot/scripts` ? list scripts (`q`, `category`, `sort`, `published=all|true|false`)
- `GET /api/bot/scripts/{script_id}` ? get one
- `PUT /api/bot/scripts/{script_id}` ? update
- `DELETE /api/bot/scripts/{script_id}` ? delete
- `POST /api/bot/scripts/{script_id}/publish`
- `POST /api/bot/scripts/{script_id}/unpublish`
- `POST /api/bot/scripts/{script_id}/feature?featured=true|false`

### Announcement endpoints

- `POST /api/bot/announcements`
- `GET /api/bot/announcements`
- `GET /api/bot/announcements/{announcement_id}`
- `PUT /api/bot/announcements/{announcement_id}`
- `DELETE /api/bot/announcements/{announcement_id}`
- `POST /api/bot/announcements/{announcement_id}/publish`
- `POST /api/bot/announcements/{announcement_id}/unpublish`

### Settings / maintenance / stats

- `GET /api/bot/settings`
- `PUT /api/bot/settings`
- `POST /api/bot/maintenance`
- `GET /api/bot/stats`
- `GET /api/bot/activity?limit=20`

## Example bot HTTP requests

Replace `https://your-xenon-site.example` and `YOUR_BOT_API_TOKEN`.

### Create a script

```bash
curl -X POST "https://your-xenon-site.example/api/bot/scripts" \
  -H "Authorization: Bearer YOUR_BOT_API_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "My Script",
    "description": "Example educational script",
    "category": "Utility",
    "content": "print(\"hello\")",
    "published": true,
    "featured": false
  }'
```

### Edit a script

```bash
curl -X PUT "https://your-xenon-site.example/api/bot/scripts/1" \
  -H "Authorization: Bearer YOUR_BOT_API_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"description":"Updated description","published":true}'
```

### Delete a script

```bash
curl -X DELETE "https://your-xenon-site.example/api/bot/scripts/1" \
  -H "Authorization: Bearer YOUR_BOT_API_TOKEN"
```

### Publish / unpublish / feature

```bash
curl -X POST "https://your-xenon-site.example/api/bot/scripts/1/publish" -H "Authorization: Bearer YOUR_BOT_API_TOKEN"
curl -X POST "https://your-xenon-site.example/api/bot/scripts/1/unpublish" -H "Authorization: Bearer YOUR_BOT_API_TOKEN"
curl -X POST "https://your-xenon-site.example/api/bot/scripts/1/feature?featured=true" -H "Authorization: Bearer YOUR_BOT_API_TOKEN"
```

### Create announcement

```bash
curl -X POST "https://your-xenon-site.example/api/bot/announcements" \
  -H "Authorization: Bearer YOUR_BOT_API_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Website Update",
    "description": "New scripts were added.",
    "author": "Xenon Team",
    "type": "update",
    "published": true
  }'
```

### Enable/disable maintenance

```bash
curl -X POST "https://your-xenon-site.example/api/bot/maintenance" \
  -H "Authorization: Bearer YOUR_BOT_API_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"enabled": true, "message": "We are updating Xenon Scripts. Back soon."}'
```

### Update settings

```bash
curl -X PUT "https://your-xenon-site.example/api/bot/settings" \
  -H "Authorization: Bearer YOUR_BOT_API_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "website_name": "Xenon Scripts",
    "discord_invite": "https://discord.gg/yourinvite",
    "announcement_banner": "New scripts just dropped!"
  }'
```

### Get stats

```bash
curl "https://your-xenon-site.example/api/bot/stats" \
  -H "Authorization: Bearer YOUR_BOT_API_TOKEN"
```

## Discord bot integration notes (for your existing bot)

Because your bot is already hosted on Pella, integrate it by making HTTP requests to this website's API.

### Python (discord.py / aiohttp) example

```py
import os
import aiohttp

SITE_URL = os.environ["XENON_SITE_URL"].rstrip("/")
BOT_API_TOKEN = os.environ["XENON_BOT_API_TOKEN"]

async def xenon_api(method: str, path: str, *, json=None, params=None):
    url = f"{SITE_URL}{path}"
    headers = {"Authorization": f"Bearer {BOT_API_TOKEN}"}
    async with aiohttp.ClientSession() as session:
        async with session.request(method, url, headers=headers, json=json, params=params, timeout=20) as resp:
            data = await resp.json()
            if resp.status >= 400:
                raise RuntimeError(data.get("detail", f"HTTP {resp.status}"))
            return data

# Example usage in a command:
# await xenon_api("POST", "/api/bot/scripts", json={"title":"Test","description":"...","category":"Utility","content":"print('hi')","published":True})
```

### Node.js (discord.js) example

```js
const SITE_URL = process.env.XENON_SITE_URL.replace(/\/$/, "");
const TOKEN = process.env.XENON_BOT_API_TOKEN;

async function xenonApi(method, path, body) {
  const res = await fetch(`${SITE_URL}${path}`, {
    method,
    headers: {
      "Authorization": `Bearer ${TOKEN}`,
      "Content-Type": "application/json",
    },
    body: body ? JSON.stringify(body) : undefined,
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
  return data;
}
```

## Security notes

- Bot API requires `BOT_API_TOKEN` and is checked on every bot endpoint.
- Admin dashboard uses username/password + signed HTTP-only session cookie.
- No secrets are exposed to frontend JS.
- SQL uses parameterized queries.
- Input is validated with Pydantic models.
- If you ever exposed a Discord webhook/token/password publicly before, rotate/regenerate it.

## Testing

```bash
pip install -r requirements.txt
pytest -q
```

## Notes / limitations

- SQLite is simple but may not persist on free ephemeral hosting. Use an external persistent DB for guaranteed persistence.
- The suggestions form requires `DISCORD_WEBHOOK_URL` to be configured. If not configured, the site shows a clear error and provides the Discord link.
- This site is intended for legitimate development/educational scripts only.
