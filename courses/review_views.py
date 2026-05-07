"""Review and rating views"""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_protect
from django.db.models import Avg, Count
from .models import Course, Enrollment, Review
from accounts.decorators import student_required


@login_required(login_url='login')
@student_required
@csrf_protect
def submit_review(request, course_id):
    """Submit a review for a completed course"""
    course = get_object_or_404(Course, id=course_id, status='published')
    
    # Check if student completed the course
    try:
        enrollment = Enrollment.objects.get(
            student=request.user,
            course=course,
            status='completed'
        )
    except Enrollment.DoesNotExist:
        messages.error(request, 'You can only review courses you have completed.')
        return redirect('course_detail', slug=course.slug)
    
    # Check if review already exists
    existing_review = Review.objects.filter(
        student=request.user,
        course=course
    ).first()
    
    if request.method == 'POST':
        rating = request.POST.get('rating')
        comment = request.POST.get('comment', '').strip()
        
        # Validation
        try:
            rating = int(rating)
            if rating < 1 or rating > 5:
                raise ValueError("Invalid rating")
        except (ValueError, TypeError):
            messages.error(request, 'Please select a valid rating (1-5 stars).')
            return redirect('submit_review', course_id=course.id)
        
        if existing_review:
            # Update existing review
            existing_review.rating = rating
            existing_review.comment = comment
            existing_review.save()
            messages.success(request, 'Your review has been updated successfully!')
        else:
            # Create new review
            Review.objects.create(
                student=request.user,
                course=course,
                enrollment=enrollment,
                rating=rating,
                comment=comment,
                is_verified=True
            )
            messages.success(request, 'Thank you for your review!')
        
        return redirect('course_detail', slug=course.slug)
    
    context = {
        'course': course,
        'enrollment': enrollment,
        'existing_review': existing_review,
    }
    
    return render(request, 'courses/submit_review.html', context)


@login_required(login_url='login')
@student_required
def course_reviews(request, course_id):
    """View all reviews for a course"""
    course = get_object_or_404(Course, id=course_id, status='published')
    
    reviews = course.reviews.all().select_related('student').order_by('-created_at')
    
    # Calculate rating statistics
    rating_stats = course.reviews.aggregate(
        average=Avg('rating'),
        total=Count('rating')
    )
    
    # Rating distribution
    rating_distribution = {}
    for i in range(1, 6):
        rating_distribution[i] = course.reviews.filter(rating=i).count()
    
    context = {
        'course': course,
        'reviews': reviews,
        'rating_stats': rating_stats,
        'rating_distribution': rating_distribution,
    }
    
    return render(request, 'courses/course_reviews.html', context)


@login_required(login_url='login')
@student_required
@require_http_methods(["POST"])
@csrf_protect
def delete_review(request, review_id):
    """Delete a review (only by the author)"""
    review = get_object_or_404(Review, id=review_id, student=request.user)
    course_slug = review.course.slug
    review.delete()
    
    messages.success(request, 'Your review has been deleted.')
    return redirect('course_detail', slug=course_slug)


@login_required(login_url='login')
@student_required
def my_reviews(request):
    """View all reviews by the current student"""
    reviews = Review.objects.filter(
        student=request.user
    ).select_related('course').order_by('-created_at')
    
    context = {
        'reviews': reviews,
        'page_title': 'My Reviews',
    }
    
    return render(request, 'courses/my_reviews.html', context)


@login_required(login_url='login')
@student_required
def quick_review_ajax(request, course_id):
    """Quick AJAX review submission"""
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Invalid method'})
    
    try:
        course = get_object_or_404(Course, id=course_id, status='published')
        
        # Check if student completed the course
        enrollment = Enrollment.objects.get(
            student=request.user,
            course=course,
            status='completed'
        )
        
        rating = int(request.POST.get('rating', 0))
        if rating < 1 or rating > 5:
            return JsonResponse({'success': False, 'error': 'Invalid rating'})
        
        # Create or update review
        review, created = Review.objects.update_or_create(
            student=request.user,
            course=course,
            defaults={
                'enrollment': enrollment,
                'rating': rating,
                'comment': '',
                'is_verified': True
            }
        )
        
        # Get updated course stats
        avg_rating = course.reviews.aggregate(Avg('rating'))['rating__avg']
        review_count = course.reviews.count()
        
        return JsonResponse({
            'success': True,
            'message': 'Thank you for your rating!' if created else 'Rating updated!',
            'average_rating': round(avg_rating, 1) if avg_rating else None,
            'review_count': review_count
        })
        
    except Enrollment.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'You must complete the course to review it'})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})