from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.decorators.http import require_http_methods
from django.views.decorators.cache import never_cache
from django.db.models import Q, Count, Sum, F, DecimalField, Max
from django.db import models
from django.utils import timezone
from django.http import JsonResponse, HttpResponse
from django.core.paginator import Paginator
from .models import CustomUser, PayoutRequest, AuditLog
from .decorators import student_required, instructor_required, admin_required
from .audit_utils import log_user_verification, log_moderation_action, log_activity
from courses.models import Course, Enrollment, Category, LessonProgress, QuizAttempt, StudentAnswer


from django.views.decorators.csrf import ensure_csrf_cookie, csrf_protect, csrf_exempt

@csrf_exempt  # Temporary fix for CSRF issues - allows login to work
@require_http_methods(["GET", "POST"])
def login_view(request):
    """Unified login portal for all user types - Email based authentication"""
    if request.user.is_authenticated:
        return redirect('home')
    
    if request.method == 'POST':
        email = request.POST.get('email')
        password = request.POST.get('password')
        remember_me = request.POST.get('remember_me')
        
        try:
            # Get user by email
            user_obj = CustomUser.objects.get(email=email)
            
            # Check if user is active
            if not user_obj.is_active:
                messages.error(request, 'Your account has been deactivated. Please contact support.')
                return render(request, 'accounts/login.html')
            
            # Authenticate with username (Django's authenticate uses username)
            authenticated_user = authenticate(request, username=user_obj.username, password=password)
            
            if authenticated_user is not None:
                login(request, authenticated_user)
                
                # Handle "Remember Me" functionality
                if remember_me:
                    # Set session to expire in 2 weeks
                    request.session.set_expiry(1209600)  # 2 weeks in seconds
                else:
                    # Set session to expire when browser closes
                    request.session.set_expiry(0)
                
                messages.success(request, f'Welcome back, {authenticated_user.get_full_name() or authenticated_user.email}!')
                
                # Role-based redirection - Check in priority order
                if authenticated_user.is_staff or authenticated_user.is_superuser:
                    # Admins and superusers go to admin portal
                    return redirect('admin_portal')
                elif authenticated_user.is_instructor:
                    # Instructors go to instructor dashboard
                    return redirect('instructor_dashboard')
                elif authenticated_user.is_student:
                    # Students go to student dashboard
                    return redirect('student_dashboard')
                else:
                    # Fallback to home
                    return redirect('home')
            else:
                messages.error(request, 'Invalid email or password.')
        except CustomUser.DoesNotExist:
            messages.error(request, 'Invalid email or password.')
    
    return render(request, 'accounts/login.html')


@csrf_exempt  # Temporary fix for CSRF issues
@require_http_methods(["GET", "POST"])
def register_view(request):
    """User registration with email-based authentication"""
    if request.user.is_authenticated:
        return redirect('home')
    
    if request.method == 'POST':
        email = request.POST.get('email')
        password = request.POST.get('password')
        password_confirm = request.POST.get('password_confirm')
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        role = request.POST.get('role', 'student')
        
        # Validation
        if not email or not email.strip():
            messages.error(request, 'Email address is required.')
            return render(request, 'accounts/register.html')
        
        if not first_name or not first_name.strip():
            messages.error(request, 'First name is required.')
            return render(request, 'accounts/register.html')
        
        if not last_name or not last_name.strip():
            messages.error(request, 'Last name is required.')
            return render(request, 'accounts/register.html')
        
        if not role or role not in ['student', 'instructor']:
            messages.error(request, 'Please select a valid role.')
            return render(request, 'accounts/register.html')
        
        if password != password_confirm:
            messages.error(request, 'Passwords do not match.')
            return render(request, 'accounts/register.html')
        
        if len(password) < 8:
            messages.error(request, 'Password must be at least 8 characters long.')
            return render(request, 'accounts/register.html')
        
        # Check if email already exists
        if CustomUser.objects.filter(email=email).exists():
            messages.error(request, 'An account with this email address already exists.')
            return render(request, 'accounts/register.html')
        
        # Generate username from email (for Django's user system)
        username = email.split('@')[0]
        counter = 1
        original_username = username
        
        # Ensure username is unique
        while CustomUser.objects.filter(username=username).exists():
            username = f"{original_username}{counter}"
            counter += 1
        
        try:
            # Create user
            user = CustomUser.objects.create_user(
                username=username,  # Auto-generated from email
                email=email,
                password=password,
                first_name=first_name.strip(),
                last_name=last_name.strip(),
                role=role
            )
            
            # Add success message with role-specific information
            if role == 'instructor':
                messages.success(
                    request, 
                    'Account created successfully! Your instructor account will require admin verification before you can create courses. Please sign in with your email.'
                )
            else:
                messages.success(
                    request, 
                    'Account created successfully! Please sign in with your email address.'
                )
            
            return redirect('login')
            
        except Exception as e:
            messages.error(request, f'An error occurred while creating your account: {str(e)}')
            return render(request, 'accounts/register.html')
    
    return render(request, 'accounts/register.html')


@require_http_methods(["GET"])
def logout_view(request):
    """Logout user"""
    logout(request)
    messages.success(request, 'You have been logged out successfully.')
    return redirect('login')


@login_required(login_url='login')
def home_view(request):
    """
    Home page with role-based redirection.
    Superusers/staff are redirected to admin portal by default,
    but can access other dashboards directly via URL.
    """
    # Redirect based on role (but allow direct URL access to other dashboards)
    if request.user.is_superuser or request.user.is_staff:
        return redirect('admin_portal')
    elif request.user.is_student:
        return redirect('student_dashboard')
    elif request.user.is_instructor:
        return redirect('instructor_dashboard')
    
    return render(request, 'accounts/home.html')


@login_required(login_url='login')
@student_required
def student_dashboard(request):
    """Student dashboard with course discovery and enrollment"""
    search_query = request.GET.get('search', '')
    category_filter = request.GET.get('category', '')
    sort_by = request.GET.get('sort', 'newest')
    
    # Get enrolled courses (both active and completed)
    enrolled_courses = Enrollment.objects.filter(
        student=request.user,
        status__in=['active', 'completed']
    ).select_related('course').prefetch_related('course__lessons')
    
    # Calculate learning analytics
    total_enrolled = enrolled_courses.count()
    
    # In Progress: courses where student has started at least one lesson but not completed all
    from courses.models import LessonProgress
    in_progress_ids = []
    for enrollment in enrolled_courses:
        if enrollment.progress_percentage < 100:
            # Check if student has started any lesson in this course
            has_started = LessonProgress.objects.filter(
                student=request.user,
                lesson__course=enrollment.course
            ).exists()
            if has_started:
                in_progress_ids.append(enrollment.id)
    in_progress = len(in_progress_ids)
    
    # Completed: courses where status is 'completed'
    completed = enrolled_courses.filter(status='completed').count()
    
    # Certificates: count actual certificates in database
    from courses.models import Certificate
    certificates_earned = Certificate.objects.filter(student=request.user).count()
    
    # Quiz Performance Analytics - MASTERY LOGIC: Use BEST SCORES per course
    quiz_performance = {
        'average_score': 0,
        'total_attempts': 0,
        'courses_with_quizzes': []
    }
    
    try:
        from courses.models import QuizAttempt
        from django.db.models import Max, Count
        
        # Get all quiz attempts for this student
        student_quiz_attempts = QuizAttempt.objects.filter(
            student=request.user
        ).select_related('quiz', 'quiz__lesson', 'quiz__lesson__course')
        
        if student_quiz_attempts.exists():
            # Use Django ORM aggregation to get BEST SCORE per course
            # This is more efficient than Python loops
            best_scores_by_course = student_quiz_attempts.values(
                'quiz__lesson__course__id',
                'quiz__lesson__course__title'
            ).annotate(
                best_score=Max('score'),
                attempt_count=Count('id')
            ).order_by('-best_score')
            
            # Build courses_with_quizzes list
            courses_with_quizzes = []
            best_scores_list = []
            
            for course_data in best_scores_by_course:
                best_score = course_data['best_score']
                best_scores_list.append(best_score)
                
                # Get the course object for additional details
                course = Course.objects.get(id=course_data['quiz__lesson__course__id'])
                
                courses_with_quizzes.append({
                    'course': course,
                    'best_score': best_score,
                    'attempt_count': course_data['attempt_count'],
                    'is_passed': best_score >= 70,  # Completed if ≥70%
                })
            
            # Calculate average from BEST SCORES only
            if best_scores_list:
                average_score = round(sum(best_scores_list) / len(best_scores_list), 1)
                quiz_performance['average_score'] = average_score
            
            # Total attempts (all attempts for reference)
            quiz_performance['total_attempts'] = student_quiz_attempts.count()
            quiz_performance['courses_with_quizzes'] = courses_with_quizzes
            
    except ImportError:
        # Quiz system not available yet
        pass
    
    # Get available courses for discovery (exclude courses student is already enrolled in)
    available_courses = Course.objects.filter(
        status='published'
    ).exclude(
        enrollment_set__student=request.user
    ).select_related('instructor', 'category')
    
    # Apply filters
    if search_query:
        available_courses = available_courses.filter(
            Q(title__icontains=search_query) |
            Q(description__icontains=search_query)
        )
    
    if category_filter:
        available_courses = available_courses.filter(category_id=category_filter)
    
    # Apply sorting
    if sort_by == 'highest_rated':
        # Since rating system is not implemented, sort by newest instead
        available_courses = available_courses.order_by('-created_at')
    elif sort_by == 'price_low':
        available_courses = available_courses.order_by('price')
    elif sort_by == 'price_high':
        available_courses = available_courses.order_by('-price')
    else:  # newest
        available_courses = available_courses.order_by('-created_at')
    
    categories = Category.objects.all()
    results_count = available_courses.count()
    
    # Get unread notifications for student
    from accounts.models import InstructorNotification
    unread_notifications = InstructorNotification.objects.filter(
        instructor=request.user,
        is_read=False
    ).order_by('-created_at')
    
    context = {
        'enrolled_courses': enrolled_courses,
        'available_courses': available_courses,
        'categories': categories,
        'search_query': search_query,
        'category_filter': category_filter,
        'sort_by': sort_by,
        'results_count': results_count,
        'total_enrolled': total_enrolled,
        'in_progress': in_progress,
        'completed': completed,
        'certificates_earned': certificates_earned,
        'quiz_performance': quiz_performance,  # Add quiz performance to context
        'unread_notifications': unread_notifications,
    }
    
    return render(request, 'accounts/student_dashboard.html', context)


@login_required(login_url='login')
@instructor_required
@login_required(login_url='login')
@instructor_required
def instructor_waiting_room(request):
    """
    Waiting room for unverified instructors - Approval Gate
    Shows verification status and prevents access to course creation
    """
    user = request.user
    
    # Redirect verified instructors to their dashboard
    if user.is_verified and user.verification_status == 'verified':
        messages.success(request, 'Your account is verified! Welcome to the instructor dashboard.')
        return redirect('instructor_dashboard')
    
    context = {
        'user': user,
        'page_title': 'Account Verification Pending',
    }
    return render(request, 'accounts/instructor_waiting_room.html', context)


@login_required(login_url='login')
@instructor_required
def instructor_dashboard(request):
    """Professional instructor dashboard with comprehensive analytics"""
    
    # Approval Gate: Redirect unverified instructors to waiting room
    if not request.user.is_verified or request.user.verification_status != 'verified':
        return redirect('instructor_waiting_room')
    
    # Get search and filter parameters
    search_query = request.GET.get('search', '')
    status_filter = request.GET.get('status', '')
    
    # Get flagged course notifications
    flagged_notifications = get_instructor_notifications(request.user)
    flagged_courses = get_instructor_flagged_courses(request.user)
    
    courses = Course.objects.filter(instructor=request.user).prefetch_related('lessons', 'enrollment_set')
    
    # Performance Analytics - Count unique students with active enrollments only
    total_students = Enrollment.objects.filter(
        course__instructor=request.user,
        status__in=['active', 'completed']  # Only count students with meaningful enrollments
    ).values('student').distinct().count()
    
    # Count active (published) courses
    active_courses = courses.filter(status='published').count()
    
    # Debug logging to help troubleshoot
    import logging
    logger = logging.getLogger(__name__)
    logger.info(f"Instructor {request.user.username} - Total enrollments: {Enrollment.objects.filter(course__instructor=request.user).count()}")
    logger.info(f"Instructor {request.user.username} - Unique active students: {total_students}")
    logger.info(f"Instructor {request.user.username} - Active courses: {active_courses}")
    
    total_revenue = sum(course.total_revenue for course in courses)
    published_courses = courses.filter(status='published').count()
    
    # Calculate real average rating across all instructor's courses
    try:
        from django.db.models import Avg
        from courses.models import Review
        
        # Get average rating across all instructor's courses
        instructor_avg_rating = Review.objects.filter(
            course__instructor=request.user
        ).aggregate(Avg('rating'))['rating__avg']
        
        # Round to 1 decimal place or None if no reviews
        average_rating = round(instructor_avg_rating, 1) if instructor_avg_rating else None
    except Exception:
        # Fallback to None if Review table doesn't exist yet (before migration)
        average_rating = None
    
    # FIXED: Course Management Data with proper student count and revenue
    courses_with_stats = []
    for course in courses:
        # Count ACTIVE enrollments only (not all enrollments)
        student_count = Enrollment.objects.filter(
            course=course,
            status__in=['active', 'completed']
        ).count()
        
        # Calculate total revenue for this course
        course_revenue = Enrollment.objects.filter(
            course=course,
            status__in=['active', 'completed']
        ).aggregate(
            total=Sum('course__price')
        )['total'] or 0
        
        courses_with_stats.append({
            'course': course,
            'student_count': student_count,
            'revenue': course_revenue,
            'status': course.status,
            'lessons_count': course.lessons.count(),
        })
    
    # Sort by student count (most popular first)
    courses_with_stats.sort(key=lambda x: x['student_count'], reverse=True)
    
    # Student Progress Tracking with real progress data
    from django.db.models import Count as CountFunc, Q as ModelsQ
    
    # Get all enrollments for instructor's courses with real progress
    all_enrollments_query = Enrollment.objects.filter(
        course__instructor=request.user
    ).select_related('student', 'course').prefetch_related('course__lessons')
    
    # Apply search filter if provided
    if search_query:
        all_enrollments_query = all_enrollments_query.filter(
            Q(student__first_name__icontains=search_query) |
            Q(student__last_name__icontains=search_query) |
            Q(student__email__icontains=search_query) |
            Q(course__title__icontains=search_query)
        )
    
    # Apply status filter if provided
    if status_filter:
        all_enrollments_query = all_enrollments_query.filter(status=status_filter)
    
    all_enrollments = all_enrollments_query.order_by('-enrolled_at')
    
    # Group enrollments by student for better organization
    from collections import defaultdict
    students_data = defaultdict(list)
    
    for enrollment in all_enrollments:
        student_key = enrollment.student.id
        students_data[student_key].append(enrollment)
    
    # Convert to list of student objects with their enrollments
    grouped_students = []
    for student_id, enrollments in students_data.items():
        student = enrollments[0].student  # Get student object from first enrollment
        
        # Calculate student's overall progress across all courses
        total_progress = sum(e.progress_percentage for e in enrollments)
        avg_progress = total_progress // len(enrollments) if enrollments else 0
        
        # Count completed courses for this student
        completed_courses = sum(1 for e in enrollments if e.status == 'completed')
        
        grouped_students.append({
            'student': student,
            'enrollments': enrollments,
            'total_enrollments': len(enrollments),
            'completed_courses': completed_courses,
            'average_progress': avg_progress,
            'latest_enrollment': max(enrollments, key=lambda x: x.enrolled_at)
        })
    
    # Sort students by latest enrollment date
    grouped_students.sort(key=lambda x: x['latest_enrollment'].enrolled_at, reverse=True)
    
    # Get top performing courses (count all enrollments)
    top_courses = Course.objects.filter(
        instructor=request.user
    ).annotate(
        student_count_annotated=CountFunc('enrollment_set')  # Count all enrollments
    ).order_by('-student_count_annotated')[:5]
    
    # Get recent enrollments (first 10 from all enrollments)
    recent_enrollments = all_enrollments[:10]
    
    # Get inactive students (no activity in last 7 days) - SQLite compatible
    from datetime import timedelta
    from django.utils import timezone
    seven_days_ago = timezone.now() - timedelta(days=7)
    
    # Get all inactive enrollments, then deduplicate in Python (SQLite compatible)
    inactive_enrollments = Enrollment.objects.filter(
        course__instructor=request.user,
        status='active',
        enrolled_at__lt=seven_days_ago
    ).select_related('student', 'course').order_by('-enrolled_at')
    
    # Deduplicate by student ID in Python
    seen_students = set()
    inactive_students = []
    for enrollment in inactive_enrollments:
        if enrollment.student_id not in seen_students:
            seen_students.add(enrollment.student_id)
            inactive_students.append(enrollment)
            if len(inactive_students) >= 5:
                break
    
    # Get unique students for additional stats
    unique_students = Enrollment.objects.filter(
        course__instructor=request.user,
        status__in=['active', 'completed']
    ).values('student__id', 'student__first_name', 'student__last_name', 'student__email').distinct()
    
    # Quiz Analytics for Dashboard - MASTERY LOGIC: Use BEST SCORE per student PER COURSE
    quiz_analytics = {
        'average_score': 0,
        'total_attempts': 0,
        'pass_rate': 0,
        'recent_attempts': [],
        'performance_list': []  # NEW: Best scores per student per course
    }
    
    try:
        from courses.models import QuizAttempt
        from django.db.models import Max
        from collections import defaultdict
        
        # Get all quiz attempts for instructor's courses
        instructor_quiz_attempts = QuizAttempt.objects.filter(
            quiz__lesson__course__instructor=request.user
        ).select_related('student', 'quiz', 'quiz__lesson', 'quiz__lesson__course')
        
        if instructor_quiz_attempts.exists():
            # MASTERY LOGIC: Group by BOTH student AND course, get MAX score per student per course
            # Step 1: Build a dictionary: {(student_id, course_id): [scores]}
            student_course_scores = defaultdict(list)
            
            for attempt in instructor_quiz_attempts:
                key = (attempt.student.id, attempt.quiz.lesson.course.id)
                student_course_scores[key].append(attempt.score)
            
            # Step 2: For each (student, course) pair, get the BEST score
            best_scores_per_student_per_course = []
            for (student_id, course_id), scores in student_course_scores.items():
                best_score = max(scores)
                best_scores_per_student_per_course.append({
                    'student_id': student_id,
                    'course_id': course_id,
                    'best_score': best_score
                })
            
            # Step 3: Calculate analytics from BEST SCORES PER COURSE
            if best_scores_per_student_per_course:
                num_entries = len(best_scores_per_student_per_course)
                
                # Average Class Score = Average of all (student, course) best scores
                total_best_scores = sum(entry['best_score'] for entry in best_scores_per_student_per_course)
                quiz_analytics['average_score'] = round(total_best_scores / num_entries, 1)
                
                # Pass Rate = Percentage of (student, course) pairs where best score >= 70%
                passed_entries = sum(1 for entry in best_scores_per_student_per_course if entry['best_score'] >= 70)
                quiz_analytics['pass_rate'] = round((passed_entries * 100 / num_entries), 1)
                
                # Debug logging to verify per-course mastery logic
                logger.info(f"PER-COURSE MASTERY ANALYTICS - Instructor {request.user.username}:")
                logger.info(f"  - {num_entries} (student, course) combinations")
                logger.info(f"  - Best scores per course: {[entry['best_score'] for entry in best_scores_per_student_per_course]}")
                logger.info(f"  - Average of best scores: {quiz_analytics['average_score']}%")
                logger.info(f"  - Entries passed (>=70%): {passed_entries}/{num_entries}")
                logger.info(f"  - Pass rate: {quiz_analytics['pass_rate']}%")
            
            # Total attempts (all attempts for reference)
            quiz_analytics['total_attempts'] = instructor_quiz_attempts.count()
            
            # Build Quiz Performance List - BEST SCORES per student per course
            quiz_performance_list = []
            
            for entry in best_scores_per_student_per_course:
                student_id = entry['student_id']
                course_id = entry['course_id']
                best_score = entry['best_score']
                
                # Get student and course objects
                student_attempts = instructor_quiz_attempts.filter(
                    student_id=student_id,
                    quiz__lesson__course_id=course_id
                )
                
                if student_attempts.exists():
                    first_attempt = student_attempts.first()
                    attempt_count = student_attempts.count()
                    
                    quiz_performance_list.append({
                        'student': first_attempt.student,
                        'course': first_attempt.quiz.lesson.course,
                        'best_score': best_score,
                        'attempt_count': attempt_count,
                        'is_passed': best_score >= 70,
                        'status': 'Passed' if best_score >= 70 else 'Failed'
                    })
            
            # Sort by best score (highest first)
            quiz_performance_list.sort(key=lambda x: x['best_score'], reverse=True)
            quiz_analytics['performance_list'] = quiz_performance_list
            
            # Recent Quiz Activity - GROUPED by (student, course) with History Dropdown
            # This matches the image: shows best score with History (N) button
            
            # Step 1: Get all attempts ordered by most recent
            all_attempts = instructor_quiz_attempts.order_by('-attempted_at')
            
            # Step 2: Group by (student, course) and collect attempts
            grouped_attempts = defaultdict(list)
            for attempt in all_attempts:
                key = (attempt.student.id, attempt.quiz.lesson.course.id)
                grouped_attempts[key].append(attempt)
            
            # Step 3: Build grouped activity list with BEST SCORE and history
            recent_activity = []
            for (student_id, course_id), attempts in grouped_attempts.items():
                # Sort attempts by date (most recent first)
                attempts_sorted = sorted(attempts, key=lambda x: x.attempted_at, reverse=True)
                
                # Get the BEST SCORE (not latest)
                best_score = max(att.score for att in attempts_sorted)
                best_attempt = next(att for att in attempts_sorted if att.score == best_score)
                
                # Most recent attempt date (for sorting the main list)
                latest_attempt = attempts_sorted[0]
                
                # All attempts for history dropdown
                history_attempts = attempts_sorted
                
                # Get unique course titles (for display)
                course_titles = set()
                for att in history_attempts:
                    course_titles.add(att.quiz.lesson.course.title.lower())
                
                recent_activity.append({
                    'student': latest_attempt.student,
                    'course': latest_attempt.quiz.lesson.course,
                    'best_score': best_score,  # MAX score to display
                    'is_passed': best_score >= 70,
                    'latest_attempt_date': latest_attempt.attempted_at,
                    'history_count': len(history_attempts),
                    'history_attempts': history_attempts,  # All attempts for dropdown
                    'course_titles': list(course_titles),
                })
            
            # Step 4: Sort by most recent attempt date (most recent first)
            recent_activity.sort(key=lambda x: x['latest_attempt_date'], reverse=True)
            
            # Take top 10 for display
            quiz_analytics['recent_attempts'] = recent_activity[:10]
            
    except ImportError:
        # Quiz system not available yet
        pass
    
    # Get unread notifications for instructor
    from accounts.models import InstructorNotification
    unread_notifications = InstructorNotification.objects.filter(
        instructor=request.user,
        is_read=False
    ).order_by('-created_at')
    
    context = {
        'courses': courses,
        'courses_with_stats': courses_with_stats,  # FIXED: Proper course management data
        'total_students': total_students,
        'active_courses': active_courses,  # Use active_courses instead of published_courses for consistency
        'total_revenue': total_revenue,
        'average_rating': average_rating,
        'total_courses': courses.count(),
        'published_courses': published_courses,
        'draft_courses': courses.filter(status='draft').count(),
        'recent_enrollments': recent_enrollments,
        'top_courses': top_courses,
        'all_enrollments': all_enrollments,
        'grouped_students': grouped_students,  # New grouped data
        'inactive_students': inactive_students,
        'flagged_notifications': flagged_notifications,
        'flagged_courses': flagged_courses,
        'search_query': search_query,
        'status_filter': status_filter,
        'unique_students': unique_students,
        'quiz_analytics': quiz_analytics,  # Add quiz analytics to context
        'unread_notifications': unread_notifications,
    }
    
    return render(request, 'accounts/instructor_dashboard_professional.html', context)


