"""
Accounts app — Decorators for role-based access control.
"""

from functools import wraps
from django.shortcuts import redirect
from django.contrib import messages


def role_required(*roles):
    """
    Decorator that restricts view access to users with specific roles.
    Usage: @role_required('manager') or @role_required('manager', 'technician')
    """
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect('accounts:login')
            if request.user.role not in roles:
                messages.error(request, 'You do not have permission to access that page.')
                return redirect('dashboard:index')
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator


def manager_required(view_func):
    """Shortcut decorator — restricts to manager role only."""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('accounts:login')
        if not request.user.is_manager:
            messages.error(request, 'This action requires manager privileges.')
            return redirect('dashboard:index')
        return view_func(request, *args, **kwargs)
    return wrapper
