from functools import wraps
from django.shortcuts import redirect
from django.contrib import messages
from django.http import HttpResponseForbidden


def role_required(*allowed_roles):
    """
    Decorator to restrict view access based on user role.
    Usage: @role_required('student', 'instructor')
    """
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                messages.warning(request, 'Please log in first.')
                return redirect('login')
            
            if request.user.role not in allowed_roles:
                messages.error(request, 'You do not have permission to access this page.')
                return redirect('home')
            
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator


def student_required(view_func):
    """
    Restrict access to students only.
    Allows superusers/staff to access for testing purposes.
    """
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.warning(request, 'Please log in first.')
            return redirect('login')
        
        # Allow superusers and staff to access student pages
        if request.user.is_superuser or request.user.is_staff:
            return view_func(request, *args, **kwargs)
        
        if not request.user.is_student:
            messages.error(request, 'This page is for students only.')
            return redirect('home')
        
        return view_func(request, *args, **kwargs)
    return wrapper


def instructor_required(view_func):
    """
    Restrict access to instructors only - allows unverified instructors.
    Allows superusers/staff to access for testing purposes.
    """
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.warning(request, 'Please log in first.')
            return redirect('login')
        
        # Allow superusers and staff to access instructor pages
        if request.user.is_superuser or request.user.is_staff:
            return view_func(request, *args, **kwargs)
        
        if not request.user.is_instructor:
            messages.error(request, 'This page is for instructors only.')
            return redirect('home')
        
        return view_func(request, *args, **kwargs)
    return wrapper


def verified_instructor_required(view_func):
    """
    Strict Approval Gate: Restrict access to verified instructors only.
    Blocks course creation, lesson management, and other instructor actions.
    Allows superusers/staff to bypass verification for testing.
    """
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.warning(request, 'Please log in first.')
            return redirect('login')
        
        # Allow superusers and staff to bypass verification
        if request.user.is_superuser or request.user.is_staff:
            return view_func(request, *args, **kwargs)
        
        if not request.user.is_instructor:
            messages.error(request, 'This page is for instructors only.')
            return redirect('home')
        
        # Strict Approval Gate: Check verification status
        if not request.user.is_verified or request.user.verification_status != 'verified':
            messages.error(request, 
                'Your instructor account is pending verification. You cannot create courses or lessons until approved by an administrator.')
            return redirect('instructor_waiting_room')
        
        return view_func(request, *args, **kwargs)
    return wrapper


def admin_required(view_func):
    """Restrict access to admins only"""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.warning(request, 'Please log in first.')
            return redirect('login')
        
        if not request.user.is_admin_user:
            messages.error(request, 'This page is for administrators only.')
            return redirect('home')
        
        return view_func(request, *args, **kwargs)
    return wrapper
