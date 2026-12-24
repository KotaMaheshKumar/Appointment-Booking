"""Find the visitor's IP address, and limit how often they can submit a form."""

from functools import wraps

from django.conf import settings
from django.core.cache import cache
from django.http import HttpResponse


def client_ip(request):
    """The visitor's address. Proxy headers are trusted only if configured."""
    count = settings.TRUSTED_PROXY_COUNT
    if count:
        forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "").split(",")
        if len(forwarded) >= count and forwarded[-count].strip():
            return forwarded[-count].strip()
    return request.META.get("REMOTE_ADDR", "")


def axes_username(request, credentials):
    """Count failed logins per email, ignoring capital letters."""
    data = credentials or request.POST
    return (data.get("username") or data.get("email") or "").strip().lower()


def rate_limit(scope, limit=10, seconds=60):
    """Allow only a few form submissions per address in each time window."""

    def decorator(view):
        @wraps(view)
        def wrapper(request, *args, **kwargs):
            if request.method == "POST":
                key = f"ratelimit:{scope}:{client_ip(request)}"
                cache.add(key, 0, seconds)
                if cache.incr(key) > limit:
                    return HttpResponse(
                        "Too many attempts. Please wait a minute.",
                        status=429,
                        content_type="text/plain",
                    )
            return view(request, *args, **kwargs)

        return wrapper

    return decorator
