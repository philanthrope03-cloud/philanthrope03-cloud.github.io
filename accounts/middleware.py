from __future__ import annotations

from typing import Any

from .models import AuditLog


class AuditLogMiddleware:
    """Capture a lightweight audit trail for sensitive hospital routes."""

    SENSITIVE_PREFIXES = (
        "/patients/",
        "/appointments/",
        "/doctors/",
        "/accounts/setup-password/",
        "/accounts/activate/",
    )

    ACTION_BY_METHOD = {
        "GET": "READ",
        "HEAD": "READ",
        "POST": "CREATE",
        "PUT": "UPDATE",
        "PATCH": "UPDATE",
        "DELETE": "DELETE",
    }

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        self._log_request(request, response)
        return response

    def _log_request(self, request, response) -> None:
        path = request.path or ""
        if not path.startswith(self.SENSITIVE_PREFIXES):
            return

        action = self.ACTION_BY_METHOD.get(request.method)
        if action is None:
            return

        actor = request.user if getattr(request, "user", None) and request.user.is_authenticated else None
        ip_address = self._extract_ip(request)
        user_agent = (request.META.get("HTTP_USER_AGENT") or "")[:255]

        object_id = ""
        object_type = ""
        resolver = getattr(request, "resolver_match", None)
        if resolver and resolver.kwargs:
            object_id = str(resolver.kwargs.get("pk") or resolver.kwargs.get("id") or "")
            object_type = resolver.url_name or ""

        try:
            AuditLog.objects.create(
                actor=actor,
                action=action,
                method=request.method,
                path=path[:255],
                status_code=int(getattr(response, "status_code", 0) or 0),
                ip_address=ip_address,
                user_agent=user_agent,
                object_type=object_type,
                object_id=object_id,
                details={"query": request.META.get("QUERY_STRING", "")[:200]},
            )
        except Exception:
            # Never block user actions due to audit persistence issues.
            return

    @staticmethod
    def _extract_ip(request) -> str | None:
        forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()
        remote = request.META.get("REMOTE_ADDR")
        return remote.strip() if remote else None
