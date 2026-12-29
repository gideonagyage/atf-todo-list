"""
Postgres-backed rate throttle for authentication endpoints.

Stores attempt counters in the AuthAttempt table so the limit is enforced
across all serverless function instances (Vercel, Render, etc.).

One row per (identifier, window).  On each request:
  1. Delete rows whose window has expired.
  2. INSERT … ON CONFLICT … DO UPDATE to increment the counter atomically.
  3. Read back the counter; if it exceeds the limit raise Throttled.

The identifier is the client IP, lowercased username, or a fixed string —
whatever the view passes via get_cache_key().

Fallback: if the DB query fails (e.g. table does not exist yet during the
very first migration run) the request is allowed through and the error is
logged.  This avoids a chicken-and-egg problem during deploy.
"""

import logging
import time

from django.db import IntegrityError, OperationalError, connection
from rest_framework.throttling import BaseThrottle
from rest_framework.exceptions import Throttled

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------
RATE_LIMIT  = 20          # maximum requests …
WINDOW_SECS = 60          # … per this many seconds


# ---------------------------------------------------------------------------
# Throttle class
# ---------------------------------------------------------------------------
class PostgresRateThrottle(BaseThrottle):
    """
    Drop-in replacement for ScopedRateThrottle on the auth endpoints.
    Uses the AuthAttempt DB table instead of in-memory cache.
    """

    scope = "auth"   # kept for compatibility with any existing scope checks

    def _identifier(self, request) -> str:
        """Return the key to throttle by: IP address."""
        xff = request.META.get("HTTP_X_FORWARDED_FOR")
        if xff:
            return xff.split(",")[0].strip()
        return request.META.get("REMOTE_ADDR", "unknown")

    def allow_request(self, request, view) -> bool:
        self.ident = self._identifier(request)
        now        = int(time.time())
        window     = now - (now % WINDOW_SECS)   # start of the current window
        expires    = window + WINDOW_SECS

        try:
            with connection.cursor() as cur:
                # Remove stale rows first (keeps the table tiny).
                cur.execute(
                    "DELETE FROM todos_authattempt "
                    "WHERE expires_at <= %s",
                    [now],
                )
                # Upsert: insert a new row or increment an existing one.
                cur.execute(
                    """
                    INSERT INTO todos_authattempt
                           (identifier, window_start, expires_at, count)
                    VALUES (%s, %s, %s, 1)
                    ON CONFLICT (identifier, window_start)
                    DO UPDATE SET count = todos_authattempt.count + 1
                    RETURNING count
                    """,
                    [self.ident, window, expires],
                )
                row   = cur.fetchone()
                count = row[0] if row else 1

        except (OperationalError, Exception) as exc:
            # Table not ready (first deploy before migration) — allow through.
            logger.warning("PostgresRateThrottle DB error, allowing request: %s", exc)
            return True

        if count > RATE_LIMIT:
            self.wait_seconds = expires - now
            return False
        return True

    def wait(self):
        return getattr(self, "wait_seconds", WINDOW_SECS)
