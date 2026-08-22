from django.shortcuts import redirect
from django.contrib import messages
from django.urls import reverse
from accounts.decorators import add_no_cache_headers

class AdminSecurityMiddleware:
    """
    Middleware that enforces admin authorization and disables caching for all /dashboard/ routes.
    Prevents manual URL typing and browser back-button access for unauthorized users.
    """
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        path = request.path_info

        # Intercept all requests targeting dashboard routes
        if path.startswith('/dashboard/'):
            # Allow admin login/logout routes if any exist under dashboard
            if path in [reverse('accounts:admin_login'), reverse('accounts:admin_logout')]:
                response = self.get_response(request)
                return add_no_cache_headers(response)

            if not request.user.is_authenticated:
                messages.error(request, "Authentication required to access Admin Panel.")
                admin_login_url = f"{reverse('accounts:admin_login')}?next={path}"
                response = redirect(admin_login_url)
                return add_no_cache_headers(response)

            if not request.user.is_admin_user:
                messages.error(request, "You do not have permission to access the Admin Panel.")
                response = redirect('accounts:access_denied')
                return add_no_cache_headers(response)

        response = self.get_response(request)

        # Disable cache on all admin dashboard responses
        if path.startswith('/dashboard/'):
            add_no_cache_headers(response)

        return response
