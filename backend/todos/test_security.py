"""
Security and bug audit tests for the to-do app.
Run with:  python manage.py test todos.security_tests --verbosity=2

Each test class maps to one audit category.  Tests are written to ATTACK the
app, not to trust it.  A test passes when the app correctly rejects the attack.
"""

from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.cache import cache
from rest_framework.test import APIClient, APITestCase

from .models import Item, TodoList

User = get_user_model()
PASSWORD = "Str0ng-pass-123"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def make_user(email):
    return User.objects.create_user(username=email, email=email, password=PASSWORD)


class TwoUserSetup(APITestCase):
    """Base: Alice owns a list+item; Bob is the attacker."""

    def setUp(self):
        cache.clear()
        self.alice = make_user("alice@sec.test")
        self.bob = make_user("bob@sec.test")
        self.lst = TodoList.objects.create(owner=self.alice, name="Private")
        self.item = self.lst.items.create(text="Secret item")

    @property
    def list_url(self):
        return f"/api/lists/{self.lst.id}/"

    @property
    def item_url(self):
        return f"/api/items/{self.item.id}/"

    @property
    def items_url(self):
        return f"/api/lists/{self.lst.id}/items/"

    @property
    def clear_url(self):
        return f"/api/lists/{self.lst.id}/clear-completed/"


# ---------------------------------------------------------------------------
# 1. SQL Injection
# ---------------------------------------------------------------------------

class SQLInjectionTests(TwoUserSetup):
    """
    The ORM is used throughout — no raw SQL or string interpolation.
    These tests confirm that injection payloads are treated as literal data.
    """

    def test_sql_in_list_name_stored_literally(self):
        """A SQL fragment in a list name must be stored as text, not executed."""
        self.client.force_authenticate(self.alice)
        payload = "'; DROP TABLE todos_todolist; --"
        r = self.client.post("/api/lists/", {"name": payload}, format="json")
        self.assertEqual(r.status_code, 201)
        # List still exists and name is the literal string
        self.assertEqual(TodoList.objects.get(id=r.data["id"]).name, payload)
        # Other lists are unaffected
        self.assertTrue(TodoList.objects.filter(id=self.lst.id).exists())

    def test_sql_in_item_text_stored_literally(self):
        self.client.force_authenticate(self.alice)
        payload = "1 OR 1=1; --"
        r = self.client.post(self.items_url, {"text": payload}, format="json")
        self.assertEqual(r.status_code, 201)
        self.assertEqual(Item.objects.get(id=r.data["id"]).text, payload)

    def test_sql_in_pk_url_returns_404_not_error(self):
        """Non-integer PKs must not cause a 500; Django URL routing rejects them."""
        self.client.force_authenticate(self.alice)
        # Django's <int:pk> converter rejects non-integers at the routing level
        r = self.client.get("/api/lists/1%20OR%201%3D1/")
        self.assertIn(r.status_code, (400, 404))

    def test_union_in_list_name_does_not_leak_data(self):
        self.client.force_authenticate(self.alice)
        payload = "x' UNION SELECT username,secret,3 FROM auth_user --"
        r = self.client.post("/api/lists/", {"name": payload}, format="json")
        self.assertEqual(r.status_code, 201)
        # Response must contain exactly the three list fields and no extra rows.
        # An ORM-parameterised query returns one row (the new list) regardless of
        # the UNION fragment in the name string.
        self.assertEqual(set(r.data.keys()), {"id", "name", "open_count"})
        self.assertEqual(len(r.data), 3)
        # The name is stored literally, not executed.
        self.assertEqual(r.data["name"], payload)


# ---------------------------------------------------------------------------
# 2. Cross-user access (IDOR)
# ---------------------------------------------------------------------------

