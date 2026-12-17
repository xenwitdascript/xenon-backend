
import base64
import hashlib
import hmac
import json
import os
import secrets
import time
from typing import Optional

from fastapi import Header, HTTPException, Request

from .config import ADMIN_PASSWORD, ADMIN_PASSWORD_HASH, ADMIN_USERNAME, BOT_API_TOKEN, SECRET_KEY, SESSION_COOKIE, SESSION_MAX_AGE


def _b64e(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).decode().rstrip('=')


def _b64d(s: str) -> bytes:
    pad = '=' * (-len(s) % 4)
    return base64.urlsafe_b64decode(s + pad)


def hash_password(password: str, salt: Optional[str] = None) -> str:
    salt_bytes = bytes.fromhex(salt) if salt else secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt_bytes, 200_000)
    return f"pbkdf2_sha256$200000${salt_bytes.hex()}${dk.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        scheme, iterations, salt, digest = stored.split('$', 3)
        if scheme != 'pbkdf2_sha256':
            return False
        dk = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), bytes.fromhex(salt), int(iterations))
        return hmac.compare_digest(dk.hex(), digest)
    except Exception:
        return False


def admin_password_is_configured() -> bool:
    return bool(ADMIN_PASSWORD_HASH or ADMIN_PASSWORD)


def verify_admin_credentials(username: str, password: str) -> bool:
    if not admin_password_is_configured() or not ADMIN_USERNAME:
        return False
    if not hmac.compare_digest(username, ADMIN_USERNAME):
        return False
    if ADMIN_PASSWORD_HASH:
        # supports either raw pbkdf2 format or "plain:" fallback (not recommended)
        if ADMIN_PASSWORD_HASH.startswith('pbkdf2_'):
            return verify_password(password, ADMIN_PASSWORD_HASH)
        return hmac.compare_digest(password, ADMIN_PASSWORD_HASH)
    return hmac.compare_digest(password, ADMIN_PASSWORD)


def sign_session(payload: dict) -> str:
    data = dict(payload)
    data.setdefault('iat', int(time.time()))
    data.setdefault('exp', int(time.time()) + SESSION_MAX_AGE)
    raw = json.dumps(data, separators=(',', ':'), sort_keys=True).encode()
    sig = hmac.new(SECRET_KEY.encode('utf-8'), raw, hashlib.sha256).digest()
    return _b64e(raw) + '.' + _b64e(sig)


def verify_session(token: str) -> Optional[dict]:
    try:
        raw_b64, sig_b64 = token.split('.', 1)
        raw = _b64d(raw_b64)
        expected = hmac.new(SECRET_KEY.encode('utf-8'), raw, hashlib.sha256).digest()
        if not hmac.compare_digest(expected, _b64d(sig_b64)):
            return None
        data = json.loads(raw.decode())
        if int(data.get('exp', 0)) < int(time.time()):
            return None
        return data
    except Exception:
        return None


def get_admin_from_request(request: Request) -> Optional[dict]:
    token = request.cookies.get(SESSION_COOKIE)
    if not token:
        auth = request.headers.get('Authorization', '')
        if auth.lower().startswith('bearer '):
            # allow bearer for admin API calls too (useful for testing)
            token = auth.split(' ', 1)[1].strip()
    if not token:
        return None
    data = verify_session(token)
    if not data or data.get('role') != 'admin':
        return None
    return data


def require_admin(request: Request) -> dict:
    admin = get_admin_from_request(request)
    if not admin:
        raise HTTPException(status_code=401, detail='Admin authentication required.')
    return admin


def require_bot_api(authorization: Optional[str] = Header(default=None), x_api_key: Optional[str] = Header(default=None)):
    token = None
    if authorization and authorization.lower().startswith('bearer '):
        token = authorization.split(' ', 1)[1].strip()
    elif x_api_key:
        token = x_api_key.strip()
    if not BOT_API_TOKEN:
        raise HTTPException(status_code=503, detail='Bot API token is not configured on the server.')
    if not token or not hmac.compare_digest(token, BOT_API_TOKEN):
        raise HTTPException(status_code=401, detail='Invalid bot API token.')
    return {'role': 'bot'}


def sanitize_text(value: Optional[str], max_len: int) -> str:
    v = (value or '').strip()
    if len(v) > max_len:
        v = v[:max_len]
    return v