@login_required(login_url='login')
@admin_required
def global_performance_report(request):
    """Global Performance Report - System-wide analytics and course performance"""
    from courses.models import Course, Enrollment, Certificate, QuizAttempt
    from django.db.models import Count, Avg, Q, F, DecimalField, Sum
    from django.db.models.functions import Coalesce
    from datetime import datetime, timedelta
    from django.utils import timezone
    
    # Get filter parameters
    category_filter = request.GET.get('category', '')
    search_query = request.GET.get('search', '')
    export_format = request.GET.get('export', '')
    
    # NEW: Date range filtering
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')
    
    # Parse date filters
    date_filter_applied = False
    if date_from:
        try:
            date_from_parsed = datetime.strptime(date_from, '%Y-%m-%d').date()
            date_filter_applied = True
        except ValueError:
            date_from_parsed = None
    else:
        date_from_parsed = None
    
    if date_to:
        try:
            date_to_parsed = datetime.strptime(date_to, '%Y-%m-%d').date()
            date_filter_applied = True
        except ValueError:
            date_to_parsed = None
    else:
        date_to_parsed = None
    
    # ===== SUMMARY CARDS =====
    
    # Build base queries for filtering
    courses_filter_query = Course.objects.filter(status='published')
    
    # Apply category filter to courses
    if category_filter:
        courses_filter_query = courses_filter_query.filter(category__id=category_filter)
    
    # Apply instructor search filter to courses
    if search_query:
        courses_filter_query = courses_filter_query.filter(
            Q(instructor__first_name__icontains=search_query) |
            Q(instructor__last_name__icontains=search_query) |
            Q(instructor__username__icontains=search_query)
        )
    
    # Get filtered course IDs
    filtered_course_ids = list(courses_filter_query.values_list('id', flat=True))
    
    # Apply date filtering to enrollments if specified
    enrollments_query = Enrollment.objects.all()
    
    # Apply course filter to enrollments (for category/instructor filters)
    if filtered_course_ids:
        enrollments_query = enrollments_query.filter(course_id__in=filtered_course_ids)
    
    if date_from_parsed:
        enrollments_query = enrollments_query.filter(enrolled_at__date__gte=date_from_parsed)
    if date_to_parsed:
        enrollments_query = enrollments_query.filter(enrolled_at__date__lte=date_to_parsed)
    
    # 1. Total Students Enrolled (with all filters applied)
    total_students_enrolled = enrollments_query.values('student').distinct().count()
    
    # 2. Overall System Pass Rate (%) - FIXED LOGIC
    # Calculate as: (Total Students who passed at least one course / Total Enrolled Students) * 100
    if total_students_enrolled > 0:
        # Get all certificates (students who passed at least one course)
        certificates_query = Certificate.objects.all()
        
        # Apply course filter (for category/instructor filters)
        if filtered_course_ids:
            certificates_query = certificates_query.filter(course_id__in=filtered_course_ids)
        
        if date_from_parsed:
            certificates_query = certificates_query.filter(issued_at__date__gte=date_from_parsed)
        if date_to_parsed:
            certificates_query = certificates_query.filter(issued_at__date__lte=date_to_parsed)
        
        # Count unique students who have at least one certificate
        students_with_certificates = certificates_query.values('student').distinct().count()
        
        # Pass Rate = (Students who passed at least one course / Total enrolled students) * 100
        overall_pass_rate = (students_with_certificates / total_students_enrolled) * 100
    else:
        overall_pass_rate = 0
    
    # 3. Total Certificates Issued (with all filters applied)
    certificates_query = Certificate.objects.all()
    
    # Apply course filter (for category/instructor filters)
    if filtered_course_ids:
        certificates_query = certificates_query.filter(course_id__in=filtered_course_ids)
    
    if date_from_parsed:
        certificates_query = certificates_query.filter(issued_at__date__gte=date_from_parsed)
    if date_to_parsed:
        certificates_query = certificates_query.filter(issued_at__date__lte=date_to_parsed)
    total_certificates_issued = certificates_query.count()
    
    # ===== MONTHLY CERTIFICATE TREND CHART DATA =====
    # Use TruncMonth for accurate monthly grouping
    from django.db.models.functions import TruncMonth
    
    # Get certificates from the last 12 months (with filters applied)
    twelve_months_ago = timezone.now() - timedelta(days=365)
    monthly_cert_query = Certificate.objects.filter(issued_at__gte=twelve_months_ago)
    
    # Apply course filter (for category/instructor filters)
    if filtered_course_ids:
        monthly_cert_query = monthly_cert_query.filter(course_id__in=filtered_course_ids)
    
    monthly_cert_data = monthly_cert_query.annotate(
        month=TruncMonth('issued_at')
    ).values('month').annotate(
        count=Count('id')
    ).order_by('month')
    
    # Create a complete 12-month dataset (fill missing months with 0)
    monthly_certificates = []
    today = timezone.now()
    
    for i in range(11, -1, -1):  # Last 12 months
        target_date = today - timedelta(days=i*30)
        month_start = target_date.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        
        # Find matching data
        cert_count = 0
        for data in monthly_cert_data:
            if data['month'].month == month_start.month and data['month'].year == month_start.year:
                cert_count = data['count']
                break
        
        month_label = month_start.strftime('%b %Y')
        monthly_certificates.append({
            'month': month_label,
            'count': cert_count
        })
    
    # ===== PERFORMANCE TABLE DATA =====
    
    # Get all published courses
    courses_query = Course.objects.filter(status='published').select_related('instructor', 'category')
    
    # Apply category filter
    if category_filter:
        courses_query = courses_query.filter(category__id=category_filter)
    
    # Apply search filter (instructor name)
    if search_query:
        courses_query = courses_query.filter(
            Q(instructor__first_name__icontains=search_query) |
            Q(instructor__last_name__icontains=search_query) |
            Q(instructor__username__icontains=search_query)
        )
    
    # Build performance data for each course
    course_performance = []
    top_courses_by_completion = []  # NEW: For top courses section
    
    for course in courses_query:
        # Apply date filtering to course enrollments
        course_enrollments = course.enrollment_set.all()
        if date_from_parsed:
            course_enrollments = course_enrollments.filter(enrolled_at__date__gte=date_from_parsed)
        if date_to_parsed:
            course_enrollments = course_enrollments.filter(enrolled_at__date__lte=date_to_parsed)
        
        # Number of students
        num_students = course_enrollments.count()
        
        # MASTERY LOGIC: Average quiz score using BEST SCORES per student (with date filtering)
        quiz_attempts = QuizAttempt.objects.filter(quiz__lesson__course=course)
        if date_from_parsed:
            quiz_attempts = quiz_attempts.filter(attempted_at__date__gte=date_from_parsed)
        if date_to_parsed:
            quiz_attempts = quiz_attempts.filter(attempted_at__date__lte=date_to_parsed)
        
        # Calculate average from best scores per student
        if quiz_attempts.exists():
            # Get unique students for this course
            student_ids = quiz_attempts.values_list('student', flat=True).distinct()
            
            # For each student, find their best score
            student_best_scores = []
            for student_id in student_ids:
                student_attempts = quiz_attempts.filter(student=student_id)
                best_score = student_attempts.aggregate(Max('score'))['score__max']
                if best_score is not None:
                    student_best_scores.append(best_score)
            
            if student_best_scores:
                avg_quiz_score = sum(student_best_scores) / len(student_best_scores)
            else:
                avg_quiz_score = 0
        else:
            avg_quiz_score = 0
        
        # FIXED: Completion rate = (Students who passed / Students enrolled) * 100
        # Students who passed = students with certificates for this course
        course_certificates = Certificate.objects.filter(course=course)
        if date_from_parsed:
            course_certificates = course_certificates.filter(issued_at__date__gte=date_from_parsed)
        if date_to_parsed:
            course_certificates = course_certificates.filter(issued_at__date__lte=date_to_parsed)
        
        students_passed = course_certificates.count()
        completion_rate = (students_passed / num_students * 100) if num_students > 0 else 0
        
        course_data = {
            'course': course,
            'course_title': course.title,
            'instructor_name': course.instructor.get_full_name() or course.instructor.username,
            'num_students': num_students,
            'avg_quiz_score': round(avg_quiz_score, 1),
            'completion_rate': round(completion_rate, 1),
            'students_passed': students_passed,  # NEW: For clarity
        }
        
        course_performance.append(course_data)
        
        # Add to top courses if it has students
        if num_students > 0:
            top_courses_by_completion.append(course_data)
    
    # Sort by number of students (descending)
    course_performance.sort(key=lambda x: x['num_students'], reverse=True)
    
    # NEW: Get top 3 courses by completion rate (students who passed / students enrolled)
    top_courses_by_completion.sort(key=lambda x: x['completion_rate'], reverse=True)
    top_3_courses = top_courses_by_completion[:3]
    
    # ===== EXPORT FUNCTIONALITY =====
    
    if export_format == 'pdf':
        return export_performance_report_pdf(course_performance, {
            'total_students_enrolled': total_students_enrolled,
            'overall_pass_rate': overall_pass_rate,
            'total_certificates_issued': total_certificates_issued,
        })
    elif export_format == 'excel':
        return export_performance_report_excel(course_performance, {
            'total_students_enrolled': total_students_enrolled,
            'overall_pass_rate': overall_pass_rate,
            'total_certificates_issued': total_certificates_issued,
        })
    
    # Get all categories for filter dropdown
    categories = Category.objects.all()
    
    context = {
        'total_students_enrolled': total_students_enrolled,
        'overall_pass_rate': round(overall_pass_rate, 2),
        'total_certificates_issued': total_certificates_issued,
        'course_performance': course_performance,
        'categories': categories,
        'category_filter': category_filter,
        'search_query': search_query,
        'date_from': date_from,
        'date_to': date_to,
        'date_filter_applied': date_filter_applied,
        'certificate_growth_data': monthly_certificates,  # NEW: Chart data
        'top_courses': top_3_courses,  # NEW: Top courses
        'page_title': 'Global Performance Report',
    }
    
    return render(request, 'accounts/admin/global_performance_report.html', context)


@login_required(login_url='login')
@admin_required
def course_students_detail(request, course_id):
    """Drill-down view showing individual student scores for a specific course"""
    from courses.models import Course, Enrollment, QuizAttempt, LessonProgress
    from django.db.models import Avg, Max, Count
    
    course = get_object_or_404(Course, id=course_id)
    
    # Get all enrollments for this course
    enrollments = Enrollment.objects.filter(course=course).select_related('student').order_by('-enrolled_at')
    
    # Build detailed student data
    students_data = []
    for enrollment in enrollments:
        student = enrollment.student
        
        # Get student's quiz attempts for this course
        quiz_attempts = QuizAttempt.objects.filter(
            quiz__lesson__course=course,
            student=student
        )
        
        # Calculate best quiz score (highest score across all attempts)
        best_quiz_score = quiz_attempts.aggregate(Max('score'))['score__max'] or 0
        
        # FIXED: Use best score instead of averaging all attempts (mastery-based approach)
        avg_quiz_score = best_quiz_score
        
        # Get total quiz attempts
        total_attempts = quiz_attempts.count()
        
        # Get lesson progress
        completed_lessons = LessonProgress.objects.filter(
            student=student,
            lesson__course=course,
            is_completed=True
        ).count()
        
        total_lessons = course.lessons.count()
        lesson_progress = (completed_lessons / total_lessons * 100) if total_lessons > 0 else 0
        
        # Determine status badge
        if enrollment.status == 'completed':
            status_badge = 'success'
            status_text = 'Completed'
        elif enrollment.status == 'active':
            if enrollment.progress_percentage > 50:
                status_badge = 'info'
                status_text = 'In Progress'
            else:
                status_badge = 'warning'
                status_text = 'Started'
        else:
            status_badge = 'secondary'
            status_text = enrollment.get_status_display()
        
        students_data.append({
            'student': student,
            'enrollment': enrollment,
            'best_quiz_score': round(best_quiz_score, 1),
            'avg_quiz_score': round(avg_quiz_score, 1),
            'total_attempts': total_attempts,
            'completed_lessons': completed_lessons,
            'total_lessons': total_lessons,
            'lesson_progress': round(lesson_progress, 1),
            'status_badge': status_badge,
            'status_text': status_text,
            'final_score': round(best_quiz_score, 1),  # FIXED: Use best quiz score as final score
        })
    
    # Sort by final score (descending)
    students_data.sort(key=lambda x: x['final_score'], reverse=True)
    
    # Calculate course statistics - FIXED: Use best scores for average
    total_students = len(students_data)
    completed_students = len([s for s in students_data if s['enrollment'].status == 'completed'])
    
    # FIXED: Calculate average from best quiz scores instead of enrollment.final_score
    avg_final_score = sum(s['best_quiz_score'] for s in students_data) / total_students if total_students > 0 else 0
    completion_rate = (completed_students / total_students * 100) if total_students > 0 else 0
    
    context = {
        'course': course,
        'students_data': students_data,
        'total_students': total_students,
        'completed_students': completed_students,
        'avg_final_score': round(avg_final_score, 1),
        'completion_rate': round(completion_rate, 1),
        'page_title': f'Student Details - {course.title}',
    }
    
    return render(request, 'accounts/admin/course_students_detail.html', context)


def export_performance_report_pdf(course_performance, summary_data):
    """Export performance report as PDF"""
    try:
        from reportlab.lib.pagesizes import letter, A4
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import inch
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
        from reportlab.lib import colors
        from datetime import datetime
        from io import BytesIO
        
        # Create PDF in memory
        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter, topMargin=0.5*inch, bottomMargin=0.5*inch)
        elements = []
        
        # Styles
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#6366f1'),
            spaceAfter=12,
            alignment=1  # Center
        )
        
        heading_style = ParagraphStyle(
            'CustomHeading',
            parent=styles['Heading2'],
            fontSize=14,
            textColor=colors.HexColor('#1e293b'),
            spaceAfter=10,
            spaceBefore=10
        )
        
        # Title
        elements.append(Paragraph("Global Performance Report", title_style))
        elements.append(Paragraph(f"Generated on {datetime.now().strftime('%B %d, %Y')}", styles['Normal']))
        elements.append(Spacer(1, 0.3*inch))
        
        # Summary Section
        elements.append(Paragraph("Summary", heading_style))
        summary_data_list = [
            ['Metric', 'Value'],
            ['Total Students Enrolled', str(summary_data['total_students_enrolled'])],
            ['Overall System Pass Rate', f"{summary_data['overall_pass_rate']:.2f}%"],
            ['Total Certificates Issued', str(summary_data['total_certificates_issued'])],
        ]
        
        summary_table = Table(summary_data_list, colWidths=[3*inch, 2*inch])
        summary_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#6366f1')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('FONTSIZE', (0, 1), (-1, -1), 10),
        ]))
        elements.append(summary_table)
        elements.append(Spacer(1, 0.3*inch))
        
        # Course Performance Section
        elements.append(Paragraph("Course Performance", heading_style))
        
        # Build course table
        course_data = [
            ['Course Title', 'Instructor', 'Students', 'Avg Quiz Score', 'Completion Rate']
        ]
        
        for item in course_performance:
            course_data.append([
                item['course_title'][:30],  # Truncate long titles
                item['instructor_name'][:20],
                str(item['num_students']),
                f"{item['avg_quiz_score']:.1f}%",
                f"{item['completion_rate']:.1f}%",
            ])
        
        course_table = Table(course_data, colWidths=[2*inch, 1.5*inch, 0.8*inch, 1.2*inch, 1.2*inch])
        course_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#6366f1')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.lightgrey),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('FONTSIZE', (0, 1), (-1, -1), 9),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey]),
        ]))
        elements.append(course_table)
        
        # Build PDF
        doc.build(elements)
        buffer.seek(0)
        
        # Return as download
        response = HttpResponse(buffer.getvalue(), content_type='application/pdf')
        response['Content-Disposition'] = 'attachment; filename="performance_report.pdf"'
        return response
    
    except ImportError:
        # If reportlab not installed, return error message
        from django.contrib import messages
        messages.error(request, 'PDF export requires reportlab. Please install it: pip install reportlab')
        return redirect('global_performance_report')