class CrossUserAccessTests(TwoUserSetup):
    """
    Bob tries every operation on Alice's data.  Every attempt must return 404.
    The item text must be unchanged after each attack.
    """

    def assert_all_404(self, responses):
        for r in responses:
            self.assertEqual(
                r.status_code, 404, f"Expected 404, got {r.status_code} for {r.wsgi_request.path}")

    def test_bob_cannot_read_alices_list(self):
        self.client.force_authenticate(self.bob)
        self.assert_all_404([self.client.get(self.list_url)])

    def test_bob_cannot_rename_alices_list(self):
        self.client.force_authenticate(self.bob)
        r = self.client.patch(self.list_url, {"name": "Hacked"}, format="json")
        self.assertEqual(r.status_code, 404)
        self.lst.refresh_from_db()
        self.assertEqual(self.lst.name, "Private")

    def test_bob_cannot_delete_alices_list(self):
        self.client.force_authenticate(self.bob)
        self.assertEqual(self.client.delete(self.list_url).status_code, 404)
        self.assertTrue(TodoList.objects.filter(id=self.lst.id).exists())

    def test_bob_cannot_read_alices_items(self):
        self.client.force_authenticate(self.bob)
        r = self.client.get(self.items_url)
        self.assertEqual(r.status_code, 404)

    def test_bob_cannot_add_item_to_alices_list(self):
        self.client.force_authenticate(self.bob)
        r = self.client.post(
            self.items_url, {"text": "Injected"}, format="json")
        self.assertEqual(r.status_code, 404)
        self.assertEqual(self.lst.items.count(), 1)

    def test_bob_cannot_read_alices_item_directly(self):
        self.client.force_authenticate(self.bob)
        self.assertEqual(self.client.get(self.item_url).status_code, 404)

    def test_bob_cannot_edit_alices_item(self):
        self.client.force_authenticate(self.bob)
        r = self.client.patch(
            self.item_url, {"text": "Hacked", "done": True}, format="json")
        self.assertEqual(r.status_code, 404)
        self.item.refresh_from_db()
        self.assertEqual(self.item.text, "Secret item")
        self.assertFalse(self.item.done)

    def test_bob_cannot_delete_alices_item(self):
        self.client.force_authenticate(self.bob)
        self.assertEqual(self.client.delete(self.item_url).status_code, 404)
        self.assertTrue(Item.objects.filter(id=self.item.id).exists())

    def test_bob_cannot_clear_alices_completed_items(self):
        self.client.force_authenticate(self.bob)
        self.item.done = True
        self.item.save()
        self.assertEqual(self.client.post(self.clear_url).status_code, 404)
        self.assertTrue(Item.objects.filter(id=self.item.id).exists())

    def test_bob_list_endpoint_shows_only_bobs_lists(self):
        """GET /api/lists/ must never expose another user's lists."""
        self.client.force_authenticate(self.bob)
        r = self.client.get("/api/lists/")
        self.assertEqual(r.status_code, 200)
        ids = [l["id"] for l in r.data]
        self.assertNotIn(self.lst.id, ids)

    def test_bob_cannot_access_id_one_above_his_list(self):
        """Enumerate adjacent IDs: Bob creates a list, then tries alice's ID."""
        self.client.force_authenticate(self.bob)
        bob_list = TodoList.objects.create(owner=self.bob, name="Bob list")
        # Try IDs adjacent to Bob's own list to reach Alice's list
        for offset in (-1, 1, 2, -2):
            target = bob_list.id + offset
            r = self.client.get(f"/api/lists/{target}/")
            if r.status_code != 404:
                # 404 is correct; any 2xx with Alice's data is a failure
                self.assertNotEqual(r.data.get("name"), "Private",
                                    f"ID enumeration leaked Alice's list at offset {offset}")


# ---------------------------------------------------------------------------
# 3. Unauthenticated access
# ---------------------------------------------------------------------------

