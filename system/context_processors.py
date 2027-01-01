def notifications_processor(request):
    """Provides unread notification counts for authenticated dashboard users."""
    user = getattr(request, 'user', None)
    if not user or not user.is_authenticated:
        return {'unread_notifications_count': 0}

    from system.models import Notification
    try:
        count = Notification.objects.filter(recipient=user, is_read=False).count()
    except Exception:
        count = 0

    return {'unread_notifications_count': count}
