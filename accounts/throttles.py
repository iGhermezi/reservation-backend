from datetime import timedelta

from django.db import connection, transaction
from django.utils import timezone
from rest_framework.throttling import ScopedRateThrottle

from accounts.models import AuthLoginAttempt


class DatabaseLoginThrottle(ScopedRateThrottle):
    def allow_request(self, request, view):
        if getattr(view, "throttle_scope", None) != "auth-login":
            return super().allow_request(request, view)

        self.scope = "auth-login"
        self.rate = self.get_rate()
        self.num_requests, self.duration = self.parse_rate(self.rate)
        client_ip = self.get_ident(request)
        now = timezone.now()
        cutoff = now - timedelta(seconds=self.duration)

        with transaction.atomic():
            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))",
                    [f"accounts:auth-login:{client_ip}"],
                )

            AuthLoginAttempt.objects.filter(created_at__lt=cutoff).delete()
            self.history = list(
                AuthLoginAttempt.objects.filter(
                    client_ip=client_ip,
                    created_at__gte=cutoff,
                )
                .order_by("-created_at")
                .values_list("created_at", flat=True)[:self.num_requests]
            )
            self.now = now
            if len(self.history) >= self.num_requests:
                return self.throttle_failure()

            AuthLoginAttempt.objects.create(client_ip=client_ip)
        return True

    def wait(self):
        if not self.history:
            return None
        elapsed = (self.now - self.history[-1]).total_seconds()
        return max(self.duration - elapsed, 0)
