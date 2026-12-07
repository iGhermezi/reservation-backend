import math
from datetime import timedelta

from django.db import connection, transaction
from django.utils import timezone
from rest_framework.exceptions import Throttled

from accounts.models import AuthLoginAttempt


def check_and_record_request_attempt(scope, key, limit, duration):
    key = str(key or "unknown")[:255]
    lock_key = f"accounts:{scope}:{key}"

    with transaction.atomic():
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))",
                [lock_key],
            )

        now = timezone.now()
        cutoff = now - timedelta(seconds=duration)
        attempts = AuthLoginAttempt.objects.filter(
            client_ip=lock_key,
            created_at__gte=cutoff,
        )
        attempts.filter(created_at__lt=cutoff).delete()
        if attempts.count() >= limit:
            oldest = attempts.order_by("created_at").values_list(
                "created_at", flat=True
            ).first()
            wait = max(
                1,
                min(duration, math.ceil(duration - (now - oldest).total_seconds())),
            )
            raise Throttled(wait=wait)
        AuthLoginAttempt.objects.create(client_ip=lock_key)
