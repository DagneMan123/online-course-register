"""
Views for course review system
"""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.db import IntegrityError

from accounts.decorators import student_required
from courses.models import Course, Review, Enrollment
from django.contrib.auth import get_user_model

User = get_user_model()


@login_required(login_url='login')
@student_required
def my_reviews(request):
    """
    Display all reviews submitted by the logged-in student.
    Professional card-based layout with edit/delete options.
    """
    reviews = Review.objects.filter(
        student=request.user
    ).select_related('course', 'enrollment').order_by('-created_at')
    
    # Get courses that can be reviewed (completed but not yet reviewed)
    completed_enrollments = Enrollment.objects.filter(
        student=request.user,
        status='completed'
    ).select_related('course')
    
    # Filter out courses that already have reviews
    reviewed_course_ids = reviews.values_list('course_id', flat=True)
    courses_to_review = [
        enrollment for enrollment in completed_enrollments 
        if enrollment.course.id not in reviewed_course_ids
    ]
    
    context = {
        'reviews': reviews,
        'courses_to_review': courses_to_review,
        'total_reviews': reviews.count(),
    }
    
    return render(request, 'courses/my_reviews.html', context)


@login_required(login_url='login')
@student_required
@require_http_methods(["GET", "POST"])
def submit_review(request, course_id):
    """
    Submit a review for a completed course.
    Validates that student has completed the course.
    """
    course = get_object_or_404(Course, id=course_id)
    
    # Verify student has completed the course
    try:
        enrollment = Enrollment.objects.get(
            student=request.user,
            course=course,
            status='completed'
        )
    except Enrollment.DoesNotExist:
        messages.error(request, '❌ You must complete this course before submitting a review.')
        return redirect('course_detail', slug=course.slug)
    
    # Check if review already exists
    existing_review = Review.objects.filter(
        student=request.user,
        course=course
    ).first()
    
    if existing_review:
        messages.warning(request, '⚠️ You have already reviewed this course. You can edit your existing review.')
        return redirect('edit_review', review_id=existing_review.id)
    
    if request.method == 'POST':
        rating = request.POST.get('rating')
        comment = request.POST.get('comment', '').strip()
        
        # Validate rating
        try:
            rating = int(rating)
            if rating < 1 or rating > 5:
                raise ValueError
        except (ValueError, TypeError):
            messages.error(request, '❌ Please select a valid rating (1-5 stars).')
            return redirect('course_detail', slug=course.slug)
        
        # Create review
        try:
            review = Review.objects.create(
                student=request.user,
                course=course,
                enrollment=enrollment,
                rating=rating,
                comment=comment,
                is_verified=True  # Verified because enrollment is completed
            )
            
            messages.success(request, '✅ Thank you for your review! Your feedback helps other students.')
            return redirect('my_reviews')
        
        except IntegrityError:
            messages.error(request, '❌ You have already reviewed this course.')
            return redirect('course_detail', slug=course.slug)
    
    # GET request - show review form
    context = {
        'course': course,
        'enrollment': enrollment,
    }
    
    return render(request, 'courses/submit_review.html', context)


@login_required(login_url='login')
@student_required
@require_http_methods(["GET", "POST"])
def edit_review(request, review_id):
    """
    Edit an existing review.
    Only the review author can edit.
    """
    review = get_object_or_404(Review, id=review_id)
    
    # Security check: Ensure user owns this review
    if review.student != request.user:
        messages.error(request, '❌ You do not have permission to edit this review.')
        return redirect('my_reviews')
    
    if request.method == 'POST':
        rating = request.POST.get('rating')
        comment = request.POST.get('comment', '').strip()
        
        # Validate rating
        try:
            rating = int(rating)
            if rating < 1 or rating > 5:
                raise ValueError
        except (ValueError, TypeError):
            messages.error(request, '❌ Please select a valid rating (1-5 stars).')
            return render(request, 'courses/edit_review.html', {'review': review})
        
        # Update review
        review.rating = rating
        review.comment = comment
        review.save()
        
        messages.success(request, '✅ Your review has been updated successfully!')
        return redirect('my_reviews')
    
    # GET request - show edit form
    context = {
        'review': review,
        'course': review.course,
    }
    
    return render(request, 'courses/edit_review.html', context)


@login_required(login_url='login')
@student_required
@require_http_methods(["POST"])
def delete_review(request, review_id):
    """
    Delete a review.
    Only the review author can delete.
    """
    review = get_object_or_404(Review, id=review_id)
    
    # Security check: Ensure user owns this review
    if review.student != request.user:
        messages.error(request, '❌ You do not have permission to delete this review.')
        return redirect('my_reviews')
    
    course_title = review.course.title
    review.delete()
    
    messages.success(request, f'✅ Your review for "{course_title}" has been deleted.')
    return redirect('my_reviews')


@login_required(login_url='login')
@student_required
@require_http_methods(["POST"])
def quick_review(request, course_id):
    """
    Quick AJAX review submission from course detail page.
    Returns JSON response for seamless UX.
    """
    course = get_object_or_404(Course, id=course_id)
    
    # Verify student has completed the course
    try:
        enrollment = Enrollment.objects.get(
            student=request.user,
            course=course,
            status='completed'
        )
    except Enrollment.DoesNotExist:
        return JsonResponse({
            'success': False,
            'error': 'You must complete this course before submitting a review.'
        }, status=403)
    
    # Check if review already exists
    existing_review = Review.objects.filter(
        student=request.user,
        course=course
    ).first()
    
    if existing_review:
        return JsonResponse({
            'success': False,
            'error': 'You have already reviewed this course.',
            'review_id': existing_review.id
        }, status=400)
    
    # Get data from request
    rating = request.POST.get('rating')
    comment = request.POST.get('comment', '').strip()
    
    # Validate rating
    try:
        rating = int(rating)
        if rating < 1 or rating > 5:
            raise ValueError
    except (ValueError, TypeError):
        return JsonResponse({
            'success': False,
            'error': 'Please select a valid rating (1-5 stars).'
        }, status=400)
    
    # Create review
    try:
        review = Review.objects.create(
            student=request.user,
            course=course,
            enrollment=enrollment,
            rating=rating,
            comment=comment,
            is_verified=True
        )
        
        return JsonResponse({
            'success': True,
            'message': 'Thank you for your review!',
            'review_id': review.id,
            'rating': review.rating,
            'comment': review.comment,
            'created_at': review.created_at.strftime('%B %d, %Y')
        })
    
    except IntegrityError:
        return JsonResponse({
            'success': False,
            'error': 'You have already reviewed this course.'
        }, status=400)
