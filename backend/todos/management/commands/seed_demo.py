import os

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from todos.models import TodoList


class Command(BaseCommand):
    help = "Create the judges' test account (needs DEMO_PASSWORD)."

    def handle(self, *args, **options):
        password = os.environ.get("DEMO_PASSWORD")
        if not password:
            self.stdout.write("DEMO_PASSWORD not set; skipping demo account.")
            return
        email = os.environ.get("DEMO_EMAIL", "judge@example.com").lower()
        User = get_user_model()
        user, _ = User.objects.get_or_create(username=email, defaults={"email": email})
        user.set_password(password)
        user.save()
        if not user.lists.exists():
            todo_list = TodoList.objects.create(owner=user, name="Demo Day")
            todo_list.items.create(text="Deploy the app", done=True)
            todo_list.items.create(text="Write the README")
            todo_list.items.create(text="Test on a phone")
        self.stdout.write(f"Demo account ready: {email}")
