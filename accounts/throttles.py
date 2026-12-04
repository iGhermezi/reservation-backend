from rest_framework.throttling import ScopedRateThrottle

from accounts.services.login_attempts import get_recent_failed_attempts


class DatabaseLoginThrottle(ScopedRateThrottle):
    def allow_request(self, request, view):
        if getattr(view, "throttle_scope", None) != "auth-login":
            return super().allow_request(request, view)

        self.scope = "auth-login"
        self.rate = self.get_rate()
        self.num_requests, self.duration = self.parse_rate(self.rate)
        client_ip = self.get_ident(request)
        request._login_throttle_client_ip = client_ip
        request._login_throttle_limit = self.num_requests
        request._login_throttle_duration = self.duration
        self.now, self.history = get_recent_failed_attempts(
            client_ip,
            self.num_requests,
            self.duration,
        )
        return len(self.history) < self.num_requests

    def wait(self):
        if not self.history:
            return None
        elapsed = (self.now - self.history[-1]).total_seconds()
        return max(self.duration - elapsed, 0)
