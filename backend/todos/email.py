"""
Transactional email via Brevo's HTTP API.

Environment variables:
  BREVO_API_KEY        — Brevo v3 API key (starts with "xkeysib-…")
  BREVO_SENDER_EMAIL   — verified sender address in your Brevo account
  SITE_URL             — public base URL, e.g. "https://stepuplists.vercel.app"
                         (no trailing slash)

Behaviour when BREVO_API_KEY is not set:
  DEBUG=true  — prints the reset link to stdout (local development).
  DEBUG=false — logs an error WITHOUT the link or token (production safety).
"""

import json
import logging
import os
import urllib.request
import urllib.error

logger = logging.getLogger(__name__)

BREVO_API_URL = "https://api.brevo.com/v3/smtp/email"


def send_password_reset_email(to_email: str, reset_link: str) -> None:
    """
    Send a password-reset email via Brevo.

    Parameters
    ----------
    to_email : str
        Recipient address.
    reset_link : str
        The full HTTPS reset URL including uid and token query parameters.
    """
    subject = "Reset your StepUp Lists password"
    html = f"""
<p>Hi,</p>
<p>We received a request to reset the password for your StepUp Lists account.</p>
<p><a href="{reset_link}">Reset my password</a></p>
<p>This link expires in 1 hour and can only be used once.
If you did not request a password reset, you can ignore this email.</p>
<p>— StepUp Lists</p>
"""
    text = (
        "Reset your StepUp Lists password\n\n"
        "Use the link below to set a new password. "
        "It expires in 1 hour and works only once.\n\n"
        f"{reset_link}\n\n"
        "If you did not request a reset, ignore this email."
    )

    api_key = os.environ.get("BREVO_API_KEY", "")
    sender_email = os.environ.get("BREVO_SENDER_EMAIL", "noreply@example.com")
    debug = os.environ.get("DEBUG", "false").lower() == "true"

    if not api_key:
        if debug:
            # Safe to print the link locally.
            print(
                f"\n{'='*60}\n"
                f"[DEV] Password reset email (not sent — no BREVO_API_KEY)\n"
                f"To:      {to_email}\n"
                f"Subject: {subject}\n"
                f"Link:    {reset_link}\n"
                f"{'='*60}\n"
            )
        else:
            # Production: never log the link or token.
            logger.error(
                "Password reset email could not be sent to %s: "
                "BREVO_API_KEY is not configured. "
                "Set it in the deployment environment variables.",
                to_email,
            )
        return

    payload = {
        "sender":      {"email": sender_email, "name": "StepUp Lists"},
        "to":          [{"email": to_email}],
        "subject":     subject,
        "htmlContent": html,
        "textContent": text,
    }

    req = urllib.request.Request(
        BREVO_API_URL,
        data=json.dumps(payload).encode(),
        headers={
            "Content-Type": "application/json",
            "api-key":      api_key,
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            logger.info(
                "Brevo accepted email to %s (HTTP %s)", to_email, resp.status)
    except urllib.error.HTTPError as exc:
        body = exc.read().decode(errors="replace")
        logger.error(
            "Brevo rejected email to %s: HTTP %s — %s",
            to_email, exc.code, body,
        )
        raise
    except urllib.error.URLError as exc:
        logger.error(
            "Brevo request failed for %s: %s", to_email, exc.reason)
        raise
