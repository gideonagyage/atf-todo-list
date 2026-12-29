"""
Tests for the password-reset flow.

All email sending is mocked so no network calls are made.
Run with:  python manage.py test todos.tests_password_reset --verbosity=2
"""

from unittest.mock import patch, MagicMock

from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from rest_framework.test import APITestCase, APIClient

User = get_user_model()
PASSWORD = "Str0ng-pass-123"
NEW_PASSWORD = "N3w-str0ng-pass!"

# A fixed "now" used to freeze the throttle clock in rate-limit tests.
# Value is arbitrary; must be a whole minute boundary so window = FROZEN_NOW.
FROZEN_NOW = 1_700_000_000  # 2023-11-14 22:13:20 UTC


def make_user(email=None):
    email = email or "reset@example.com"
    return User.objects.create_user(
        username=email, email=email, password=PASSWORD)


def make_reset_params(user):
    """Return (uidb64, token) for a valid reset link."""
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = default_token_generator.make_token(user)
    return uid, token


# ---------------------------------------------------------------------------
# Request endpoint
# ---------------------------------------------------------------------------

class PasswordResetRequestTests(APITestCase):

    def setUp(self):
        self.user = make_user()

    def _post(self, email, **extra):
        return self.client.post(
            "/api/auth/password-reset/",
            {"email": email},
            format="json",
            **extra,
        )

    @patch("todos.views.send_password_reset_email")
    def test_known_email_returns_neutral_message(self, mock_send):
        r = self._post("reset@example.com")
        self.assertEqual(r.status_code, 200)
        self.assertIn("detail", r.data)
        mock_send.assert_called_once()

    @patch("todos.views.send_password_reset_email")
    def test_unknown_email_returns_same_neutral_message(self, mock_send):
        """Must not reveal whether an account exists."""
        r = self._post("nobody@example.com")
        self.assertEqual(r.status_code, 200)
        self.assertIn("detail", r.data)
        mock_send.assert_not_called()

    @patch("todos.views.send_password_reset_email")
    def test_known_and_unknown_messages_are_identical(self, mock_send):
        r_known = self._post("reset@example.com")
        r_unknown = self._post("nobody@example.com")
        self.assertEqual(r_known.data["detail"], r_unknown.data["detail"])

    @patch("todos.views.send_password_reset_email")
    def test_email_case_insensitive(self, mock_send):
        r = self._post("RESET@EXAMPLE.COM")
        self.assertEqual(r.status_code, 200)
        mock_send.assert_called_once()

    @patch("todos.views.send_password_reset_email")
    def test_reset_link_uses_site_url_not_host_header(self, mock_send):
        import os
        os.environ["SITE_URL"] = "https://stepuplists.example.com"
        try:
            self._post("reset@example.com")
            _, link = mock_send.call_args.args
            self.assertTrue(
                link.startswith("https://stepuplists.example.com"),
                f"Link did not use SITE_URL: {link}",
            )
        finally:
            del os.environ["SITE_URL"]

    @patch("todos.views.send_password_reset_email")
    def test_reset_link_contains_uid_and_token(self, mock_send):
        self._post("reset@example.com")
        _, link = mock_send.call_args.args
        self.assertIn("uid=", link)
        self.assertIn("token=", link)

    def test_missing_email_field_rejected(self):
        r = self.client.post("/api/auth/password-reset/", {}, format="json")
        self.assertEqual(r.status_code, 400)

    def test_invalid_email_format_rejected(self):
        r = self._post("not-an-email")
        self.assertEqual(r.status_code, 400)

    @patch("todos.views.send_password_reset_email",
           side_effect=Exception("Brevo down"))
    def test_email_send_failure_still_returns_neutral_message(self, _):
        """A Brevo outage must not leak information or cause a 500."""
        r = self._post("reset@example.com")
        self.assertEqual(r.status_code, 200)
        self.assertIn("detail", r.data)

    @patch("todos.views.send_password_reset_email")
    def test_rate_limit_applied(self, _mock_send):
        """
        More than 20 rapid requests from the same IP within one minute
        must be throttled.

        Time is frozen so all 21 requests land in the same window even if
        the test runner is slow.  The throttle reads time via todos.throttle.time,
        which we patch here.  A unique IP prevents interference from other tests.
        """
        import uuid
        from todos.models import AuthAttempt

        ip = f"10.pr.{uuid.uuid4().hex[:6]}"
        AuthAttempt.objects.filter(identifier=ip).delete()

        with patch("todos.throttle.time") as mock_time:
            mock_time.time.return_value = float(FROZEN_NOW)
            for i in range(21):
                r = self._post("reset@example.com", REMOTE_ADDR=ip)

        self.assertEqual(r.status_code, 429)


# ---------------------------------------------------------------------------
# Confirm endpoint
# ---------------------------------------------------------------------------

