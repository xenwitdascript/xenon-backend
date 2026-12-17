# Xenon Scripts — FastAPI edition

This package turns the supplied Xenon Scripts HTML page into a FastAPI application.
The existing visual design and tabs are retained. Script data is stored in SQLite
on the server, admin-only changes are protected by backend authentication, and
suggestions are sent to Discord from the backend (so the webhook is not exposed
in browser code).

## Project layout

```text
.
├── main.py
├── requirements.txt
├── .env.example
├── Procfile
├── runtime.txt
├── data/                 # created automatically; SQLite database lives here
└── static/
    ├── index.html
    └── app.js
```

## Environment variables

Set these in your hosting provider's environment/secrets settings:

- `ADMIN_KEYWORD`: your new private admin keyword
- `ADMIN_PASSWORD`: your new private admin password
- `DISCORD_WEBHOOK_URL`: a newly-created Discord webhook URL (optional; suggestions
  will show a setup message until configured)
- `DISCORD_INVITE`: optional invite URL; defaults to the invite in the supplied page
- `DATABASE_PATH`: optional SQLite file path; defaults to `./data/xenon.db`
- `PORT`: normally supplied by the hosting provider

**Do not put secrets in `static/`, HTML, JavaScript, or a public repository.**
The original uploaded HTML contained an admin keyword/password and a Discord
webhook URL. Treat the webhook as exposed: delete/rotate it in Discord and use
the replacement only as `DISCORD_WEBHOOK_URL`. Choose new admin credentials;
do not reuse the values from the original file.

## Run locally

Python 3.10+ is recommended.

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
```

Set environment variables before starting. For example, macOS/Linux:

```bash
export ADMIN_KEYWORD="choose-a-new-keyword"
export ADMIN_PASSWORD="choose-a-long-new-password"
export DISCORD_WEBHOOK_URL="https://discord.com/api/webhooks/REPLACE_ME"
uvicorn main:app --host 0.0.0.0 --port 8000
```

Windows PowerShell:

```powershell
$env:ADMIN_KEYWORD="choose-a-new-keyword"
$env:ADMIN_PASSWORD="choose-a-long-new-password"
$env:DISCORD_WEBHOOK_URL="https://discord.com/api/webhooks/REPLACE_ME"
uvicorn main:app --host 0.0.0.0 --port 8000
```

Open `http://localhost:8000`.

## Pella / free hosting deployment

Create a Python web app using the hosting provider's FastAPI/Python option.
Upload this ZIP and configure:

- Install command: `pip install -r requirements.txt`
- Start command: `uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000}`

If the provider requires a fixed start command, use its documented port variable
syntax. Add the environment variables listed above in its Secrets/Environment
Variables panel, not in source files.

### Important free-tier storage note

SQLite needs persistent disk storage. Some free hosting plans delete local files
when the app restarts or redeploys. If Pella's free tier has an ephemeral filesystem,
scripts may reset after a restart. Use a persistent volume or a hosted database if
the plan provides one. The app uses `DATABASE_PATH` so you can point it at the
provider's persistent directory.

## Routes

- `GET /` — website
- `GET /health` — health check
- `GET /api/scripts` — public script list
- `POST /api/admin/login` — verifies admin keyword and password
- `POST /api/scripts` — admin-only script creation
- `DELETE /api/scripts/{id}` — admin-only deletion
- `POST /api/suggestions` — sends suggestion to configured Discord webhook

## Notes

- Admin sessions are kept in server memory and end when the server restarts.
- This package does not execute uploaded Roblox/Lua code; it only stores and displays
  script text for visitors to copy.
- The Discord invite link is a public link and remains in the frontend.
