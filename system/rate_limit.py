import ipaddress
import time
from django.core.cache import cache


def get_client_ip(request):
    """
    Extracts the client IP address from request META headers safely.
    Validates IP format and falls back to REMOTE_ADDR.
    """
    if not request:
        return None

    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        parts = [p.strip() for p in x_forwarded_for.split(',') if p.strip()]
        for part in parts:
            try:
                ipaddress.ip_address(part)
                return part
            except ValueError:
                continue

    remote_addr = request.META.get('REMOTE_ADDR')
    if remote_addr:
        try:
            ipaddress.ip_address(remote_addr)
            return remote_addr
        except ValueError:
            pass

    return remote_addr or None


def is_rate_limited(request, action='enquiry_submission', max_requests=5, timeout_seconds=600):
    """
    Checks if the client (IP + Session) has exceeded the allowable request limit within the time window.
    Returns: (is_limited: bool, remaining_seconds: int)
    """
    ip = get_client_ip(request)
    session_key = request.session.session_key or 'anonymous'
    cache_key = f"rate_limit:{action}:{ip}:{session_key}"

    history = cache.get(cache_key, [])
    now = time.time()

    # Filter entries within the sliding window
    history = [t for t in history if now - t < timeout_seconds]

    if len(history) >= max_requests:
        oldest = history[0]
        remaining = int(timeout_seconds - (now - oldest))
        return True, max(1, remaining)

    # Record this attempt
    history.append(now)
    cache.set(cache_key, history, timeout_seconds)
    return False, 0
