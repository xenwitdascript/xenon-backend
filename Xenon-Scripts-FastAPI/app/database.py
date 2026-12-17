import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .config import DATABASE_PATH

DB_PATH = Path(DATABASE_PATH)
DB_PATH.parent.mkdir(parents=True, exist_ok=True)


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


@contextmanager
def db():
    conn = sqlite3.connect(DB_PATH, timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with db() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS scripts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                category TEXT NOT NULL DEFAULT 'General',
                content TEXT NOT NULL DEFAULT '',
                published INTEGER NOT NULL DEFAULT 1,
                featured INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS announcements (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                author TEXT NOT NULL DEFAULT 'Admin',
                type TEXT NOT NULL DEFAULT 'update',
                published INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS activity_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                action TEXT NOT NULL,
                actor TEXT NOT NULL DEFAULT 'system',
                description TEXT NOT NULL DEFAULT '',
                timestamp TEXT NOT NULL
            );
            """
        )
        defaults = {
            'website_name': 'Xenon Scripts',
            'website_description': 'A modern platform for legitimate Roblox development and educational scripts.',
            'discord_invite': '',
            'maintenance_mode': '0',
            'maintenance_message': 'Xenon Scripts is currently being updated. Please check back soon.',
            'announcement_banner': '',
            'featured_script_id': '',
        }
        for k, v in defaults.items():
            conn.execute("INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)", (k, v))

        # Migrate old schema (uploaded project used name/game/content/author)
        cols = {r['name'] for r in conn.execute("PRAGMA table_info(scripts)").fetchall()}
        if 'name' in cols and 'title' not in cols:
            conn.execute("ALTER TABLE scripts RENAME TO scripts_old")
            conn.execute("""
                CREATE TABLE scripts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    description TEXT NOT NULL DEFAULT '',
                    category TEXT NOT NULL DEFAULT 'General',
                    content TEXT NOT NULL DEFAULT '',
                    published INTEGER NOT NULL DEFAULT 1,
                    featured INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
            """)
            rows = conn.execute("SELECT * FROM scripts_old").fetchall()
            for r in rows:
                created = r['created_at'] if 'created_at' in r.keys() else utc_now()
                game = (r['game'] if 'game' in r.keys() else '') or 'General'
                name = r['name'] if 'name' in r.keys() else 'Untitled'
                desc = r['description'] if 'description' in r.keys() else ''
                content_val = r['content'] if 'content' in r.keys() else ''
                conn.execute(
                    """INSERT INTO scripts (id,title,description,category,content,published,featured,created_at,updated_at)
                       VALUES (?,?,?,?,?,?,?,?,?)""",
                    (r['id'], name, desc, game, content_val, 1, 0, created, created),
                )
            conn.execute("DROP TABLE scripts_old")


def row_to_dict(row):
    if row is None:
        return None
    return dict(row)


def rows_to_dicts(rows):
    return [dict(r) for r in rows]


def get_setting(key: str, default: str = '') -> str:
    with db() as conn:
        row = conn.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
    return row['value'] if row else default


def get_all_settings() -> dict[str, str]:
    with db() as conn:
        rows = conn.execute("SELECT key, value FROM settings").fetchall()
    return {r['key']: r['value'] for r in rows}


def set_setting(key: str, value: str):
    with db() as conn:
        conn.execute(
            "INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (key, str(value)),
        )


def set_settings(data: dict[str, Any]):
    with db() as conn:
        for k, v in data.items():
            conn.execute(
                "INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                (str(k), str(v)),
            )


def log_activity(action: str, actor: str, description: str = ''):
    with db() as conn:
        conn.execute(
            "INSERT INTO activity_log(action, actor, description, timestamp) VALUES (?,?,?,?)",
            (action, actor, description, utc_now()),
        )


def get_recent_activity(limit: int = 20) -> list[dict]:
    with db() as conn:
        rows = conn.execute(
            "SELECT * FROM activity_log ORDER BY id DESC LIMIT ?",
            (max(1, min(limit, 100)),),
        ).fetchall()
    return rows_to_dicts(rows)


def list_scripts(*, published_only: bool = False, q: str = '', category: str = '', featured_only: bool = False,
                 sort: str = 'newest', limit: int = 200, offset: int = 0) -> list[dict]:
    where = []
    params: list[Any] = []
    if published_only:
        where.append('published = 1')
    if featured_only:
        where.append('featured = 1')
    if category:
        where.append('LOWER(category) = LOWER(?)')
        params.append(category.strip())
    if q:
        like = f"%{q.strip().lower()}%"
        where.append('(LOWER(title) LIKE ? OR LOWER(description) LIKE ? OR LOWER(category) LIKE ? OR LOWER(content) LIKE ?)')
        params.extend([like, like, like, like])
    order = 'created_at DESC, id DESC'
    if sort == 'oldest':
        order = 'created_at ASC, id ASC'
    elif sort == 'alpha':
        order = 'LOWER(title) ASC, id DESC'
    elif sort == 'updated':
        order = 'updated_at DESC, id DESC'
    sql = 'SELECT * FROM scripts'
    if where:
        sql += ' WHERE ' + ' AND '.join(where)
    sql += f' ORDER BY {order} LIMIT ? OFFSET ?'
    params.extend([max(1, min(limit, 500)), max(0, offset)])
    with db() as conn:
        rows = conn.execute(sql, params).fetchall()
    return rows_to_dicts(rows)


def get_script(script_id: int):
    with db() as conn:
        row = conn.execute('SELECT * FROM scripts WHERE id=?', (script_id,)).fetchone()
    return row_to_dict(row)


def create_script(data: dict) -> dict:
    now = utc_now()
    with db() as conn:
        cur = conn.execute(
            """INSERT INTO scripts(title,description,category,content,published,featured,created_at,updated_at)
               VALUES (?,?,?,?,?,?,?,?)""",
            (
                data['title'].strip(),
                (data.get('description') or '').strip(),
                ((data.get('category') or 'General').strip() or 'General'),
                (data.get('content') or '').strip(),
                1 if data.get('published', True) else 0,
                1 if data.get('featured', False) else 0,
                now, now,
            ),
        )
        row = conn.execute('SELECT * FROM scripts WHERE id=?', (cur.lastrowid,)).fetchone()
    return row_to_dict(row)


def update_script(script_id: int, data: dict):
    existing = get_script(script_id)
    if not existing:
        return None
    merged = {
        'title': data.get('title', existing['title']),
        'description': data.get('description', existing['description']),
        'category': data.get('category', existing['category']),
        'content': data.get('content', existing['content']),
        'published': existing['published'] if data.get('published') is None else (1 if data.get('published') else 0),
        'featured': existing['featured'] if data.get('featured') is None else (1 if data.get('featured') else 0),
    }
    with db() as conn:
        conn.execute(
            """UPDATE scripts SET title=?,description=?,category=?,content=?,published=?,featured=?,updated_at=? WHERE id=?""",
            (
                str(merged['title']).strip(),
                str(merged['description'] or '').strip(),
                (str(merged['category']).strip() or 'General'),
                str(merged['content'] or '').strip(),
                int(merged['published']), int(merged['featured']), utc_now(), script_id,
            ),
        )
        row = conn.execute('SELECT * FROM scripts WHERE id=?', (script_id,)).fetchone()
    return row_to_dict(row)


def delete_script(script_id: int) -> bool:
    with db() as conn:
        cur = conn.execute('DELETE FROM scripts WHERE id=?', (script_id,))
        return cur.rowcount > 0


def count_scripts(*, published_only: bool = False) -> int:
    with db() as conn:
        if published_only:
            row = conn.execute('SELECT COUNT(*) as c FROM scripts WHERE published=1').fetchone()
        else:
            row = conn.execute('SELECT COUNT(*) as c FROM scripts').fetchone()
    return int(row['c'])


def list_categories(*, published_only: bool = True) -> list[str]:
    with db() as conn:
        if published_only:
            rows = conn.execute("SELECT DISTINCT category FROM scripts WHERE published=1 AND TRIM(category)!='' ORDER BY LOWER(category)").fetchall()
        else:
            rows = conn.execute("SELECT DISTINCT category FROM scripts WHERE TRIM(category)!='' ORDER BY LOWER(category)").fetchall()
    return [r['category'] for r in rows]


def list_announcements(*, published_only: bool = False, limit: int = 100) -> list[dict]:
    with db() as conn:
        if published_only:
            rows = conn.execute('SELECT * FROM announcements WHERE published=1 ORDER BY created_at DESC, id DESC LIMIT ?', (limit,)).fetchall()
        else:
            rows = conn.execute('SELECT * FROM announcements ORDER BY created_at DESC, id DESC LIMIT ?', (limit,)).fetchall()
    return rows_to_dicts(rows)


def get_announcement(ann_id: int):
    with db() as conn:
        row = conn.execute('SELECT * FROM announcements WHERE id=?', (ann_id,)).fetchone()
    return row_to_dict(row)


def create_announcement(data: dict) -> dict:
    now = utc_now()
    with db() as conn:
        cur = conn.execute(
            """INSERT INTO announcements(title,description,author,type,published,created_at,updated_at)
               VALUES (?,?,?,?,?,?,?)""",
            (
                data['title'].strip(),
                (data.get('description') or '').strip(),
                ((data.get('author') or 'Admin').strip() or 'Admin'),
                ((data.get('type') or 'update').strip() or 'update'),
                1 if data.get('published', True) else 0,
                now, now,
            ),
        )
        row = conn.execute('SELECT * FROM announcements WHERE id=?', (cur.lastrowid,)).fetchone()
    return row_to_dict(row)


def update_announcement(ann_id: int, data: dict):
    existing = get_announcement(ann_id)
    if not existing:
        return None
    merged = {
        'title': data.get('title', existing['title']),
        'description': data.get('description', existing['description']),
        'author': data.get('author', existing['author']),
        'type': data.get('type', existing['type']),
        'published': existing['published'] if data.get('published') is None else (1 if data.get('published') else 0),
    }
    with db() as conn:
        conn.execute(
            """UPDATE announcements SET title=?,description=?,author=?,type=?,published=?,updated_at=? WHERE id=?""",
            (
                str(merged['title']).strip(),
                str(merged['description'] or '').strip(),
                str(merged['author'] or 'Admin').strip(),
                str(merged['type'] or 'update').strip(),
                int(merged['published']), utc_now(), ann_id,
            ),
        )
        row = conn.execute('SELECT * FROM announcements WHERE id=?', (ann_id,)).fetchone()
    return row_to_dict(row)


def delete_announcement(ann_id: int) -> bool:
    with db() as conn:
        cur = conn.execute('DELETE FROM announcements WHERE id=?', (ann_id,))
        return cur.rowcount > 0


def count_announcements(*, published_only: bool = False) -> int:
    with db() as conn:
        if published_only:
            row = conn.execute('SELECT COUNT(*) as c FROM announcements WHERE published=1').fetchone()
        else:
            row = conn.execute('SELECT COUNT(*) as c FROM announcements').fetchone()
    return int(row['c'])


def get_stats() -> dict:
    with db() as conn:
        total_scripts = conn.execute('SELECT COUNT(*) c FROM scripts').fetchone()['c']
        published_scripts = conn.execute('SELECT COUNT(*) c FROM scripts WHERE published=1').fetchone()['c']
        draft_scripts = conn.execute('SELECT COUNT(*) c FROM scripts WHERE published=0').fetchone()['c']
        featured_scripts = conn.execute('SELECT COUNT(*) c FROM scripts WHERE featured=1 AND published=1').fetchone()['c']
        categories = conn.execute("SELECT COUNT(DISTINCT category) c FROM scripts WHERE published=1 AND TRIM(category)!=''").fetchone()['c']
        total_announcements = conn.execute('SELECT COUNT(*) c FROM announcements').fetchone()['c']
        published_announcements = conn.execute('SELECT COUNT(*) c FROM announcements WHERE published=1').fetchone()['c']
        latest_update_row = conn.execute('SELECT title, created_at FROM announcements WHERE published=1 ORDER BY created_at DESC, id DESC LIMIT 1').fetchone()
    return {
        'total_scripts': int(total_scripts),
        'published_scripts': int(published_scripts),
        'draft_scripts': int(draft_scripts),
        'featured_scripts': int(featured_scripts),
        'total_categories': int(categories),
        'total_announcements': int(total_announcements),
        'published_announcements': int(published_announcements),
        'latest_update': row_to_dict(latest_update_row) if latest_update_row else None,
        'website_status': 'maintenance' if get_setting('maintenance_mode', '0') == '1' else 'online',
    }
