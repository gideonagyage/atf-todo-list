from django.contrib.auth import get_user_model
from django.core.cache import cache
from rest_framework.test import APIClient, APITestCase

from .models import TodoList

User = get_user_model()
PASSWORD = "Str0ng-pass-123"


class AuthTests(APITestCase):
    def setUp(self):
        cache.clear()

    def signup(self, email="a@example.com", password=PASSWORD):
        return self.client.post("/api/auth/signup/", {"email": email, "password": password}, format="json")

    def test_signup_login_logout_and_hashed_password(self):
        self.assertEqual(self.signup().status_code, 201)
        self.assertNotEqual(User.objects.get().password, PASSWORD)
        self.assertEqual(self.client.get("/api/auth/me/").data["email"], "a@example.com")
        self.assertEqual(self.client.post("/api/auth/logout/").status_code, 204)
        self.assertIsNone(self.client.get("/api/auth/me/").data["email"])
        response = self.client.post("/api/auth/login/", {"email": "A@example.com", "password": PASSWORD})
        self.assertEqual(response.status_code, 200)

    def test_clear_errors(self):
        self.signup()
        self.client.post("/api/auth/logout/")
        self.assertIn("email", self.signup().data)  # duplicate
        self.assertIn("email", self.signup(email="").data)  # empty
        self.assertIn("password", self.signup(email="b@example.com", password="123").data)
        wrong = self.client.post("/api/auth/login/", {"email": "a@example.com", "password": "nope"})
        self.assertEqual(wrong.status_code, 400)

    def test_signed_out_visitor_sees_nothing(self):
        self.assertEqual(self.client.get("/api/lists/").status_code, 403)

    def test_login_needs_csrf_token(self):
        client = APIClient(enforce_csrf_checks=True)
        response = client.post("/api/auth/login/", {"email": "a@example.com", "password": PASSWORD})
        self.assertEqual(response.status_code, 403)


class ListTests(APITestCase):
    def setUp(self):
        self.alice = User.objects.create_user("alice@example.com", password=PASSWORD)
        self.bob = User.objects.create_user("bob@example.com", password=PASSWORD)
        self.list = TodoList.objects.create(owner=self.alice, name="Private")
        self.item = self.list.items.create(text="Secret")

    def test_full_flow(self):
        self.client.force_authenticate(self.alice)
        list_id = self.client.post("/api/lists/", {"name": "Shop"}).data["id"]
        self.assertEqual(self.client.patch(f"/api/lists/{list_id}/", {"name": "Market"}).data["name"], "Market")
        item_id = self.client.post(f"/api/lists/{list_id}/items/", {"text": "Rice"}).data["id"]
        self.assertEqual(self.client.get(f"/api/lists/{list_id}/").data["open_count"], 1)
        self.client.patch(f"/api/items/{item_id}/", {"done": True}, format="json")
        self.assertEqual(self.client.get(f"/api/lists/{list_id}/").data["open_count"], 0)
        self.client.patch(f"/api/items/{item_id}/", {"done": False, "text": "Beans"}, format="json")
        self.assertEqual(self.client.get(f"/api/items/{item_id}/").data["text"], "Beans")
        self.assertEqual(self.client.delete(f"/api/items/{item_id}/").status_code, 204)
        self.assertEqual(self.client.delete(f"/api/lists/{list_id}/").status_code, 204)

    def test_other_user_cannot_read_or_change(self):
        self.client.force_authenticate(self.bob)
        self.assertEqual(self.client.get("/api/lists/").data, [])
        lst, item = f"/api/lists/{self.list.id}/", f"/api/items/{self.item.id}/"
        attempts = [
            self.client.get(lst), self.client.patch(lst, {"name": "x"}), self.client.delete(lst),
            self.client.get(lst + "items/"), self.client.post(lst + "items/", {"text": "x"}),
            self.client.post(lst + "clear-completed/"),
            self.client.get(item), self.client.patch(item, {"text": "x"}), self.client.delete(item),
        ]
        self.assertEqual({r.status_code for r in attempts}, {404})
        self.item.refresh_from_db()
        self.assertEqual(self.item.text, "Secret")

    def test_blank_values_rejected(self):
        self.client.force_authenticate(self.alice)
        self.assertEqual(self.client.post("/api/lists/", {"name": "   "}).status_code, 400)
        self.assertEqual(self.client.post(f"/api/lists/{self.list.id}/items/", {"text": ""}).status_code, 400)