class UnauthenticatedTests(TwoUserSetup):
    """Every data endpoint must refuse an unauthenticated request with 403."""

    def setUp(self):
        super().setUp()
        self.client = APIClient()  # fresh, no credentials

    def test_cannot_list_lists(self):
        self.assertEqual(self.client.get("/api/lists/").status_code, 403)

    def test_cannot_create_list(self):
        self.assertEqual(self.client.post(
            "/api/lists/", {"name": "x"}).status_code, 403)

    def test_cannot_read_list(self):
        self.assertEqual(self.client.get(self.list_url).status_code, 403)

    def test_cannot_edit_list(self):
        self.assertEqual(self.client.patch(
            self.list_url, {"name": "x"}).status_code, 403)

    def test_cannot_delete_list(self):
        self.assertEqual(self.client.delete(self.list_url).status_code, 403)

    def test_cannot_list_items(self):
        self.assertEqual(self.client.get(self.items_url).status_code, 403)

    def test_cannot_add_item(self):
        self.assertEqual(self.client.post(
            self.items_url, {"text": "x"}).status_code, 403)

    def test_cannot_read_item(self):
        self.assertEqual(self.client.get(self.item_url).status_code, 403)

    def test_cannot_edit_item(self):
        self.assertEqual(self.client.patch(
            self.item_url, {"done": True}).status_code, 403)

    def test_cannot_delete_item(self):
        self.assertEqual(self.client.delete(self.item_url).status_code, 403)

    def test_cannot_clear_completed(self):
        self.assertEqual(self.client.post(self.clear_url).status_code, 403)

    def test_me_endpoint_returns_null_not_403(self):
        """/api/auth/me/ is public and returns {email: null}, not 403."""
        r = self.client.get("/api/auth/me/")
        self.assertEqual(r.status_code, 200)
        self.assertIsNone(r.data["email"])


# ---------------------------------------------------------------------------
# 4. CSRF and logout
# ---------------------------------------------------------------------------

class CSRFAndLogoutTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.user = make_user("csrf@sec.test")

    def test_login_blocked_without_csrf_token(self):
        """POSTs without a CSRF token must be rejected when enforcement is on."""
        client = APIClient(enforce_csrf_checks=True)
        r = client.post("/api/auth/login/",
                        {"email": "csrf@sec.test", "password": PASSWORD})
        self.assertEqual(r.status_code, 403)

    def test_signup_blocked_without_csrf_token(self):
        client = APIClient(enforce_csrf_checks=True)
        r = client.post("/api/auth/signup/",
                        {"email": "new@sec.test", "password": PASSWORD})
        self.assertEqual(r.status_code, 403)

    def test_logout_destroys_session(self):
        """After logout the session cookie must no longer authenticate.

        Uses a real login so Django creates an actual session record.
        force_authenticate() only sets in-memory credentials and never writes a
        session row, so logout() would have nothing to flush — that's why the
        original test was wrong, not the app.
        """
        # Obtain a CSRF cookie first, then perform a real login.
        client = APIClient(enforce_csrf_checks=False)
        client.get("/api/auth/me/")           # sets csrftoken cookie
        csrf = client.cookies.get("csrftoken")
        client.credentials(HTTP_X_CSRFTOKEN=csrf.value if csrf else "")
        r = client.post("/api/auth/login/",
                        {"email": "csrf@sec.test", "password": PASSWORD},
                        format="json")
        self.assertEqual(r.status_code, 200, "Login failed in setUp")

        # Confirm the real session authenticates correctly.
        r = client.get("/api/auth/me/")
        self.assertEqual(r.data["email"], "csrf@sec.test")

        # Log out — Django flushes the session row.
        client.post("/api/auth/logout/")

        # The same client (same cookie jar) must now be rejected.
        r = client.get("/api/lists/")
        self.assertEqual(r.status_code, 403)

    def test_logout_requires_post_not_get(self):
        """GET to logout must not destroy the session (no accidental logout via link)."""
        self.client.force_authenticate(self.user)
        self.client.get("/api/auth/logout/")  # wrong method
        # Still authenticated
        r = self.client.get("/api/auth/me/")
        self.assertEqual(r.data["email"], "csrf@sec.test")

    def test_data_endpoints_require_csrf_when_enforced(self):
        """Write operations on data endpoints must enforce CSRF for session users.

        force_authenticate() bypasses SessionAuthentication entirely — DRF's
        CSRF check only fires when the request carries a real session cookie.
        This test performs a full login so the session cookie is present, then
        sends a PATCH without a CSRF token and expects 403.
        """
        # Real login to get a session cookie.
        login_client = APIClient(enforce_csrf_checks=False)
        login_client.get("/api/auth/me/")
        csrf = login_client.cookies.get("csrftoken")
        login_client.credentials(HTTP_X_CSRFTOKEN=csrf.value if csrf else "")
        r = login_client.post("/api/auth/login/",
                              {"email": "csrf@sec.test", "password": PASSWORD},
                              format="json")
        self.assertEqual(r.status_code, 200, "Login failed")
        session_cookie = login_client.cookies.get("sessionid")

        # Build a new client with CSRF enforcement, carrying the session cookie
        # but deliberately omitting the X-CSRFToken header.
        strict_client = APIClient(enforce_csrf_checks=True)
        if session_cookie:
            strict_client.cookies["sessionid"] = session_cookie.value
        strict_client.credentials()   # no X-CSRFToken header

        lst = TodoList.objects.create(owner=self.user, name="Test")
        r = strict_client.patch(
            f"/api/lists/{lst.id}/", {"name": "Hacked"}, format="json")
        self.assertEqual(r.status_code, 403)


