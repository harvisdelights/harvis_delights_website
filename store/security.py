"""Small shared security controls for public account endpoints."""

import hashlib
import hmac
from datetime import timedelta

from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils import timezone

from .models import RequestThrottle


def _client_identity(request):
    """Use Render's forwarded client address without retaining it in plaintext."""
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
    return forwarded.split(",", 1)[0].strip() or request.META.get("REMOTE_ADDR", "unknown")


def _key(request, scope):
    value = f"{scope}:{_client_identity(request)}".encode("utf-8")
    return hmac.new(settings.SECRET_KEY.encode("utf-8"), value, hashlib.sha256).hexdigest()


def allow_request(request, *, scope, limit, window_seconds):
    """Atomically consume a request from a per-client, per-route window."""
    now = timezone.now()
    key = _key(request, scope)
    defaults = {
        "attempts": 0,
        "window_started_at": now,
        "expires_at": now + timedelta(seconds=window_seconds),
    }
    try:
        RequestThrottle.objects.get_or_create(key=key, defaults=defaults)
    except IntegrityError:
        # Another Gunicorn worker created this bucket concurrently.
        pass

    with transaction.atomic():
        bucket = RequestThrottle.objects.select_for_update().get(key=key)
        if bucket.expires_at <= now:
            bucket.attempts = 0
            bucket.window_started_at = now
            bucket.expires_at = now + timedelta(seconds=window_seconds)
        if bucket.attempts >= limit:
            return False, max(1, int((bucket.expires_at - now).total_seconds()))
        bucket.attempts += 1
        bucket.save(update_fields=("attempts", "window_started_at", "expires_at", "updated_at"))
    return True, 0