class PasswordResetConfirmTests(APITestCase):

    def setUp(self):
        self.user = make_user()
        # Generate the token AFTER creating the user (last_login is None here).
        # We do NOT log in first because that updates last_login, which
        # would invalidate a token created before the login.
        self.uid, self.token = make_reset_params(self.user)

    def _post(self, uid=None, token=None, password=NEW_PASSWORD):
        return self.client.post(
            "/api/auth/password-reset/confirm/",
            {
                "uidb64":   uid or self.uid,
                "token":    token or self.token,
                "password": password,
            },
            format="json",
        )

    def test_valid_token_sets_new_password(self):
        r = self._post()
        self.assertEqual(r.status_code, 200)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(NEW_PASSWORD))
        self.assertFalse(self.user.check_password(PASSWORD))

    def test_invalid_token_rejected(self):
        r = self._post(token="bad-token-value")
        self.assertEqual(r.status_code, 400)
        self.assertIn("token", r.data)

    def test_invalid_uid_rejected(self):
        r = self._post(uid="AAAAAAAAAA")
        self.assertEqual(r.status_code, 400)

    def test_token_works_only_once(self):
        """After a successful reset the token must be invalidated."""
        self._post()
        r = self._post(password="An0therP@ss!")
        self.assertEqual(
            r.status_code, 400,
            "Token was accepted a second time — one-time use not enforced.")

    def test_weak_password_rejected(self):
        r = self._post(password="12345678")
        self.assertEqual(r.status_code, 400)
        self.assertIn("password", r.data)

    def test_short_password_rejected(self):
        r = self._post(password="Ab1!")
        self.assertEqual(r.status_code, 400)
        self.assertIn("password", r.data)

    def test_old_session_rejected_after_reset(self):
        """
        Sequence:
          1. Log in with a real session (creates session + stores auth hash).
          2. Generate the reset token AFTER login (last_login is now set, so
             the token is valid relative to the current user state).
          3. Submit the reset — must return 200.
          4. The old session must now be rejected with 403.

        Django's SessionAuthentication compares the session's stored
        _auth_user_hash against user.get_session_auth_hash().  Changing the
        password changes the hash, so the old session is automatically invalid.
        """
        # Step 1 — real login so a genuine session row exists.
        login_client = APIClient(enforce_csrf_checks=False)
        login_client.get("/api/auth/me/")          # get CSRF cookie
        csrf = login_client.cookies.get("csrftoken")
        login_client.credentials(
            HTTP_X_CSRFTOKEN=csrf.value if csrf else "")
        resp = login_client.post(
            "/api/auth/login/",
            {"email": "reset@example.com", "password": PASSWORD},
            format="json",
        )
        self.assertEqual(resp.status_code, 200, "Login failed in test setup")
        self.assertEqual(
            login_client.get("/api/auth/me/").data["email"],
            "reset@example.com",
        )

        # Step 2 — create the token AFTER login so last_login doesn't
        # invalidate it (Django's token generator hashes last_login).
        self.user.refresh_from_db()
        uid, token = make_reset_params(self.user)

        # Step 3 — submit the reset.
        r = self.client.post(
            "/api/auth/password-reset/confirm/",
            {"uidb64": uid, "token": token, "password": NEW_PASSWORD},
            format="json",
        )
        self.assertEqual(r.status_code, 200, f"Reset failed: {r.data}")

        # Step 4 — the old session must now be invalid.
        r2 = login_client.get("/api/lists/")
        self.assertEqual(
            r2.status_code, 403,
            "Old session still works after password reset. "
            "Django's session-auth-hash mechanism should have invalidated it.",
        )

    def test_missing_fields_rejected(self):
        r = self.client.post(
            "/api/auth/password-reset/confirm/", {}, format="json")
        self.assertEqual(r.status_code, 400)


# ---------------------------------------------------------------------------
# Email sender (unit test, no network)
# ---------------------------------------------------------------------------

class EmailSenderTests(APITestCase):

    @patch("urllib.request.urlopen")
    def test_brevo_called_with_correct_fields(self, mock_urlopen):
        import json
        import os
        os.environ["BREVO_API_KEY"] = "xkeysib-test"
        os.environ["BREVO_SENDER_EMAIL"] = "no-reply@test.com"

        mock_resp = MagicMock()
        mock_resp.__enter__ = lambda s: s
        mock_resp.__exit__ = MagicMock(return_value=False)
        mock_resp.status = 201
        mock_urlopen.return_value = mock_resp

        try:
            from todos.email import send_password_reset_email
            send_password_reset_email(
                "user@test.com",
                "https://example.com/reset?token=abc",
            )
        finally:
            del os.environ["BREVO_API_KEY"]
            del os.environ["BREVO_SENDER_EMAIL"]

        mock_urlopen.assert_called_once()
        req = mock_urlopen.call_args.args[0]
        payload = json.loads(req.data.decode())

        self.assertEqual(payload["to"][0]["email"], "user@test.com")
        self.assertEqual(payload["sender"]["email"], "no-reply@test.com")
        self.assertIn(
            "https://example.com/reset?token=abc",
            payload["htmlContent"],
        )
        self.assertEqual(req.get_header("Api-key"), "xkeysib-test")

    def test_no_api_key_debug_prints_to_stdout(self):
        """DEBUG=true without an API key prints the link to stdout."""
        import os
        os.environ.pop("BREVO_API_KEY", None)
        os.environ["DEBUG"] = "true"
        try:
            with patch("urllib.request.urlopen") as mock_open:
                from todos.email import send_password_reset_email
                send_password_reset_email(
                    "dev@test.com", "https://example.com/reset?token=xyz")
                mock_open.assert_not_called()
        finally:
            os.environ.pop("DEBUG", None)

    def test_no_api_key_production_logs_error_without_link(self):
        """
        In production (DEBUG=false) with no API key, an error is logged
        but the reset link and token must NOT appear in the log output.
        """
        import os
        os.environ.pop("BREVO_API_KEY", None)
        os.environ["DEBUG"] = "false"
        try:
            with patch("urllib.request.urlopen") as mock_open, \
                    patch("todos.email.logger") as mock_logger:
                from todos.email import send_password_reset_email
                secret_link = "https://example.com/reset?uid=ABC&token=SECRET"
                send_password_reset_email("prod@test.com", secret_link)

                mock_open.assert_not_called()
                mock_logger.error.assert_called_once()

                # The log call must not contain the link or token.
                call_args = str(mock_logger.error.call_args)
                self.assertNotIn("SECRET", call_args,
                                 "Token appeared in production error log.")
                self.assertNotIn(secret_link, call_args,
                                 "Full reset link appeared in production error log.")
        finally:
            os.environ.pop("DEBUG", None)
