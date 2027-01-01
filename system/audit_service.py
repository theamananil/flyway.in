from .models import AuditLog
from .rate_limit import get_client_ip


def log_audit_event(
    user,
    action,
    target_model='',
    target_id='',
    description='',
    previous_value='',
    new_value='',
    reason='',
    request=None,
    ip_address=None
):
    """
    Central helper for creating structured audit log entries across the Flyway system.
    Captures actor, action, target object, state deltas, operational rationale, and network context safely.
    """
    if request and not ip_address:
        ip_address = get_client_ip(request)

    return AuditLog.objects.create(
        user=user if (user and user.is_authenticated) else None,
        action=str(action).upper(),
        target_model=str(target_model),
        target_id=str(target_id),
        description=str(description),
        previous_value=str(previous_value) if previous_value else '',
        new_value=str(new_value) if new_value else '',
        reason=str(reason) if reason else '',
        ip_address=ip_address
    )