def export_performance_report_excel(course_performance, summary_data):
    """Export performance report as Excel"""
    try:
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
        from io import BytesIO
        from datetime import datetime
        
        # Create workbook
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Performance Report"
        
        # Set column widths
        ws.column_dimensions['A'].width = 30
        ws.column_dimensions['B'].width = 20
        ws.column_dimensions['C'].width = 12
        ws.column_dimensions['D'].width = 15
        ws.column_dimensions['E'].width = 15
        
        # Title
        ws['A1'] = "Global Performance Report"
        ws['A1'].font = Font(size=16, bold=True, color="FFFFFF")
        ws['A1'].fill = PatternFill(start_color="6366F1", end_color="6366F1", fill_type="solid")
        ws.merge_cells('A1:E1')
        ws['A1'].alignment = Alignment(horizontal='center', vertical='center')
        
        # Generated date
        ws['A2'] = f"Generated on {datetime.now().strftime('%B %d, %Y')}"
        ws['A2'].font = Font(size=10, italic=True)
        
        # Summary section
        ws['A4'] = "Summary"
        ws['A4'].font = Font(size=12, bold=True)
        
        ws['A5'] = "Total Students Enrolled"
        ws['B5'] = summary_data['total_students_enrolled']
        
        ws['A6'] = "Overall System Pass Rate"
        ws['B6'] = f"{summary_data['overall_pass_rate']:.2f}%"
        
        ws['A7'] = "Total Certificates Issued"
        ws['B7'] = summary_data['total_certificates_issued']
        
        # Course Performance section
        ws['A9'] = "Course Performance"
        ws['A9'].font = Font(size=12, bold=True)
        
        # Headers
        headers = ['Course Title', 'Instructor', 'Students', 'Avg Quiz Score', 'Completion Rate']
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=10, column=col)
            cell.value = header
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill(start_color="6366F1", end_color="6366F1", fill_type="solid")
            cell.alignment = Alignment(horizontal='center', vertical='center')
        
        # Data rows
        for row_idx, item in enumerate(course_performance, 11):
            ws.cell(row=row_idx, column=1).value = item['course_title']
            ws.cell(row=row_idx, column=2).value = item['instructor_name']
            ws.cell(row=row_idx, column=3).value = item['num_students']
            ws.cell(row=row_idx, column=4).value = f"{item['avg_quiz_score']:.1f}%"
            ws.cell(row=row_idx, column=5).value = f"{item['completion_rate']:.1f}%"
            
            # Alternate row colors
            if row_idx % 2 == 0:
                for col in range(1, 6):
                    ws.cell(row=row_idx, column=col).fill = PatternFill(start_color="F0F0F0", end_color="F0F0F0", fill_type="solid")
        
        # Save to BytesIO
        buffer = BytesIO()
        wb.save(buffer)
        buffer.seek(0)
        
        # Return as download
        response = HttpResponse(
            buffer.getvalue(),
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        response['Content-Disposition'] = 'attachment; filename="performance_report.xlsx"'
        return response
    
    except ImportError:
        # If openpyxl not installed, return error message
        from django.contrib import messages
        messages.error(request, 'Excel export requires openpyxl. Please install it: pip install openpyxl')
        return redirect('global_performance_report')


def admin_portal(request):
    """Admin dashboard with platform insights and pending instructor approvals"""
    total_users = CustomUser.objects.count()
    total_students = CustomUser.objects.filter(role='student').count()
    total_instructors = CustomUser.objects.filter(role='instructor').count()
    total_courses = Course.objects.count()
    total_enrollments = Enrollment.objects.count()
    
    # PLATFORM-WIDE FINANCIALS
    # Calculate total revenue from all courses (completed enrollments only)
    from django.db.models import Sum, F, DecimalField, Count as CountFunc
    from courses.models import Certificate
    
    total_platform_revenue = Enrollment.objects.filter(
        status='completed'
    ).aggregate(
        total=Sum(F('course__price'), output_field=DecimalField())
    )['total'] or 0
    
    # Total certificates issued
    total_certificates_issued = Certificate.objects.count()
    
    # Get all instructors for the table (case-insensitive query)
    all_instructors = CustomUser.objects.filter(
        role__iexact='instructor'
    ).order_by('-created_at')
    
    # Approval Gate: Get pending instructors for admin attention
    pending_instructors = CustomUser.objects.filter(
        role='instructor',
        verification_status='pending'
    ).order_by('-created_at')
    
    action_required_instructors = CustomUser.objects.filter(
        role='instructor',
        verification_status='action_required'
    ).order_by('-updated_at')
    
    verified_instructors_count = CustomUser.objects.filter(
        role='instructor',
        verification_status='verified'
    ).count()
    
    # Count unverified instructors (matching the pending list logic)
    unverified_instructors_count = CustomUser.objects.filter(
        role='instructor',
        verification_status__in=['pending', 'action_required']
    ).count()
    
    # Get popular courses with student count
    popular_courses = Course.objects.annotate(
        student_count_annotated=CountFunc('enrollment_set')
    ).order_by('-student_count_annotated')[:5]
    
    # Get all categories
    categories = Category.objects.all()
    
    # Get recent enrollments
    recent_enrollments = Enrollment.objects.select_related(
        'student', 'course'
    ).order_by('-enrolled_at')[:10]
    
    # Get top earning instructors (calculate in Python to avoid complex aggregation)
    instructors_with_revenue = []
    for instructor in CustomUser.objects.filter(role='instructor'):
        total_revenue = 0
        for course in instructor.courses.all():
            completed_enrollments = course.enrollment_set.filter(status='completed').count()
            course_revenue = completed_enrollments * float(course.price)
            total_revenue += course_revenue
        
        if total_revenue > 0:  # Only include instructors with revenue
            instructors_with_revenue.append({
                'instructor': instructor,
                'total_revenue': total_revenue
            })
    
    # Sort by revenue descending and get top 5
    instructors_with_revenue.sort(key=lambda x: x['total_revenue'], reverse=True)
    top_earning_instructors = instructors_with_revenue[:5]
    
    # MONTHLY CERTIFICATES TREND CHART DATA
    from datetime import datetime, timedelta
    from django.utils import timezone
    
    monthly_certificates = []
    today = timezone.now()
    
    for i in range(11, -1, -1):  # Last 12 months
        month_start = today - timedelta(days=today.day + i*30)
        month_start = month_start.replace(day=1)
        
        if i == 0:
            month_end = today
        else:
            month_end = today - timedelta(days=today.day + (i-1)*30)
            month_end = month_end.replace(day=1) - timedelta(days=1)
        
        # Count certificates issued in this month
        cert_count = Certificate.objects.filter(
            issued_at__gte=month_start,
            issued_at__lte=month_end
        ).count()
        
        month_label = month_start.strftime('%b %Y')
        monthly_certificates.append({
            'month': month_label,
            'count': cert_count
        })
    
    # MONTHLY ENROLLMENTS DATA FOR CHART
    # Get enrollments for the last 12 months
    from datetime import datetime, timedelta
    from django.utils import timezone
    
    monthly_enrollments = []
    today = timezone.now()
    
    for i in range(11, -1, -1):  # Last 12 months
        month_start = today - timedelta(days=today.day + i*30)
        month_start = month_start.replace(day=1)
        
        if i == 0:
            month_end = today
        else:
            month_end = today - timedelta(days=today.day + (i-1)*30)
            month_end = month_end.replace(day=1) - timedelta(days=1)
        
        count = Enrollment.objects.filter(
            enrolled_at__gte=month_start,
            enrolled_at__lte=month_end
        ).count()
        
        month_label = month_start.strftime('%b %Y')
        monthly_enrollments.append({
            'month': month_label,
            'count': count
        })
    
    # CATEGORY DISTRIBUTION DATA FOR PIE CHART
    category_distribution = []
    for category in categories:
        course_count = category.courses.count()
        if course_count > 0:  # Only include categories with courses
            category_distribution.append({
                'category': category.name,
                'count': course_count
            })
    
    # Sort by count descending
    category_distribution.sort(key=lambda x: x['count'], reverse=True)
    
    # PAYOUT STATISTICS FOR DASHBOARD
    total_pending = PayoutRequest.objects.filter(status='pending').count()
    total_approved = PayoutRequest.objects.filter(status='approved').count()
    total_paid = PayoutRequest.objects.filter(status='paid').count()
    total_rejected = PayoutRequest.objects.filter(status='rejected').count()
    
    total_pending_amount = PayoutRequest.objects.filter(
        status='pending'
    ).aggregate(total=models.Sum('amount'))['total'] or 0
    
    total_approved_amount = PayoutRequest.objects.filter(
        status='approved'
    ).aggregate(total=models.Sum('amount'))['total'] or 0
    
    total_paid_amount = PayoutRequest.objects.filter(
        status='paid'
    ).aggregate(total=models.Sum('amount'))['total'] or 0
    
    # SALES DATA - Individual Course Purchases (Recent 20)
    recent_sales = Enrollment.objects.filter(
        status__in=['active', 'completed']
    ).select_related('student', 'course', 'course__instructor').order_by('-enrolled_at')[:20]
    
    # Calculate total sales count and revenue
    total_sales_count = Enrollment.objects.filter(
        status__in=['active', 'completed']
    ).count()
    
    # Sales by course (top 10)
    from django.db.models import Count as CountFunc
    top_selling_courses = Course.objects.annotate(
        sales_count=CountFunc('enrollment_set', filter=models.Q(enrollment_set__status__in=['active', 'completed']))
    ).filter(sales_count__gt=0).order_by('-sales_count')[:10]
    
    context = {
        'total_users': total_users,
        'total_students': total_students,
        'total_instructors': total_instructors,
        'total_courses': total_courses,
        'total_enrollments': total_enrollments,
        'total_platform_revenue': total_platform_revenue,
        'total_certificates_issued': total_certificates_issued,
        'all_instructors': all_instructors,
        'pending_instructors': pending_instructors,
        'action_required_instructors': action_required_instructors,
        'verified_instructors_count': verified_instructors_count,
        'unverified_instructors_count': unverified_instructors_count,
        'popular_courses': popular_courses,
        'categories': categories,
        'recent_enrollments': recent_enrollments,
        'top_earning_instructors': top_earning_instructors,
        'monthly_enrollments': monthly_enrollments,
        'monthly_certificates': monthly_certificates,
        'category_distribution': category_distribution,
        # Payout statistics
        'total_pending': total_pending,
        'total_approved': total_approved,
        'total_paid': total_paid,
        'total_rejected': total_rejected,
        'total_pending_amount': total_pending_amount,
        'total_approved_amount': total_approved_amount,
        'total_paid_amount': total_paid_amount,
        # Sales data
        'recent_sales': recent_sales,
        'total_sales_count': total_sales_count,
        'top_selling_courses': top_selling_courses,
    }
    
    return render(request, 'accounts/admin_portal.html', context)


@login_required(login_url='login')
def profile_view(request):
    """User profile management"""
    if request.method == 'POST':
        user = request.user
        user.first_name = request.POST.get('first_name', user.first_name)
        user.last_name = request.POST.get('last_name', user.last_name)
        user.email = request.POST.get('email', user.email)
        user.bio = request.POST.get('bio', user.bio)
        user.phone_number = request.POST.get('phone_number', user.phone_number)
        
        if 'profile_picture' in request.FILES:
            user.profile_picture = request.FILES['profile_picture']
        
        user.save()
        messages.success(request, 'Profile updated successfully!')
        return redirect('profile')
    
    return render(request, 'accounts/profile.html')


# Admin Actions
@login_required(login_url='login')
@admin_required
@require_http_methods(["POST"])
def verify_instructor(request, instructor_id):
    """Verify an instructor with new verification workflow"""
    instructor = get_object_or_404(CustomUser, id=instructor_id, role='instructor')
    
    # Update verification status
    instructor.verification_status = 'verified'
    instructor.is_verified = True
    instructor.admin_notes = ''  # Clear any previous notes
    instructor.save()
    
    # Log the verification action
    log_user_verification(request.user, instructor, 'verified', request)
    
    messages.success(request, f'{instructor.get_full_name() or instructor.username} has been verified!')
    return redirect('admin_verifications')


@login_required(login_url='login')
@admin_required
@require_http_methods(["POST"])
def reject_instructor(request, instructor_id):
    """Reject instructor verification with feedback"""
    instructor = get_object_or_404(CustomUser, id=instructor_id, role='instructor')
    
    # Get admin notes from POST data
    admin_notes = request.POST.get('admin_notes', '').strip()
    
    if not admin_notes:
        messages.error(request, 'Admin notes are required when rejecting instructor verification.')
        return redirect('admin_verifications')
    
    # Update verification status
    instructor.verification_status = 'action_required'
    instructor.is_verified = False
    instructor.admin_notes = admin_notes
    instructor.save()
    
    # Log the rejection action
    log_user_verification(request.user, instructor, 'rejected', request)
    
    messages.warning(request, f'{instructor.get_full_name() or instructor.username} verification requires action. Feedback provided.')
    return redirect('admin_verifications')


@login_required(login_url='login')
@admin_required
@require_http_methods(["POST"])
def activate_instructor(request, instructor_id):
    """Activate a deactivated instructor"""
    instructor = get_object_or_404(CustomUser, id=instructor_id, role='instructor')
    instructor.is_active = True
    instructor.save()
    messages.success(request, f'{instructor.get_full_name() or instructor.username} has been activated!')
    return redirect('admin_portal')


@login_required(login_url='login')
@admin_required
@require_http_methods(["POST"])
def approve_instructor_admin(request, instructor_id):
    """Approve instructor from admin portal (quick action)"""
    instructor = get_object_or_404(CustomUser, id=instructor_id, role='instructor')
    
    # Update verification status
    instructor.verification_status = 'verified'
    instructor.is_verified = True
    instructor.admin_notes = ''  # Clear any previous notes
    instructor.save()
    
    # Log the approval action
    log_user_verification(request.user, instructor, 'verified', request)
    
    messages.success(request, f'{instructor.get_full_name() or instructor.username} has been approved and verified!')
    return redirect('admin_portal')


@login_required(login_url='login')
@admin_required
@require_http_methods(["POST"])
def deactivate_instructor_admin(request, instructor_id):
    """Deactivate instructor from admin portal (quick action)"""
    instructor = get_object_or_404(CustomUser, id=instructor_id, role='instructor')
    
    # Prevent admin from deactivating themselves
    if instructor == request.user:
        messages.error(request, 'You cannot deactivate your own account!')
        return redirect('admin_portal')
    
    # Deactivate the instructor
    instructor.is_active = False
    instructor.save()
    
    messages.warning(request, f'{instructor.get_full_name() or instructor.username} has been deactivated!')
    return redirect('admin_portal')


@login_required(login_url='login')
@admin_required
@require_http_methods(["GET", "POST"])
def manage_categories(request):
    """Manage course categories with enhanced functionality"""
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        description = request.POST.get('description', '').strip()
        icon = request.POST.get('icon', 'folder').strip()
        
        if name:
            # Auto-Capitalize: Ensure category names start with Capital Letter
            name = name.title()  # Capitalizes first letter of each word
            
            # Validate icon name (basic validation)
            if not icon:
                icon = 'folder'
            
            try:
                category, created = Category.objects.get_or_create(
                    name=name,
                    defaults={
                        'description': description,
                        'icon': icon
                    }
                )
                
                if created:
                    messages.success(request, f'Category "{name}" created successfully!')
                    
                    # Log the category creation
                    from .audit_utils import log_activity
                    log_activity(
                        user=request.user,
                        action_type='created',
                        object_name=f'Category: {name}',
                        object_type='Category',
                        object_id=category.id,
                        details=f'New category created with icon: {icon}',
                        request=request
                    )
                else:
                    messages.warning(request, f'Category "{name}" already exists!')
                    
            except Exception as e:
                messages.error(request, f'Error creating category: {str(e)}')
        else:
            messages.error(request, 'Category name is required!')
        
        return redirect('manage_categories')
    
    # Dynamic Count: Get categories with course count annotation
    categories = Category.objects.annotate(
        course_count=Count('courses')  # Count related courses
    ).order_by('name')
    
    # Get total statistics
    total_categories = categories.count()
    total_courses = Course.objects.count()
    categories_with_courses = categories.filter(course_count__gt=0).count()
    
    context = {
        'categories': categories,
        'total_categories': total_categories,
        'total_courses': total_courses,
        'categories_with_courses': categories_with_courses,
        'page_title': 'Manage Categories',
    }
    return render(request, 'accounts/manage_categories.html', context)


@login_required(login_url='login')
@admin_required
@require_http_methods(["POST"])
def delete_category(request, category_id):
    """Delete a category with safety checks"""
    category = get_object_or_404(Category, id=category_id)
    category_name = category.name
    
    # Check if category has associated courses
    course_count = category.courses.count()
    
    try:
        # Log the deletion before actually deleting
        from .audit_utils import log_activity
        log_activity(
            user=request.user,
            action_type='deleted',
            object_name=f'Category: {category_name}',
            object_type='Category',
            object_id=category.id,
            details=f'Category deleted (had {course_count} course{"s" if course_count != 1 else ""})',
            request=request
        )
        
        # Delete the category
        category.delete()
        
        if course_count > 0:
            messages.warning(
                request, 
                f'Category "{category_name}" deleted successfully! '
                f'{course_count} course{"s" if course_count != 1 else ""} '
                f'{"were" if course_count != 1 else "was"} affected and may need to be recategorized.'
            )
        else:
            messages.success(request, f'Category "{category_name}" deleted successfully!')
            
    except Exception as e:
        messages.error(request, f'Error deleting category: {str(e)}')
    
    return redirect('manage_categories')


# ============ USER MANAGEMENT ACTIONS ============

@login_required(login_url='login')
@admin_required
@require_http_methods(["POST"])
def toggle_user_status(request, user_id):
    """Toggle user active/inactive status (block/unblock)"""
    user = get_object_or_404(CustomUser, id=user_id)
    
    # Prevent admin from blocking themselves
    if user == request.user:
        messages.error(request, 'You cannot block yourself!')
        return redirect('admin_users')
    
    # Prevent blocking other admins
    if user.is_admin_user and user != request.user:
        messages.error(request, 'You cannot block other administrators!')
        return redirect('admin_users')
    
    # Toggle status
    user.is_active = not user.is_active
    user.save()
    
    action = 'unblocked' if user.is_active else 'blocked'
    messages.success(request, f'User "{user.get_full_name() or user.username}" has been {action}!')
    
    return redirect('admin_users')


@login_required(login_url='login')
@admin_required
@require_http_methods(["POST"])
def delete_user(request, user_id):
    """Delete a user account (with safety checks)"""
    user = get_object_or_404(CustomUser, id=user_id)
    
    # Prevent admin from deleting themselves
    if user == request.user:
        messages.error(request, 'You cannot delete your own account!')
        return redirect('admin_users')
    
    # Prevent deleting other admins
    if user.is_admin_user and user != request.user:
        messages.error(request, 'You cannot delete other administrators!')
        return redirect('admin_users')
    
    # Store user info before deletion
    user_name = user.get_full_name() or user.username
    user_email = user.email
    
    # Delete the user
    user.delete()
    
    messages.warning(request, f'User "{user_name}" ({user_email}) has been permanently deleted!')
    return redirect('admin_users')


@login_required(login_url='login')
@admin_required
def edit_user(request, user_id):
    """Edit user details (basic admin editing)"""
    user = get_object_or_404(CustomUser, id=user_id)
    
    if request.method == 'POST':
        # Update basic user fields
        user.first_name = request.POST.get('first_name', user.first_name)
        user.last_name = request.POST.get('last_name', user.last_name)
        user.email = request.POST.get('email', user.email)
        user.role = request.POST.get('role', user.role)
        
        # Handle verification status for instructors
        if user.is_instructor:
            verification_status = request.POST.get('verification_status', user.verification_status)
            admin_notes = request.POST.get('admin_notes', user.admin_notes)
            
            # Validate admin notes for action_required status
            if verification_status == 'action_required' and not admin_notes.strip():
                messages.error(request, 'Admin notes are required when setting status to "Action Required"')
            else:
                user.verification_status = verification_status
                user.admin_notes = admin_notes
                
                # Update is_verified flag
                user.is_verified = (verification_status == 'verified')
        
        user.save()
        messages.success(request, f'User "{user.get_full_name() or user.username}" updated successfully!')
        return redirect('admin_users')
    
    context = {
        'edit_user': user,
        'page_title': f'Edit User - {user.get_full_name() or user.username}',
    }
    return render(request, 'accounts/admin/edit_user.html', context)


# ============ STUDENT VIEWS ============

@login_required(login_url='login')
@student_required
def student_my_learning(request):
    """Student's enrolled courses (both active and completed)"""
    enrolled_courses = Enrollment.objects.filter(
        student=request.user,
        status__in=['active', 'completed']
    ).select_related('course').prefetch_related('course__lessons')
    
    context = {
        'enrolled_courses': enrolled_courses,
        'page_title': 'My Learning',
    }
    return render(request, 'accounts/student/my_learning.html', context)


@login_required(login_url='login')
@student_required
def student_course_catalog(request):
    """Browse and discover courses"""
    search_query = request.GET.get('search', '')
    category_filter = request.GET.get('category', '')
    
    # Filter: Show only courses with status='published'
    # Exclude: Hide any course where the current user already has an enrollment record
    # Logic: available_courses = Course.objects.filter(status='published').exclude(enrollment_set__student=request.user)
    available_courses = Course.objects.filter(
        status='published'
    ).exclude(
        enrollment_set__student=request.user
    ).select_related('instructor', 'category')
    
    if search_query:
        available_courses = available_courses.filter(
            Q(title__icontains=search_query) |
            Q(description__icontains=search_query)
        )
    
    if category_filter:
        available_courses = available_courses.filter(category_id=category_filter)
    
    categories = Category.objects.all()
    
    context = {
        'available_courses': available_courses,
        'categories': categories,
        'search_query': search_query,
        'category_filter': category_filter,
        'page_title': 'Course Catalog',
    }
    return render(request, 'accounts/student/course_catalog.html', context)


@login_required(login_url='login')
@student_required
def student_certificates(request):
    """View completed courses and certificates"""
    completed_courses = Enrollment.objects.filter(
        student=request.user,
        status='completed'
    ).select_related('course')
    
    context = {
        'completed_courses': completed_courses,
        'page_title': 'Certificates',
    }
    return render(request, 'accounts/student/certificates.html', context)


@login_required(login_url='login')
@student_required
def student_wishlist(request):
    """Student's wishlist of courses"""
    from courses.models import Wishlist
    
    wishlist_items = Wishlist.objects.filter(
        student=request.user
    ).select_related('course', 'course__instructor', 'course__category')
    
    context = {
        'wishlist_items': wishlist_items,
        'page_title': 'Wishlist',
    }
    return render(request, 'accounts/student/wishlist.html', context)


# ============ INSTRUCTOR VIEWS ============

@login_required(login_url='login')
@login_required(login_url='login')
@instructor_required
@never_cache
def instructor_my_courses(request):
    """Instructor's courses with edit/delete options"""
    courses = Course.objects.filter(instructor=request.user).prefetch_related('lessons')
    
    context = {
        'courses': courses,
        'page_title': 'My Courses',
    }
    
    response = render(request, 'accounts/instructor/my_courses.html', context)
    # Prevent browser caching to ensure fresh course list after deletion
    response['Cache-Control'] = 'no-cache, no-store, must-revalidate'
    response['Pragma'] = 'no-cache'
    response['Expires'] = '0'
    return response


@login_required(login_url='login')
@instructor_required
def instructor_analytics(request):
    """Student analytics and enrollment tracking with real data"""
    
    # Get search and filter parameters
    search_query = request.GET.get('search', '')
    status_filter = request.GET.get('status', '')
    
    courses = Course.objects.filter(instructor=request.user)
    
    # Accurate student counting - only unique students with active/completed enrollments
    total_students = Enrollment.objects.filter(
        course__instructor=request.user,
        status__in=['active', 'completed']
    ).values('student').distinct().count()
    
    # Count active (published) courses
    active_courses = courses.filter(status='published').count()
    
    # Get all enrollments with real progress data
    enrollments_query = Enrollment.objects.filter(
        course__instructor=request.user
    ).select_related('student', 'course')
    
    # Apply search filter if provided
    if search_query:
        enrollments_query = enrollments_query.filter(
            Q(student__first_name__icontains=search_query) |
            Q(student__last_name__icontains=search_query) |
            Q(student__email__icontains=search_query) |
            Q(course__title__icontains=search_query)
        )
    
    # Apply status filter if provided
    if status_filter:
        enrollments_query = enrollments_query.filter(status=status_filter)
    
    enrollments = enrollments_query.order_by('-enrolled_at')
    
    # Group enrollments by student for better organization
    from collections import defaultdict
    students_data = defaultdict(list)
    
    for enrollment in enrollments:
        student_key = enrollment.student.id
        students_data[student_key].append(enrollment)
    
    # Convert to list of student objects with their enrollments
    grouped_students = []
    for student_id, student_enrollments in students_data.items():
        student = student_enrollments[0].student  # Get student object from first enrollment
        
        # Calculate student's overall progress across all courses
        total_progress = sum(e.progress_percentage for e in student_enrollments)
        avg_progress = total_progress // len(student_enrollments) if student_enrollments else 0
        
        # Count completed courses for this student
        completed_courses = sum(1 for e in student_enrollments if e.status == 'completed')
        
        # NEW: Calculate total time spent (sum of completed lesson durations)
        total_time_spent = 0
        for enrollment in student_enrollments:
            # Get all completed lessons for this enrollment
            completed_lessons = LessonProgress.objects.filter(
                student=student,
                lesson__course=enrollment.course,
                is_completed=True
            ).select_related('lesson')
            
            # Sum the duration_minutes from the Lesson model
            for progress in completed_lessons:
                total_time_spent += progress.lesson.duration_minutes
        
        # NEW: Get last active timestamp (most recent LessonProgress update)
        last_active = LessonProgress.objects.filter(
            student=student,
            lesson__course__instructor=request.user
        ).order_by('-updated_at').first()
        
        last_active_date = last_active.updated_at if last_active else None
        
        grouped_students.append({
            'student': student,
            'enrollments': student_enrollments,
            'total_enrollments': len(student_enrollments),
            'completed_courses': completed_courses,
            'average_progress': avg_progress,
            'latest_enrollment': max(student_enrollments, key=lambda x: x.enrolled_at),
            'total_time_spent': total_time_spent,  # NEW
            'last_active': last_active_date,  # NEW
        })
    
    # Sort students by latest enrollment date
    grouped_students.sort(key=lambda x: x['latest_enrollment'].enrolled_at, reverse=True)
    
    context = {
        'courses': courses,
        'total_students': total_students,
        'active_courses': active_courses,
        'enrollments': enrollments,
        'grouped_students': grouped_students,
        'search_query': search_query,
        'status_filter': status_filter,
        'page_title': 'Student Analytics',
    }
    return render(request, 'accounts/instructor/analytics.html', context)


@login_required(login_url='login')
@instructor_required
def export_analytics_csv(request):
    """Export student analytics data as CSV"""
    import csv
    from django.http import HttpResponse
    from datetime import datetime
    
    # Create the HttpResponse object with CSV header
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="student_analytics_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv"'
    
    writer = csv.writer(response)
    
    # Write header row
    writer.writerow([
        'Student Name',
        'Email',
        'Course Title',
        'Progress (%)',
        'Status',
        'Enrolled Date',
        'Total Time Spent (minutes)',
        'Last Active',
        'Completed Courses',
    ])
    
    # Get all enrollments for this instructor
    enrollments = Enrollment.objects.filter(
        course__instructor=request.user
    ).select_related('student', 'course').order_by('student__last_name', 'student__first_name')
    
    # Group by student to calculate aggregates
    from collections import defaultdict
    students_data = defaultdict(list)
    
    for enrollment in enrollments:
        students_data[enrollment.student.id].append(enrollment)
    
    # Write data rows
    for student_id, student_enrollments in students_data.items():
        student = student_enrollments[0].student
        
        # Calculate total time spent
        total_time_spent = 0
        for enrollment in student_enrollments:
            completed_lessons = LessonProgress.objects.filter(
                student=student,
                lesson__course=enrollment.course,
                is_completed=True
            ).select_related('lesson')
            
            for progress in completed_lessons:
                total_time_spent += progress.lesson.duration_minutes
        
        # Get last active
        last_active = LessonProgress.objects.filter(
            student=student,
            lesson__course__instructor=request.user
        ).order_by('-updated_at').first()
        
        last_active_str = last_active.updated_at.strftime('%Y-%m-%d %H:%M') if last_active else 'Never'
        
        # Count completed courses
        completed_courses = sum(1 for e in student_enrollments if e.status == 'completed')
        
        # Write a row for each enrollment
        for enrollment in student_enrollments:
            writer.writerow([
                student.get_full_name() or student.username,
                student.email,
                enrollment.course.title,
                enrollment.progress_percentage,
                enrollment.status.title(),
                enrollment.enrolled_at.strftime('%Y-%m-%d'),
                total_time_spent,
                last_active_str,
                completed_courses,
            ])
    
    return response


@login_required(login_url='login')
@instructor_required
def quiz_drilldown(request, student_id, course_id):
    """Show detailed quiz performance for a specific student in a course"""
    from django.shortcuts import get_object_or_404
    
    # Verify the course belongs to this instructor
    course = get_object_or_404(Course, id=course_id, instructor=request.user)
    student = get_object_or_404(CustomUser, id=student_id)
    
    # Get all quiz attempts for this student in this course
    quiz_attempts = QuizAttempt.objects.filter(
        student=student,
        quiz__lesson__course=course
    ).select_related('quiz', 'quiz__lesson').prefetch_related(
        'answers__question__options',  # Prefetch all options for each question
        'answers__selected_option'
    ).order_by('-attempted_at')
    
    # Group attempts by quiz and get best score
    from collections import defaultdict
    quiz_data = defaultdict(list)
    
    for attempt in quiz_attempts:
        quiz_data[attempt.quiz.id].append(attempt)
    
    # Prepare detailed quiz performance data
    quiz_performance = []
    for quiz_id, attempts in quiz_data.items():
        # Get best attempt
        best_attempt = max(attempts, key=lambda x: x.score)
        
        # Get all answers for the best attempt with proper prefetching
        answers = StudentAnswer.objects.filter(
            attempt=best_attempt
        ).select_related(
            'question',
            'selected_option'
        ).prefetch_related(
            'question__options'  # Prefetch all options to find correct answer
        ).order_by('question__order')
        
        correct_count = sum(1 for ans in answers if ans.is_correct)
        total_questions = answers.count()
        wrong_count = total_questions - correct_count  # Calculate wrong answers
        
        quiz_performance.append({
            'quiz': best_attempt.quiz,
            'lesson': best_attempt.quiz.lesson,
            'best_score': best_attempt.score,
            'is_passed': best_attempt.is_passed,
            'total_attempts': len(attempts),
            'correct_count': correct_count,
            'wrong_count': wrong_count,  # Add wrong count
            'total_questions': total_questions,
            'answers': answers,
            'attempted_at': best_attempt.attempted_at,
            'attempt_id': best_attempt.id,  # Add attempt ID for feedback
            'teacher_feedback': best_attempt.teacher_feedback,  # Add existing feedback
        })
    
    # Sort by lesson order
    quiz_performance.sort(key=lambda x: x['lesson'].order)
    
    context = {
        'student': student,
        'course': course,
        'quiz_performance': quiz_performance,
        'page_title': f'Quiz Drill-down: {student.get_full_name()}',
    }
    
    return render(request, 'accounts/instructor/quiz_drilldown.html', context)


@login_required(login_url='login')
@instructor_required
def save_quiz_feedback(request, attempt_id):
    """Save instructor feedback for a quiz attempt via AJAX"""
    from django.http import JsonResponse
    from django.shortcuts import get_object_or_404
    import json
    
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Invalid request method'}, status=405)
    
    try:
        # Get the quiz attempt
        attempt = get_object_or_404(QuizAttempt, id=attempt_id)
        
        # Verify the instructor owns the course
        if attempt.quiz.lesson.course.instructor != request.user:
            return JsonResponse({'success': False, 'error': 'Permission denied'}, status=403)
        
        # Get feedback from request
        data = json.loads(request.body)
        feedback = data.get('feedback', '').strip()
        
        # Save feedback
        attempt.teacher_feedback = feedback
        attempt.save(update_fields=['teacher_feedback'])
        
        return JsonResponse({
            'success': True,
            'message': 'Feedback saved successfully',
            'feedback': feedback
        })
        
    except json.JSONDecodeError:
        return JsonResponse({'success': False, 'error': 'Invalid JSON data'}, status=400)
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)


@login_required(login_url='login')
@instructor_required
def export_quiz_drilldown_pdf(request, student_id, course_id):
    """Export quiz drill-down report as PDF"""
    from django.shortcuts import get_object_or_404
    from django.http import HttpResponse
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import letter, A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
    from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
    from collections import defaultdict
    from datetime import datetime
    
    # Verify the course belongs to this instructor
    course = get_object_or_404(Course, id=course_id, instructor=request.user)
    student = get_object_or_404(CustomUser, id=student_id)
    
    # Get all quiz attempts for this student in this course
    quiz_attempts = QuizAttempt.objects.filter(
        student=student,
        quiz__lesson__course=course
    ).select_related('quiz', 'quiz__lesson').prefetch_related(
        'answers__question__options',
        'answers__selected_option'
    ).order_by('-attempted_at')
    
    # Group attempts by quiz and get best score
    quiz_data = defaultdict(list)
    for attempt in quiz_attempts:
        quiz_data[attempt.quiz.id].append(attempt)
    
    # Prepare detailed quiz performance data
    quiz_performance = []
    for quiz_id, attempts in quiz_data.items():
        best_attempt = max(attempts, key=lambda x: x.score)
        
        answers = StudentAnswer.objects.filter(
            attempt=best_attempt
        ).select_related(
            'question',
            'selected_option'
        ).prefetch_related(
            'question__options'
        ).order_by('question__order')
        
        correct_count = sum(1 for ans in answers if ans.is_correct)
        total_questions = answers.count()
        wrong_count = total_questions - correct_count
        
        quiz_performance.append({
            'quiz': best_attempt.quiz,
            'lesson': best_attempt.quiz.lesson,
            'best_score': best_attempt.score,
            'is_passed': best_attempt.is_passed,
            'total_attempts': len(attempts),
            'correct_count': correct_count,
            'wrong_count': wrong_count,
            'total_questions': total_questions,
            'answers': answers,
            'attempted_at': best_attempt.attempted_at,
        })
    
    # Sort by lesson order
    quiz_performance.sort(key=lambda x: x['lesson'].order)
    
    # Create the PDF
    response = HttpResponse(content_type='application/pdf')
    filename = f'Quiz_Report_{student.get_full_name().replace(" ", "_")}_{course.title[:30].replace(" ", "_")}.pdf'
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    
    # Create the PDF document
    doc = SimpleDocTemplate(response, pagesize=letter, topMargin=0.5*inch, bottomMargin=0.5*inch)
    elements = []
    
    # Define styles
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=24,
        textColor=colors.HexColor('#667eea'),
        spaceAfter=12,
        alignment=TA_CENTER,
        fontName='Helvetica-Bold'
    )
    
    heading_style = ParagraphStyle(
        'CustomHeading',
        parent=styles['Heading2'],
        fontSize=16,
        textColor=colors.HexColor('#1e293b'),
        spaceAfter=10,
        spaceBefore=15,
        fontName='Helvetica-Bold'
    )
    
    subheading_style = ParagraphStyle(
        'CustomSubHeading',
        parent=styles['Heading3'],
        fontSize=12,
        textColor=colors.HexColor('#64748b'),
        spaceAfter=8,
        fontName='Helvetica-Bold'
    )
    
    normal_style = ParagraphStyle(
        'CustomNormal',
        parent=styles['Normal'],
        fontSize=10,
        textColor=colors.HexColor('#1e293b'),
        spaceAfter=6
    )
    
    # Title
    elements.append(Paragraph("Quiz Performance Report", title_style))
    elements.append(Spacer(1, 0.2*inch))
    
    # Student Information Table
    student_data = [
        ['Student Name:', student.get_full_name() or student.username],
        ['Email:', student.email],
        ['Course:', course.title],
        ['Report Generated:', datetime.now().strftime('%B %d, %Y at %I:%M %p')],
        ['Total Quizzes Taken:', str(len(quiz_performance))]
    ]
    
    student_table = Table(student_data, colWidths=[2*inch, 4.5*inch])
    student_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#f8fafc')),
        ('TEXTCOLOR', (0, 0), (-1, -1), colors.HexColor('#1e293b')),
        ('ALIGN', (0, 0), (0, -1), 'RIGHT'),
        ('ALIGN', (1, 0), (1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTNAME', (1, 0), (1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#e2e8f0')),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ('LEFTPADDING', (0, 0), (-1, -1), 10),
        ('RIGHTPADDING', (0, 0), (-1, -1), 10),
    ]))
    
    elements.append(student_table)
    elements.append(Spacer(1, 0.3*inch))
    
    # Quiz Performance Details
    if quiz_performance:
        for idx, quiz_data in enumerate(quiz_performance):
            # Quiz Header
            quiz_title = f"Lesson {quiz_data['lesson'].order}: {quiz_data['lesson'].title} - Quiz"
            elements.append(Paragraph(quiz_title, heading_style))
            
            # Quiz Summary Stats
            status_color = colors.HexColor('#22c55e') if quiz_data['is_passed'] else colors.HexColor('#ef4444')
            status_text = 'PASSED' if quiz_data['is_passed'] else 'FAILED'
            
            summary_data = [
                ['Score', 'Status', 'Correct', 'Wrong', 'Total Questions', 'Attempts'],
                [
                    f"{quiz_data['best_score']}%",
                    status_text,
                    str(quiz_data['correct_count']),
                    str(quiz_data['wrong_count']),
                    str(quiz_data['total_questions']),
                    str(quiz_data['total_attempts'])
                ]
            ]
            
            summary_table = Table(summary_data, colWidths=[1*inch, 1*inch, 1*inch, 1*inch, 1.3*inch, 1*inch])
            summary_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#667eea')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 10),
                ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 1), (-1, -1), 10),
                ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#f8fafc')),
                ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#e2e8f0')),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('TOPPADDING', (0, 0), (-1, -1), 8),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ]))
            
            elements.append(summary_table)
            elements.append(Spacer(1, 0.15*inch))
            
            # Question-by-Question Analysis
            elements.append(Paragraph("Question-by-Question Analysis", subheading_style))
            
            for q_idx, answer in enumerate(quiz_data['answers'], 1):
                # Get correct answer
                correct_answer = None
                for option in answer.question.options.all():
                    if option.is_correct:
                        correct_answer = option.text
                        break
                
                student_answer = answer.selected_option.text if answer.selected_option else "No answer selected"
                
                question_data = [
                    [f"Q{q_idx}", Paragraph(answer.question.text, normal_style)],
                    ['Student Answer:', Paragraph(student_answer, normal_style)],
                ]
                
                if not answer.is_correct and correct_answer:
                    question_data.append(['Correct Answer:', Paragraph(correct_answer, normal_style)])
                
                question_data.append(['Result:', '✓ Correct' if answer.is_correct else '✗ Wrong'])
                
                question_table = Table(question_data, colWidths=[1.2*inch, 5.1*inch])
                
                bg_color = colors.HexColor('#d4edda') if answer.is_correct else colors.HexColor('#f8d7da')
                border_color = colors.HexColor('#28a745') if answer.is_correct else colors.HexColor('#dc3545')
                
                question_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#f8fafc')),
                    ('BACKGROUND', (1, 0), (1, -1), bg_color),
                    ('TEXTCOLOR', (0, 0), (-1, -1), colors.HexColor('#1e293b')),
                    ('ALIGN', (0, 0), (0, -1), 'RIGHT'),
                    ('ALIGN', (1, 0), (1, -1), 'LEFT'),
                    ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
                    ('FONTNAME', (1, 0), (1, -1), 'Helvetica'),
                    ('FONTSIZE', (0, 0), (-1, -1), 9),
                    ('GRID', (0, 0), (-1, -1), 1.5, border_color),
                    ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                    ('TOPPADDING', (0, 0), (-1, -1), 6),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
                    ('LEFTPADDING', (0, 0), (-1, -1), 8),
                    ('RIGHTPADDING', (0, 0), (-1, -1), 8),
                ]))
                
                elements.append(question_table)
                elements.append(Spacer(1, 0.1*inch))
            
            # Attempt timestamp
            timestamp_text = f"Best attempt recorded on: {quiz_data['attempted_at'].strftime('%B %d, %Y at %I:%M %p')}"
            elements.append(Paragraph(timestamp_text, ParagraphStyle('Timestamp', parent=normal_style, fontSize=8, textColor=colors.HexColor('#64748b'), alignment=TA_RIGHT)))
            
            # Add page break between quizzes (except for the last one)
            if idx < len(quiz_performance) - 1:
                elements.append(PageBreak())
    else:
        elements.append(Paragraph("No quiz attempts found for this student in this course.", normal_style))
    
    # Build PDF
    doc.build(elements)
    
    return response


