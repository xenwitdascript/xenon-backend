# Xenon Scripts Bot API Examples

Use these from your **existing** Discord bot (already hosted on Pella). Do not expose the token publicly.

## Auth header

```http
Authorization: Bearer YOUR_BOT_API_TOKEN
Content-Type: application/json
```

## Common endpoints

- `POST /api/bot/scripts`
- `GET /api/bot/scripts`
- `GET /api/bot/scripts/{id}`
- `PUT /api/bot/scripts/{id}`
- `DELETE /api/bot/scripts/{id}`
- `POST /api/bot/scripts/{id}/publish`
- `POST /api/bot/scripts/{id}/unpublish`
- `POST /api/bot/scripts/{id}/feature?featured=true`
- `POST /api/bot/announcements`
- `GET /api/bot/announcements`
- `PUT /api/bot/announcements/{id}`
- `DELETE /api/bot/announcements/{id}`
- `GET /api/bot/settings`
- `PUT /api/bot/settings`
- `POST /api/bot/maintenance`
- `GET /api/bot/stats`
- `GET /api/bot/activity`

## Python aiohttp helper

```py
import os, aiohttp

SITE_URL = os.environ["XENON_SITE_URL"].rstrip("/")
TOKEN = os.environ["XENON_BOT_API_TOKEN"]

async def xenon_api(method, path, json=None, params=None):
    async with aiohttp.ClientSession() as session:
        async with session.request(
            method,
            f"{SITE_URL}{path}",
            headers={"Authorization": f"Bearer {TOKEN}"},
            json=json,
            params=params,
            timeout=aiohttp.ClientTimeout(total=20),
        ) as resp:
            data = await resp.json(content_type=None)
            if resp.status >= 400:
                raise RuntimeError(data.get("detail") or str(data))
            return data
```

## Example: /addscript command handler logic

```py
await xenon_api("POST", "/api/bot/scripts", json={
    "title": title,
    "description": description,
    "category": category,
    "content": content,
    "published": True,
    "featured": False
})
```

## Example: maintenance toggle

```py
await xenon_api("POST", "/api/bot/maintenance", json={
    "enabled": True,
    "message": "Maintenance in progress. Back soon."
})
```
