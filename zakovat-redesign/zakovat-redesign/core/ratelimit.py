"""Oddiy rate limiting: IP bo'yicha, belgilangan vaqt oynasida urinishlar soni chegarasi.

Hisoblagich Django cache'da (bitta gunicorn worker uchun to'g'ri). Ko'p worker yoki bir necha server bo'lsa,
umumiy cache (masalan Redis) kerak bo'ladi — bu cheklov hujjatlashtirilgan.
"""

from functools import wraps

from django.conf import settings
from django.core.cache import cache
from django.http import HttpResponse


def client_ip(request) -> str:
    # Caddy klient IP sini X-Forwarded-For ro'yxatining OXIRIGA qo'shadi; oxirgisi ishonchli
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
    if forwarded:
        return forwarded.split(",")[-1].strip()
    return request.META.get("REMOTE_ADDR", "unknown")


def rate_limit(scope: str, limit: int, window: int):
    def decorator(view):
        @wraps(view)
        def wrapper(request, *args, **kwargs):
            if not getattr(settings, "RATELIMIT_ENABLED", True):  # testlarda o'chiriladi
                return view(request, *args, **kwargs)
            key = f"rl:{scope}:{client_ip(request)}"
            cache.add(key, 0, window)
            try:
                count = cache.incr(key)
            except ValueError:  # kalit muddati tugagan bo'lsa
                cache.set(key, 1, window)
                count = 1
            if count > limit:
                response = HttpResponse(
                    "Juda ko'p urinish. Bir necha daqiqadan keyin qayta urinib ko'ring.",
                    status=429, content_type="text/plain; charset=utf-8",
                )
                response["Retry-After"] = str(window)
                return response
            return view(request, *args, **kwargs)
        return wrapper
    return decorator