@login_required(login_url='login')
@instructor_required
def instructor_finance(request):
    """Unified Finance dashboard - Revenue, Payouts, and Payout Requests"""
    
    # Get all payout requests for this instructor
    payout_requests = PayoutRequest.objects.filter(
        instructor=request.user
    ).order_by('-requested_at')
    
    # Calculate available balance (total revenue - already paid out)
    courses = Course.objects.filter(instructor=request.user)
    total_revenue = sum(course.total_revenue for course in courses)
    
    # Sum of all paid payouts
    paid_payouts = PayoutRequest.objects.filter(
        instructor=request.user,
        status='paid'
    ).aggregate(total=models.Sum('amount'))['total'] or 0
    
    # Sum of approved but not yet paid payouts
    approved_payouts = PayoutRequest.objects.filter(
        instructor=request.user,
        status='approved'
    ).aggregate(total=models.Sum('amount'))['total'] or 0
    
    available_balance = total_revenue - paid_payouts - approved_payouts
    
    # Count by status
    pending_count = payout_requests.filter(status='pending').count()
    approved_count = payout_requests.filter(status='approved').count()
    paid_count = payout_requests.filter(status='paid').count()
    rejected_count = payout_requests.filter(status='rejected').count()
    
    context = {
        'courses': courses,
        'payout_requests': payout_requests,
        'total_revenue': total_revenue,
        'paid_payouts': paid_payouts,
        'approved_payouts': approved_payouts,
        'available_balance': available_balance,
        'pending_count': pending_count,
        'approved_count': approved_count,
        'paid_count': paid_count,
        'rejected_count': rejected_count,
        'page_title': 'Finance',
    }
    return render(request, 'accounts/instructor/finance.html', context)


@login_required(login_url='login')
@instructor_required
@require_http_methods(["POST"])
def update_bank_details(request):
    """AJAX endpoint to update instructor bank details"""
    from django.http import JsonResponse
    from .forms import BankDetailsForm
    
    try:
        # Get the current user (instructor)
        user = request.user
        
        # Create form with POST data
        form = BankDetailsForm(request.POST)
        
        if not form.is_valid():
            # Return form errors
            errors = form.errors.as_json()
            return JsonResponse({
                'success': False,
                'error': 'Form validation failed.',
                'errors': form.errors
            }, status=400)
        
        # Get cleaned data
        bank_name = form.cleaned_data['bank_name']
        account_holder = form.cleaned_data['account_holder']
        account_number = form.cleaned_data['account_number']
        routing_number = form.cleaned_data['routing_number']
        
        # Update user bank details
        user.bank_name = bank_name
        user.bank_account_holder = account_holder
        user.bank_account_number = account_number
        user.bank_routing_number = routing_number
        user.bank_account_last_four = account_number[-4:]  # Store last 4 digits
        user.save()
        
        # Log the activity
        log_activity(
            user=request.user,
            action_type='updated',
            object_name='Bank Details',
            object_type='BankDetails',
            object_id=user.id,
            details=f'Instructor updated bank details for {bank_name}',
            request=request
        )
        
        return JsonResponse({
            'success': True,
            'message': 'Bank details updated successfully!',
            'bank_name': bank_name,
            'account_holder': account_holder,
            'account_last_four': account_number[-4:]
        })
    
    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f'Error updating bank details: {str(e)}', exc_info=True)
        
        return JsonResponse({
            'success': False,
            'error': f'An error occurred: {str(e)}'
        }, status=500)


def instructor_revenue(request):
    """Redirect to the new unified Finance page"""
    from django.shortcuts import redirect
    return redirect('instructor_finance')


@login_required(login_url='login')
@instructor_required
def instructor_reviews(request):
    """Reviews and feedback from students"""
    try:
        from courses.models import Review
        from django.db.models import Avg, Count
        
        # Get all reviews for courses belonging to the current instructor
        reviews = Review.objects.filter(
            course__instructor=request.user
        ).select_related('student', 'course', 'enrollment').order_by('-created_at')
        
        # Get review statistics
        review_stats = Review.objects.filter(
            course__instructor=request.user
        ).aggregate(
            total_reviews=Count('id'),
            average_rating=Avg('rating')
        )
        
        # Get rating distribution with percentages
        total_reviews = review_stats['total_reviews']
        rating_distribution = {}
        for i in range(1, 6):
            count = Review.objects.filter(
                course__instructor=request.user,
                rating=i
            ).count()
            percentage = (count * 100 / total_reviews) if total_reviews > 0 else 0
            rating_distribution[i] = {
                'count': count,
                'percentage': round(percentage, 1)
            }
        
        # Get courses with review counts
        from courses.models import Course
        courses_with_reviews = Course.objects.filter(
            instructor=request.user
        ).annotate(
            review_count_annotated=Count('reviews'),
            avg_rating_annotated=Avg('reviews__rating')
        ).order_by('-review_count_annotated')
        
        context = {
            'reviews': reviews,
            'review_stats': review_stats,
            'rating_distribution': rating_distribution,
            'courses_with_reviews': courses_with_reviews,
            'page_title': 'Reviews & Feedback',
        }
    except Exception as e:
        # Fallback if Review model doesn't exist yet (before migration)
        rating_distribution_fallback = {}
        for i in range(1, 6):
            rating_distribution_fallback[i] = {'count': 0, 'percentage': 0}
        
        context = {
            'reviews': [],
            'review_stats': {'total_reviews': 0, 'average_rating': None},
            'rating_distribution': rating_distribution_fallback,
            'courses_with_reviews': [],
            'page_title': 'Reviews & Feedback',
            'migration_needed': True,
        }
    
    return render(request, 'accounts/instructor/reviews.html', context)


# ============ ADMIN VIEWS ============

@login_required(login_url='login')
@admin_required
def admin_users(request):
    """Enhanced user management with search, filtering, and pagination"""
    from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
    
    search_query = request.GET.get('search', '').strip()
    role_filter = request.GET.get('role', 'all')
    page_number = request.GET.get('page', 1)
    
    # Start with all users
    users = CustomUser.objects.all()
    
    # Apply search filter (name or email)
    if search_query:
        users = users.filter(
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query) |
            Q(email__icontains=search_query) |
            Q(username__icontains=search_query)
        )
    
    # Apply role filter
    if role_filter == 'instructors':
        users = users.filter(role='instructor')
    elif role_filter == 'students':
        users = users.filter(role='student')
    # 'all' shows all users (no additional filter)
    
    users = users.order_by('-created_at')
    
    # Count users by role for tab badges (before pagination)
    total_users = CustomUser.objects.count()
    instructor_count = CustomUser.objects.filter(role='instructor').count()
    student_count = CustomUser.objects.filter(role='student').count()
    
    # Count filtered results
    filtered_count = users.count()
    
    # Implement pagination
    paginator = Paginator(users, 10)  # Show 10 users per page
    
    try:
        users_page = paginator.page(page_number)
    except PageNotAnInteger:
        # If page is not an integer, deliver first page
        users_page = paginator.page(1)
    except EmptyPage:
        # If page is out of range, deliver last page of results
        users_page = paginator.page(paginator.num_pages)
    
    # Build query parameters for pagination links
    query_params = {}
    if search_query:
        query_params['search'] = search_query
    if role_filter != 'all':
        query_params['role'] = role_filter
    
    context = {
        'users': users_page,
        'search_query': search_query,
        'role_filter': role_filter,
        'total_users': total_users,
        'instructor_count': instructor_count,
        'student_count': student_count,
        'filtered_count': filtered_count,
        'query_params': query_params,
        'page_title': 'User Management',
    }
    return render(request, 'accounts/admin/users.html', context)


@login_required(login_url='login')
@admin_required
def admin_verifications(request):
    """Professional instructor verification queue - pending approvals only"""
    # Get only pending instructors for approval
    pending_instructors = CustomUser.objects.filter(
        role='instructor',
        verification_status='pending'
    ).order_by('-created_at')
    
    # Count statistics for dashboard
    total_pending = pending_instructors.count()
    total_verified = CustomUser.objects.filter(
        role='instructor',
        verification_status='verified'
    ).count()
    total_action_required = CustomUser.objects.filter(
        role='instructor',
        verification_status='action_required'
    ).count()
    
    context = {
        'pending_instructors': pending_instructors,
        'total_pending': total_pending,
        'total_verified': total_verified,
        'total_action_required': total_action_required,
        'page_title': 'Instructor Verifications',
    }
    return render(request, 'accounts/admin/verifications.html', context)


@login_required(login_url='login')
@admin_required
def admin_moderation(request):
    """Content moderation - flag or remove courses"""
    from django.core.paginator import Paginator
    from django.db.models import Q, Count
    from django.db import connection
    
    # Check if ModerationFlag table exists
    table_names = connection.introspection.table_names()
    moderation_table_exists = 'courses_moderationflag' in table_names
    
    # 1. Capture Filter Inputs from request.GET
    search_query = request.GET.get('search', '').strip()
    status_filter = request.GET.get('status', '').strip()
    sort_by = request.GET.get('sort', 'newest_first').strip()  # Default to newest first
    
    # Start with all courses
    if moderation_table_exists:
        try:
            from courses.models import ModerationFlag
            courses = Course.objects.select_related('instructor', 'category').annotate(
                flag_count=Count('moderation_flags', filter=models.Q(moderation_flags__is_resolved=False))
            ).all()
        except Exception:
            # Fallback if there's still an issue
            courses = Course.objects.select_related('instructor', 'category').all()
    else:
        courses = Course.objects.select_related('instructor', 'category').all()
    
    # 2. Implement Filtering Logic
    
    # Search Filter: title__icontains OR instructor__username__icontains
    if search_query:
        courses = courses.filter(
            Q(title__icontains=search_query) |
            Q(instructor__username__icontains=search_query)
        )
    
    # Status Filter: Map dropdown values to database status
    if status_filter:
        status_mapping = {
            'Published': 'published',
            'Draft': 'draft', 
            'Pending Review': 'pending_review',
            'Hidden (Moderated)': 'hidden',
            'Flagged for Review': 'flagged',
            'Archived': 'archived'
        }
        
        # Map the display name to database value
        db_status = status_mapping.get(status_filter, status_filter.lower())
        courses = courses.filter(status=db_status)
    
    # 3. Sorting Logic
    if sort_by == 'newest_first':
        courses = courses.order_by('-created_at')
    elif sort_by == 'title_az':
        courses = courses.order_by('title')
    elif sort_by == 'most_flagged' and moderation_table_exists:
        courses = courses.annotate(
            flag_count_sort=Count('moderation_flags', filter=models.Q(moderation_flags__is_resolved=False))
        ).order_by('-flag_count_sort')
    elif sort_by == 'instructor_az':
        courses = courses.order_by('instructor__username')
    elif sort_by == 'oldest_first':
        courses = courses.order_by('created_at')
    elif sort_by == 'title_za':
        courses = courses.order_by('-title')
    else:
        # Default fallback
        courses = courses.order_by('-created_at')
    
    # Pagination - 5 courses per page (for testing)
    paginator = Paginator(courses, 5)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Get recent moderation flags (if table exists)
    recent_flags = []
    
    if moderation_table_exists:
        try:
            from courses.models import ModerationFlag
            recent_flags = ModerationFlag.objects.select_related(
                'course', 'moderator'
            ).order_by('-created_at')[:5]  # Reduced to 5 for compact display
            
        except Exception:
            pass
    
    # Statistics with CORRECTED logic
    total_courses = Course.objects.count()
    
    # Hidden: Count ONLY courses where status == 'hidden'
    hidden_courses = Course.objects.filter(status='hidden').count()
    
    # Flagged: Count ONLY courses where status != 'hidden' AND flag_count > 0
    # This prevents double-counting (hidden courses won't be counted as flagged)
    if moderation_table_exists:
        try:
            from courses.models import ModerationFlag
            # Count courses that are NOT hidden AND have unresolved flags
            flagged_courses = Course.objects.exclude(
                status='hidden'
            ).annotate(
                flag_count=Count('moderation_flags', filter=models.Q(moderation_flags__is_resolved=False))
            ).filter(flag_count__gt=0).count()
        except Exception:
            flagged_courses = 0
    else:
        flagged_courses = 0
    
    # Pending: Count courses with pending_review status
    pending_review = Course.objects.filter(status='pending_review').count()
    
    # Get flag reasons (define here if ModerationFlag doesn't exist yet)
    if moderation_table_exists:
        try:
            from courses.models import ModerationFlag
            flag_reasons = ModerationFlag.FLAG_REASONS
        except Exception:
            flag_reasons = [
                ('low_quality', 'Low Quality Content'),
                ('inappropriate', 'Inappropriate Content'),
                ('spam', 'Spam or Misleading'),
                ('copyright', 'Copyright Violation'),
                ('offensive', 'Offensive Language'),
                ('other', 'Other'),
            ]
    else:
        flag_reasons = [
            ('low_quality', 'Low Quality Content'),
            ('inappropriate', 'Inappropriate Content'),
            ('spam', 'Spam or Misleading'),
            ('copyright', 'Copyright Violation'),
            ('offensive', 'Offensive Language'),
            ('other', 'Other'),
        ]
    
    # Sort options for dropdown (matching the requested format)
    sort_options = [
        ('newest_first', 'Newest First'),
        ('title_az', 'Title A-Z'),
        ('instructor_az', 'Instructor A-Z'),
        ('oldest_first', 'Oldest First'),
        ('title_za', 'Title Z-A'),
    ]
    
    if moderation_table_exists:
        sort_options.append(('most_flagged', 'Most Flagged'))
    
    # Status options for dropdown (using display names)
    status_options = [
        ('Published', 'Published'),
        ('Draft', 'Draft'),
        ('Pending Review', 'Pending Review'),
        ('Hidden (Moderated)', 'Hidden (Moderated)'),
        ('Flagged for Review', 'Flagged for Review'),
        ('Archived', 'Archived'),
    ]
    
    context = {
        'courses': page_obj,
        'recent_flags': recent_flags,
        'total_courses': total_courses,
        'flagged_courses': flagged_courses,
        'hidden_courses': hidden_courses,
        'pending_review': pending_review,
        'current_status_filter': status_filter,  # Keep the display name for template
        'current_search': search_query,
        'current_sort': sort_by,
        'status_options': status_options,  # Use custom status options
        'sort_options': sort_options,
        'flag_reasons': flag_reasons,
        'page_title': 'Content Moderation',
        'moderation_table_exists': moderation_table_exists,
    }
    return render(request, 'accounts/admin/moderation.html', context)


@login_required(login_url='login')
@admin_required
@login_required(login_url='login')
@admin_required
@require_http_methods(["POST"])
def flag_course(request, course_id):
    """Flag a course for moderation with comprehensive tracking and notifications"""
    try:
        from courses.models import ModerationFlag
    except ImportError:
        messages.error(request, 'Moderation features are not available. Please run database migrations.')
        return redirect('admin_moderation')
    
    course = get_object_or_404(Course, id=course_id)
    reason = request.POST.get('reason', 'other')
    notes = request.POST.get('notes', '').strip()
    
    try:
        # 1. Flag the course (sets status to 'flagged')
        flag = course.flag_for_review(request.user, reason, notes)
        
        if not flag:
            # Fallback: create flag manually if course method failed
            flag = ModerationFlag.objects.create(
                course=course,
                moderator=request.user,
                reason=reason,
                action_type='flagged',
                notes=notes
            )
        
        # 2. Log the moderation action in Audit Logs
        log_moderation_action(
            request.user, 
            course, 
            'flagged', 
            flag.get_reason_display(), 
            request
        )
        
        # 3. Create instructor notification
        create_instructor_notification(
            instructor=course.instructor,
            course=course,
            flag=flag,
            admin_user=request.user
        )
        
        # 4. Success message with flag details
        messages.warning(
            request, 
            f'Course "{course.title}" has been flagged for review. '
            f'Reason: {flag.get_reason_display()}. '
            f'The instructor has been notified and the course remains visible to students.'
        )
        
    except Exception as e:
        messages.error(request, f'Error flagging course: {str(e)}')
    
    return redirect('admin_moderation')


@login_required(login_url='login')
@admin_required
@require_http_methods(["POST"])
def resolve_course_flags(request, course_id):
    """Resolve all flags for a course - delete ALL flags and set status to published"""
    try:
        from courses.models import ModerationFlag
    except ImportError:
        messages.error(request, 'Moderation features are not available. Please run database migrations.')
        return redirect('admin_moderation')
    
    course = get_object_or_404(Course, id=course_id)
    
    try:
        # Get ALL flags for this course (resolved and unresolved)
        all_flags = ModerationFlag.objects.filter(course=course)
        total_flag_count = all_flags.count()
        
        # Get unresolved flags for counting
        unresolved_flags = all_flags.filter(is_resolved=False)
        unresolved_count = unresolved_flags.count()
        
        # Store original status for logging
        original_status = course.status
        
        # 1. DELETE ALL RECORDS in ModerationFlag table for this course
        if total_flag_count > 0:
            deleted_count = all_flags.delete()[0]  # Delete ALL flags (resolved and unresolved)
        else:
            deleted_count = 0
        
        # 2. EXPLICITLY SET course.status = 'published'
        course.status = 'published'
        
        # 3. FORCE SAVE at the very end
        course.save()
        
        # 4. Log the resolution action
        log_moderation_action(
            request.user, 
            course, 
            'resolved', 
            f'RESOLVED: Deleted ALL {deleted_count} flags and set status to published', 
            request
        )
        
        # 5. Clear instructor notifications for this course
        try:
            from .models import InstructorNotification
            InstructorNotification.objects.filter(
                instructor=course.instructor,
                course=course,
                is_read=False
            ).update(is_read=True)
        except Exception:
            pass
        
        # 6. Return JSON for AJAX or redirect for form submission
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': True,
                'message': f'All flags resolved for "{course.title}"',
                'status': 'published',
                'flag_count': 0
            })
        
        messages.success(
            request, 
            f'✅ RESOLVED: Deleted ALL {deleted_count} flag records for course "{course.title}". '
            f'Status changed from "{original_status}" to "published". '
            f'Course is now clean and approved.'
        )
        
    except Exception as e:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'success': False, 'message': f'Error resolving flags: {str(e)}'})
        messages.error(request, f'❌ Error resolving flags: {str(e)}')
    
    return redirect('admin_moderation')


@login_required(login_url='login')
@admin_required
@require_http_methods(["POST"])
def hide_course(request, course_id):
    """Hide a course from students (block/hide feature)"""
    try:
        from courses.models import ModerationFlag
    except ImportError:
        messages.error(request, 'Moderation features are not available. Please run database migrations.')
        return redirect('admin_moderation')
    
    course = get_object_or_404(Course, id=course_id)
    reason = request.POST.get('reason', 'other')
    notes = request.POST.get('notes', '').strip()
    
    if not notes:
        messages.error(request, 'Notes are required when hiding a course.')
        return redirect('admin_moderation')
    
    try:
        # 1. Hide the course (sets status to 'hidden')
        flag = course.hide_from_students(request.user, reason, notes)
        
        if not flag:
            # Fallback: create flag manually if course method failed
            flag = ModerationFlag.objects.create(
                course=course,
                moderator=request.user,
                reason=reason,
                action_type='hidden',
                notes=notes
            )
        
        # 2. Log the moderation action in Audit Logs
        log_moderation_action(
            request.user, 
            course, 
            'hidden', 
            flag.get_reason_display(), 
            request
        )
        
        # 3. Create instructor notification
        create_instructor_notification(
            instructor=course.instructor,
            course=course,
            flag=flag,
            admin_user=request.user
        )
        
        # 4. Success message with hide details
        messages.error(
            request, 
            f'Course "{course.title}" has been hidden from students. '
            f'Reason: {flag.get_reason_display()}. '
            f'The instructor has been notified and existing students can still access the course.'
        )
        
    except Exception as e:
        messages.error(request, f'Error hiding course: {str(e)}')
    
    return redirect('admin_moderation')


@login_required(login_url='login')
@admin_required
@require_http_methods(["POST"])
def bulk_toggle_flags(request):
    """Bulk toggle flags - flag unflagged courses and resolve flagged courses"""
    course_ids = request.POST.getlist('course_ids')
    if not course_ids:
        messages.error(request, 'No courses selected for flag toggle.')
        return redirect('admin_moderation')
    
    try:
        from courses.models import ModerationFlag
        flagged_count = 0
        resolved_count = 0
        
        for course_id in course_ids:
            try:
                course = Course.objects.get(id=course_id)
                
                # Check current flag status
                current_flags = ModerationFlag.objects.filter(
                    course=course, 
                    is_resolved=False
                ).count()
                
                if current_flags > 0:
                    # Course is flagged - resolve it
                    flags_resolved = course.resolve_flags(moderator=request.user)
                    if flags_resolved > 0:
                        log_moderation_action(
                            request.user, course, 'resolved', 
                            f'Bulk Toggle - Resolved {flags_resolved} flags', request
                        )
                        resolved_count += 1
                else:
                    # Course is not flagged - flag it
                    flag = course.flag_for_review(
                        moderator=request.user,
                        reason='bulk_toggle',
                        notes='Bulk toggle action by administrator'
                    )
                    if flag:
                        log_moderation_action(
                            request.user, course, 'flagged', 'Bulk Toggle', request
                        )
                        create_instructor_notification(
                            instructor=course.instructor,
                            course=course,
                            flag=flag,
                            admin_user=request.user
                        )
                        flagged_count += 1
                    
            except Course.DoesNotExist:
                continue
        
        # Success message
        if flagged_count > 0 and resolved_count > 0:
            messages.success(
                request, 
                f'Bulk toggle completed: Flagged {flagged_count} course{"s" if flagged_count != 1 else ""}, '
                f'resolved {resolved_count} course{"s" if resolved_count != 1 else ""}.'
            )
        elif flagged_count > 0:
            messages.warning(
                request, 
                f'Flagged {flagged_count} course{"s" if flagged_count != 1 else ""} for review.'
            )
        elif resolved_count > 0:
            messages.success(
                request, 
                f'Resolved flags for {resolved_count} course{"s" if resolved_count != 1 else ""}.'
            )
        else:
            messages.info(request, 'No changes were made.')
        
    except Exception as e:
        messages.error(request, f'Error during bulk flag toggle: {str(e)}')
    
    return redirect('admin_moderation')


@login_required(login_url='login')
@admin_required
@require_http_methods(["POST"])
def bulk_resolve_courses(request):
    """Bulk resolve flags for multiple courses by deleting ALL flags and setting status to published"""
    course_ids = request.POST.getlist('course_ids')
    if not course_ids:
        messages.error(request, 'No courses selected for flag resolution.')
        return redirect('admin_moderation')
    
    try:
        from courses.models import ModerationFlag
        resolved_count = 0
        total_flags_deleted = 0
        
        for course_id in course_ids:
            try:
                course = Course.objects.get(id=course_id)
                
                # Get ALL flags for this course
                all_flags = ModerationFlag.objects.filter(course=course)
                flag_count = all_flags.count()
                
                if flag_count > 0:
                    # Delete ALL flags for this course
                    deleted_count = all_flags.delete()[0]
                    
                    # Set status to published
                    course.status = 'published'
                    course.save()
                    
                    # Log the action
                    log_moderation_action(
                        request.user, course, 'resolved', 
                        f'Bulk Resolution - Deleted ALL {deleted_count} flags and set status to published', request
                    )
                    
                    # Clear instructor notifications
                    try:
                        from .models import InstructorNotification
                        InstructorNotification.objects.filter(
                            instructor=course.instructor,
                            course=course,
                            is_read=False
                        ).update(is_read=True)
                    except Exception:
                        pass
                    
                    resolved_count += 1
                    total_flags_deleted += deleted_count
                else:
                    # Even if no flags, ensure status is published
                    if course.status != 'published':
                        course.status = 'published'
                        course.save()
                        resolved_count += 1
                    
            except Course.DoesNotExist:
                continue
        
        if resolved_count > 0:
            messages.success(
                request, 
                f'Successfully resolved {resolved_count} course{"s" if resolved_count != 1 else ""}. '
                f'Total flags deleted: {total_flags_deleted}. All courses set to "published" status.'
            )
        else:
            messages.info(
                request,
                'No courses needed resolution.'
            )
        
    except Exception as e:
        messages.error(request, f'Error during bulk flag resolution: {str(e)}')
    
    return redirect('admin_moderation')


