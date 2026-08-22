from functools import wraps
from django.shortcuts import redirect
from django.contrib import messages
from django.urls import reverse

def add_no_cache_headers(response):
    """Adds security headers to prevent browser caching of protected pages."""
    response['Cache-Control'] = 'no-cache, no-store, must-revalidate, max-age=0, private'
    response['Pragma'] = 'no-cache'
    response['Expires'] = '0'
    return response

def admin_required(view_func):
    """
    Decorator for views that checks if the user is authenticated and is an Admin.
    Rejects client users completely and prevents back-button caching.
    """
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.error(request, "Please log in to access the Admin Panel.")
            admin_login_url = f"{reverse('accounts:admin_login')}?next={request.path}"
            return add_no_cache_headers(redirect(admin_login_url))

        # Check role: User must be admin (user_type == 'admin' or is_staff / is_superuser)
        if not request.user.is_admin_user:
            messages.error(request, "You do not have permission to access the Admin Panel.")
            return add_no_cache_headers(redirect('accounts:access_denied'))

        response = view_func(request, *args, **kwargs)
        return add_no_cache_headers(response)

    return _wrapped_view

def client_required(view_func):
    """
    Decorator for views that checks if the user is authenticated as a Client/Customer.
    """
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            login_url = f"{reverse('accounts:login')}?next={request.path}"
            return redirect(login_url)

        if not request.user.is_client_user:
            messages.warning(request, "You are logged in as Administrator.")

        return view_func(request, *args, **kwargs)

    return _wrapped_view
