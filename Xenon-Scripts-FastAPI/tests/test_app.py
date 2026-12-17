import os
import importlib
from pathlib import Path

from fastapi.testclient import TestClient


def make_client(tmp_path: Path):
    os.environ["DATABASE_PATH"] = str(tmp_path / "test.db")
    os.environ["ADMIN_USERNAME"] = "admin"
    os.environ["ADMIN_PASSWORD"] = "pass123"
    os.environ["BOT_API_TOKEN"] = "bot-token"
    os.environ["SECRET_KEY"] = "test-secret"
    os.environ["DISCORD_INVITE"] = "https://discord.gg/example"

    # reload modules so config/database pick up env
    import app.config as config
    import app.database as database
    import app.security as security
    import app.routers.public as public
    import app.routers.admin as admin
    import app.routers.bot_api as bot_api
    import main
    importlib.reload(config)
    importlib.reload(database)
    importlib.reload(security)
    importlib.reload(public)
    importlib.reload(admin)
    importlib.reload(bot_api)
    importlib.reload(main)
    return TestClient(main.app)


def test_home_and_public_api(tmp_path):
    with make_client(tmp_path) as client:
        r = client.get("/")
        assert r.status_code == 200
        assert "Xenon" in r.text

        r = client.get("/api/stats")
        assert r.status_code == 200
        assert "stats" in r.json()

        r = client.get("/api/scripts")
        assert r.status_code == 200
        assert r.json()["scripts"] == []


def test_bot_api_auth_and_script_crud(tmp_path):
    with make_client(tmp_path) as client:
        # unauthorized
        r = client.get("/api/bot/scripts")
        assert r.status_code == 401

        headers = {"Authorization": "Bearer bot-token"}
        # create
        r = client.post("/api/bot/scripts", headers=headers, json={
            "title": "Test Script",
            "description": "desc",
            "category": "Utility",
            "content": "print('hi')",
            "published": True,
            "featured": True,
        })
        assert r.status_code == 200
        script = r.json()["script"]
        sid = script["id"]
        assert script["title"] == "Test Script"

        # list
        r = client.get("/api/bot/scripts", headers=headers)
        assert r.status_code == 200
        assert len(r.json()["scripts"]) == 1

        # update
        r = client.put(f"/api/bot/scripts/{sid}", headers=headers, json={"title": "Updated", "published": False})
        assert r.status_code == 200
        assert r.json()["script"]["title"] == "Updated"
        assert r.json()["script"]["published"] == 0

        # publish
        r = client.post(f"/api/bot/scripts/{sid}/publish", headers=headers)
        assert r.status_code == 200
        assert r.json()["script"]["published"] == 1

        # delete
        r = client.delete(f"/api/bot/scripts/{sid}", headers=headers)
        assert r.status_code == 200
        r = client.get("/api/bot/scripts", headers=headers)
        assert r.json()["scripts"] == []


def test_announcements_settings_maintenance(tmp_path):
    with make_client(tmp_path) as client:
        headers = {"Authorization": "Bearer bot-token"}

        r = client.post("/api/bot/announcements", headers=headers, json={
            "title": "Update",
            "description": "Hello",
            "author": "Team",
            "type": "update",
            "published": True
        })
        assert r.status_code == 200
        ann_id = r.json()["announcement"]["id"]

        r = client.get("/api/announcements")
        assert r.status_code == 200
        assert len(r.json()["announcements"]) == 1

        r = client.put("/api/bot/settings", headers=headers, json={"announcement_banner": "Banner", "website_name": "Xenon Scripts"})
        assert r.status_code == 200
        assert r.json()["settings"]["announcement_banner"] == "Banner"

        # maintenance on blocks public pages/api but allows bot api
        r = client.post("/api/bot/maintenance", headers=headers, json={"enabled": True, "message": "BRB"})
        assert r.status_code == 200

        r = client.get("/")
        assert r.status_code == 503
        assert "BRB" in r.text

        r = client.get("/api/scripts")
        assert r.status_code == 503

        # bot still works
        r = client.get("/api/bot/stats", headers=headers)
        assert r.status_code == 200

        # disable maintenance
        r = client.post("/api/bot/maintenance", headers=headers, json={"enabled": False})
        assert r.status_code == 200
        r = client.get("/")
        assert r.status_code == 200
