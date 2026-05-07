# Course Approval Submission View
from django.shortcuts import get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from django.views.decorators.http import require_http_methods
from .models import Course
from accounts.decorators import instructor_required


@login_required(login_url='login')
@instructor_required
@require_http_methods(["POST"])
def submit_course_for_approval(request, course_id):
    """
    Submit a draft or rejected course for admin approval
    """
    course = get_object_or_404(Course, id=course_id, instructor=request.user)
    
    # Only allow submission if course is draft or rejected
    if course.status not in ['draft', 'rejected']:
        messages.error(request, f'Course "{course.title}" cannot be submitted. Current status: {course.get_status_display()}')
        return redirect('instructor_dashboard')
    
    # Validate course has minimum content
    if not course.lessons.exists():
        messages.error(request, 'Please add at least one lesson before submitting for approval.')
        return redirect('manage_curriculum', course_id=course.id)
    
    # Update course status to pending
    course.status = 'pending'
    course.rejection_reason = None  # Clear previous rejection reason
    course.reviewed_by = None  # Clear previous reviewer
    course.reviewed_at = None  # Clear previous review date
    course.save()
    
    # Create notification for admin
    try:
        from accounts.models import CustomUser, InstructorNotification
        admins = CustomUser.objects.filter(role='admin')
        for admin in admins:
            InstructorNotification.objects.create(
                instructor=admin,
                course=course,
                notification_type='course_submitted',
                title='New Course Submitted for Review',
                message=f'Instructor {course.instructor.get_full_name()} has submitted "{course.title}" for approval.',
                is_read=False
            )
    except Exception as e:
        # Log error but don't fail the submission
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Failed to create admin notification: {e}")
    
    messages.success(request, f'Your course has been submitted for admin review.')
    return redirect('instructor_dashboard')
