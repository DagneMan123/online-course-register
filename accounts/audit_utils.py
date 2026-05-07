"""
Audit logging utilities for tracking user activities and system changes
"""
from django.contrib.auth import get_user_model
from .models import AuditLog


User = get_user_model()


def log_activity(user, action_type, object_name, object_type=None, object_id=None, 
                details=None, request=None):
    """
    Log user activity to the audit trail
    
    Args:
        user: User who performed the action (can be None for system actions)
        action_type: Type of action (must be in AuditLog.ACTION_TYPES)
        object_name: Name/description of the affected object
        object_type: Type of object (Course, User, Lesson, etc.)
        object_id: ID of the affected object
        details: Additional details about the action
        request: HTTP request object (for IP and user agent)
    """
    ip_address = None
    user_agent = None
    
    if request:
        # Get IP address
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip_address = x_forwarded_for.split(',')[0]
        else:
            ip_address = request.META.get('REMOTE_ADDR')
        
        # Get user agent
        user_agent = request.META.get('HTTP_USER_AGENT', '')
    
    AuditLog.objects.create(
        user=user,
        action_type=action_type,
        object_name=object_name,
        object_type=object_type,
        object_id=object_id,
        details=details,
        ip_address=ip_address,
        user_agent=user_agent
    )


def log_login(user, request=None):
    """Log user login"""
    log_activity(
        user=user,
        action_type='login',
        object_name=f"User {user.get_full_name() or user.username}",
        object_type='User',
        object_id=user.id,
        details=f"User logged in as {user.get_role_display()}",
        request=request
    )


def log_logout(user, request=None):
    """Log user logout"""
    log_activity(
        user=user,
        action_type='logout',
        object_name=f"User {user.get_full_name() or user.username}",
        object_type='User',
        object_id=user.id,
        details=f"User logged out",
        request=request
    )


def log_registration(user, request=None):
    """Log user registration"""
    log_activity(
        user=user,
        action_type='register',
        object_name=f"New {user.get_role_display()}: {user.get_full_name() or user.username}",
        object_type='User',
        object_id=user.id,
        details=f"New user registered with role: {user.get_role_display()}",
        request=request
    )


def log_course_created(user, course, request=None):
    """Log course creation"""
    log_activity(
        user=user,
        action_type='created',
        object_name=f"Course: {course.title}",
        object_type='Course',
        object_id=course.id,
        details=f"Course created by {user.get_full_name() or user.username}",
        request=request
    )


def log_course_published(user, course, request=None):
    """Log course publication"""
    log_activity(
        user=user,
        action_type='published',
        object_name=f"Course: {course.title}",
        object_type='Course',
        object_id=course.id,
        details=f"Course published by {user.get_full_name() or user.username}",
        request=request
    )


def log_lesson_created(user, lesson, request=None):
    """Log lesson creation"""
    log_activity(
        user=user,
        action_type='created',
        object_name=f"Lesson: {lesson.title}",
        object_type='Lesson',
        object_id=lesson.id,
        details=f"Lesson added to course '{lesson.course.title}'",
        request=request
    )


def log_user_verification(admin_user, instructor, action_type, request=None):
    """Log instructor verification actions"""
    action_name = 'verified' if action_type == 'verified' else 'rejected'
    log_activity(
        user=admin_user,
        action_type=action_name,
        object_name=f"Instructor: {instructor.get_full_name() or instructor.username}",
        object_type='User',
        object_id=instructor.id,
        details=f"Instructor {action_name} by admin {admin_user.get_full_name() or admin_user.username}",
        request=request
    )


def log_enrollment(student, course, request=None):
    """Log course enrollment"""
    log_activity(
        user=student,
        action_type='enrolled',
        object_name=f"Course: {course.title}",
        object_type='Enrollment',
        object_id=course.id,
        details=f"Student enrolled in course",
        request=request
    )


def log_course_completion(student, course, request=None):
    """Log course completion"""
    log_activity(
        user=student,
        action_type='completed',
        object_name=f"Course: {course.title}",
        object_type='Enrollment',
        object_id=course.id,
        details=f"Student completed course",
        request=request
    )


def log_moderation_action(moderator, course, action_type, reason=None, request=None):
    """Log moderation actions (flag, hide, resolve)"""
    action_name = action_type
    details = f"Course {action_name} by moderator {moderator.get_full_name() or moderator.username}"
    if reason:
        details += f" - Reason: {reason}"
    
    log_activity(
        user=moderator,
        action_type=action_name,
        object_name=f"Course: {course.title}",
        object_type='Course',
        object_id=course.id,
        details=details,
        request=request
    )