@login_required(login_url='login')
@admin_required
@require_http_methods(["POST"])
def bulk_flag_courses(request):
    """Bulk flag multiple courses"""
    course_ids = request.POST.getlist('course_ids')
    if not course_ids:
        messages.error(request, 'No courses selected for flagging.')
        return redirect('admin_moderation')
    
    try:
        from courses.models import ModerationFlag
        flagged_count = 0
        
        for course_id in course_ids:
            try:
                course = Course.objects.get(id=course_id)
                flag = course.flag_for_review(
                    moderator=request.user,
                    reason='bulk_action',
                    notes='Bulk flagged by administrator'
                )
                
                if flag:
                    # Log the action
                    log_moderation_action(
                        request.user, course, 'flagged', 'Bulk Action', request
                    )
                    
                    # Create notification
                    create_instructor_notification(
                        instructor=course.instructor,
                        course=course,
                        flag=flag,
                        admin_user=request.user
                    )
                    flagged_count += 1
                    
            except Course.DoesNotExist:
                continue
        
        messages.success(
            request, 
            f'Successfully flagged {flagged_count} course{"s" if flagged_count != 1 else ""} for review.'
        )
        
    except Exception as e:
        messages.error(request, f'Error during bulk flagging: {str(e)}')
    
    return redirect('admin_moderation')


@login_required(login_url='login')
@admin_required
@require_http_methods(["POST"])
def bulk_hide_courses(request):
    """Bulk hide multiple courses"""
    course_ids = request.POST.getlist('course_ids')
    if not course_ids:
        messages.error(request, 'No courses selected for hiding.')
        return redirect('admin_moderation')
    
    try:
        from courses.models import ModerationFlag
        hidden_count = 0
        
        for course_id in course_ids:
            try:
                course = Course.objects.get(id=course_id)
                flag = course.hide_from_students(
                    moderator=request.user,
                    reason='bulk_action',
                    notes='Bulk hidden by administrator'
                )
                
                if flag:
                    # Log the action
                    log_moderation_action(
                        request.user, course, 'hidden', 'Bulk Action', request
                    )
                    
                    # Create notification
                    create_instructor_notification(
                        instructor=course.instructor,
                        course=course,
                        flag=flag,
                        admin_user=request.user
                    )
                    hidden_count += 1
                    
            except Course.DoesNotExist:
                continue
        
        messages.warning(
            request, 
            f'Successfully hidden {hidden_count} course{"s" if hidden_count != 1 else ""} from students.'
        )
        
    except Exception as e:
        messages.error(request, f'Error during bulk hiding: {str(e)}')
    
    return redirect('admin_moderation')


@login_required(login_url='login')
@admin_required
@require_http_methods(["POST"])
def bulk_delete_courses(request):
    """Bulk delete multiple courses"""
    course_ids = request.POST.getlist('course_ids')
    if not course_ids:
        messages.error(request, 'No courses selected for deletion.')
        return redirect('admin_moderation')
    
    try:
        deleted_count = 0
        course_titles = []
        
        for course_id in course_ids:
            try:
                course = Course.objects.get(id=course_id)
                course_titles.append(course.title)
                
                # Log the deletion before deleting
                log_moderation_action(
                    request.user, course, 'deleted', 'Bulk Deletion', request
                )
                
                course.delete()
                deleted_count += 1
                
            except Course.DoesNotExist:
                continue
        
        messages.error(
            request, 
            f'Permanently deleted {deleted_count} course{"s" if deleted_count != 1 else ""}. '
            f'This action cannot be undone.'
        )
        
    except Exception as e:
        messages.error(request, f'Error during bulk deletion: {str(e)}')
    
    return redirect('admin_moderation')


@login_required(login_url='login')
@admin_required
@require_http_methods(["GET"])
def course_flag_history(request, course_id):
    """Get flag history for a course (AJAX endpoint)"""
    try:
        course = get_object_or_404(Course, id=course_id)
        
        # Check if moderation table exists
        from django.db import connection
        table_names = connection.introspection.table_names()
        
        if 'courses_moderationflag' not in table_names:
            return JsonResponse({
                'success': False,
                'error': 'Moderation features not available'
            })
        
        from courses.models import ModerationFlag
        flags = ModerationFlag.objects.filter(
            course=course
        ).select_related('moderator').order_by('-created_at')
        
        flag_data = []
        for flag in flags:
            flag_data.append({
                'action_type': flag.action_type,
                'action_type_display': flag.get_action_type_display(),
                'reason': flag.reason,
                'reason_display': flag.get_reason_display(),
                'notes': flag.notes,
                'moderator_name': flag.moderator.get_full_name() or flag.moderator.username,
                'created_at': flag.created_at.strftime('%B %d, %Y at %I:%M %p'),
                'is_resolved': flag.is_resolved,
            })
        
        return JsonResponse({
            'success': True,
            'flags': flag_data
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        })
    """Hide a course from students (block/hide feature)"""
    try:
        from courses.models import ModerationFlag
    except ImportError:
        messages.error(request, 'Moderation features are not available. Please run database migrations.')
        return redirect('admin_moderation')
    
    course = get_object_or_404(Course, id=course_id)
    reason = request.POST.get('reason', 'other')
    notes = request.POST.get('notes', '').strip()
    
    try:
        # 1. Hide the course (sets status to 'hidden')
        old_status = course.status
        flag = course.hide_from_students(request.user, reason, notes or f'Course hidden from students (was {old_status})')
        
        if not flag:
            # Fallback: create flag manually if course method failed
            flag = ModerationFlag.objects.create(
                course=course,
                moderator=request.user,
                reason=reason,
                action_type='hidden',
                notes=notes or f'Course hidden from students (was {old_status})'
            )
        
        # 2. Log the moderation action
        log_moderation_action(
            request.user, 
            course, 
            'hidden', 
            flag.get_reason_display(), 
            request
        )
        
        # 3. Create instructor notification
        create_instructor_notification(
            instructor=course.instructor,
            course=course,
            flag=flag,
            admin_user=request.user
        )
        
        messages.error(request, f'Course "{course.title}" has been hidden from students. New enrollments are blocked, but existing students retain access.')
    except Exception as e:
        messages.error(request, f'Error hiding course: {str(e)}')
    
    return redirect('admin_moderation')


@login_required(login_url='login')
@admin_required
@require_http_methods(["POST"])
def unhide_course(request, course_id):
    """Unhide a course (restore visibility)"""
    course = get_object_or_404(Course, id=course_id)
    
    try:
        # Restore course using the new method
        course.resolve_flags(request.user)
        
        # Log the moderation action
        log_moderation_action(
            request.user, 
            course, 
            'resolved', 
            'Course unhidden and restored', 
            request
        )
        
        messages.success(request, f'Course "{course.title}" has been restored and is now visible to students.')
    except Exception as e:
        messages.error(request, f'Error restoring course: {str(e)}')
    
    return redirect('admin_moderation')


@login_required(login_url='login')
@admin_required
@require_http_methods(["POST"])
def delete_course_admin(request, course_id):
    """Delete a course (admin action)"""
    course = get_object_or_404(Course, id=course_id)
    course_title = course.title
    
    try:
        # Log the deletion before actually deleting
        log_moderation_action(
            request.user, 
            course, 
            'deleted', 
            'Course permanently deleted by admin', 
            request
        )
        
        # Delete the course
        course.delete()
        
        messages.error(request, f'Course "{course_title}" has been permanently deleted.')
    except Exception as e:
        if 'courses_moderationflag' in str(e):
            # Handle missing ModerationFlag table
            try:
                # Try to delete without cascade by using raw SQL
                from django.db import connection
                with connection.cursor() as cursor:
                    cursor.execute("DELETE FROM courses_course WHERE id = %s", [course_id])
                
                messages.error(request, f'Course "{course_title}" has been permanently deleted.')
            except Exception as inner_e:
                messages.error(request, f'Error deleting course: {str(inner_e)}')
        else:
            messages.error(request, f'Error deleting course: {str(e)}')
    
    return redirect('admin_moderation')


@login_required(login_url='login')
@admin_required
def admin_course_approvals(request):
    """
    Professional Course Approval System - Admin reviews pending courses
    Shows only courses with status='pending'
    """
    from django.core.paginator import Paginator
    
    # Get only pending courses
    pending_courses = Course.objects.filter(
        status='pending'
    ).select_related('instructor', 'category').order_by('-updated_at')
    
    # Pagination
    paginator = Paginator(pending_courses, 10)  # 10 courses per page
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)
    
    # Get statistics
    total_pending = pending_courses.count()
    total_published = Course.objects.filter(status='published').count()
    total_rejected = Course.objects.filter(status='rejected').count()
    
    context = {
        'page_obj': page_obj,
        'pending_courses': page_obj,
        'total_pending': total_pending,
        'total_published': total_published,
        'total_rejected': total_rejected,
    }
    
    return render(request, 'accounts/admin/course_approvals.html', context)


@login_required(login_url='login')
@admin_required
@require_http_methods(["POST"])
def approve_course(request, course_id):
    """
    Approve a pending course - sets status to 'published'
    """
    course = get_object_or_404(Course, id=course_id, status='pending')
    
    # Update course status
    course.status = 'published'
    course.reviewed_by = request.user
    course.reviewed_at = timezone.now()
    course.rejection_reason = None  # Clear any previous rejection reason
    course.save()
    
    # Log the approval
    log_moderation_action(
        request.user,
        course,
        'approved',
        f'Course approved and published by {request.user.get_full_name()}',
        request
    )
    
    # Create notification for instructor
    from accounts.models import InstructorNotification
    InstructorNotification.objects.create(
        instructor=course.instructor,
        course=course,
        notification_type='course_approved',
        title='Course Approved!',
        message=f'Your course "{course.title}" has been approved and is now published.',
        is_read=False
    )
    
    messages.success(request, f'Course "{course.title}" has been approved and published!')
    return redirect('admin_course_approvals')


@login_required(login_url='login')
@admin_required
@require_http_methods(["POST"])
def reject_course(request, course_id):
    """
    Reject a pending course - sets status to 'rejected' with reason
    """
    course = get_object_or_404(Course, id=course_id, status='pending')
    rejection_reason = request.POST.get('rejection_reason', '').strip()
    
    if not rejection_reason:
        messages.error(request, 'Please provide a reason for rejection.')
        return redirect('admin_course_approvals')
    
    # Update course status
    course.status = 'rejected'
    course.rejection_reason = rejection_reason
    course.reviewed_by = request.user
    course.reviewed_at = timezone.now()
    course.save()
    
    # Log the rejection
    log_moderation_action(
        request.user,
        course,
        'rejected',
        f'Course rejected by {request.user.get_full_name()}: {rejection_reason}',
        request
    )
    
    # Create notification for instructor
    from accounts.models import InstructorNotification
    InstructorNotification.objects.create(
        instructor=course.instructor,
        course=course,
        notification_type='course_rejected',
        title='Course Rejected',
        message=f'Your course "{course.title}" has been rejected. Reason: {rejection_reason}',
        is_read=False
    )
    
    messages.warning(request, f'Course "{course.title}" has been rejected.')
    return redirect('admin_course_approvals')


@login_required(login_url='login')
@admin_required
def admin_audit_logs(request):
    """System audit logs with filtering and pagination"""
    from django.core.paginator import Paginator
    from django.db.models import Q
    from .models import AuditLog
    
    # Get filter parameters and clean them
    user_filter = request.GET.get('user', '').strip()
    action_filter = request.GET.get('action', '').strip()
    search_query = request.GET.get('search', '').strip()
    
    # Start with all logs ordered by timestamp (newest first)
    logs = AuditLog.objects.select_related('user').order_by('-timestamp')
    
    # Apply User Filter
    if user_filter and user_filter.isdigit():
        logs = logs.filter(user_id=int(user_filter))
    
    # Apply Action Filter
    if action_filter:
        # Validate that the action_filter is a valid choice
        valid_actions = [choice[0] for choice in AuditLog.ACTION_TYPES]
        if action_filter in valid_actions:
            logs = logs.filter(action_type=action_filter)
    
    # Apply Search Filter
    if search_query:
        logs = logs.filter(
            Q(object_name__icontains=search_query) |
            Q(details__icontains=search_query) |
            Q(user__username__icontains=search_query) |
            Q(user__first_name__icontains=search_query) |
            Q(user__last_name__icontains=search_query) |
            Q(ip_address__icontains=search_query)
        )
    
    # Get total count before pagination
    total_filtered_logs = logs.count()
    
    # Pagination - 10 logs per page for professional display
    paginator = Paginator(logs, 10)
    page_number = request.GET.get('page', 1)
    
    try:
        page_obj = paginator.page(page_number)
    except:
        # If page is out of range, deliver first page
        page_obj = paginator.page(1)
    
    # Get unique users who have audit logs (for dropdown)
    users_with_logs = CustomUser.objects.filter(
        id__in=AuditLog.objects.values_list('user_id', flat=True).distinct()
    ).exclude(id__isnull=True).order_by('first_name', 'last_name', 'username')
    
    # Get all action types for dropdown
    action_types = AuditLog.ACTION_TYPES
    
    # Convert user_filter to int for template comparison
    current_user_filter_int = None
    selected_user_name = None
    if user_filter and user_filter.isdigit():
        current_user_filter_int = int(user_filter)
        # Get the selected user's name for display
        try:
            selected_user = CustomUser.objects.get(id=current_user_filter_int)
            selected_user_name = selected_user.get_full_name() or selected_user.username
        except CustomUser.DoesNotExist:
            selected_user_name = "Unknown User"
    
    # Get human-readable action name for display
    selected_action_name = None
    if action_filter:
        action_dict = dict(AuditLog.ACTION_TYPES)
        selected_action_name = action_dict.get(action_filter, action_filter.title())
    
    context = {
        'page_title': 'Audit Logs',
        'logs': page_obj,
        'users_with_logs': users_with_logs,
        'action_types': action_types,
        'current_user_filter': user_filter,
        'current_user_filter_int': current_user_filter_int,
        'selected_user_name': selected_user_name,
        'current_action_filter': action_filter,
        'selected_action_name': selected_action_name,
        'current_search': search_query,
        'total_logs': AuditLog.objects.count(),  # Total logs in system
        'filtered_logs_count': total_filtered_logs,  # Filtered results count
    }
    return render(request, 'accounts/admin/audit_logs.html', context)


@login_required(login_url='login')
@admin_required
def export_audit_logs_csv(request):
    """Export audit logs as CSV file"""
    import csv
    from django.http import HttpResponse
    from django.db.models import Q
    
    # Get filter parameters (same as admin_audit_logs)
    user_filter = request.GET.get('user', '').strip()
    action_filter = request.GET.get('action', '').strip()
    search_query = request.GET.get('search', '').strip()
    
    # Start with all logs
    logs = AuditLog.objects.select_related('user').order_by('-timestamp')
    
    # Apply User Filter
    if user_filter and user_filter.isdigit():
        logs = logs.filter(user_id=int(user_filter))
    
    # Apply Action Filter
    if action_filter:
        valid_actions = [choice[0] for choice in AuditLog.ACTION_TYPES]
        if action_filter in valid_actions:
            logs = logs.filter(action_type=action_filter)
    
    # Apply Search Filter
    if search_query:
        logs = logs.filter(
            Q(object_name__icontains=search_query) |
            Q(details__icontains=search_query) |
            Q(user__username__icontains=search_query) |
            Q(user__first_name__icontains=search_query) |
            Q(user__last_name__icontains=search_query) |
            Q(ip_address__icontains=search_query)
        )
    
    # Create CSV response
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="audit_logs.csv"'
    
    writer = csv.writer(response)
    
    # Write header row
    writer.writerow([
        'Timestamp',
        'User',
        'User Role',
        'Action Type',
        'Object Name',
        'Object Type',
        'Object ID',
        'Details',
        'IP Address',
        'User Agent'
    ])
    
    # Write data rows
    for log in logs:
        writer.writerow([
            log.timestamp.strftime('%Y-%m-%d %H:%M:%S'),
            log.user.get_full_name() or log.user.username if log.user else 'System',
            log.user.get_role_display() if log.user else 'N/A',
            log.get_action_type_display(),
            log.object_name,
            log.object_type or '',
            log.object_id or '',
            log.details or '',
            log.ip_address or '',
            log.user_agent or ''
        ])
    
    return response


@login_required(login_url='login')
@admin_required
@require_http_methods(["POST"])
def delete_audit_log(request, log_id):
    """
    Delete a single audit log entry PERMANENTLY from database (superuser only)
    Does NOT create a new audit log entry for the deletion
    """
    # Additional security: Only superusers can delete logs
    if not request.user.is_superuser:
        return JsonResponse({
            'status': 'error',
            'success': False,
            'error': 'Only superusers can delete audit logs.'
        }, status=403)
    
    try:
        # Get the log object
        log = get_object_or_404(AuditLog, id=log_id)
        log_description = f"{log.get_action_type_display()} - {log.object_name}"
        
        # CRITICAL: Delete from database PERMANENTLY
        # DO NOT log this deletion to avoid creating new audit log entries
        log.delete()
        
        # Verify deletion (optional but good for debugging)
        try:
            AuditLog.objects.get(id=log_id)
            # If we get here, deletion failed
            return JsonResponse({
                'status': 'error',
                'success': False,
                'error': 'Failed to delete log from database.'
            }, status=500)
        except AuditLog.DoesNotExist:
            # Good! Log was deleted
            pass
        
        # NOTE: We do NOT call log_activity() here to avoid creating a new audit log
        # This prevents the "Deleted" entry from appearing in the database
        
        return JsonResponse({
            'status': 'success',
            'success': True,
            'message': f'Audit log #{log_id} deleted permanently. No new audit log created.'
        })
    except AuditLog.DoesNotExist:
        return JsonResponse({
            'status': 'error',
            'success': False,
            'error': f'Audit log #{log_id} not found in database.'
        }, status=404)
    except Exception as e:
        return JsonResponse({
            'status': 'error',
            'success': False,
            'error': f'Database error: {str(e)}'
        }, status=500)


@login_required(login_url='login')
@admin_required
@require_http_methods(["POST"])
def clear_all_audit_logs(request):
    """
    Delete all audit log entries (superuser only)
    Does NOT create a new audit log entry for the deletion
    """
    # Additional security: Only superusers can clear all logs
    if not request.user.is_superuser:
        return JsonResponse({
            'status': 'error',
            'success': False,
            'error': 'Only superusers can clear all audit logs.'
        }, status=403)
    
    try:
        # Count logs before deletion
        total_logs = AuditLog.objects.count()
        
        # Delete all logs - DO NOT create new audit log entry
        AuditLog.objects.all().delete()
        
        # NOTE: We do NOT call log_activity() here to avoid creating a new audit log
        # This ensures the audit log table is completely empty after clearing
        
        return JsonResponse({
            'status': 'success',
            'success': True,
            'message': f'Successfully cleared {total_logs} audit log(s). No new audit log created.'
        })
    except Exception as e:
        return JsonResponse({
            'status': 'error',
            'success': False,
            'error': str(e)
        }, status=500)


# ============ VIEW AS MODE (ADMIN TESTING) ============

@login_required(login_url='login')
@require_http_methods(["POST"])
def view_as_student(request):
    """
    Enable 'View As Student' mode for superusers/staff.
    Allows admins to test the student UI without logging out.
    """
    if not (request.user.is_superuser or request.user.is_staff):
        messages.error(request, 'Only administrators can use View As mode.')
        return redirect('home')
    
    # Set session variable to enable 'View As Student' mode
    request.session['view_as_role'] = 'student'
    messages.success(request, '👁️ Viewing as Student - You can now test the student UI')
    
    return redirect('student_dashboard')


@login_required(login_url='login')
@require_http_methods(["POST"])
def view_as_instructor(request):
    """
    Enable 'View As Instructor' mode for superusers/staff.
    Allows admins to test the instructor UI without logging out.
    """
    if not (request.user.is_superuser or request.user.is_staff):
        messages.error(request, 'Only administrators can use View As mode.')
        return redirect('home')
    
    # Set session variable to enable 'View As Instructor' mode
    request.session['view_as_role'] = 'instructor'
    messages.success(request, '👁️ Viewing as Instructor - You can now test the instructor UI')
    
    return redirect('instructor_dashboard')


@login_required(login_url='login')
@require_http_methods(["POST"])
def exit_view_as(request):
    """
    Exit 'View As' mode and return to normal admin view.
    """
    if not (request.user.is_superuser or request.user.is_staff):
        messages.error(request, 'Only administrators can use View As mode.')
        return redirect('home')
    
    # Clear session variable
    if 'view_as_role' in request.session:
        del request.session['view_as_role']
    
    messages.success(request, '✅ Exited View As mode - Back to Admin view')
    
    return redirect('admin_portal')


# ============ WISHLIST VIEWS ============

@login_required(login_url='login')
@student_required
@require_http_methods(["POST"])
def toggle_wishlist(request, course_id):
    """Toggle course in wishlist (add if not present, remove if present) via AJAX"""
    from courses.models import Course, Wishlist, Enrollment
    from django.http import JsonResponse
    
    try:
        course = get_object_or_404(Course, id=course_id, status='published')
        
        # Check if already enrolled
        if Enrollment.objects.filter(student=request.user, course=course).exists():
            return JsonResponse({
                'success': False,
                'message': 'You are already enrolled in this course',
                'in_wishlist': False
            }, status=400)
        
        # Check if in wishlist
        wishlist_item = Wishlist.objects.filter(
            student=request.user,
            course=course
        ).first()
        
        if wishlist_item:
            # Remove from wishlist
            wishlist_item.delete()
            return JsonResponse({
                'success': True,
                'message': f'Removed "{course.title}" from your wishlist',
                'in_wishlist': False,
                'action': 'removed'
            })
        else:
            # Add to wishlist
            Wishlist.objects.create(
                student=request.user,
                course=course
            )
            return JsonResponse({
                'success': True,
                'message': f'Added "{course.title}" to your wishlist',
                'in_wishlist': True,
                'action': 'added'
            })
    
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Error: {str(e)}'
        }, status=500)


@login_required(login_url='login')
@student_required
@require_http_methods(["POST"])
def add_to_wishlist(request, course_id):
    """Add course to wishlist via AJAX"""
    from courses.models import Course, Wishlist, Enrollment
    from django.http import JsonResponse
    
    try:
        course = get_object_or_404(Course, id=course_id, status='published')
        
        # Check if already enrolled
        if Enrollment.objects.filter(student=request.user, course=course).exists():
            return JsonResponse({
                'success': False,
                'message': 'You are already enrolled in this course'
            }, status=400)
        
        # Add to wishlist (or get if already exists)
        wishlist_item, created = Wishlist.objects.get_or_create(
            student=request.user,
            course=course
        )
        
        if created:
            return JsonResponse({
                'success': True,
                'message': f'Added "{course.title}" to your wishlist',
                'in_wishlist': True
            })
        else:
            return JsonResponse({
                'success': False,
                'message': 'Course is already in your wishlist',
                'in_wishlist': True
            })
    
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Error: {str(e)}'
        }, status=500)


@login_required(login_url='login')
@student_required
@require_http_methods(["POST"])
def remove_from_wishlist(request, course_id):
    """Remove course from wishlist via AJAX"""
    from courses.models import Course, Wishlist
    from django.http import JsonResponse
    
    try:
        course = get_object_or_404(Course, id=course_id)
        
        # Remove from wishlist
        deleted_count, _ = Wishlist.objects.filter(
            student=request.user,
            course=course
        ).delete()
        
        if deleted_count > 0:
            return JsonResponse({
                'success': True,
                'message': f'Removed "{course.title}" from your wishlist',
                'in_wishlist': False
            })
        else:
            return JsonResponse({
                'success': False,
                'message': 'Course was not in your wishlist'
            }, status=404)
    
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Error: {str(e)}'
        }, status=500)


@login_required(login_url='login')
@student_required
def check_wishlist_status(request, course_id):
    """Check if course is in wishlist (for AJAX)"""
    from courses.models import Wishlist
    from django.http import JsonResponse
    
    try:
        in_wishlist = Wishlist.objects.filter(
            student=request.user,
            course_id=course_id
        ).exists()
        
        return JsonResponse({
            'success': True,
            'in_wishlist': in_wishlist
        })
    
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Error: {str(e)}'
        }, status=500)

@login_required(login_url='login')
def profile_settings(request):
    """Profile settings page for users to update their information"""
    if request.method == 'POST':
        # Handle profile updates
        user = request.user
        
        # Track if verification status should be reset
        verification_reset = False
        
        # Update basic profile fields
        user.first_name = request.POST.get('first_name', user.first_name)
        user.last_name = request.POST.get('last_name', user.last_name)
        user.email = request.POST.get('email', user.email)
        user.phone_number = request.POST.get('phone_number', user.phone_number)
        
        # Update bio (triggers verification reset for instructors)
        new_bio = request.POST.get('bio', '')
        if user.bio != new_bio:
            user.bio = new_bio
            if user.is_instructor and user.verification_status == 'action_required':
                verification_reset = True
        
        # Handle profile picture upload
        if 'profile_picture' in request.FILES:
            user.profile_picture = request.FILES['profile_picture']
            if user.is_instructor and user.verification_status == 'action_required':
                verification_reset = True
        
        # Save user (signal will handle verification status reset)
        user.save()
        
        # Provide appropriate success message
        if verification_reset:
            messages.success(request, 
                'Profile updated successfully! Your verification status has been reset to "Pending" for admin review.')
        else:
            messages.success(request, 'Profile updated successfully!')
        
        return redirect('profile_settings')
    
    context = {
        'user': request.user,
        'page_title': 'Profile Settings',
    }
    return render(request, 'accounts/profile_settings.html', context)


