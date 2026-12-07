import math
from datetime import timedelta

from django.db import connection, transaction
from django.utils import timezone
from rest_framework.exceptions import AuthenticationFailed, Throttled

from accounts.models import AuthLoginAttempt


def _lock_client_ip(client_ip):
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))",
            [f"accounts:auth-login:{client_ip}"],
        )


def authenticate_with_failed_login_limit(
    serializer, client_ip, limit, duration
):
    client_ip = str(client_ip)[:255]
    authentication_error = None

    with transaction.atomic():
        _lock_client_ip(client_ip)
        now = timezone.now()
        cutoff = now - timedelta(seconds=duration)
        AuthLoginAttempt.objects.filter(
            client_ip=client_ip,
            created_at__lt=cutoff,
        ).delete()
        attempts = AuthLoginAttempt.objects.filter(
            client_ip=client_ip,
            created_at__gte=cutoff,
        )
        if attempts.count() >= limit:
            oldest_attempt = attempts.order_by("created_at").values_list(
                "created_at", flat=True
            ).first()
            wait = max(
                1,
                math.ceil(
                    duration - (now - oldest_attempt).total_seconds()
                ),
            )
            raise Throttled(wait=wait)

        try:
            serializer.is_valid(raise_exception=True)
        except AuthenticationFailed as exc:
            AuthLoginAttempt.objects.create(client_ip=client_ip)
            authentication_error = exc

    if authentication_error is not None:
        raise authentication_error
    return serializer.validated_data
