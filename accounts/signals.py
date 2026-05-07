"""
Django signals for automatic audit logging
"""
from django.db.models.signals import post_save, post_delete
from django.contrib.auth.signals import user_logged_in, user_logged_out
from django.dispatch import receiver
from django.contrib.auth import get_user_model
from .audit_utils import (
    log_login, log_logout, log_registration, log_course_created, 
    log_lesson_created, log_user_verification, log_enrollment
)

User = get_user_model()


@receiver(user_logged_in)
def log_user_login(sender, request, user, **kwargs):
    """Log when a user logs in"""
    log_login(user, request)


@receiver(user_logged_out)
def log_user_logout(sender, request, user, **kwargs):
    """Log when a user logs out"""
    if user and user.is_authenticated:
        log_logout(user, request)


@receiver(post_save, sender=User)
def log_user_registration(sender, instance, created, **kwargs):
    """Log when a new user registers"""
    if created:
        log_registration(instance)


# Course and Lesson signals will be added after importing the models
# This prevents circular import issues
def setup_course_signals():
    """Setup signals for course-related models"""
    try:
        from courses.models import Course, Lesson, Enrollment
        
        @receiver(post_save, sender=Course)
        def log_course_activity(sender, instance, created, **kwargs):
            """Log course creation and status changes"""
            if created:
                log_course_created(instance.instructor, instance)
            elif hasattr(instance, '_status_changed') and instance._status_changed:
                # This will be set in the course model when status changes
                if instance.status == 'published':
                    from .audit_utils import log_course_published
                    log_course_published(instance.instructor, instance)
        
        @receiver(post_save, sender=Lesson)
        def log_lesson_activity(sender, instance, created, **kwargs):
            """Log lesson creation"""
            if created:
                log_lesson_created(instance.course.instructor, instance)
        
        @receiver(post_save, sender=Enrollment)
        def log_enrollment_activity(sender, instance, created, **kwargs):
            """Log course enrollments"""
            if created:
                log_enrollment(instance.student, instance.course)
                
    except ImportError:
        # Courses app not available yet
        pass


# Setup course signals when this module is imported
setup_course_signals()