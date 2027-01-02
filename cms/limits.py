"""Simple counters for the enquiry form and the login page."""
import hashlib

from django.conf import settings
from django.core.cache import cache


def client_key(request, scope):
    address = request.META.get("REMOTE_ADDR", "")
    if settings.TRUST_PROXY:
        address = request.META.get("HTTP_X_REAL_IP", address)
    return f"limit:{scope}:{hashlib.sha256(address.encode()).hexdigest()[:24]}"


def hit(key, seconds):
    """Count one attempt and return the number so far in this window."""
    cache.add(key, 0, seconds)
    try:
        return cache.incr(key)
    except ValueError:
        cache.set(key, 1, seconds)
        return 1