def create_instructor_notification(instructor, course, flag, admin_user):
    """
    Create a notification for instructor when their course is flagged.
    Uses the InstructorNotification model for persistent storage.
    """
    try:
        from .models import InstructorNotification
        
        # Determine notification type based on flag action
        notification_type = 'course_flagged' if flag.action_type == 'flagged' else 'course_hidden'
        
        # Create title and message
        if flag.action_type == 'flagged':
            title = f"Course Flagged: {course.title}"
            message = (
                f'Your course "{course.title}" has been flagged for review by an administrator. '
                f'Reason: {flag.get_reason_display()}. '
            )
        else:  # hidden
            title = f"Course Hidden: {course.title}"
            message = (
                f'Your course "{course.title}" has been hidden from students by an administrator. '
                f'Reason: {flag.get_reason_display()}. '
            )
        
        if flag.notes:
            message += f'Additional details: {flag.notes} '
        
        if flag.action_type == 'flagged':
            message += (
                'Please review the course content and make any necessary improvements, '
                'then click "Resubmit for Review" to have it reviewed again. '
                'Contact support if you have questions about this moderation action.'
            )
        else:
            message += (
                'New students cannot enroll in this course while it is hidden. '
                'Contact support to resolve this issue.'
            )
        
        # Create the notification
        notification = InstructorNotification.objects.create(
            instructor=instructor,
            notification_type=notification_type,
            title=title,
            message=message,
            course=course,
            admin_user=admin_user
        )
        
        return notification
        
    except Exception as e:
        # Log error but don't fail the main operation
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Failed to create instructor notification: {str(e)}")
        return None


def get_instructor_notifications(instructor):
    """
    Get unread notifications for an instructor from the database.
    """
    try:
        from .models import InstructorNotification
        return InstructorNotification.objects.filter(
            instructor=instructor,
            is_read=False
        ).order_by('-created_at')
    except Exception:
        # Return empty list if table doesn't exist yet
        return []


def get_instructor_flagged_courses(instructor):
    """
    Get courses that are flagged for this instructor with notification details.
    """
    try:
        from courses.models import Course
        flagged_courses = Course.objects.filter(
            instructor=instructor,
            status='flagged'
        ).prefetch_related('moderation_flags')
        
        course_notifications = []
        for course in flagged_courses:
            latest_flag = course.get_latest_flag()
            if latest_flag:
                course_notifications.append({
                    'course': course,
                    'flag': latest_flag,
                    'message': f"Action Required: This course has been flagged for {latest_flag.get_reason_display()}. Please resolve the issue to avoid suspension."
                })
        
        return course_notifications
    except Exception:
        # Return empty list if there are any issues
        return []


def _mark_notification_read_helper(instructor, notification_id):
    """
    Mark a specific notification as read.
    """
    try:
        from django.core.cache import cache
        cache_key = f"instructor_notifications_{instructor.id}"
        notifications = cache.get(cache_key, [])
        
        # Find and mark notification as read
        for notification in notifications:
            if notification.get('id') == notification_id:
                notification['is_read'] = True
                break
        
        # Update cache
        cache.set(cache_key, notifications, 60 * 60 * 24 * 30)
        return True
    except Exception:
        return False


@login_required(login_url='login')
@instructor_required
@require_http_methods(["POST"])
def mark_notification_read(request, notification_id):
    """
    AJAX endpoint to mark instructor notification as read
    """
    from django.http import JsonResponse
    
    try:
        success = _mark_notification_read_helper(request.user, notification_id)
        
        if success:
            return JsonResponse({
                'success': True,
                'message': 'Notification marked as read'
            })
        else:
            return JsonResponse({
                'success': False,
                'message': 'Failed to mark notification as read'
            }, status=500)
            
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Error: {str(e)}'
        }, status=500)


@login_required(login_url='login')
@instructor_required
@require_http_methods(["POST"])
def resubmit_course(request, course_id):
    """Allow instructor to resubmit a flagged course for review"""
    course = get_object_or_404(Course, id=course_id, instructor=request.user)
    
    if course.status != 'flagged':
        messages.error(request, 'This course is not flagged and cannot be resubmitted.')
        return redirect('instructor_dashboard')
    
    try:
        # Resubmit the course for review
        if course.resubmit_for_review():
            # Log the action
            log_moderation_action(
                request.user,
                course,
                'resubmitted',
                'Course resubmitted for review by instructor',
                request
            )
            
            messages.success(request, f'Course "{course.title}" has been resubmitted for review. An administrator will review it shortly.')
        else:
            messages.error(request, 'Failed to resubmit course. Please try again.')
            
    except Exception as e:
        messages.error(request, f'Error resubmitting course: {str(e)}')
    
    return redirect('instructor_dashboard')


@login_required(login_url='login')
@instructor_required  
@login_required(login_url='login')
@instructor_required  
@login_required(login_url='login')
@instructor_required  
@require_http_methods(["POST"])
def mark_instructor_notification_read(request, notification_id):
    """Mark an instructor notification as read"""
    from django.http import JsonResponse
    
    try:
        from .models import InstructorNotification
        notification = get_object_or_404(
            InstructorNotification, 
            id=notification_id, 
            instructor=request.user
        )
        
        notification.mark_as_read()
        
        return JsonResponse({
            'success': True,
            'message': 'Notification marked as read'
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Error: {str(e)}'
        }, status=500)


@login_required(login_url='login')
@instructor_required
@require_http_methods(["POST"])
def send_student_message(request):
    """Send a message to a student via email and/or in-app notification"""
    from django.http import JsonResponse
    from django.core.mail import send_mail
    from django.conf import settings
    from django.template.loader import render_to_string
    
    try:
        # Get form data
        student_id = request.POST.get('student_id')
        course_title = request.POST.get('course_title', '')
        message_type = request.POST.get('message_type', 'general')
        subject = request.POST.get('subject', '').strip()
        message_content = request.POST.get('message', '').strip()
        send_email = request.POST.get('send_email') == 'on'
        send_notification = request.POST.get('send_notification') == 'on'
        
        # Validation
        if not student_id or not subject or not message_content:
            messages.error(request, 'Student, subject, and message are required.')
            return redirect('instructor_analytics')
        
        # Get student and verify they are enrolled in instructor's courses
        student = get_object_or_404(CustomUser, id=student_id, role='student')
        
        # Verify instructor has permission to message this student
        enrollment_exists = Enrollment.objects.filter(
            student=student,
            course__instructor=request.user
        ).exists()
        
        if not enrollment_exists:
            messages.error(request, 'You can only message students enrolled in your courses.')
            return redirect('instructor_analytics')
        
        # Prepare email content
        instructor_name = request.user.get_full_name() or request.user.username
        
        # Send email if requested
        email_sent = False
        if send_email:
            try:
                email_subject = f"Message from your instructor: {subject}"
                
                # Create email context
                email_context = {
                    'student_name': student.get_full_name() or student.username,
                    'instructor_name': instructor_name,
                    'course_title': course_title,
                    'message_type': message_type,
                    'subject': subject,
                    'message_content': message_content,
                    'platform_name': 'EduFlow'
                }
                
                # Render email template (create a simple text version for now)
                email_body = f"""
Dear {student.get_full_name() or student.username},

You have received a message from your instructor {instructor_name}.

Course: {course_title}
Subject: {subject}

Message:
{message_content}

---
This message was sent through the EduFlow learning platform.
If you have any questions, please log in to your account or reply to this email.

Best regards,
The EduFlow Team
                """.strip()
                
                send_mail(
                    subject=email_subject,
                    message=email_body,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[student.email],
                    fail_silently=False,
                )
                email_sent = True
                
            except Exception as e:
                # Log email error but don't fail the entire operation
                import logging
                logger = logging.getLogger(__name__)
                logger.error(f"Failed to send email to {student.email}: {str(e)}")
        
        # Create in-app notification if requested
        notification_created = False
        if send_notification:
            try:
                # Create a simple notification record (you can expand this with a proper notification system)
                from .audit_utils import log_activity
                log_activity(
                    user=request.user,
                    action_type='message_sent',
                    object_name=f'Message to {student.get_full_name() or student.username}',
                    object_type='StudentMessage',
                    object_id=student.id,
                    details=f'Subject: {subject} | Course: {course_title} | Type: {message_type}',
                    request=request
                )
                notification_created = True
                
            except Exception as e:
                # Log notification error but don't fail
                import logging
                logger = logging.getLogger(__name__)
                logger.error(f"Failed to create notification: {str(e)}")
        
        # Create success message
        success_parts = []
        if email_sent:
            success_parts.append("email sent")
        if notification_created:
            success_parts.append("notification created")
        
        if success_parts:
            success_message = f'Message sent to {student.get_full_name() or student.username} - {" and ".join(success_parts)}.'
        else:
            success_message = f'Message recorded for {student.get_full_name() or student.username}.'
        
        messages.success(request, success_message)
        
        # Log the messaging action
        from .audit_utils import log_activity
        log_activity(
            user=request.user,
            action_type='instructor_message',
            object_name=f'Student Message: {subject}',
            object_type='Communication',
            object_id=student.id,
            details=f'Instructor {instructor_name} sent message to student {student.get_full_name() or student.username} about course "{course_title}"',
            request=request
        )
        
    except Exception as e:
        messages.error(request, f'Error sending message: {str(e)}')
    
    return redirect('instructor_analytics')


@login_required(login_url='login')
@instructor_required
def student_detailed_report(request, student_id):
    """Detailed report page for a specific student's learning progress"""
    
    # Get student and verify instructor has permission to view
    student = get_object_or_404(CustomUser, id=student_id, role='student')
    
    # Verify instructor has permission to view this student's data
    instructor_courses = Course.objects.filter(instructor=request.user)
    student_enrollments = Enrollment.objects.filter(
        student=student,
        course__in=instructor_courses
    ).select_related('course').prefetch_related('course__lessons')
    
    if not student_enrollments.exists():
        messages.error(request, 'You can only view reports for students enrolled in your courses.')
        return redirect('instructor_analytics')
    
    # Calculate comprehensive student statistics
    total_enrollments = student_enrollments.count()
    completed_courses = student_enrollments.filter(status='completed').count()
    active_courses = student_enrollments.filter(status='active').count()
    dropped_courses = student_enrollments.filter(status='dropped').count()
    
    # Calculate overall progress
    total_progress = sum(e.progress_percentage for e in student_enrollments)
    average_progress = total_progress // total_enrollments if total_enrollments > 0 else 0
    
    # Get lesson progress data
    from courses.models import LessonProgress
    lesson_progress_data = []
    total_lessons_completed = 0
    total_lessons_available = 0
    total_minutes_studied = 0  # NEW: Track actual lesson duration
    
    # NEW: Track last activity per course for table display
    course_last_activity = {}
    
    for enrollment in student_enrollments:
        course_lessons = enrollment.course.lessons.all()
        total_lessons_available += course_lessons.count()
        
        # Track last activity for this course
        course_last_accessed = None
        
        for lesson in course_lessons:
            try:
                lesson_progress = LessonProgress.objects.get(
                    student=student,
                    lesson=lesson
                )
                lesson_progress_data.append({
                    'course': enrollment.course,
                    'lesson': lesson,
                    'progress': lesson_progress,
                    'completed': lesson_progress.is_completed,
                    'time_spent': lesson_progress.time_spent_minutes,
                    'last_accessed': lesson_progress.updated_at,
                })
                if lesson_progress.is_completed:
                    total_lessons_completed += 1
                    # FIXED: Add lesson duration for completed lessons only
                    total_minutes_studied += lesson.duration_minutes
                
                # Track most recent access for this course
                if lesson_progress.updated_at:
                    if course_last_accessed is None or lesson_progress.updated_at > course_last_accessed:
                        course_last_accessed = lesson_progress.updated_at
                        
            except LessonProgress.DoesNotExist:
                lesson_progress_data.append({
                    'course': enrollment.course,
                    'lesson': lesson,
                    'progress': None,
                    'completed': False,
                    'time_spent': 0,
                    'last_accessed': None,
                })
        
        # Store last activity for this course - attach to enrollment object
        course_last_activity[enrollment.course.id] = course_last_accessed
        enrollment.last_activity = course_last_accessed  # Attach directly to enrollment
    
    # Calculate lesson completion rate
    lesson_completion_rate = (total_lessons_completed * 100 // total_lessons_available) if total_lessons_available > 0 else 0
    
    # Get quiz performance data - MASTERY LOGIC: Use BEST SCORE per student only
    quiz_performance = []
    try:
        from courses.models import QuizAttempt
        from django.db.models import Max
        
        quiz_attempts = QuizAttempt.objects.filter(
            student=student,
            quiz__lesson__course__instructor=request.user
        ).select_related('quiz', 'quiz__lesson', 'quiz__lesson__course').order_by('-attempted_at')
        
        # MASTERY LOGIC: Group by quiz and get the best score for each quiz
        quiz_best_scores = []
        processed_quizzes = set()
        
        for attempt in quiz_attempts:
            if attempt.quiz.id not in processed_quizzes:
                # Get the best score for this specific quiz
                quiz_best_score = quiz_attempts.filter(quiz=attempt.quiz).aggregate(Max('score'))['score__max']
                
                quiz_performance.append({
                    'course': attempt.quiz.lesson.course,
                    'lesson': attempt.quiz.lesson,
                    'quiz': attempt.quiz,
                    'attempt': attempt,
                    'score_percentage': quiz_best_score,  # Use best score, not this attempt's score
                })
                quiz_best_scores.append(quiz_best_score)
                processed_quizzes.add(attempt.quiz.id)
        
        # Calculate average from BEST SCORES only
        average_quiz_score = sum(quiz_best_scores) / len(quiz_best_scores) if quiz_best_scores else 0
        quiz_count = len(quiz_best_scores)
        
    except ImportError:
        # Quiz system not available
        quiz_performance = []
        average_quiz_score = 0
        quiz_count = 0
    
    # Calculate time-based statistics
    # FIXED: Use total_minutes_studied (sum of completed lesson durations)
    total_time_spent = total_minutes_studied
    
    # Get enrollment timeline
    enrollment_timeline = student_enrollments.order_by('enrolled_at')
    
    # Calculate engagement score (0-100)
    engagement_factors = []
    
    # Factor 1: Course completion rate (40% weight)
    completion_rate = (completed_courses * 100 // total_enrollments) if total_enrollments > 0 else 0
    engagement_factors.append(completion_rate * 0.4)
    
    # Factor 2: Lesson completion rate (30% weight)
    engagement_factors.append(lesson_completion_rate * 0.3)
    
    # Factor 3: Quiz performance (30% weight) - Increased from 20% since we removed recent activity
    engagement_factors.append(average_quiz_score * 0.3)
    
    # Factor 4: Lesson progress (10% weight) - Simplified engagement metric
    lesson_progress_score = lesson_completion_rate
    engagement_factors.append(lesson_progress_score * 0.1)
    
    engagement_score = sum(engagement_factors)
    
    # FIXED: Cap engagement score at 100.0 to prevent exceeding maximum
    engagement_score = min(engagement_score, 100.0)
    
    # Determine engagement level
    if engagement_score >= 80:
        engagement_level = 'Excellent'
        engagement_color = 'success'
    elif engagement_score >= 60:
        engagement_level = 'Good'
        engagement_color = 'info'
    elif engagement_score >= 40:
        engagement_level = 'Fair'
        engagement_color = 'warning'
    else:
        engagement_level = 'Needs Attention'
        engagement_color = 'danger'
    
    # Calculate stroke-dashoffset for SVG progress ring (circumference = 283)
    progress_stroke_offset = round(average_progress * 2.83)
    
    # FIXED: Get last activity timestamp for UI consistency
    last_activity_timestamp = None
    if lesson_progress_data:
        # Get the most recent lesson access across all courses
        recent_activities = [lp['last_accessed'] for lp in lesson_progress_data if lp['last_accessed']]
        if recent_activities:
            last_activity_timestamp = max(recent_activities)
    
    context = {
        'student': student,
        'student_enrollments': student_enrollments,
        'total_enrollments': total_enrollments,
        'completed_courses': completed_courses,
        'active_courses': active_courses,
        'dropped_courses': dropped_courses,
        'average_progress': average_progress,
        'progress_stroke_offset': progress_stroke_offset,
        'lesson_progress_data': lesson_progress_data,
        'total_lessons_completed': total_lessons_completed,
        'total_lessons_available': total_lessons_available,
        'lesson_completion_rate': lesson_completion_rate,
        'quiz_performance': quiz_performance,
        'average_quiz_score': average_quiz_score,
        'quiz_count': quiz_count,
        'total_time_spent': total_time_spent,
        'total_minutes_studied': total_minutes_studied,  # NEW: Add for card display
        'enrollment_timeline': enrollment_timeline,
        'engagement_score': round(engagement_score, 1),
        'engagement_level': engagement_level,
        'engagement_color': engagement_color,
        'last_activity_timestamp': last_activity_timestamp,  # NEW: For UI consistency
        'course_last_activity': course_last_activity,  # NEW: For table Last Activity column
        'page_title': f'Student Report - {student.get_full_name() or student.username}',
    }
    
    return render(request, 'accounts/instructor/student_detailed_report.html', context)


@login_required(login_url='login')
@instructor_required
def instructor_quiz_results(request):
    """Quiz results page showing grouped student performance with history"""
    from django.core.paginator import Paginator
    from django.db.models import Q, Avg, Count, Max
    from courses.models import QuizAttempt
    from collections import defaultdict
    
    # Get search and filter parameters
    search_query = request.GET.get('search', '').strip()
    course_filter = request.GET.get('course', '')
    date_filter = request.GET.get('date_range', '')
    
    # Get all quiz attempts for instructor's courses
    all_quiz_attempts = QuizAttempt.objects.filter(
        quiz__lesson__course__instructor=request.user
    ).select_related(
        'student', 
        'quiz', 
        'quiz__lesson', 
        'quiz__lesson__course'
    ).order_by('-attempted_at')
    
    # Apply search filter (student name or email)
    if search_query:
        all_quiz_attempts = all_quiz_attempts.filter(
            Q(student__first_name__icontains=search_query) |
            Q(student__last_name__icontains=search_query) |
            Q(student__email__icontains=search_query) |
            Q(student__username__icontains=search_query)
        )
    
    # Apply course filter
    if course_filter:
        all_quiz_attempts = all_quiz_attempts.filter(quiz__lesson__course_id=course_filter)
    
    # Apply date filter
    if date_filter:
        from datetime import datetime, timedelta
        from django.utils import timezone
        
        today = timezone.now().date()
        if date_filter == 'today':
            all_quiz_attempts = all_quiz_attempts.filter(attempted_at__date=today)
        elif date_filter == 'week':
            week_ago = today - timedelta(days=7)
            all_quiz_attempts = all_quiz_attempts.filter(attempted_at__date__gte=week_ago)
        elif date_filter == 'month':
            month_ago = today - timedelta(days=30)
            all_quiz_attempts = all_quiz_attempts.filter(attempted_at__date__gte=month_ago)
    
    # GROUP BY STUDENT: Create grouped student data with best scores
    student_groups = defaultdict(lambda: {
        'student': None,
        'best_score': 0,
        'total_attempts': 0,
        'passed_count': 0,
        'failed_count': 0,
        'courses': set(),
        'attempts': []
    })
    
    for attempt in all_quiz_attempts:
        student_id = attempt.student.id
        group = student_groups[student_id]
        
        # Set student object
        if group['student'] is None:
            group['student'] = attempt.student
        
        # Track best score
        if attempt.score > group['best_score']:
            group['best_score'] = attempt.score
        
        # Count attempts
        group['total_attempts'] += 1
        
        # Count passed/failed
        if attempt.is_passed:
            group['passed_count'] += 1
        else:
            group['failed_count'] += 1
        
        # Track courses
        group['courses'].add(attempt.quiz.lesson.course.title)
        
        # Store all attempts for history
        group['attempts'].append(attempt)
    
    # Convert to list and sort by best score (highest first)
    grouped_students = []
    for student_id, data in student_groups.items():
        # Sort attempts by date (most recent first)
        data['attempts'].sort(key=lambda x: x.attempted_at, reverse=True)
        data['courses_list'] = list(data['courses'])
        grouped_students.append(data)
    
    grouped_students.sort(key=lambda x: x['best_score'], reverse=True)
    
    # Get instructor's courses for filter dropdown
    instructor_courses = Course.objects.filter(
        instructor=request.user,
        status='published'
    ).order_by('title')
    
    # Calculate statistics
    total_attempts = all_quiz_attempts.count()
    total_students = len(grouped_students)
    
    if total_students > 0:
        # Calculate average best score
        total_best_scores = sum(s['best_score'] for s in grouped_students)
        average_score = round(total_best_scores / total_students, 1)
        
        # Calculate pass rate (students with best score >= 70%)
        passed_students = sum(1 for s in grouped_students if s['best_score'] >= 70)
        pass_rate = round((passed_students / total_students * 100), 1)
        
        # Top performing students (already sorted)
        top_students = grouped_students[:5]
    else:
        average_score = 0
        pass_rate = 0
        top_students = []
    
    # Course performance breakdown
    course_performance = []
    if course_filter:
        courses_to_analyze = Course.objects.filter(id=course_filter, instructor=request.user)
    else:
        courses_to_analyze = Course.objects.filter(instructor=request.user, status='published')
    
    for course in courses_to_analyze:
        course_attempts = all_quiz_attempts.filter(quiz__lesson__course=course)
        if course_attempts.exists():
            # Get best scores per student for this course
            student_best_scores = {}
            for attempt in course_attempts:
                student_id = attempt.student.id
                if student_id not in student_best_scores or attempt.score > student_best_scores[student_id]:
                    student_best_scores[student_id] = attempt.score
            
            if student_best_scores:
                avg_course_score = sum(student_best_scores.values()) / len(student_best_scores)
                course_performance.append({
                    'quiz__lesson__course__title': course.title,
                    'avg_score': round(avg_course_score, 1),
                    'attempt_count': course_attempts.count(),
                    'student_count': len(student_best_scores)
                })
    
    # Sort by average score descending
    course_performance.sort(key=lambda x: x['avg_score'], reverse=True)
    
    # Pagination on grouped students
    paginator = Paginator(grouped_students, 15)  # Show 15 students per page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'grouped_students': page_obj,
        'instructor_courses': instructor_courses,
        'search_query': search_query,
        'course_filter': course_filter,
        'date_filter': date_filter,
        'total_attempts': total_attempts,
        'total_students': total_students,
        'average_score': average_score,
        'pass_rate': pass_rate,
        'top_students': top_students,
        'course_performance': course_performance,
        'page_title': 'Quiz Results & Analytics',
    }
    
    return render(request, 'accounts/instructor/quiz_results.html', context)



# ============================================================================
# PAYOUT MANAGEMENT VIEWS
# ============================================================================

@login_required(login_url='login')
@instructor_required
def instructor_payout_requests(request):
    """Instructor view to see their payout requests and request new payouts"""
    
    # Get all payout requests for this instructor
    payout_requests = PayoutRequest.objects.filter(
        instructor=request.user
    ).order_by('-requested_at')
    
    # Calculate available balance (total revenue - already paid out)
    courses = Course.objects.filter(instructor=request.user)
    total_revenue = sum(course.total_revenue for course in courses)
    
    # Sum of all paid payouts
    paid_payouts = PayoutRequest.objects.filter(
        instructor=request.user,
        status='paid'
    ).aggregate(total=models.Sum('amount'))['total'] or 0
    
    # Sum of approved but not yet paid payouts
    approved_payouts = PayoutRequest.objects.filter(
        instructor=request.user,
        status='approved'
    ).aggregate(total=models.Sum('amount'))['total'] or 0
    
    available_balance = total_revenue - paid_payouts - approved_payouts
    
    # Count by status
    pending_count = payout_requests.filter(status='pending').count()
    approved_count = payout_requests.filter(status='approved').count()
    paid_count = payout_requests.filter(status='paid').count()
    rejected_count = payout_requests.filter(status='rejected').count()
    
    context = {
        'payout_requests': payout_requests,
        'total_revenue': total_revenue,
        'paid_payouts': paid_payouts,
        'approved_payouts': approved_payouts,
        'available_balance': available_balance,
        'pending_count': pending_count,
        'approved_count': approved_count,
        'paid_count': paid_count,
        'rejected_count': rejected_count,
        'page_title': 'Payout Requests',
    }
    
    return render(request, 'accounts/instructor/payout_requests.html', context)


@login_required(login_url='login')
@instructor_required
@require_http_methods(["POST"])
def request_payout(request):
    """Instructor submits a payout request"""
    from accounts.models import PlatformSettings
    
    amount = request.POST.get('amount', '0')
    bank_account_last_four = request.POST.get('bank_account_last_four', '')
    
    try:
        amount = float(amount)
        
        if amount <= 0:
            messages.error(request, 'Payout amount must be greater than zero.')
            return redirect('instructor_payout_requests')
        
        # Get platform settings for minimum payout amount
        platform_settings = PlatformSettings.get_settings()
        minimum_payout = float(platform_settings.minimum_payout_amount)
        
        # Check if amount meets minimum payout requirement
        if amount < minimum_payout:
            messages.error(
                request, 
                f'Minimum payout amount is ${minimum_payout:.2f}. Your requested amount (${amount:.2f}) is below the minimum.'
            )
            return redirect('instructor_payout_requests')
        
        # Calculate available balance
        courses = Course.objects.filter(instructor=request.user)
        total_revenue = sum(course.total_revenue for course in courses)
        
        paid_payouts = PayoutRequest.objects.filter(
            instructor=request.user,
            status='paid'
        ).aggregate(total=models.Sum('amount'))['total'] or 0
        
        approved_payouts = PayoutRequest.objects.filter(
            instructor=request.user,
            status='approved'
        ).aggregate(total=models.Sum('amount'))['total'] or 0
        
        available_balance = total_revenue - paid_payouts - approved_payouts
        
        if amount > available_balance:
            messages.error(
                request, 
                f'Requested amount (${amount:.2f}) exceeds available balance (${available_balance:.2f}).'
            )
            return redirect('instructor_payout_requests')
        
        # Create payout request
        payout = PayoutRequest.objects.create(
            instructor=request.user,
            amount=amount,
            bank_account_last_four=bank_account_last_four[-4:] if bank_account_last_four else ''
        )
        
        messages.success(
            request, 
            f'Payout request for ${amount:.2f} submitted successfully. Awaiting admin review.'
        )
        
        # Log the action
        log_activity(
            user=request.user,
            action_type='created',
            object_name=f'Payout Request: ${amount:.2f}',
            object_type='PayoutRequest',
            object_id=payout.id,
            details=f'Instructor requested payout of ${amount:.2f}',
            request=request
        )
        
    except ValueError:
        messages.error(request, 'Invalid amount entered.')
    except Exception as e:
        messages.error(request, f'Error creating payout request: {str(e)}')
    
    return redirect('instructor_payout_requests')


@login_required(login_url='login')
@admin_required
def admin_payout_requests(request):
    """Admin dashboard for reviewing and approving payout requests"""
    
    # Get filter parameters
    status_filter = request.GET.get('status', '')
    search_query = request.GET.get('search', '')
    sort_by = request.GET.get('sort', '-requested_at')
    
    # Get all payout requests
    payout_requests = PayoutRequest.objects.select_related(
        'instructor', 'reviewed_by'
    )
    
    # Apply filters
    if status_filter:
        payout_requests = payout_requests.filter(status=status_filter)
    
    if search_query:
        payout_requests = payout_requests.filter(
            Q(instructor__first_name__icontains=search_query) |
            Q(instructor__last_name__icontains=search_query) |
            Q(instructor__email__icontains=search_query)
        )
    
    # Apply sorting
    payout_requests = payout_requests.order_by(sort_by)
    
    # Calculate statistics - Real-time counts and amounts
    total_pending = PayoutRequest.objects.filter(status='pending').count()
    total_approved = PayoutRequest.objects.filter(status='approved').count()
    total_paid = PayoutRequest.objects.filter(status='paid').count()
    total_rejected = PayoutRequest.objects.filter(status='rejected').count()
    
    total_pending_amount = PayoutRequest.objects.filter(
        status='pending'
    ).aggregate(total=models.Sum('amount'))['total'] or 0
    
    total_approved_amount = PayoutRequest.objects.filter(
        status='approved'
    ).aggregate(total=models.Sum('amount'))['total'] or 0
    
    total_paid_amount = PayoutRequest.objects.filter(
        status='paid'
    ).aggregate(total=models.Sum('amount'))['total'] or 0
    
    total_rejected_amount = PayoutRequest.objects.filter(
        status='rejected'
    ).aggregate(total=models.Sum('amount'))['total'] or 0
    
    # Get top earning instructors (calculate in Python to avoid complex aggregation)
    instructors_with_revenue = []
    for instructor in CustomUser.objects.filter(role='instructor'):
        total_revenue = 0
        for course in instructor.courses.all():
            completed_enrollments = course.enrollment_set.filter(status='completed').count()
            course_revenue = completed_enrollments * float(course.price)
            total_revenue += course_revenue
        
        if total_revenue > 0:  # Only include instructors with revenue
            instructors_with_revenue.append({
                'instructor': instructor,
                'total_revenue': total_revenue
            })
    
    # Sort by revenue descending and get top 10
    instructors_with_revenue.sort(key=lambda x: x['total_revenue'], reverse=True)
    top_instructors = instructors_with_revenue[:10]
    
    # Pagination
    paginator = Paginator(payout_requests, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'payout_requests': page_obj,
        'total_pending': total_pending,
        'total_approved': total_approved,
        'total_paid': total_paid,
        'total_rejected': total_rejected,
        'total_pending_amount': total_pending_amount,
        'total_approved_amount': total_approved_amount,
        'total_paid_amount': total_paid_amount,
        'total_rejected_amount': total_rejected_amount,
        'top_instructors': top_instructors,
        'status_filter': status_filter,
        'search_query': search_query,
        'sort_by': sort_by,
        'page_title': 'Payout Requests Management',
    }
    
    return render(request, 'accounts/admin/payout_requests.html', context)


@login_required(login_url='login')
@admin_required
@require_http_methods(["POST"])
def approve_payout(request, payout_id):
    """Admin approves a payout request"""
    
    payout = get_object_or_404(PayoutRequest, id=payout_id)
    
    if payout.status != 'pending':
        messages.error(request, 'Only pending payout requests can be approved.')
        return redirect('admin_payout_requests')
    
    payout.status = 'approved'
    payout.reviewed_by = request.user
    payout.reviewed_at = timezone.now()
    payout.save()
    
    messages.success(
        request, 
        f'Payout of ${payout.amount:.2f} for {payout.instructor.get_full_name()} approved.'
    )
    
    # Log the action
    log_activity(
        user=request.user,
        action_type='updated',
        object_name=f'Payout Request: ${payout.amount:.2f}',
        object_type='PayoutRequest',
        object_id=payout.id,
        details=f'Admin approved payout request',
        request=request
    )
    
    return redirect('admin_payout_requests')


@login_required(login_url='login')
@admin_required
@require_http_methods(["POST"])
def reject_payout(request, payout_id):
    """Admin rejects a payout request"""
    
    payout = get_object_or_404(PayoutRequest, id=payout_id)
    
    if payout.status != 'pending':
        messages.error(request, 'Only pending payout requests can be rejected.')
        return redirect('admin_payout_requests')
    
    notes = request.POST.get('notes', '').strip()
    
    if not notes:
        messages.error(request, 'Please provide a reason for rejection.')
        return redirect('admin_payout_requests')
    
    payout.status = 'rejected'
    payout.reviewed_by = request.user
    payout.reviewed_at = timezone.now()
    payout.notes = notes
    payout.save()
    
    messages.warning(
        request, 
        f'Payout of ${payout.amount:.2f} for {payout.instructor.get_full_name()} rejected.'
    )
    
    # Log the action
    log_activity(
        user=request.user,
        action_type='updated',
        object_name=f'Payout Request: ${payout.amount:.2f}',
        object_type='PayoutRequest',
        object_id=payout.id,
        details=f'Admin rejected payout request. Reason: {notes}',
        request=request
    )
    
    return redirect('admin_payout_requests')


@login_required(login_url='login')
@admin_required
@require_http_methods(["POST"])
def mark_payout_paid(request, payout_id):
    """Admin marks a payout as paid"""
    
    payout = get_object_or_404(PayoutRequest, id=payout_id)
    
    if payout.status != 'approved':
        messages.error(request, 'Only approved payout requests can be marked as paid.')
        return redirect('admin_payout_requests')
    
    payout.status = 'paid'
    payout.paid_at = timezone.now()
    payout.save()
    
    messages.success(
        request, 
        f'Payout of ${payout.amount:.2f} for {payout.instructor.get_full_name()} marked as paid.'
    )
    
    # Log the action
    log_activity(
        user=request.user,
        action_type='updated',
        object_name=f'Payout Request: ${payout.amount:.2f}',
        object_type='PayoutRequest',
        object_id=payout.id,
        details=f'Admin marked payout as paid',
        request=request
    )
    
    return redirect('admin_payout_requests')


# ============================================================================
# PHASE 2: ADMIN FEATURES - VIEWS FOR 5 MAJOR FEATURES
# ============================================================================

# Feature 1: Student Performance Report
@admin_required
def student_performance_report(request):
    """Admin view for system-wide student performance analytics"""
    from django.db.models import Avg, Count
    from courses.models import QuizAttempt, Certificate
    
    # Apply filters first to determine which courses to include
    category_filter = request.GET.get('category')
    instructor_search = request.GET.get('instructor')
    
    # Start with published courses
    courses_queryset = Course.objects.filter(status='published')
    
    # Apply category filter
    if category_filter:
        courses_queryset = courses_queryset.filter(category_id=int(category_filter))
    
    # Apply instructor search filter
    if instructor_search:
        courses_queryset = courses_queryset.filter(
            Q(instructor__first_name__icontains=instructor_search) |
            Q(instructor__last_name__icontains=instructor_search) |
            Q(instructor__username__icontains=instructor_search)
        )
    
    # Get course IDs for filtered courses
    filtered_course_ids = list(courses_queryset.values_list('id', flat=True))
    
    # Calculate system-wide metrics based on filtered courses
    # Get all quiz attempts for filtered courses
    quiz_attempts = QuizAttempt.objects.filter(
        quiz__lesson__course_id__in=filtered_course_ids
    ) if filtered_course_ids else QuizAttempt.objects.none()
    
    if quiz_attempts.exists():
        # Get best score per student per course (mastery-based approach)
        # Group by student_id and course_id, then get MAX score
        best_scores_per_student_course = quiz_attempts.values(
            'student_id', 
            'quiz__lesson__course_id'
        ).annotate(
            best_score=Max('score')
        )
        
        # System-wide Pass Rate: Count (student, course) pairs with best score >= 70%
        passed_pairs = sum(1 for item in best_scores_per_student_course if item['best_score'] >= 70)
        total_pairs = best_scores_per_student_course.count()
        pass_rate = (passed_pairs / total_pairs * 100) if total_pairs > 0 else 0
        
        # System-wide Average Quiz Score: Average of all best scores per (student, course)
        if best_scores_per_student_course:
            total_best_scores = sum(item['best_score'] for item in best_scores_per_student_course)
            avg_quiz_score = total_best_scores / len(best_scores_per_student_course)
        else:
            avg_quiz_score = 0
    else:
        pass_rate = 0
        avg_quiz_score = 0
    
    # Total certificates issued (filter by courses if needed)
    if filtered_course_ids:
        total_certificates = Certificate.objects.filter(course_id__in=filtered_course_ids).count()
    else:
        total_certificates = Certificate.objects.count()
    
    # Course performance data for table
    course_performance = []
    for course in courses_queryset:
        # Get quiz attempts for this specific course
        course_quiz_attempts = QuizAttempt.objects.filter(quiz__lesson__course=course)
        
        if course_quiz_attempts.exists():
            # Get best score per student for this course
            course_best_scores = course_quiz_attempts.values('student').annotate(
                best_score=Max('score')
            )
            
            if course_best_scores:
                # Average of best scores for this course
                total_course_best_scores = sum(item['best_score'] for item in course_best_scores)
                avg_score = total_course_best_scores / len(course_best_scores)
            else:
                avg_score = 0
        else:
            avg_score = 0
        
        # Completion rate based on enrollments
        total_enrolled = course.enrollment_set.count()
        completed = course.enrollment_set.filter(status='completed').count()
        completion_rate = (completed / total_enrolled * 100) if total_enrolled > 0 else 0
        
        course_performance.append({
            'course': course,
            'avg_score': round(avg_score, 1),
            'completion_rate': round(completion_rate, 1),
            'total_students': total_enrolled,
        })
    
    # Sort by completion rate (descending)
    course_performance.sort(key=lambda x: x['completion_rate'], reverse=True)
    
    # Pagination
    paginator = Paginator(course_performance, 10)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)
    
    # Get all categories for filter dropdown
    categories = Category.objects.all()
    
    context = {
        'pass_rate': round(pass_rate, 1),
        'avg_quiz_score': round(avg_quiz_score, 1),
        'total_certificates': total_certificates,
        'page_obj': page_obj,
        'categories': categories,
        'selected_category': category_filter,
        'instructor_search': instructor_search,
    }
    
    return render(request, 'accounts/admin/student_performance.html', context)


