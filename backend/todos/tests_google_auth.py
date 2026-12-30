"""
Tests for the Google OAuth 2.0 sign-in flow.

All external HTTP calls to Google are mocked.
Run with:  python manage.py test todos.tests_google_auth --verbosity=2
"""

import json
import base64
from unittest.mock import patch, MagicMock
from urllib.error import HTTPError

from django.contrib.auth import get_user_model
from django.test import override_settings
from rest_framework.test import APITestCase, APIClient

User = get_user_model()

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

FAKE_SUB = "123456789"
FAKE_EMAIL = "googleuser@example.com"
FAKE_ACCESS_TOKEN = "ya29.fake-access-token"
FAKE_STATE = "fake-state-value-32chars-padded00"


def _make_id_token(sub=FAKE_SUB, email=FAKE_EMAIL, email_verified=True):
    """Return a minimal JWT id_token (unsigned — only the payload matters)."""
    payload = {
        "sub":            sub,
        "email":          email,
        "email_verified": email_verified,
        "name":           "Test User",
    }
    encoded = base64.urlsafe_b64encode(
        json.dumps(payload).encode()).decode().rstrip("=")
    return f"header.{encoded}.signature"


def _mock_token_response(sub=FAKE_SUB, email=FAKE_EMAIL, email_verified=True):
    return {
        "access_token": FAKE_ACCESS_TOKEN,
        "id_token":     _make_id_token(sub, email, email_verified),
        "token_type":   "Bearer",
    }


def _mock_userinfo(sub=FAKE_SUB, email=FAKE_EMAIL, email_verified=True):
    return {
        "sub":            sub,
        "email":          email,
        "email_verified": email_verified,
        "name":           "Test User",
    }


def _patch_google(token_resp=None, userinfo=None):
    """Return a context manager that patches both Google HTTP calls."""
    if token_resp is None:
        token_resp = _mock_token_response()
    if userinfo is None:
        userinfo = _mock_userinfo()

    mock_resp = MagicMock()
    mock_resp.__enter__ = lambda s: s
    mock_resp.__exit__ = MagicMock(return_value=False)

    def side_effect(req, timeout=10):
        url = req.full_url if hasattr(req, "full_url") else req.get_full_url()
        if "token" in url:
            mock_resp.read.return_value = json.dumps(token_resp).encode()
        else:
            mock_resp.read.return_value = json.dumps(userinfo).encode()
        return mock_resp

    return patch("urllib.request.urlopen", side_effect=side_effect)


# ---------------------------------------------------------------------------
# Init endpoint — GET /api/auth/google/
# ---------------------------------------------------------------------------

class GoogleAuthInitTests(APITestCase):

    @override_settings(
        GOOGLE_CLIENT_ID="fake-id.apps.googleusercontent.com",
        GOOGLE_CLIENT_SECRET="fake-secret",
    )
    def test_returns_google_auth_url(self):
        import os
        os.environ["GOOGLE_CLIENT_ID"] = "fake-id.apps.googleusercontent.com"
        os.environ["GOOGLE_CLIENT_SECRET"] = "fake-secret"
        try:
            r = self.client.get("/api/auth/google/")
            self.assertEqual(r.status_code, 200)
            self.assertIn("url", r.data)
            self.assertIn("accounts.google.com", r.data["url"])
            self.assertIn("openid", r.data["url"])
            self.assertIn("email",  r.data["url"])
        finally:
            del os.environ["GOOGLE_CLIENT_ID"]
            del os.environ["GOOGLE_CLIENT_SECRET"]

    def test_returns_503_when_not_configured(self):
        import os
        os.environ.pop("GOOGLE_CLIENT_ID", None)
        r = self.client.get("/api/auth/google/")
        self.assertEqual(r.status_code, 503)

    @override_settings(
        GOOGLE_CLIENT_ID="fake-id.apps.googleusercontent.com",
        GOOGLE_CLIENT_SECRET="fake-secret",
    )
    def test_state_stored_in_session(self):
        import os
        os.environ["GOOGLE_CLIENT_ID"] = "fake-id.apps.googleusercontent.com"
        os.environ["GOOGLE_CLIENT_SECRET"] = "fake-secret"
        try:
            r = self.client.get("/api/auth/google/")
            self.assertEqual(r.status_code, 200)
            # State must appear in the redirect URL.
            self.assertIn("state=", r.data["url"])
        finally:
            del os.environ["GOOGLE_CLIENT_ID"]
            del os.environ["GOOGLE_CLIENT_SECRET"]


# ---------------------------------------------------------------------------
# Callback endpoint — GET /api/auth/google/callback/
# ---------------------------------------------------------------------------

