from django.conf import settings
from django.db import models


class TodoList(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL,
                              on_delete=models.CASCADE, related_name="lists")
    name = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]


class Item(models.Model):
    todo_list = models.ForeignKey(
        TodoList, on_delete=models.CASCADE, related_name="items")
    text = models.CharField(max_length=500)
    done = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        # done items sink to the bottom
        ordering = ["done", "created_at", "id"]


class AuthAttempt(models.Model):
    """Stores per-IP auth attempt counts for the Postgres-backed rate throttle."""
    identifier = models.CharField(max_length=200)
    window_start = models.BigIntegerField()   # Unix timestamp of window start
    expires_at = models.BigIntegerField()    # Unix timestamp when this row expires
    count = models.PositiveIntegerField(default=1)

    class Meta:
        # The throttle upserts on (identifier, window_start).
        unique_together = [("identifier", "window_start")]
        indexes = [
            models.Index(fields=["expires_at"]),  # fast cleanup of stale rows
        ]
