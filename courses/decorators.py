"""
Decorators for course content gating and access control
"""
from functools import wraps
from django.shortcuts import redirect, get_object_or_404
from django.contrib import messages
from courses.models import Lesson, Quiz, Enrollment, LessonProgress


def quiz_access_required(view_func):
    """
    Decorator to ensure student has completed all lessons before accessing quiz.
    
    Security: Prevents URL-based bypass of quiz gating.
    
    Usage:
        @quiz_access_required
        def take_quiz(request, lesson_id):
            ...
    """
    @wraps(view_func)
    def wrapper(request, lesson_id, *args, **kwargs):
        # Get the lesson and quiz
        lesson = get_object_or_404(Lesson, id=lesson_id)
        course = lesson.course
        
        # Check if user is enrolled
        try:
            enrollment = Enrollment.objects.get(
                student=request.user,
                course=course
            )
        except Enrollment.DoesNotExist:
            messages.error(request, '🔒 You must be enrolled in this course to access the quiz.')
            return redirect('course_detail', slug=course.slug)
        
        # SECURITY CHECK: Verify all lessons are completed
        total_lessons = course.lessons.count()
        completed_lessons = LessonProgress.objects.filter(
            student=request.user,
            lesson__course=course,
            is_completed=True
        ).count()
        
        # Calculate progress
        progress_percentage = int((completed_lessons / total_lessons) * 100) if total_lessons > 0 else 0
        
        # STRICT GATING: Must have 100% progress
        if progress_percentage < 100:
            messages.error(
                request,
                f'🔒 Quiz Locked: You must complete all lessons before taking the quiz. '
                f'Progress: {completed_lessons}/{total_lessons} lessons ({progress_percentage}%)'
            )
            return redirect('course_detail', slug=course.slug)
        
        # All checks passed - allow access
        return view_func(request, lesson_id, *args, **kwargs)
    
    return wrapper


def final_quiz_access_required(view_func):
    """
    Decorator for final exam access control.
    Ensures student has completed all lessons in the course.
    
    Usage:
        @final_quiz_access_required
        def take_final_quiz(request, course_id):
            ...
    """
    @wraps(view_func)
    def wrapper(request, course_id, *args, **kwargs):
        from courses.models import Course
        
        # Get the course
        course = get_object_or_404(Course, id=course_id)
        
        # Check if user is enrolled
        try:
            enrollment = Enrollment.objects.get(
                student=request.user,
                course=course
            )
        except Enrollment.DoesNotExist:
            messages.error(request, '🔒 You must be enrolled in this course to access the final exam.')
            return redirect('course_detail', slug=course.slug)
        
        # SECURITY CHECK: Verify all lessons are completed
        total_lessons = course.lessons.count()
        completed_lessons = LessonProgress.objects.filter(
            student=request.user,
            lesson__course=course,
            is_completed=True
        ).count()
        
        # Calculate progress
        progress_percentage = int((completed_lessons / total_lessons) * 100) if total_lessons > 0 else 0
        
        # Update enrollment progress if needed
        if enrollment.progress_percentage != progress_percentage:
            enrollment.progress_percentage = progress_percentage
            enrollment.save()
        
        # STRICT GATING: Must have 100% progress
        if progress_percentage < 100:
            messages.error(
                request,
                f'🔒 Final Exam Locked: You must complete all lessons before taking the final exam. '
                f'Progress: {completed_lessons}/{total_lessons} lessons ({progress_percentage}%)'
            )
            return redirect('course_detail', slug=course.slug)
        
        # All checks passed - allow access
        return view_func(request, course_id, *args, **kwargs)
    
    return wrapper


def certificate_access_required(view_func):
    """
    Decorator to ensure student has completed course before downloading certificate.
    
    Security: Prevents unauthorized certificate downloads.
    
    Usage:
        @certificate_access_required
        def download_certificate(request, certificate_id):
            ...
    """
    @wraps(view_func)
    def wrapper(request, certificate_id, *args, **kwargs):
        from courses.models import Certificate
        
        # Get the certificate
        certificate = get_object_or_404(Certificate, id=certificate_id)
        
        # SECURITY CHECK 1: Verify ownership
        if certificate.student != request.user:
            messages.error(request, '🔒 You do not have permission to access this certificate.')
            return redirect('student_dashboard')
        
        # SECURITY CHECK 2: Verify course is completed
        enrollment = certificate.enrollment
        if enrollment.status != 'completed':
            messages.error(request, '🔒 Certificate not available: Course must be completed first.')
            return redirect('course_detail', slug=enrollment.course.slug)
        
        # SECURITY CHECK 3: Verify eligibility
        if not enrollment.is_eligible_for_certificate:
            messages.error(
                request,
                f'🔒 Certificate not available: Minimum requirements not met. '
                f'(Accuracy: {enrollment.accuracy_score}%, Final Score: {enrollment.final_score}%)'
            )
            return redirect('course_detail', slug=enrollment.course.slug)
        
        # All checks passed - allow download
        return view_func(request, certificate_id, *args, **kwargs)
    
    return wrapper