# Feature 2: Sales Transactions
@admin_required
def sales_transactions(request):
    """Admin view for all course purchase transactions"""
    from accounts.models import SalesTransaction
    
    # Get all transactions
    transactions = SalesTransaction.objects.select_related('student', 'course').order_by('-purchased_at')
    
    # Apply filters
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    payment_method = request.GET.get('payment_method')
    search_query = request.GET.get('search')
    
    if date_from:
        transactions = transactions.filter(purchased_at__gte=date_from)
    
    if date_to:
        transactions = transactions.filter(purchased_at__lte=date_to)
    
    if payment_method:
        transactions = transactions.filter(payment_method=payment_method)
    
    if search_query:
        transactions = transactions.filter(
            Q(student__first_name__icontains=search_query) |
            Q(student__last_name__icontains=search_query) |
            Q(student__email__icontains=search_query) |
            Q(course__title__icontains=search_query)
        )
    
    # Calculate totals
    total_gross_income = transactions.aggregate(Sum('amount'))['amount__sum'] or 0
    total_transactions = transactions.count()
    
    # Payment method breakdown
    payment_methods = SalesTransaction.PAYMENT_METHOD_CHOICES
    
    # Pagination
    paginator = Paginator(transactions, 20)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'total_gross_income': total_gross_income,
        'total_transactions': total_transactions,
        'payment_methods': payment_methods,
        'date_from': date_from,
        'date_to': date_to,
        'selected_payment_method': payment_method,
        'search_query': search_query,
    }
    
    return render(request, 'accounts/admin/sales_transactions.html', context)


# Feature 3: Platform Settings
@admin_required
def platform_settings(request):
    """Admin view for managing global platform settings"""
    from accounts.models import PlatformSettings
    
    settings = PlatformSettings.get_settings()
    
    if request.method == 'POST':
        settings.site_name = request.POST.get('site_name', settings.site_name)
        settings.support_email = request.POST.get('support_email', settings.support_email)
        
        try:
            commission = float(request.POST.get('instructor_commission_percentage', settings.instructor_commission_percentage))
            if 0 <= commission <= 100:
                settings.instructor_commission_percentage = commission
            else:
                messages.error(request, 'Commission percentage must be between 0 and 100.')
                return render(request, 'accounts/admin/platform_settings.html', {'settings': settings})
        except ValueError:
            messages.error(request, 'Invalid commission percentage.')
            return render(request, 'accounts/admin/platform_settings.html', {'settings': settings})
        
        try:
            min_payout = float(request.POST.get('minimum_payout_amount', settings.minimum_payout_amount))
            if min_payout >= 0:
                settings.minimum_payout_amount = min_payout
            else:
                messages.error(request, 'Minimum payout amount must be positive.')
                return render(request, 'accounts/admin/platform_settings.html', {'settings': settings})
        except ValueError:
            messages.error(request, 'Invalid minimum payout amount.')
            return render(request, 'accounts/admin/platform_settings.html', {'settings': settings})
        
        settings.updated_by = request.user
        settings.save()
        
        messages.success(request, 'Platform settings updated successfully!')
        
        # Log the action
        log_activity(
            user=request.user,
            action_type='updated',
            object_name='Platform Settings',
            object_type='PlatformSettings',
            object_id=settings.id,
            details=f'Updated: Site Name={settings.site_name}, Commission={settings.instructor_commission_percentage}%, Min Payout=${settings.minimum_payout_amount}',
            request=request
        )
    
    context = {
        'settings': settings,
    }
    
    return render(request, 'accounts/admin/platform_settings.html', context)


# Feature 4: Support Tickets
@admin_required
def support_tickets(request):
    """Admin view for managing support tickets"""
    from accounts.models import SupportTicket, TicketReply
    
    # Get all tickets
    tickets = SupportTicket.objects.select_related('user', 'assigned_to').prefetch_related('replies').order_by('-created_at')
    
    # Apply filters
    status_filter = request.GET.get('status')
    priority_filter = request.GET.get('priority')
    search_query = request.GET.get('search')
    
    if status_filter:
        tickets = tickets.filter(status=status_filter)
    
    if priority_filter:
        tickets = tickets.filter(priority=priority_filter)
    
    if search_query:
        tickets = tickets.filter(
            Q(subject__icontains=search_query) |
            Q(description__icontains=search_query) |
            Q(user__first_name__icontains=search_query) |
            Q(user__last_name__icontains=search_query)
        )
    
    # Count by status
    status_counts = {
        'open': SupportTicket.objects.filter(status='open').count(),
        'in_progress': SupportTicket.objects.filter(status='in_progress').count(),
        'resolved': SupportTicket.objects.filter(status='resolved').count(),
        'closed': SupportTicket.objects.filter(status='closed').count(),
    }
    
    # Pagination
    paginator = Paginator(tickets, 15)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)
    
    # Get all admins for assignment
    admins = CustomUser.objects.filter(role='admin')
    
    context = {
        'page_obj': page_obj,
        'status_counts': status_counts,
        'status_filter': status_filter,
        'priority_filter': priority_filter,
        'search_query': search_query,
        'admins': admins,
        'status_choices': SupportTicket.STATUS_CHOICES,
        'priority_choices': SupportTicket.PRIORITY_CHOICES,
    }
    
    return render(request, 'accounts/admin/support_tickets.html', context)


# Support Ticket Actions
@admin_required
@require_http_methods(["POST"])
def update_ticket_status(request, ticket_id):
    """Update support ticket status"""
    from accounts.models import SupportTicket
    
    ticket = get_object_or_404(SupportTicket, id=ticket_id)
    new_status = request.POST.get('status')
    
    if new_status not in dict(SupportTicket.STATUS_CHOICES):
        return JsonResponse({'success': False, 'error': 'Invalid status'})
    
    ticket.status = new_status
    if new_status == 'resolved':
        ticket.resolved_at = timezone.now()
    ticket.save()
    
    messages.success(request, f'Ticket status updated to {new_status}')
    
    return JsonResponse({'success': True, 'status': new_status})


@admin_required
@require_http_methods(["POST"])
def assign_ticket(request, ticket_id):
    """Assign ticket to an admin"""
    from accounts.models import SupportTicket
    
    ticket = get_object_or_404(SupportTicket, id=ticket_id)
    admin_id = request.POST.get('admin_id')
    
    if admin_id:
        admin = get_object_or_404(CustomUser, id=admin_id, role='admin')
        ticket.assigned_to = admin
        ticket.save()
        messages.success(request, f'Ticket assigned to {admin.get_full_name()}')
    
    return JsonResponse({'success': True})


@admin_required
@require_http_methods(["POST"])
def reply_to_ticket(request, ticket_id):
    """Add reply to support ticket"""
    from accounts.models import SupportTicket, TicketReply
    
    ticket = get_object_or_404(SupportTicket, id=ticket_id)
    message = request.POST.get('message')
    
    if not message:
        return JsonResponse({'success': False, 'error': 'Message cannot be empty'})
    
    reply = TicketReply.objects.create(
        ticket=ticket,
        author=request.user,
        message=message
    )
    
    # Update ticket status to in_progress if it was open
    if ticket.status == 'open':
        ticket.status = 'in_progress'
        ticket.save()
    
    messages.success(request, 'Reply added successfully')
    
    return JsonResponse({
        'success': True,
        'reply_id': reply.id,
        'author': request.user.get_full_name(),
        'created_at': reply.created_at.strftime('%Y-%m-%d %H:%M:%S'),
    })


# Feature 5: Announcements
@admin_required
def announcements(request):
    """Admin view for managing global announcements"""
    from accounts.models import Announcement
    
    # Get all announcements
    announcements_list = Announcement.objects.select_related('created_by').order_by('-created_at')
    
    # Apply filters
    audience_filter = request.GET.get('audience')
    active_filter = request.GET.get('active')
    
    if audience_filter:
        announcements_list = announcements_list.filter(audience=audience_filter)
    
    if active_filter == 'active':
        announcements_list = announcements_list.filter(is_active=True)
    elif active_filter == 'inactive':
        announcements_list = announcements_list.filter(is_active=False)
    
    # Pagination
    paginator = Paginator(announcements_list, 10)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'audience_choices': Announcement.AUDIENCE_CHOICES,
        'audience_filter': audience_filter,
        'active_filter': active_filter,
    }
    
    return render(request, 'accounts/admin/announcements.html', context)


@admin_required
@require_http_methods(["POST"])
def create_announcement(request):
    """Create a new announcement"""
    from accounts.models import Announcement
    
    title = request.POST.get('title')
    message = request.POST.get('message')
    audience = request.POST.get('audience', 'all')
    
    if not title or not message:
        messages.error(request, 'Title and message are required.')
        return redirect('announcements')
    
    announcement = Announcement.objects.create(
        title=title,
        message=message,
        audience=audience,
        created_by=request.user,
        is_active=True
    )
    
    messages.success(request, 'Announcement created successfully!')
    
    # Log the action
    log_activity(
        user=request.user,
        action_type='created',
        object_name=f'Announcement: {title}',
        object_type='Announcement',
        object_id=announcement.id,
        details=f'Created announcement for {audience} audience',
        request=request
    )
    
    return redirect('announcements')


@admin_required
@require_http_methods(["POST"])
def update_announcement(request, announcement_id):
    """Update an announcement"""
    from accounts.models import Announcement
    
    announcement = get_object_or_404(Announcement, id=announcement_id)
    
    announcement.title = request.POST.get('title', announcement.title)
    announcement.message = request.POST.get('message', announcement.message)
    announcement.audience = request.POST.get('audience', announcement.audience)
    announcement.save()
    
    messages.success(request, 'Announcement updated successfully!')
    
    # Log the action
    log_activity(
        user=request.user,
        action_type='updated',
        object_name=f'Announcement: {announcement.title}',
        object_type='Announcement',
        object_id=announcement.id,
        details=f'Updated announcement',
        request=request
    )
    
    return redirect('announcements')


@admin_required
@require_http_methods(["POST"])
def toggle_announcement_status(request, announcement_id):
    """Toggle announcement active/inactive status"""
    from accounts.models import Announcement
    
    announcement = get_object_or_404(Announcement, id=announcement_id)
    announcement.is_active = not announcement.is_active
    announcement.save()
    
    status = 'activated' if announcement.is_active else 'deactivated'
    messages.success(request, f'Announcement {status} successfully!')
    
    return JsonResponse({'success': True, 'is_active': announcement.is_active})


@admin_required
@require_http_methods(["POST"])
def delete_announcement(request, announcement_id):
    """Delete an announcement"""
    from accounts.models import Announcement
    
    announcement = get_object_or_404(Announcement, id=announcement_id)
    announcement_title = announcement.title
    announcement.delete()
    
    messages.success(request, f'Announcement "{announcement_title}" deleted successfully!')
    
    # Log the action
    log_activity(
        user=request.user,
        action_type='deleted',
        object_name=f'Announcement: {announcement_title}',
        object_type='Announcement',
        object_id=announcement_id,
        details=f'Admin deleted announcement',
        request=request
    )
    
    return redirect('announcements')


# ============================================================================
# SUPPORT TICKETS SYSTEM - USER SUBMISSION & ADMIN MANAGEMENT
# ============================================================================

@login_required(login_url='login')
def submit_support_ticket(request):
    """User submits a support ticket"""
    from accounts.forms import SupportTicketForm
    from accounts.models import SupportTicket
    
    if request.method == 'POST':
        form = SupportTicketForm(request.POST)
        if form.is_valid():
            ticket = form.save(commit=False)
            ticket.user = request.user
            ticket.status = 'open'
            ticket.save()
            
            messages.success(
                request,
                f'Support ticket #{ticket.id} created successfully. We will respond shortly.'
            )
            
            # Log the action
            log_activity(
                user=request.user,
                action_type='created',
                object_name=f'Support Ticket: {ticket.subject}',
                object_type='SupportTicket',
                object_id=ticket.id,
                details=f'User submitted support ticket with priority {ticket.get_priority_display()}',
                request=request
            )
            
            return redirect('user_tickets')
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f'{field}: {error}')
    else:
        form = SupportTicketForm()
    
    context = {
        'form': form,
        'page_title': 'Submit Support Ticket',
    }
    
    return render(request, 'accounts/submit_ticket.html', context)


@login_required(login_url='login')
def user_tickets(request):
    """View user's support tickets"""
    from accounts.models import SupportTicket
    
    tickets = SupportTicket.objects.filter(user=request.user).order_by('-created_at')
    
    # Apply filters
    status_filter = request.GET.get('status')
    if status_filter:
        tickets = tickets.filter(status=status_filter)
    
    # Pagination
    paginator = Paginator(tickets, 10)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)
    
    # Count by status
    status_counts = {
        'open': SupportTicket.objects.filter(user=request.user, status='open').count(),
        'in_progress': SupportTicket.objects.filter(user=request.user, status='in_progress').count(),
        'resolved': SupportTicket.objects.filter(user=request.user, status='resolved').count(),
        'closed': SupportTicket.objects.filter(user=request.user, status='closed').count(),
    }
    
    context = {
        'page_obj': page_obj,
        'status_counts': status_counts,
        'status_filter': status_filter,
        'status_choices': SupportTicket.STATUS_CHOICES,
    }
    
    return render(request, 'accounts/user_tickets.html', context)


@login_required(login_url='login')
def ticket_detail(request, ticket_id):
    """View ticket details and reply"""
    from accounts.models import SupportTicket, TicketReply
    from accounts.forms import TicketReplyForm
    
    ticket = get_object_or_404(SupportTicket, id=ticket_id)
    
    # Check if user is the ticket creator or admin
    if ticket.user != request.user and not request.user.is_admin_user:
        messages.error(request, 'You do not have permission to view this ticket.')
        return redirect('user_tickets')
    
    if request.method == 'POST':
        form = TicketReplyForm(request.POST)
        if form.is_valid():
            reply = form.save(commit=False)
            reply.ticket = ticket
            reply.author = request.user
            reply.save()
            
            # Update ticket status to in_progress if it was open
            if ticket.status == 'open':
                ticket.status = 'in_progress'
                ticket.save()
            
            messages.success(request, 'Reply added successfully!')
            
            # Log the action
            log_activity(
                user=request.user,
                action_type='updated',
                object_name=f'Support Ticket #{ticket.id}',
                object_type='SupportTicket',
                object_id=ticket.id,
                details=f'Added reply to ticket',
                request=request
            )
            
            return redirect('ticket_detail', ticket_id=ticket.id)
    else:
        form = TicketReplyForm()
    
    # Get all replies
    replies = ticket.replies.all().order_by('created_at')
    
    context = {
        'ticket': ticket,
        'replies': replies,
        'form': form,
    }
    
    return render(request, 'accounts/ticket_detail.html', context)


@admin_required
def ticket_detail_admin(request, ticket_id):
    """Admin view for ticket details with chat interface"""
    from accounts.models import SupportTicket, TicketReply
    from accounts.forms import TicketReplyForm
    
    ticket = get_object_or_404(SupportTicket, id=ticket_id)
    
    if request.method == 'POST':
        # Handle status update
        new_status = request.POST.get('status')
        if new_status and new_status in dict(SupportTicket.STATUS_CHOICES):
            ticket.status = new_status
            if new_status == 'resolved':
                ticket.resolved_at = timezone.now()
            ticket.save()
            messages.success(request, f'Ticket status updated to {new_status}')
            
            # Log the action
            log_activity(
                user=request.user,
                action_type='updated',
                object_name=f'Support Ticket #{ticket.id}',
                object_type='SupportTicket',
                object_id=ticket.id,
                details=f'Admin updated ticket status to {new_status}',
                request=request
            )
        
        # Handle reply
        form = TicketReplyForm(request.POST)
        if form.is_valid():
            reply = form.save(commit=False)
            reply.ticket = ticket
            reply.author = request.user
            reply.save()
            
            # Update ticket status to in_progress if it was open
            if ticket.status == 'open':
                ticket.status = 'in_progress'
                ticket.save()
            
            # Create notification for user
            from accounts.models import InstructorNotification
            InstructorNotification.objects.create(
                instructor=ticket.user,
                notification_type='general',
                title=f'Reply to Support Ticket #{ticket.id}',
                message=f'Admin replied to your support ticket: {ticket.subject}',
                admin_user=request.user,
            )
            
            messages.success(request, 'Reply added and user notified!')
            
            # Log the action
            log_activity(
                user=request.user,
                action_type='updated',
                object_name=f'Support Ticket #{ticket.id}',
                object_type='SupportTicket',
                object_id=ticket.id,
                details=f'Admin replied to ticket and notified user',
                request=request
            )
            
            return redirect('ticket_detail_admin', ticket_id=ticket.id)
    else:
        form = TicketReplyForm()
    
    # Get all replies
    replies = ticket.replies.all().order_by('created_at')
    
    # Assign ticket to admin if not already assigned
    if not ticket.assigned_to:
        ticket.assigned_to = request.user
        ticket.save()
    
    context = {
        'ticket': ticket,
        'replies': replies,
        'form': form,
        'status_choices': SupportTicket.STATUS_CHOICES,
    }
    
    return render(request, 'accounts/admin/ticket_detail.html', context)