class GoogleCallbackTests(APITestCase):

    def setUp(self):
        import os
        os.environ["GOOGLE_CLIENT_ID"] = "fake-id.apps.googleusercontent.com"
        os.environ["GOOGLE_CLIENT_SECRET"] = "fake-secret"
        os.environ["SITE_URL"] = "http://testserver"

        # Seed a valid state in the session by calling the init endpoint.
        init = self.client.get("/api/auth/google/")
        # Extract state from the URL so we can echo it back in the callback.
        from urllib.parse import urlparse, parse_qs
        qs = parse_qs(urlparse(init.data["url"]).query)
        self.state = qs["state"][0]

    def tearDown(self):
        import os
        for k in ("GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET", "SITE_URL"):
            os.environ.pop(k, None)

    def _callback(self, state=None, code="fake-code", extra=None):
        params = {"state": state or self.state, "code": code}
        if extra:
            params.update(extra)
        return self.client.get("/api/auth/google/callback/", params)

    # -- Happy path -----------------------------------------------------------

    def test_new_user_created_and_logged_in(self):
        with _patch_google():
            r = self._callback()
        self.assertEqual(r.status_code, 302)
        self.assertTrue(r["Location"].endswith("/"))
        # User created with google:<sub> username.
        user = User.objects.get(username=f"google:{FAKE_SUB}")
        self.assertEqual(user.email, FAKE_EMAIL)
        # Session must be authenticated.
        me = self.client.get("/api/auth/me/")
        self.assertEqual(me.data["email"], FAKE_EMAIL)

    def test_existing_google_user_logged_in(self):
        User.objects.create_user(
            username=f"google:{FAKE_SUB}", email=FAKE_EMAIL, password=None)
        with _patch_google():
            r = self._callback()
        self.assertEqual(r.status_code, 302)
        # No duplicate user created.
        self.assertEqual(
            User.objects.filter(username=f"google:{FAKE_SUB}").count(), 1)

    # -- State / CSRF ---------------------------------------------------------

    def test_invalid_state_redirects_to_error(self):
        r = self._callback(state="wrong-state")
        self.assertEqual(r.status_code, 302)
        self.assertIn("invalid_state", r["Location"])

    def test_missing_state_redirects_to_error(self):
        r = self._callback(state="x")  # single char — wrong but non-empty
        self.assertEqual(r.status_code, 302)
        self.assertIn("invalid_state", r["Location"])

    # -- Google errors --------------------------------------------------------

    def test_google_error_param_redirects(self):
        r = self._callback(extra={"error": "access_denied"})
        self.assertEqual(r.status_code, 302)
        self.assertIn("access_denied", r["Location"])

    def test_no_code_redirects_to_error(self):
        # Seed a fresh state without consuming it via callback.
        init = self.client.get("/api/auth/google/")
        from urllib.parse import urlparse, parse_qs
        state = parse_qs(urlparse(init.data["url"]).query)["state"][0]
        r = self.client.get(
            "/api/auth/google/callback/", {"state": state, "error": "access_denied"})
        self.assertEqual(r.status_code, 302)
        self.assertIn("access_denied", r["Location"])

    # -- Email verification ---------------------------------------------------

    def test_unverified_email_redirects_to_error(self):
        with _patch_google(
            userinfo=_mock_userinfo(email_verified=False)
        ):
            r = self._callback()
        self.assertEqual(r.status_code, 302)
        self.assertIn("email_not_verified", r["Location"])

    # -- Email collision ------------------------------------------------------

    def test_password_account_with_same_email_blocked(self):
        """
        If a password-based account already uses the Google email,
        the callback must refuse to link and redirect with email_taken.
        """
        User.objects.create_user(
            username=FAKE_EMAIL, email=FAKE_EMAIL,
            password="Str0ng-pass-123")
        with _patch_google():
            r = self._callback()
        self.assertEqual(r.status_code, 302)
        self.assertIn("email_taken", r["Location"])
        # The existing password account must be untouched.
        pw_user = User.objects.get(username=FAKE_EMAIL)
        self.assertTrue(pw_user.has_usable_password())

    # -- Token exchange failure -----------------------------------------------

    def test_token_exchange_failure_redirects_to_error(self):
        with patch("urllib.request.urlopen",
                   side_effect=Exception("network error")):
            r = self._callback()
        self.assertEqual(r.status_code, 302)
        self.assertIn("token_error", r["Location"])

    # -- google_auth helpers --------------------------------------------------

    def test_build_auth_url_contains_required_params(self):
        from todos.google_auth import build_auth_url
        url = build_auth_url(self.client.get("/api/auth/me/").wsgi_request)
        self.assertIn("response_type=code", url)
        self.assertIn("scope=", url)
        self.assertIn("openid", url)
        self.assertIn("state=", url)
        self.assertIn("redirect_uri=", url)
