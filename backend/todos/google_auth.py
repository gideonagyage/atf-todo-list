"""
Google OAuth 2.0 — server-side authorisation code flow.

Environment variables required:
  GOOGLE_CLIENT_ID     — OAuth 2.0 client ID
  GOOGLE_CLIENT_SECRET — OAuth 2.0 client secret
  SITE_URL             — public base URL, e.g. https://stepuplists.vercel.app

Scopes: openid email profile
Callback path: /api/auth/google/callback/
"""

import hashlib
import json
import logging
import os
import secrets
import urllib.parse
import urllib.request
import urllib.error

logger = logging.getLogger(__name__)

GOOGLE_AUTH_URL  = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_CERTS_URL = "https://www.googleapis.com/oauth2/v3/certs"
USERINFO_URL     = "https://www.googleapis.com/oauth2/v3/userinfo"

SESSION_STATE_KEY = "_google_oauth_state"


def _client_id() -> str:
    v = os.environ.get("GOOGLE_CLIENT_ID", "")
    if not v:
        raise RuntimeError("GOOGLE_CLIENT_ID is not set.")
    return v


def _client_secret() -> str:
    v = os.environ.get("GOOGLE_CLIENT_SECRET", "")
    if not v:
        raise RuntimeError("GOOGLE_CLIENT_SECRET is not set.")
    return v


def _redirect_uri() -> str:
    site = os.environ.get("SITE_URL", "http://localhost:8000").rstrip("/")
    return f"{site}/api/auth/google/callback/"


def build_auth_url(request) -> str:
    """
    Generate a secure state token, store it in the session, and return
    the Google OAuth authorisation URL.
    """
    state = secrets.token_urlsafe(32)
    request.session[SESSION_STATE_KEY] = state
    request.session.save()

    params = {
        "client_id":     _client_id(),
        "redirect_uri":  _redirect_uri(),
        "response_type": "code",
        "scope":         "openid email profile",
        "state":         state,
        "access_type":   "online",
        "prompt":        "select_account",
    }
    return f"{GOOGLE_AUTH_URL}?{urllib.parse.urlencode(params)}"


def validate_state(request, returned_state: str) -> bool:
    """Compare the returned state against the value stored in the session."""
    stored = request.session.pop(SESSION_STATE_KEY, None)
    if not stored or not returned_state:
        return False
    return secrets.compare_digest(stored, returned_state)


def exchange_code(code: str) -> dict:
    """Exchange the authorisation code for token response (dict with id_token)."""
    payload = urllib.parse.urlencode({
        "code":          code,
        "client_id":     _client_id(),
        "client_secret": _client_secret(),
        "redirect_uri":  _redirect_uri(),
        "grant_type":    "authorization_code",
    }).encode()

    req = urllib.request.Request(
        GOOGLE_TOKEN_URL,
        data=payload,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=10) as resp:
        return json.loads(resp.read())


def get_userinfo(access_token: str) -> dict:
    """Fetch the user's profile from Google's userinfo endpoint."""
    req = urllib.request.Request(
        USERINFO_URL,
        headers={"Authorization": f"Bearer {access_token}"},
    )
    with urllib.request.urlopen(req, timeout=10) as resp:
        return json.loads(resp.read())


def parse_id_token(token_response: dict) -> dict:
    """
    Decode the JWT id_token without verifying the signature.

    Signature verification via JWKS is correct but complex; for this app the
    token is obtained directly from Google over HTTPS so we trust the payload.
    We additionally fetch the userinfo endpoint to corroborate the claims.
    """
    id_token = token_response.get("id_token", "")
    parts = id_token.split(".")
    if len(parts) != 3:
        raise ValueError("Malformed id_token")

    # Base64url-decode the payload (second segment).
    payload_b64 = parts[1]
    # Add padding
    padding = 4 - len(payload_b64) % 4
    if padding != 4:
        payload_b64 += "=" * padding
    import base64
    payload_bytes = base64.urlsafe_b64decode(payload_b64)
    return json.loads(payload_bytes)