# ---------------------------------------------------------------------------
# 5. Brute force and password policy
# ---------------------------------------------------------------------------

class BruteForceAndPasswordTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.user = make_user("brute@sec.test")

    def test_common_password_rejected_at_signup(self):
        r = self.client.post("/api/auth/signup/",
                             {"email": "new@sec.test", "password": "password123"},
                             format="json")
        self.assertEqual(r.status_code, 400)
        self.assertIn("password", r.data)

    def test_numeric_only_password_rejected(self):
        r = self.client.post("/api/auth/signup/",
                             {"email": "new2@sec.test", "password": "12345678"},
                             format="json")
        self.assertEqual(r.status_code, 400)
        self.assertIn("password", r.data)

    def test_short_password_rejected(self):
        r = self.client.post("/api/auth/signup/",
                             {"email": "new3@sec.test", "password": "Ab1!"},
                             format="json")
        self.assertEqual(r.status_code, 400)
        self.assertIn("password", r.data)

    def test_wrong_password_returns_400_not_200(self):
        r = self.client.post("/api/auth/login/",
                             {"email": "brute@sec.test",
                                 "password": "wrongpassword"},
                             format="json")
        self.assertEqual(r.status_code, 400)

    def test_rate_limit_kicks_in_after_many_requests(self):
        """
        PostgresRateThrottle allows 20 requests per minute per IP.
        After 21 rapid attempts the API must return 429.

        Time is frozen so all 21 requests land in the same window even when
        the test runner is slow.  A unique IP prevents interference from
        other tests that also exercise the throttle.
        """
        import uuid
        from todos.models import AuthAttempt

        ip = f"10.bf.{uuid.uuid4().hex[:6]}"
        AuthAttempt.objects.filter(identifier=ip).delete()

        FROZEN = 1_700_000_060  # arbitrary fixed timestamp
        with patch("todos.throttle.time") as mock_time:
            mock_time.time.return_value = float(FROZEN)
            for i in range(21):
                r = self.client.post(
                    "/api/auth/login/",
                    {"email": "brute@sec.test", "password": f"wrong{i}"},
                    format="json",
                    REMOTE_ADDR=ip,
                )
        self.assertEqual(r.status_code, 429)

    def test_password_not_in_response_body(self):
        """Signup response must never echo the password back."""
        r = self.client.post("/api/auth/signup/",
                             {"email": "echo@sec.test", "password": PASSWORD},
                             format="json")
        self.assertNotIn(PASSWORD, str(r.data))
        self.assertNotIn("password", r.data)

    def test_password_is_hashed_in_database(self):
        self.assertNotEqual(self.user.password, PASSWORD)
        self.assertFalse(self.user.check_password("not-the-password"))
        self.assertTrue(self.user.check_password(PASSWORD))


# ---------------------------------------------------------------------------
# 6. Input validation — empty, long, malformed
# ---------------------------------------------------------------------------

