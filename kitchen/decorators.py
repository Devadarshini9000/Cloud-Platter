from django.shortcuts import redirect
from django.contrib import messages
from functools import wraps

def role_required(*allowed_roles):
    """
    Decorator to restrict view access based on user role.
    Allowed roles: 'customer', 'admin'
    """
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            if not request.user.is_authenticated:
                messages.warning(request, "Please log in to continue.")
                return redirect('login')
            
            # Superusers always have full admin access
            if request.user.is_superuser:
                return view_func(request, *args, **kwargs)

            profile = getattr(request.user, 'profile', None)
            if profile and profile.role in allowed_roles:
                return view_func(request, *args, **kwargs)

            messages.error(request, "You are not authorized to view that page.")
            return redirect('dashboard_dispatch')
        return _wrapped_view
    return decorator