@admin_required
@require_http_methods(["POST"])
def update_ticket_status_ajax(request, ticket_id):
    """AJAX endpoint to update ticket status"""
    from accounts.models import SupportTicket
    
    ticket = get_object_or_404(SupportTicket, id=ticket_id)
    new_status = request.POST.get('status')
    
    if new_status not in dict(SupportTicket.STATUS_CHOICES):
        return JsonResponse({'success': False, 'error': 'Invalid status'})
    
    ticket.status = new_status
    if new_status == 'resolved':
        ticket.resolved_at = timezone.now()
    ticket.save()
    
    # Log the action
    log_activity(
        user=request.user,
        action_type='updated',
        object_name=f'Support Ticket #{ticket.id}',
        object_type='SupportTicket',
        object_id=ticket.id,
        details=f'Admin updated ticket status to {new_status}',
        request=request
    )
    
    return JsonResponse({'success': True, 'status': new_status})


@admin_required
@require_http_methods(["POST"])
def assign_ticket_ajax(request, ticket_id):
    """AJAX endpoint to assign ticket to admin"""
    from accounts.models import SupportTicket
    
    ticket = get_object_or_404(SupportTicket, id=ticket_id)
    admin_id = request.POST.get('admin_id')
    
    if admin_id:
        admin = get_object_or_404(CustomUser, id=admin_id, role='admin')
        ticket.assigned_to = admin
        ticket.save()
        
        # Log the action
        log_activity(
            user=request.user,
            action_type='updated',
            object_name=f'Support Ticket #{ticket.id}',
            object_type='SupportTicket',
            object_id=ticket.id,
            details=f'Ticket assigned to {admin.get_full_name()}',
            request=request
        )
        
        return JsonResponse({'success': True, 'assigned_to': admin.get_full_name()})
    
    return JsonResponse({'success': False, 'error': 'No admin selected'})


@login_required(login_url='login')
@instructor_required
@require_http_methods(["POST"])
def export_instructor_analytics(request):
    """Export instructor quiz analytics as PDF or Excel - PER-COURSE MASTERY LOGIC"""
    from django.http import HttpResponse
    from datetime import datetime
    from collections import defaultdict
    
    format_type = request.POST.get('format', 'pdf')
    
    try:
        from courses.models import QuizAttempt
        from django.db.models import Max
        
        # Get quiz analytics data (same logic as dashboard)
        instructor_quiz_attempts = QuizAttempt.objects.filter(
            quiz__lesson__course__instructor=request.user
        ).select_related('student', 'quiz', 'quiz__lesson', 'quiz__lesson__course')
        
        if not instructor_quiz_attempts.exists():
            messages.error(request, 'No quiz data available for export.')
            return redirect('instructor_dashboard')
        
        # PER-COURSE MASTERY LOGIC: Group by BOTH student AND course, get MAX score per student per course
        student_course_scores = defaultdict(list)
        
        for attempt in instructor_quiz_attempts:
            key = (attempt.student.id, attempt.quiz.lesson.course.id)
            student_course_scores[key].append(attempt.score)
        
        # For each (student, course) pair, get the BEST score
        best_scores_per_student_per_course = []
        for (student_id, course_id), scores in student_course_scores.items():
            best_score = max(scores)
            best_scores_per_student_per_course.append({
                'student_id': student_id,
                'course_id': course_id,
                'best_score': best_score
            })
        
        # Prepare data for export
        export_data = []
        for entry in best_scores_per_student_per_course:
            student_id = entry['student_id']
            course_id = entry['course_id']
            best_score = entry['best_score']
            
            # Get student attempts for this course
            student_attempts = instructor_quiz_attempts.filter(
                student_id=student_id,
                quiz__lesson__course_id=course_id
            )
            
            if student_attempts.exists():
                # Count total attempts for this student in this course
                attempt_count = student_attempts.count()
                
                # Get the first attempt for student/course info
                first_attempt = student_attempts.first()
                
                export_data.append({
                    'student_name': first_attempt.student.get_full_name() or first_attempt.student.username,
                    'student_email': first_attempt.student.email,
                    'course_title': first_attempt.quiz.lesson.course.title,
                    'best_score': best_score,
                    'attempt_count': attempt_count,
                    'passed': 'Yes' if best_score >= 70 else 'No',
                })
        
        # Sort by best score (highest first)
        export_data.sort(key=lambda x: x['best_score'], reverse=True)
        
        # Calculate summary stats from BEST SCORES PER COURSE
        total_entries = len(best_scores_per_student_per_course)
        passed_entries = sum(1 for entry in best_scores_per_student_per_course if entry['best_score'] >= 70)
        average_score = sum(entry['best_score'] for entry in best_scores_per_student_per_course) / total_entries if total_entries > 0 else 0
        pass_rate = (passed_entries / total_entries * 100) if total_entries > 0 else 0
        
        summary_data = {
            'instructor_name': request.user.get_full_name() or request.user.username,
            'total_entries': total_entries,
            'passed_entries': passed_entries,
            'average_score': round(average_score, 1),
            'pass_rate': round(pass_rate, 1),
            'export_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'total_attempts': instructor_quiz_attempts.count()
        }
        
        if format_type == 'pdf':
            return export_analytics_pdf(export_data, summary_data)
        elif format_type == 'excel':
            return export_analytics_excel(export_data, summary_data)
        else:
            messages.error(request, 'Invalid export format.')
            return redirect('instructor_dashboard')
            
    except Exception as e:
        messages.error(request, f'Export failed: {str(e)}')
        return redirect('instructor_dashboard')


def export_analytics_pdf(export_data, summary_data):
    """Export analytics as PDF - PER-COURSE MASTERY LOGIC"""
    try:
        from reportlab.lib.pagesizes import letter, A4
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import inch
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
        from reportlab.lib import colors
        from io import BytesIO
        from django.http import HttpResponse
        
        # Create PDF in memory
        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter, topMargin=0.5*inch, bottomMargin=0.5*inch)
        elements = []
        
        # Styles
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=20,
            textColor=colors.HexColor('#667eea'),
            spaceAfter=12,
            alignment=1  # Center
        )
        
        # Title
        elements.append(Paragraph("Instructor Quiz Analytics Report", title_style))
        elements.append(Paragraph(f"Generated on {summary_data['export_date']}", styles['Normal']))
        elements.append(Spacer(1, 0.3*inch))
        
        # Summary Section
        elements.append(Paragraph("Summary Statistics (Per-Course Mastery)", styles['Heading2']))
        summary_table_data = [
            ['Instructor', summary_data['instructor_name']],
            ['Student-Course Combinations', str(summary_data['total_entries'])],
            ['Combinations Passed (≥70%)', f"{summary_data['passed_entries']} ({summary_data['pass_rate']}%)"],
            ['Average Best Score', f"{summary_data['average_score']}%"],
            ['Total Quiz Attempts', str(summary_data['total_attempts'])],
        ]
        
        summary_table = Table(summary_table_data, colWidths=[2.5*inch, 3*inch])
        summary_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#f8f9fa')),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ]))
        elements.append(summary_table)
        elements.append(Spacer(1, 0.3*inch))
        
        # Student Details Section
        elements.append(Paragraph("Student Performance Details (Best Scores per Course)", styles['Heading2']))
        
        if export_data:
            # Build student table
            student_data = [
                ['Student Name', 'Course', 'Best Score', 'Attempts', 'Status']
            ]
            
            for item in export_data:
                student_data.append([
                    item['student_name'][:25],  # Truncate long names
                    item['course_title'][:30],
                    f"{item['best_score']}%",
                    str(item['attempt_count']),
                    item['passed'],
                ])
            
            student_table = Table(student_data, colWidths=[1.8*inch, 2.2*inch, 1*inch, 0.8*inch, 0.8*inch])
            student_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#667eea')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 10),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
                ('FONTSIZE', (0, 1), (-1, -1), 9),
            ]))
            elements.append(student_table)
        
        # Build PDF
        doc.build(elements)
        
        # Return response
        buffer.seek(0)
        response = HttpResponse(buffer.getvalue(), content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="instructor_analytics_{summary_data["export_date"][:10]}.pdf"'
        return response
        
    except ImportError:
        from django.contrib import messages
        from django.shortcuts import redirect
        messages.error(request, 'PDF export requires reportlab. Please install it: pip install reportlab')
        return redirect('instructor_dashboard')


def export_analytics_excel(export_data, summary_data):
    """Export analytics as Excel - PER-COURSE MASTERY LOGIC"""
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill, Alignment
        from django.http import HttpResponse
        from io import BytesIO
        
        # Create workbook
        wb = Workbook()
        ws = wb.active
        ws.title = "Quiz Analytics"
        
        # Header styling
        header_font = Font(bold=True, color="FFFFFF")
        header_fill = PatternFill(start_color="667eea", end_color="667eea", fill_type="solid")
        
        # Summary section
        ws['A1'] = "Instructor Quiz Analytics Report"
        ws['A1'].font = Font(bold=True, size=16)
        ws['A3'] = "Summary Statistics (Per-Course Mastery)"
        ws['A3'].font = Font(bold=True, size=14)
        
        # Summary data
        ws['A4'] = "Instructor"
        ws['B4'] = summary_data['instructor_name']
        ws['A5'] = "Student-Course Combinations"
        ws['B5'] = summary_data['total_entries']
        ws['A6'] = "Combinations Passed (≥70%)"
        ws['B6'] = f"{summary_data['passed_entries']} ({summary_data['pass_rate']}%)"
        ws['A7'] = "Average Best Score"
        ws['B7'] = f"{summary_data['average_score']}%"
        ws['A8'] = "Total Quiz Attempts"
        ws['B8'] = summary_data['total_attempts']
        ws['A9'] = "Export Date"
        ws['B9'] = summary_data['export_date']
        
        # Student details header
        ws['A11'] = "Student Performance Details (Best Scores per Course)"
        ws['A11'].font = Font(bold=True, size=14)
        
        # Column headers
        headers = ['Student Name', 'Email', 'Course', 'Best Score', 'Attempts', 'Status']
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=13, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal='center')
        
        # Student data
        for row, item in enumerate(export_data, 14):
            ws.cell(row=row, column=1, value=item['student_name'])
            ws.cell(row=row, column=2, value=item['student_email'])
            ws.cell(row=row, column=3, value=item['course_title'])
            ws.cell(row=row, column=4, value=f"{item['best_score']}%")
            ws.cell(row=row, column=5, value=item['attempt_count'])
            ws.cell(row=row, column=6, value=item['passed'])
        
        # Auto-adjust column widths
        for column in ws.columns:
            max_length = 0
            column_letter = column[0].column_letter
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = min(max_length + 2, 50)
            ws.column_dimensions[column_letter].width = adjusted_width
        
        # Save to buffer
        buffer = BytesIO()
        wb.save(buffer)
        buffer.seek(0)
        
        # Return response
        response = HttpResponse(
            buffer.getvalue(),
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        response['Content-Disposition'] = f'attachment; filename="instructor_analytics_{summary_data["export_date"][:10]}.xlsx"'
        return response
        
    except ImportError:
        from django.contrib import messages
        from django.shortcuts import redirect
        messages.error(request, 'Excel export requires openpyxl. Please install it: pip install openpyxl')
        return redirect('instructor_dashboard')



@login_required(login_url='login')
@instructor_required
@require_http_methods(["GET"])
def export_quiz_performance_pdf(request):
    """Export quiz performance as professional PDF with logo and branding"""
    try:
        from reportlab.lib.pagesizes import letter
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import inch
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image
        from reportlab.lib import colors
        from reportlab.lib.enums import TA_CENTER, TA_LEFT
        from io import BytesIO
        from datetime import datetime
        from collections import defaultdict
        from courses.models import QuizAttempt
        
        # Get quiz data for instructor's courses
        instructor_quiz_attempts = QuizAttempt.objects.filter(
            quiz__lesson__course__instructor=request.user
        ).select_related('student', 'quiz', 'quiz__lesson', 'quiz__lesson__course')
        
        if not instructor_quiz_attempts.exists():
            messages.error(request, 'No quiz data available for export.')
            return redirect('instructor_dashboard')
        
        # Calculate per-course mastery data
        student_course_scores = defaultdict(list)
        for attempt in instructor_quiz_attempts:
            key = (attempt.student.id, attempt.quiz.lesson.course.id)
            student_course_scores[key].append(attempt.score)
        
        # Prepare export data
        export_data = []
        for (student_id, course_id), scores in student_course_scores.items():
            best_score = max(scores)
            attempt_count = len(scores)
            
            # Get student and course info
            student_attempts = instructor_quiz_attempts.filter(
                student_id=student_id,
                quiz__lesson__course_id=course_id
            )
            
            if student_attempts.exists():
                first_attempt = student_attempts.first()
                export_data.append({
                    'student_name': first_attempt.student.get_full_name() or first_attempt.student.username,
                    'course_title': first_attempt.quiz.lesson.course.title,
                    'best_score': best_score,
                    'attempt_count': attempt_count,
                })
        
        # Sort by best score (highest first)
        export_data.sort(key=lambda x: x['best_score'], reverse=True)
        
        # Create PDF
        buffer = BytesIO()
        doc = SimpleDocTemplate(
            buffer, 
            pagesize=letter,
            topMargin=0.75*inch,
            bottomMargin=0.75*inch,
            leftMargin=0.75*inch,
            rightMargin=0.75*inch
        )
        elements = []
        
        # Styles
        styles = getSampleStyleSheet()
        
        # Custom title style
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#667eea'),
            spaceAfter=6,
            alignment=TA_CENTER,
            fontName='Helvetica-Bold'
        )
        
        # Subtitle style
        subtitle_style = ParagraphStyle(
            'Subtitle',
            parent=styles['Normal'],
            fontSize=11,
            textColor=colors.HexColor('#6c757d'),
            spaceAfter=20,
            alignment=TA_CENTER
        )
        
        # Section header style
        section_style = ParagraphStyle(
            'SectionHeader',
            parent=styles['Heading2'],
            fontSize=14,
            textColor=colors.HexColor('#495057'),
            spaceAfter=12,
            spaceBefore=12,
            fontName='Helvetica-Bold'
        )
        
        # Platform branding
        elements.append(Paragraph("EduFlow", title_style))
        elements.append(Paragraph("Quiz Performance Report", subtitle_style))
        
        # Report metadata
        current_date = datetime.now().strftime('%B %d, %Y at %I:%M %p')
        instructor_name = request.user.get_full_name() or request.user.username
        
        metadata_style = ParagraphStyle(
            'Metadata',
            parent=styles['Normal'],
            fontSize=10,
            textColor=colors.HexColor('#6c757d'),
            alignment=TA_LEFT,
            spaceAfter=20
        )
        
        elements.append(Paragraph(f"<b>Instructor:</b> {instructor_name}", metadata_style))
        elements.append(Paragraph(f"<b>Generated:</b> {current_date}", metadata_style))
        elements.append(Spacer(1, 0.2*inch))
        
        # Summary statistics
        total_combinations = len(export_data)
        passed_count = sum(1 for item in export_data if item['best_score'] >= 70)
        average_score = sum(item['best_score'] for item in export_data) / total_combinations if total_combinations > 0 else 0
        pass_rate = (passed_count / total_combinations * 100) if total_combinations > 0 else 0
        
        elements.append(Paragraph("Summary Statistics", section_style))
        
        summary_data = [
            ['Metric', 'Value'],
            ['Total Student-Course Combinations', str(total_combinations)],
            ['Combinations Passed (≥70%)', f"{passed_count} ({pass_rate:.1f}%)"],
            ['Average Best Score', f"{average_score:.1f}%"],
            ['Total Quiz Attempts', str(instructor_quiz_attempts.count())],
        ]
        
        summary_table = Table(summary_data, colWidths=[3.5*inch, 2.5*inch])
        summary_table.setStyle(TableStyle([
            # Header row
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#667eea')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 11),
            ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            
            # Data rows
            ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#f8f9fa')),
            ('TEXTCOLOR', (0, 1), (-1, -1), colors.HexColor('#212529')),
            ('FONTNAME', (0, 1), (0, -1), 'Helvetica-Bold'),
            ('FONTNAME', (1, 1), (1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -1), 10),
            ('ALIGN', (0, 1), (0, -1), 'LEFT'),
            ('ALIGN', (1, 1), (1, -1), 'RIGHT'),
            ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#dee2e6')),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('TOPPADDING', (0, 1), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 1), (-1, -1), 8),
        ]))
        elements.append(summary_table)
        elements.append(Spacer(1, 0.3*inch))
        
        # Student performance details
        elements.append(Paragraph("Student Performance Details", section_style))
        
        if export_data:
            # Build performance table
            performance_data = [
                ['Student Name', 'Course', 'Best Score', 'Total Attempts']
            ]
            
            for item in export_data:
                performance_data.append([
                    item['student_name'][:30],  # Truncate long names
                    item['course_title'][:35],   # Truncate long titles
                    f"{item['best_score']:.1f}%",
                    str(item['attempt_count']),
                ])
            
            performance_table = Table(
                performance_data, 
                colWidths=[2*inch, 2.5*inch, 1*inch, 1*inch]
            )
            performance_table.setStyle(TableStyle([
                # Header row
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#667eea')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 10),
                ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                
                # Data rows - alternating colors
                ('BACKGROUND', (0, 1), (-1, -1), colors.white),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8f9fa')]),
                ('TEXTCOLOR', (0, 1), (-1, -1), colors.HexColor('#212529')),
                ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 1), (-1, -1), 9),
                ('ALIGN', (0, 1), (1, -1), 'LEFT'),
                ('ALIGN', (2, 1), (-1, -1), 'CENTER'),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#dee2e6')),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('TOPPADDING', (0, 1), (-1, -1), 6),
                ('BOTTOMPADDING', (0, 1), (-1, -1), 6),
            ]))
            elements.append(performance_table)
        
        # Footer
        elements.append(Spacer(1, 0.3*inch))
        footer_style = ParagraphStyle(
            'Footer',
            parent=styles['Normal'],
            fontSize=8,
            textColor=colors.HexColor('#6c757d'),
            alignment=TA_CENTER
        )
        elements.append(Paragraph(
            f"Generated by EduFlow Learning Management System | {current_date}",
            footer_style
        ))
        
        # Build PDF
        doc.build(elements)
        
        # Return response
        buffer.seek(0)
        response = HttpResponse(buffer.getvalue(), content_type='application/pdf')
        filename = f"quiz_performance_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response
        
    except ImportError as e:
        messages.error(request, f'PDF export requires reportlab. Please install it: pip install reportlab')
        return redirect('instructor_dashboard')
    except Exception as e:
        messages.error(request, f'Export failed: {str(e)}')
        return redirect('instructor_dashboard')


@login_required(login_url='login')
@instructor_required
@require_http_methods(["GET"])
def export_quiz_performance_excel(request):
    """Export quiz performance as professional Excel file"""
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
        from openpyxl.utils import get_column_letter
        from io import BytesIO
        from datetime import datetime
        from collections import defaultdict
        from courses.models import QuizAttempt
        
        # Get quiz data for instructor's courses
        instructor_quiz_attempts = QuizAttempt.objects.filter(
            quiz__lesson__course__instructor=request.user
        ).select_related('student', 'quiz', 'quiz__lesson', 'quiz__lesson__course')
        
        if not instructor_quiz_attempts.exists():
            messages.error(request, 'No quiz data available for export.')
            return redirect('instructor_dashboard')
        
        # Calculate per-course mastery data
        student_course_scores = defaultdict(list)
        for attempt in instructor_quiz_attempts:
            key = (attempt.student.id, attempt.quiz.lesson.course.id)
            student_course_scores[key].append(attempt.score)
        
        # Prepare export data
        export_data = []
        for (student_id, course_id), scores in student_course_scores.items():
            best_score = max(scores)
            attempt_count = len(scores)
            
            # Get student and course info
            student_attempts = instructor_quiz_attempts.filter(
                student_id=student_id,
                quiz__lesson__course_id=course_id
            )
            
            if student_attempts.exists():
                first_attempt = student_attempts.first()
                export_data.append({
                    'student_name': first_attempt.student.get_full_name() or first_attempt.student.username,
                    'course_title': first_attempt.quiz.lesson.course.title,
                    'best_score': best_score,
                    'attempt_count': attempt_count,
                })
        
        # Sort by best score (highest first)
        export_data.sort(key=lambda x: x['best_score'], reverse=True)
        
        # Create workbook
        wb = Workbook()
        ws = wb.active
        ws.title = "Quiz Performance"
        
        # Styling
        title_font = Font(name='Calibri', size=20, bold=True, color="667eea")
        header_font = Font(name='Calibri', size=11, bold=True, color="FFFFFF")
        header_fill = PatternFill(start_color="667eea", end_color="667eea", fill_type="solid")
        section_font = Font(name='Calibri', size=14, bold=True, color="495057")
        
        border_style = Border(
            left=Side(style='thin', color='dee2e6'),
            right=Side(style='thin', color='dee2e6'),
            top=Side(style='thin', color='dee2e6'),
            bottom=Side(style='thin', color='dee2e6')
        )
        
        # Title
        ws['A1'] = "EduFlow - Quiz Performance Report"
        ws['A1'].font = title_font
        ws.merge_cells('A1:D1')
        ws['A1'].alignment = Alignment(horizontal='center', vertical='center')
        
        # Metadata
        current_date = datetime.now().strftime('%B %d, %Y at %I:%M %p')
        instructor_name = request.user.get_full_name() or request.user.username
        
        ws['A3'] = "Instructor:"
        ws['B3'] = instructor_name
        ws['A3'].font = Font(bold=True)
        
        ws['A4'] = "Generated:"
        ws['B4'] = current_date
        ws['A4'].font = Font(bold=True)
        
        # Summary statistics
        total_combinations = len(export_data)
        passed_count = sum(1 for item in export_data if item['best_score'] >= 70)
        average_score = sum(item['best_score'] for item in export_data) / total_combinations if total_combinations > 0 else 0
        pass_rate = (passed_count / total_combinations * 100) if total_combinations > 0 else 0
        
        ws['A6'] = "Summary Statistics"
        ws['A6'].font = section_font
        ws.merge_cells('A6:D6')
        
        # Summary table
        summary_start_row = 7
        summary_headers = ['Metric', 'Value']
        for col, header in enumerate(summary_headers, 1):
            cell = ws.cell(row=summary_start_row, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal='center', vertical='center')
            cell.border = border_style
        
        summary_data = [
            ['Total Student-Course Combinations', total_combinations],
            ['Combinations Passed (≥70%)', f"{passed_count} ({pass_rate:.1f}%)"],
            ['Average Best Score', f"{average_score:.1f}%"],
            ['Total Quiz Attempts', instructor_quiz_attempts.count()],
        ]
        
        for row_idx, (metric, value) in enumerate(summary_data, summary_start_row + 1):
            ws.cell(row=row_idx, column=1, value=metric).border = border_style
            ws.cell(row=row_idx, column=1).font = Font(bold=True)
            ws.cell(row=row_idx, column=2, value=value).border = border_style
            ws.cell(row=row_idx, column=2).alignment = Alignment(horizontal='right')
        
        # Student performance details
        detail_start_row = summary_start_row + len(summary_data) + 3
        ws.cell(row=detail_start_row - 1, column=1, value="Student Performance Details").font = section_font
        ws.merge_cells(f'A{detail_start_row - 1}:D{detail_start_row - 1}')
        
        # Performance table headers
        performance_headers = ['Student Name', 'Course', 'Best Score', 'Total Attempts']
        for col, header in enumerate(performance_headers, 1):
            cell = ws.cell(row=detail_start_row, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal='center', vertical='center')
            cell.border = border_style
        
        # Performance data
        for row_idx, item in enumerate(export_data, detail_start_row + 1):
            ws.cell(row=row_idx, column=1, value=item['student_name']).border = border_style
            ws.cell(row=row_idx, column=2, value=item['course_title']).border = border_style
            ws.cell(row=row_idx, column=3, value=f"{item['best_score']:.1f}%").border = border_style
            ws.cell(row=row_idx, column=3).alignment = Alignment(horizontal='center')
            ws.cell(row=row_idx, column=4, value=item['attempt_count']).border = border_style
            ws.cell(row=row_idx, column=4).alignment = Alignment(horizontal='center')
            
            # Alternate row colors
            if row_idx % 2 == 0:
                for col in range(1, 5):
                    ws.cell(row=row_idx, column=col).fill = PatternFill(
                        start_color="f8f9fa", end_color="f8f9fa", fill_type="solid"
                    )
        
        # Auto-adjust column widths
        for col in range(1, 5):
            max_length = 0
            column_letter = get_column_letter(col)
            for row in ws[column_letter]:
                try:
                    if len(str(row.value)) > max_length:
                        max_length = len(str(row.value))
                except:
                    pass
            adjusted_width = min(max_length + 3, 50)
            ws.column_dimensions[column_letter].width = adjusted_width
        
        # Save to buffer
        buffer = BytesIO()
        wb.save(buffer)
        buffer.seek(0)
        
        # Return response
        response = HttpResponse(
            buffer.getvalue(),
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        filename = f"quiz_performance_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response
        
    except ImportError as e:
        messages.error(request, f'Excel export requires openpyxl. Please install it: pip install openpyxl')
        return redirect('instructor_dashboard')
    except Exception as e:
        messages.error(request, f'Export failed: {str(e)}')
        return redirect('instructor_dashboard')
