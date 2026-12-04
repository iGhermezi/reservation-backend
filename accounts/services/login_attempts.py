from datetime import timedelta

from django.db import connection, transaction
from django.utils import timezone

from accounts.models import AuthLoginAttempt


def _lock_client_ip(client_ip):
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))",
            [f"accounts:auth-login:{client_ip}"],
        )


def _delete_expired_attempts(cutoff):
    AuthLoginAttempt.objects.filter(created_at__lt=cutoff).delete()


def get_recent_failed_attempts(client_ip, limit, duration):
    now = timezone.now()
    cutoff = now - timedelta(seconds=duration)
    with transaction.atomic():
        _lock_client_ip(client_ip)
        _delete_expired_attempts(cutoff)
        history = list(
            AuthLoginAttempt.objects.filter(
                client_ip=client_ip,
                created_at__gte=cutoff,
            )
            .order_by("-created_at")
            .values_list("created_at", flat=True)[:limit]
        )
    return now, history


def record_failed_login(client_ip, limit, duration):
    now = timezone.now()
    cutoff = now - timedelta(seconds=duration)
    with transaction.atomic():
        _lock_client_ip(client_ip)
        _delete_expired_attempts(cutoff)
        if AuthLoginAttempt.objects.filter(
            client_ip=client_ip,
            created_at__gte=cutoff,
        ).count() >= limit:
            return
        AuthLoginAttempt.objects.create(client_ip=client_ip)