class InputValidationTests(TwoUserSetup):

    def test_empty_list_name_rejected(self):
        self.client.force_authenticate(self.alice)
        self.assertEqual(
            self.client.post("/api/lists/", {"name": ""}).status_code, 400)

    def test_whitespace_only_list_name_rejected(self):
        self.client.force_authenticate(self.alice)
        self.assertEqual(
            self.client.post("/api/lists/", {"name": "   "}).status_code, 400)

    def test_list_name_at_max_length_accepted(self):
        self.client.force_authenticate(self.alice)
        r = self.client.post("/api/lists/", {"name": "x" * 100})
        self.assertEqual(r.status_code, 201)

    def test_list_name_over_max_length_rejected(self):
        self.client.force_authenticate(self.alice)
        r = self.client.post("/api/lists/", {"name": "x" * 101})
        self.assertEqual(r.status_code, 400)

    def test_empty_item_text_rejected(self):
        self.client.force_authenticate(self.alice)
        self.assertEqual(
            self.client.post(self.items_url, {"text": ""}).status_code, 400)

    def test_item_text_at_max_length_accepted(self):
        self.client.force_authenticate(self.alice)
        r = self.client.post(self.items_url, {"text": "x" * 500})
        self.assertEqual(r.status_code, 201)

    def test_item_text_over_max_length_rejected(self):
        self.client.force_authenticate(self.alice)
        r = self.client.post(self.items_url, {"text": "x" * 501})
        self.assertEqual(r.status_code, 400)

    def test_missing_name_field_rejected(self):
        self.client.force_authenticate(self.alice)
        self.assertEqual(self.client.post("/api/lists/", {}).status_code, 400)

    def test_missing_text_field_rejected(self):
        self.client.force_authenticate(self.alice)
        self.assertEqual(self.client.post(self.items_url, {}).status_code, 400)

    def test_non_boolean_done_rejected(self):
        self.client.force_authenticate(self.alice)
        r = self.client.patch(
            self.item_url, {"done": "yes_please"}, format="json")
        self.assertEqual(r.status_code, 400)

    def test_nonexistent_list_id_returns_404(self):
        self.client.force_authenticate(self.alice)
        self.assertEqual(self.client.get(
            "/api/lists/999999/").status_code, 404)

    def test_nonexistent_item_id_returns_404(self):
        self.client.force_authenticate(self.alice)
        self.assertEqual(self.client.get(
            "/api/items/999999/").status_code, 404)

    def test_invalid_content_type_handled(self):
        """Malformed JSON with Content-Type application/json must return 400, not 500.

        DRF intentionally accepts form-encoded bodies (FormParser is a default
        parser), so sending application/x-www-form-urlencoded is not an error.
        What must NOT happen is a 500 when the body is claimed to be JSON but
        cannot be parsed.
        """
        self.client.force_authenticate(self.alice)
        r = self.client.post(
            "/api/lists/",
            data="{this is : not : json}",
            content_type="application/json",
        )
        self.assertIn(r.status_code, (400, 415),
                      f"Malformed JSON body returned {r.status_code}, expected 400 or 415")

    def test_unicode_in_list_name(self):
        self.client.force_authenticate(self.alice)
        r = self.client.post("/api/lists/", {"name": "买菜 🛒"}, format="json")
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.data["name"], "买菜 🛒")

    def test_unicode_in_item_text(self):
        self.client.force_authenticate(self.alice)
        r = self.client.post(
            self.items_url, {"text": "<script>alert(1)</script>"}, format="json")
        self.assertEqual(r.status_code, 201)
        # Stored literally; XSS prevention is the frontend's job (React escapes by default)
        self.assertEqual(Item.objects.get(
            id=r.data["id"]).text, "<script>alert(1)</script>")

    def test_empty_email_at_signup_rejected(self):
        self.assertEqual(
            self.client.post("/api/auth/signup/", {"email": "", "password": PASSWORD}).status_code, 400)

    def test_invalid_email_format_rejected(self):
        self.assertEqual(
            self.client.post("/api/auth/signup/", {"email": "not-an-email", "password": PASSWORD}).status_code, 400)

    def test_very_long_email_rejected(self):
        long_email = "a" * 200 + "@example.com"
        self.assertEqual(
            self.client.post("/api/auth/signup/", {"email": long_email, "password": PASSWORD}).status_code, 400)

    def test_duplicate_email_signup_rejected(self):
        self.client.post(
            "/api/auth/signup/", {"email": "dup@sec.test", "password": PASSWORD}, format="json")
        r = self.client.post(
            "/api/auth/signup/", {"email": "dup@sec.test", "password": PASSWORD}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertIn("email", r.data)


# ---------------------------------------------------------------------------
# 7. PostgresRateThrottle unit tests
# ---------------------------------------------------------------------------

class PostgresRateThrottleTests(APITestCase):
    """
    Targeted tests for the Postgres-backed throttle.
    These run against the in-process SQLite test DB, which supports the
    INSERT ... ON CONFLICT ... DO UPDATE syntax used by the throttle.
    """

    def setUp(self):
        from todos.models import AuthAttempt
        AuthAttempt.objects.all().delete()
        self.user = make_user("throttle@sec.test")

    def _login(self, password=PASSWORD):
        return self.client.post(
            "/api/auth/login/",
            {"email": "throttle@sec.test", "password": password},
            format="json",
        )

    def test_first_twenty_attempts_pass(self):
        """Requests 1–20 must not be throttled (may fail auth but not 429)."""
        from todos.models import AuthAttempt
        AuthAttempt.objects.all().delete()
        for i in range(20):
            r = self._login(password=f"wrong{i}")
            self.assertNotEqual(r.status_code, 429,
                                f"Request {i+1} was throttled unexpectedly")

    def test_twenty_first_attempt_throttled(self):
        """The 21st attempt within the same window must return 429."""
        from todos.models import AuthAttempt
        AuthAttempt.objects.all().delete()
        for i in range(20):
            self._login(password=f"wrong{i}")
        r = self._login(password="wrong20")
        self.assertEqual(r.status_code, 429)

    def test_throttle_resets_after_window(self):
        """
        Manipulating the stored window_start to a past window simulates the
        window expiring.  The next request should be allowed (count resets).
        """
        import time
        from todos.models import AuthAttempt

        AuthAttempt.objects.all().delete()
        # Fill the current window to the limit.
        for i in range(20):
            self._login(password=f"wrong{i}")

        # Expire all rows by back-dating expires_at.
        AuthAttempt.objects.update(expires_at=int(time.time()) - 1)

        # Next request should succeed (the row is deleted as expired).
        r = self._login(password="wrong_after_reset")
        self.assertNotEqual(r.status_code, 429)

    def test_different_ips_have_independent_counters(self):
        """
        Two clients with different REMOTE_ADDR values must each get their
        own counter; exhausting one must not affect the other.
        """
        from todos.models import AuthAttempt
        from rest_framework.test import APIClient

        AuthAttempt.objects.all().delete()

        client_a = APIClient(SERVER_NAME="testserver", REMOTE_ADDR="1.2.3.4")
        client_b = APIClient(SERVER_NAME="testserver", REMOTE_ADDR="5.6.7.8")

        # Exhaust client_a's quota.
        for i in range(21):
            client_a.post("/api/auth/login/",
                          {"email": "throttle@sec.test", "password": f"w{i}"},
                          format="json")

        # client_b should still be under its own limit.
        r = client_b.post("/api/auth/login/",
                          {"email": "throttle@sec.test", "password": "nope"},
                          format="json")
        self.assertNotEqual(r.status_code, 429,
                            "client_b was incorrectly throttled by client_a's counter")

    def test_authattempt_rows_cleaned_up(self):
        """
        Expired rows are deleted on the next request; the table must not
        grow unboundedly.
        """
        import time
        from todos.models import AuthAttempt

        AuthAttempt.objects.all().delete()
        self._login(password="wrong1")
        self.assertEqual(AuthAttempt.objects.count(), 1)

        # Expire the existing row.
        AuthAttempt.objects.update(expires_at=int(time.time()) - 1)

        # Next request triggers cleanup then inserts a fresh row.
        self._login(password="wrong2")
        # Only one row should exist (the fresh one for this window).
        self.assertEqual(AuthAttempt.objects.count(), 1)
