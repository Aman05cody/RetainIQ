"""Minimal test-mode Stripe adapter. Keep provider secrets on the server."""

import hmac
import json
import re
import time
from hashlib import sha256
from urllib.error import URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from retainiq.api.errors import ApiError


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def test_configuration(settings):
    secret = settings.stripe_test_secret_key
    price = settings.stripe_test_price_id
    origin = str(settings.stripe_site_origin or "").rstrip("/")
    parsed = urlsplit(origin)
    if (
        not secret or not secret.get_secret_value().startswith("sk_test_")
        or not price or not re.fullmatch(r"price_[A-Za-z0-9]+", price)
        or parsed.scheme != "https" or not parsed.hostname
        or parsed.username or parsed.password or parsed.path or parsed.query or parsed.fragment
    ):
        raise ApiError(503, "test_billing_unavailable", "Stripe test mode is not configured.")
    return secret.get_secret_value(), price, origin


def provider_session(path, key, fields, expected_host, idempotency_key):
    request = Request(
        f"https://api.stripe.com/v1/{path}",
        data=urlencode(fields).encode(),
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/x-www-form-urlencoded",
            "Idempotency-Key": idempotency_key,
        },
    )
    try:
        with build_opener(NoRedirect()).open(request, timeout=8) as response:
            data = json.loads(response.read(65536))
        target = data["url"]
        url = urlsplit(target)
        if (
            url.scheme != "https" or url.netloc != expected_host
            or (path == "checkout/sessions" and data.get("livemode") is not False)
        ):
            raise ValueError("Unexpected Stripe session")
        return target
    except (URLError, OSError, ValueError, KeyError, TypeError):
        raise ApiError(503, "test_billing_unavailable", "Stripe test mode did not return a valid session.") from None


def verify_event(body, header, secret, *, now=None):
    if not secret or not secret.startswith("whsec_") or not header or len(header) > 2048:
        raise ApiError(400, "invalid_webhook", "Webhook verification failed.")
    try:
        items = [part.split("=", 1) for part in header.split(",")]
        timestamps = [value for key, value in items if key == "t"]
        if len(timestamps) != 1 or not timestamps[0].isascii() or not timestamps[0].isdigit():
            raise ValueError
        timestamp = timestamps[0]
        if abs((time.time() if now is None else now) - int(timestamp)) > 300:
            raise ValueError
        expected = hmac.new(secret.encode(), timestamp.encode() + b"." + body, sha256).hexdigest()
        if not any(key == "v1" and value.isascii() and hmac.compare_digest(expected, value) for key, value in items):
            raise ValueError
        event = json.loads(body)
        if not isinstance(event, dict) or event.get("livemode") is not False:
            raise ValueError
        return event
    except (ValueError, UnicodeError):
        raise ApiError(400, "invalid_webhook", "Webhook verification failed.") from None
