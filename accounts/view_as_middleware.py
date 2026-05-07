"""
Middleware to support 'View As' mode for superusers/staff.
Allows admins to test the UI as different user roles without logging out.
"""
from django.utils.deprecation import MiddlewareMixin


class ViewAsMiddleware(MiddlewareMixin):
    """
    Middleware that allows superusers/staff to view the site as different roles.
    
    Usage:
    - Admin sets session variable 'view_as_role' to 'student' or 'instructor'
    - Middleware temporarily overrides role checks
    - Admin can exit 'View As' mode to return to normal admin view
    """
    
    def process_request(self, request):
        """
        Process request and apply 'View As' mode if active.
        """
        if not request.user.is_authenticated:
            return None
        
        # Only allow superusers and staff to use 'View As' mode
        if not (request.user.is_superuser or request.user.is_staff):
            # Clear any view_as_role if non-admin somehow has it
            if 'view_as_role' in request.session:
                del request.session['view_as_role']
            return None
        
        # Check if 'View As' mode is active
        view_as_role = request.session.get('view_as_role', None)
        
        if view_as_role:
            # Store original role properties for reference
            request.user._original_is_student = request.user.is_student
            request.user._original_is_instructor = request.user.is_instructor
            request.user._original_is_admin_user = request.user.is_admin_user
            request.user._original_role = request.user.role
            
            # Override role properties based on 'View As' mode
            if view_as_role == 'student':
                request.user.is_student = True
                request.user.is_instructor = False
                request.user.is_admin_user = False
                request.user.role = 'student'
            elif view_as_role == 'instructor':
                request.user.is_student = False
                request.user.is_instructor = True
                request.user.is_admin_user = False
                request.user.role = 'instructor'
            
            # Mark that user is in 'View As' mode
            request.user.is_viewing_as = True
            request.user.viewing_as_role = view_as_role
        else:
            request.user.is_viewing_as = False
            request.user.viewing_as_role = None
        
        return None
