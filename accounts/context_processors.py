"""
Context processors for EduFlow
Provides global context variables to all templates
"""

from accounts.models import PlatformSettings, InstructorNotification


def platform_settings(request):
    """
    Add platform settings to template context
    Makes site_name and support_email available in all templates
    """
    try:
        settings = PlatformSettings.get_settings()
        return {
            'platform_settings': settings,
            'site_name': settings.site_name,
            'support_email': settings.support_email,
            'instructor_commission': settings.instructor_commission_percentage,
            'minimum_payout': settings.minimum_payout_amount,
        }
    except Exception:
        # Return defaults if settings table doesn't exist yet
        return {
            'platform_settings': None,
            'site_name': 'EduFlow',
            'support_email': 'support@eduflow.com',
            'instructor_commission': 70.0,
            'minimum_payout': 50.0,
        }


def unread_notifications(request):
    """
    Add unread notifications count to template context
    Makes unread_notifications_count and unread_notifications available in all templates
    """
    if request.user.is_authenticated:
        try:
            unread_notifs = InstructorNotification.objects.filter(
                instructor=request.user,
                is_read=False
            ).order_by('-created_at')
            
            return {
                'unread_notifications_count': unread_notifs.count(),
                'unread_notifications': unread_notifs[:5],  # Show top 5 in navbar
            }
        except Exception:
            # Return empty if notifications table doesn't exist yet
            return {
                'unread_notifications_count': 0,
                'unread_notifications': [],
            }
    else:
        return {
            'unread_notifications_count': 0,
            'unread_notifications': [],
        }


def view_as_mode(request):
    """
    Add 'View As' mode status to template context.
    Makes is_viewing_as and viewing_as_role available in all templates.
    """
    if request.user.is_authenticated and (request.user.is_superuser or request.user.is_staff):
        is_viewing_as = hasattr(request.user, 'is_viewing_as') and request.user.is_viewing_as
        viewing_as_role = getattr(request.user, 'viewing_as_role', None)
        
        return {
            'is_viewing_as': is_viewing_as,
            'viewing_as_role': viewing_as_role,
        }
    else:
        return {
            'is_viewing_as': False,
            'viewing_as_role': None,
        }
