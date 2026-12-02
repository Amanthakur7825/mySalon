"""Middleware to lock the owner dashboard session whenever the owner leaves it."""
from django.conf import settings
from django.contrib.auth import logout


class OwnerDashboardLeaveMiddleware:
    """Automatically sign out an owner session if they navigate away from /owner/."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        path = request.path_info or '/'
        static_prefix = f"/{settings.STATIC_URL.lstrip('/')}"
        media_prefix = f"/{settings.MEDIA_URL.lstrip('/')}"

        is_asset_or_api = (
            path.startswith(static_prefix)
            or path.startswith(media_prefix)
            or path.startswith('/api/')
            or path == '/favicon.ico'
        )

        if (
            not is_asset_or_api
            and not path.startswith('/owner/')
            and request.user.is_authenticated
            and request.session.get('owner_dashboard_active')
        ):
            logout(request)

        return self.get_response(request)
