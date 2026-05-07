from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_protect
from django.db.models import Q, Count, Prefetch
from django.http import JsonResponse, Http404
from .models import Course, Lesson, Enrollment, LessonProgress, Category
from .utils import get_embed_url
from accounts.decorators import instructor_required, student_required, verified_instructor_required


@login_required(login_url='login')
def course_detail(request, slug):
    """Course detail page with enrollment option"""
    try:
        # Allow admins to view any course, students can only view published courses
        if request.user.is_admin_user:
            course = get_object_or_404(Course, slug=slug)
        else:
            course = get_object_or_404(Course, slug=slug, status='published')
    except:
        # If course not found, redirect to debug page with helpful message
        messages.error(request, f'Course with slug "{slug}" not found. Check available courses below.')
        return redirect('debug_courses')
    
    # Check if student is enrolled (only for non-admin users)
    enrollment = None
    if not request.user.is_admin_user:
        enrollment = Enrollment.objects.filter(
            student=request.user,
            course=course
        ).first()
    
    lessons = course.lessons.all().order_by('order')
    
    context = {
        'course': course,
        'enrollment': enrollment,
        'lessons': lessons,
        'student_count': course.student_count,
        'is_admin_view': request.user.is_admin_user,
    }
    
    return render(request, 'courses/course_detail.html', context)


@login_required(login_url='login')
def course_detail_by_id(request, course_id):
    """Course detail page accessed by ID - redirects to slug-based URL"""
    course = get_object_or_404(Course, id=course_id)
    
    # Allow admins to view any course, students can only view published courses
    if not request.user.is_admin_user and course.status != 'published':
        raise Http404("Course not found")
    
    return redirect('course_detail', slug=course.slug)


@login_required(login_url='login')
@student_required
@require_http_methods(["POST"])
def enroll_course(request, slug):
    """Enroll student in a course"""
    course = get_object_or_404(Course, slug=slug, status='published')
    
    # Check if already enrolled
    if Enrollment.objects.filter(student=request.user, course=course).exists():
        messages.warning(request, 'You are already enrolled in this course.')
        return redirect('course_detail', slug=slug)
    
    # Create enrollment
    enrollment = Enrollment.objects.create(
        student=request.user,
        course=course,
        status='active'
    )
    
    messages.success(request, f'Successfully enrolled in {course.title}!')
    return redirect('course_detail', slug=slug)


@login_required(login_url='login')
@student_required
def lesson_view(request, slug, lesson_id):
    """View lesson content with review mode for completed lessons"""
    course = get_object_or_404(Course, slug=slug, status='published')
    lesson = get_object_or_404(Lesson, id=lesson_id, course=course)
    
    # Check enrollment
    enrollment = get_object_or_404(Enrollment, student=request.user, course=course)
    
    # Get or create lesson progress
    progress, created = LessonProgress.objects.get_or_create(
        student=request.user,
        lesson=lesson
    )
    
    # Get all lessons for navigation (ordered by order field)
    lessons = course.lessons.all().order_by('order')
    
    # Find next and previous lessons using order field (more reliable)
    next_lesson = course.lessons.filter(order__gt=lesson.order).order_by('order').first()
    prev_lesson = course.lessons.filter(order__lt=lesson.order).order_by('-order').first()
    
    # Check if lesson is completed and quiz status
    is_lesson_completed = progress.is_completed
    quiz_passed = False
    best_quiz_score = None
    quiz_attempts_count = 0
    
    # Safely check if lesson has a quiz
    try:
        lesson_quiz = lesson.quiz
        has_quiz = True
    except:
        lesson_quiz = None
        has_quiz = False
    
    if has_quiz:
        from courses.models import QuizAttempt
        # Get best quiz attempt for this student
        best_attempt = QuizAttempt.objects.filter(
            student=request.user,
            quiz=lesson_quiz,
            is_passed=True
        ).order_by('-score').first()
        
        if best_attempt:
            quiz_passed = True
            best_quiz_score = best_attempt.score
        
        # Count total attempts
        quiz_attempts_count = QuizAttempt.objects.filter(
            student=request.user,
            quiz=lesson_quiz
        ).count()
    
    # Determine review mode status
    is_review_mode = is_lesson_completed and (not has_quiz or quiz_passed)
    
    # Debug info (remove in production)
    import logging
    logger = logging.getLogger(__name__)
    logger.info(f"Current lesson: {lesson.title} (ID: {lesson.id}, Order: {lesson.order})")
    logger.info(f"Review mode: {is_review_mode}, Lesson completed: {is_lesson_completed}, Quiz passed: {quiz_passed}")
    if next_lesson:
        logger.info(f"Next lesson: {next_lesson.title} (ID: {next_lesson.id}, Order: {next_lesson.order})")
    else:
        logger.info("No next lesson found")
    
    # Get current lesson index for template (if needed)
    lesson_ids = list(lessons.values_list('id', flat=True))
    current_index = lesson_ids.index(lesson.id) if lesson.id in lesson_ids else 0
    
    # Get completion status for all lessons (for sidebar checkmarks)
    completed_lesson_ids = LessonProgress.objects.filter(
        student=request.user,
        lesson__course=course,
        is_completed=True
    ).values_list('lesson_id', flat=True)
    
    # Video URL is already in embed format (converted by model save method)
    embed_url = lesson.video_url
    
    context = {
        'course': course,
        'lesson': lesson,
        'embed_url': embed_url,
        'progress': progress,
        'enrollment': enrollment,
        'next_lesson': next_lesson,
        'prev_lesson': prev_lesson,
        'lessons': lessons,
        'current_index': current_index,
        'completed_lesson_ids': list(completed_lesson_ids),
        # Review mode context
        'is_review_mode': is_review_mode,
        'is_lesson_completed': is_lesson_completed,
        'quiz_passed': quiz_passed,
        'best_quiz_score': best_quiz_score,
        'quiz_attempts_count': quiz_attempts_count,
        'has_quiz': has_quiz,
    }
    
    return render(request, 'courses/lesson_view.html', context)


@login_required(login_url='login')
@student_required
@require_http_methods(["POST"])
def mark_lesson_complete(request, lesson_id):
    """Mark lesson as completed - signals will handle course completion and certificate generation"""
    from django.db import transaction
    from django.utils import timezone
    import json
    
    lesson = get_object_or_404(Lesson, id=lesson_id)
    
    # Verify enrollment
    enrollment = get_object_or_404(
        Enrollment,
        student=request.user,
        course=lesson.course
    )
    
    # Check if this is a course completion request
    try:
        body = json.loads(request.body) if request.body else {}
        complete_course_request = body.get('complete_course', False)
    except:
        complete_course_request = False
    
    with transaction.atomic():
        # If it's a course completion request, check if all lessons are completed
        if complete_course_request:
            total_lessons = lesson.course.lessons.count()
            completed_lessons = LessonProgress.objects.filter(
                student=request.user,
                lesson__course=lesson.course,
                is_completed=True
            ).count()
            
            if completed_lessons < total_lessons:
                return JsonResponse({
                    'success': False,
                    'message': f'Please complete all {total_lessons} lessons before finishing the course. You have completed {completed_lessons} lessons.',
                    'progress': enrollment.progress_percentage,
                    'course_completed': False
                })
            
            # If all lessons are completed, ensure enrollment is marked as completed
            if enrollment.status != 'completed':
                enrollment.status = 'completed'
                enrollment.progress_percentage = 100
                enrollment.completed_at = timezone.now()
                enrollment.save()
        else:
            # Regular lesson completion
            progress, created = LessonProgress.objects.get_or_create(
                student=request.user,
                lesson=lesson
            )
            
            # Only update if not already completed
            if not progress.is_completed:
                progress.is_completed = True
                progress.completed_at = timezone.now()
                progress.save()  # This will trigger the signal to check course completion
        
        # Get updated enrollment data (may have been updated by signal)
        enrollment.refresh_from_db()
        
        # Calculate lesson completion stats
        total_lessons = lesson.course.lessons.count()
        completed_lessons = LessonProgress.objects.filter(
            student=request.user,
            lesson__course=lesson.course,
            is_completed=True
        ).count()
        
        # Check if course was completed and certificate generated
        course_completed = enrollment.status == 'completed'
        certificate_generated = False
        certificate_id = None
        
        if course_completed:
            from courses.models import Certificate
            certificate = Certificate.objects.filter(
                student=request.user,
                course=lesson.course
            ).first()
            
            if certificate:
                certificate_generated = True
                certificate_id = certificate.id
        
        # Check if this was the last lesson to be completed
        is_last_lesson = (completed_lessons == total_lessons) and not course_completed
    
    return JsonResponse({
        'success': True,
        'lesson_id': lesson.id,
        'progress_percentage': enrollment.progress_percentage,
        'completed_lessons': completed_lessons,
        'total_lessons': total_lessons,
        'course_completed': course_completed,
        'certificate_generated': certificate_generated,
        'certificate_id': certificate_id,
        'is_last_lesson': is_last_lesson,
        'message': 'Course completed successfully!' if course_completed else 'Lesson completed successfully!'
    })


@login_required(login_url='login')
@verified_instructor_required
def create_course(request):
    """Create a new course - Auto-fetch categories and set default status to draft"""
    if request.method == 'POST':
        title = request.POST.get('title')
        description = request.POST.get('description')
        category_id = request.POST.get('category')
        price_type = request.POST.get('price_type', 'free')
        price = request.POST.get('price', 0)
        
        # Validate required fields
        if not title or not description:
            messages.error(request, 'Title and description are required.')
            categories = Category.objects.all()
            return render(request, 'courses/create_course.html', {'categories': categories})
        
        # Get category if provided
        category = None
        if category_id:
            try:
                category = Category.objects.get(id=category_id)
            except Category.DoesNotExist:
                messages.error(request, 'Selected category does not exist.')
                categories = Category.objects.all()
                return render(request, 'courses/create_course.html', {'categories': categories})
        
        # Create course with default status 'draft'
        try:
            course = Course.objects.create(
                title=title,
                description=description,
                instructor=request.user,
                category=category,
                price_type=price_type,
                price=price if price_type == 'paid' else 0,
                status='draft',  # Default to draft - instructor must submit for approval
                # slug will be auto-generated by model's save() method
            )
            
            # Handle thumbnail upload
            if 'thumbnail' in request.FILES:
                course.thumbnail = request.FILES['thumbnail']
                course.save()
            
            messages.success(request, f'Course "{title}" created as draft! Add lessons and submit for approval when ready.')
            # Redirect to curriculum builder
            return redirect('manage_curriculum', course_id=course.id)
        
        except Exception as e:
            messages.error(request, f'Error creating course: {str(e)}')
            categories = Category.objects.all()
            return render(request, 'courses/create_course.html', {'categories': categories})
    
    # Auto-fetch all categories from database
    categories = Category.objects.all()
    context = {
        'categories': categories,
    }
    return render(request, 'courses/create_course.html', context)


@login_required(login_url='login')
@instructor_required
def manage_curriculum(request, course_id):
    """Manage course curriculum - Add and organize lessons"""
    course = get_object_or_404(Course, id=course_id, instructor=request.user)
    lessons = course.lessons.all().order_by('order')
    
    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        description = request.POST.get('description', '').strip()
        content_type = request.POST.get('content_type', 'video')
        duration_minutes = request.POST.get('duration_minutes', 0)
        
        # Validate required fields
        if not title:
            messages.error(request, 'Lesson title is required.')
            context = {
                'course': course,
                'lessons': lessons,
                'total_duration': sum(lesson.duration_minutes for lesson in lessons),
            }
            return render(request, 'courses/manage_curriculum.html', context)
        
        # Validate duration is positive
        try:
            duration_minutes = int(duration_minutes)
            if duration_minutes < 0:
                messages.error(request, 'Duration must be a positive number.')
                context = {
                    'course': course,
                    'lessons': lessons,
                    'total_duration': sum(lesson.duration_minutes for lesson in lessons),
                }
                return render(request, 'courses/manage_curriculum.html', context)
        except (ValueError, TypeError):
            duration_minutes = 0
        
        # Validate content based on type
        if content_type == 'video':
            video_url = request.POST.get('video_url', '').strip()
            if not video_url:
                messages.error(request, 'Video URL is required for video lessons.')
                context = {
                    'course': course,
                    'lessons': lessons,
                    'total_duration': sum(lesson.duration_minutes for lesson in lessons),
                }
                return render(request, 'courses/manage_curriculum.html', context)
            
            # Validate URL format
            if not (video_url.startswith('http://') or video_url.startswith('https://')):
                messages.error(request, 'Please enter a valid URL starting with http:// or https://')
                context = {
                    'course': course,
                    'lessons': lessons,
                    'total_duration': sum(lesson.duration_minutes for lesson in lessons),
                }
                return render(request, 'courses/manage_curriculum.html', context)
        
        elif content_type == 'text':
            text_content = request.POST.get('text_content', '').strip()
            if not text_content:
                messages.error(request, 'Lesson content is required for text lessons.')
                context = {
                    'course': course,
                    'lessons': lessons,
                    'total_duration': sum(lesson.duration_minutes for lesson in lessons),
                }
                return render(request, 'courses/manage_curriculum.html', context)
        
        elif content_type == 'pdf':
            pdf_file = request.FILES.get('pdf_file')
            if not pdf_file:
                messages.error(request, 'PDF file is required for PDF lessons.')
                context = {
                    'course': course,
                    'lessons': lessons,
                    'total_duration': sum(lesson.duration_minutes for lesson in lessons),
                }
                return render(request, 'courses/manage_curriculum.html', context)
            
            # Validate PDF file size (max 50MB)
            if pdf_file.size > 50 * 1024 * 1024:
                messages.error(request, 'PDF file size must be less than 50MB.')
                context = {
                    'course': course,
                    'lessons': lessons,
                    'total_duration': sum(lesson.duration_minutes for lesson in lessons),
                }
                return render(request, 'courses/manage_curriculum.html', context)
        
        # Auto-increment lesson order (next available number)
        next_order = course.lessons.count() + 1
        
        # Create lesson with auto-incremented order
        lesson_data = {
            'course': course,
            'title': title,
            'description': description,
            'content_type': content_type,
            'duration_minutes': duration_minutes,
            'order': next_order
        }
        
        # Add content based on type
        if content_type == 'video':
            lesson_data['video_url'] = request.POST.get('video_url')
            # URL conversion happens automatically in model's save() method
        elif content_type == 'text':
            lesson_data['text_content'] = request.POST.get('text_content')
        elif content_type == 'pdf':
            lesson_data['pdf_file'] = request.FILES.get('pdf_file')
        
        try:
            lesson = Lesson.objects.create(**lesson_data)
            messages.success(request, f'✓ Lesson "{title}" added successfully! (Order: {next_order})')
        except Exception as e:
            messages.error(request, f'Error creating lesson: {str(e)}')
        
        return redirect('manage_curriculum', course_id=course.id)
    
    # GET request - display curriculum management page
    context = {
        'course': course,
        'lessons': lessons,
        'total_duration': sum(lesson.duration_minutes for lesson in lessons),
        'next_order': lessons.count() + 1,  # Pass next order to template
    }
    return render(request, 'courses/manage_curriculum.html', context)


@login_required(login_url='login')
@verified_instructor_required
def edit_course(request, course_id):
    """Edit course details"""
    course = get_object_or_404(Course, id=course_id, instructor=request.user)
    
    if request.method == 'POST':
        course.title = request.POST.get('title', course.title)
        course.description = request.POST.get('description', course.description)
        course.price_type = request.POST.get('price_type', course.price_type)
        
        if course.price_type == 'paid':
            course.price = request.POST.get('price', course.price)
        else:
            course.price = 0
        
        if 'thumbnail' in request.FILES:
            course.thumbnail = request.FILES['thumbnail']
        
        category_id = request.POST.get('category')
        if category_id:
            course.category = get_object_or_404(Category, id=category_id)
        
        course.save()
        messages.success(request, 'Course updated successfully!')
        return redirect('edit_course', course_id=course.id)
    
    categories = Category.objects.all()
    lessons = course.lessons.all().order_by('order')
    enrolled_students = Enrollment.objects.filter(course=course, status='active')
    
    context = {
        'course': course,
        'categories': categories,
        'lessons': lessons,
        'enrolled_students': enrolled_students,
    }
    
    return render(request, 'courses/edit_course.html', context)


@login_required(login_url='login')
@login_required(login_url='login')
@verified_instructor_required
@csrf_protect
@require_http_methods(["POST"])
def delete_course(request, course_id):
    """Delete a course with professional validation logic"""
    course = get_object_or_404(Course, id=course_id, instructor=request.user)
    course_title = course.title
    
    # Check if course has any enrolled students
    from .models import Enrollment
    enrolled_students_count = Enrollment.objects.filter(course=course).count()
    
    if enrolled_students_count > 0:
        # Prevent deletion if students are enrolled
        messages.error(
            request, 
            f'You cannot delete a course with active students. '
            f'"{course_title}" has {enrolled_students_count} enrolled student{"s" if enrolled_students_count != 1 else ""}. '
            f'Please unpublish it instead to stop new enrollments.'
        )
        return redirect('instructor_my_courses')
    
    # If no students enrolled, proceed with deletion
    try:
        # Django's CASCADE will automatically delete related lessons, quizzes, etc.
        course.delete()
        messages.success(
            request, 
            f'Course "{course_title}" has been permanently deleted. '
            f'All related lessons and quizzes have been removed.'
        )
    except Exception as e:
        messages.error(request, f'Error deleting course: {str(e)}')
    
    return redirect('instructor_my_courses')


@login_required(login_url='login')
@verified_instructor_required
def add_lesson(request, course_id):
    """Add a lesson to a course"""
    course = get_object_or_404(Course, id=course_id, instructor=request.user)
    
    if request.method == 'POST':
        title = request.POST.get('title')
        description = request.POST.get('description')
        content_type = request.POST.get('content_type', 'text')
        order = request.POST.get('order', course.lessons.count() + 1)
        duration_minutes = request.POST.get('duration_minutes', 0)
        generate_quiz = request.POST.get('generate_quiz') == 'true'
        
        # Prepare lesson data
        lesson_data = {
            'course': course,
            'title': title,
            'description': description,
            'content_type': content_type,
            'order': order,
            'duration_minutes': int(duration_minutes) if duration_minutes else 0
        }
        
        # Add content based on type
        if content_type == 'video':
            # Check if video file is uploaded (preferred)
            if 'video_file' in request.FILES:
                # Video file will be added after lesson creation
                pass
            else:
                # Fallback to video URL (legacy)
                video_url = request.POST.get('video_url', '').strip()
                if video_url:
                    lesson_data['video_url'] = video_url
        elif content_type == 'text':
            text_content = request.POST.get('text_content', '').strip()
            if text_content:
                lesson_data['text_content'] = text_content
        
        # Create lesson with all data at once
        lesson = Lesson.objects.create(**lesson_data)
        
        # Handle file uploads separately (can't be in create())
        if content_type == 'video' and 'video_file' in request.FILES:
            lesson.video_file = request.FILES['video_file']
            lesson.save()
        elif content_type == 'pdf' and 'pdf_file' in request.FILES:
            lesson.pdf_file = request.FILES['pdf_file']
            lesson.save()
        
        messages.success(request, f'Lesson "{title}" added successfully!')
        
        # If AI quiz generation requested, redirect to quiz generation
        if generate_quiz:
            return redirect('generate_quiz_ai', lesson_id=lesson.id)
        
        # Redirect to course detail page to see the video immediately
        return redirect('course_detail', slug=course.slug)
    
    lessons_count = course.lessons.count()
    return render(request, 'courses/add_lesson.html', {
        'course': course,
        'next_order': lessons_count + 1
    })


@login_required(login_url='login')
@verified_instructor_required
def edit_lesson(request, lesson_id):
    """Edit a lesson"""
    lesson = get_object_or_404(Lesson, id=lesson_id)
    
    # Verify instructor ownership
    if lesson.course.instructor != request.user:
        messages.error(request, 'You do not have permission to edit this lesson.')
        return redirect('instructor_dashboard')
    
    if request.method == 'POST':
        lesson.title = request.POST.get('title', lesson.title)
        lesson.description = request.POST.get('description', lesson.description)
        lesson.content_type = request.POST.get('content_type', lesson.content_type)
        lesson.order = request.POST.get('order', lesson.order)
        
        if lesson.content_type == 'video':
            # Check if video file is uploaded (preferred)
            if 'video_file' in request.FILES:
                lesson.video_file = request.FILES['video_file']
                # Clear video URL if file is uploaded
                lesson.video_url = None
            else:
                # Fallback to video URL (legacy)
                video_url = request.POST.get('video_url', '').strip()
                if video_url:
                    lesson.video_url = video_url
        elif lesson.content_type == 'pdf':
            if 'pdf_file' in request.FILES:
                lesson.pdf_file = request.FILES['pdf_file']
        elif lesson.content_type == 'text':
            lesson.text_content = request.POST.get('text_content')
        
        lesson.duration_minutes = request.POST.get('duration_minutes', 0)
        lesson.save()
        
        messages.success(request, 'Lesson updated successfully!')
        return redirect('edit_course', course_id=lesson.course.id)
    
    return render(request, 'courses/edit_lesson.html', {'lesson': lesson})


@login_required(login_url='login')
@verified_instructor_required
@csrf_protect
@require_http_methods(["POST"])
def delete_lesson(request, lesson_id):
    """Delete a lesson"""
    lesson = get_object_or_404(Lesson, id=lesson_id)
    
    if lesson.course.instructor != request.user:
        messages.error(request, 'You do not have permission to delete this lesson.')
        return redirect('instructor_dashboard')
    
    course_id = lesson.course.id
    lesson.delete()
    messages.success(request, 'Lesson deleted successfully!')
    return redirect('edit_course', course_id=course_id)


@login_required(login_url='login')
@instructor_required
def publish_course(request, course_id):
    """Publish a course"""
    course = get_object_or_404(Course, id=course_id, instructor=request.user)
    
    if course.lessons.count() == 0:
        messages.error(request, 'Please add at least one lesson before publishing.')
        return redirect('edit_course', course_id=course.id)
    
    course.status = 'published'
    course.save()
    messages.success(request, 'Course published successfully!')
    return redirect('edit_course', course_id=course.id)


@login_required(login_url='login')
@instructor_required
@require_http_methods(["POST"])
@csrf_protect
def generate_ai_quiz_api(request, lesson_id):
    """
    Generate AI quiz with dynamic question count based on lesson description length.
    Shows actual error messages from API for debugging.
    """
    from .ai_quiz_generator import generate_quiz_from_lesson
    from .models import Quiz, Question, QuestionOption
    from django.db import transaction
    import logging
    
    logger = logging.getLogger(__name__)
    
    try:
        lesson = get_object_or_404(Lesson, id=lesson_id, course__instructor=request.user)
        
        logger.info(f"Generating quiz for lesson {lesson_id}: {lesson.title}")
        logger.info(f"Lesson description length: {len(lesson.description) if lesson.description else 0} characters")
        
        # Generate questions with DYNAMIC question count (1, 3, or 5 based on description length)
        # Pass None to let the function calculate the count automatically
        questions_data, status_message = generate_quiz_from_lesson(lesson, num_questions=None)
        
        if not questions_data:
            # Return actual error message from API
            logger.error(f"Quiz generation failed: {status_message}")
            return JsonResponse({
                'success': False,
                'error': status_message,  # Show actual error to user
                'content_type': 'lesson_description'
            }, status=400)
        
        # Save questions to database
        with transaction.atomic():
            # Get or create quiz
            quiz, created = Quiz.objects.get_or_create(
                lesson=lesson,
                defaults={
                    'passing_score': 70,
                    'max_attempts': 3,
                    'shuffle_questions': True,
                    'is_active': True
                }
            )
            
            # Delete old questions if quiz already exists
            if not created:
                old_question_count = quiz.questions.count()
                quiz.questions.all().delete()  # Cascades to QuestionOption
                logger.info(f"Deleted {old_question_count} old questions")
            
            # Create new questions
            for idx, q_data in enumerate(questions_data, 1):
                # Create question
                question = Question.objects.create(
                    quiz=quiz,
                    text=q_data['question'],
                    order=idx,
                    is_ai_generated=True
                )
                
                # Validate options
                options_list = q_data['options']
                
                if len(options_list) != 4:
                    logger.error(f"Question {idx} has {len(options_list)} options, expected 4")
                    continue
                
                # Validate exactly 1 correct answer
                correct_count = sum(1 for opt in options_list if opt.get('is_correct', False))
                if correct_count != 1:
                    logger.error(f"Question {idx} has {correct_count} correct answers, expected 1")
                    continue
                
                # Create options for this question
                for opt_idx, option_data in enumerate(options_list, 1):
                    QuestionOption.objects.create(
                        question=question,
                        text=option_data['text'],
                        is_correct=option_data.get('is_correct', False),
                        explanation=q_data.get('explanation', ''),
                        order=opt_idx
                    )
                
                logger.debug(f"Created question {idx} with 4 options (question ID: {question.id})")
        
        logger.info(f"✅ Successfully created quiz with {len(questions_data)} questions for lesson {lesson_id}")
        
        return JsonResponse({
            'success': True,
            'message': status_message,  # Shows "Successfully generated X questions"
            'quiz_id': quiz.id,
            'question_count': len(questions_data),
            'content_source': 'lesson_description'
        })
        
    except Lesson.DoesNotExist:
        logger.error(f"Lesson {lesson_id} not found")
        return JsonResponse({
            'success': False,
            'error': 'Lesson not found'
        }, status=404)
    except Exception as e:
        # Return actual exception message to user for debugging
        logger.error(f"Error generating quiz for lesson {lesson_id}: {str(e)}", exc_info=True)
        return JsonResponse({
            'success': False,
            'error': f'Error: {str(e)}'  # Show actual error
        }, status=500)
        
        logger.info(f"Successfully created STRICT quiz with {len(questions_data)} questions for lesson {lesson_id}")
        
        # Create success message with strict content source info
        success_message = f'AI has successfully generated a {len(questions_data)}-question assessment using STRICT content mapping. {status_message}'
        
        return JsonResponse({
            'success': True,
            'message': success_message,
            'quiz_id': quiz.id,
            'question_count': len(questions_data),
            'content_source': status_message,
            'content_type': lesson.content_type,
            'strict_mode': True
        })
        
    except Lesson.DoesNotExist:
        logger.error(f"Lesson {lesson_id} not found")
        return JsonResponse({
            'success': False,
            'error': 'Lesson not found'
        }, status=404)
    except Exception as e:
        logger.error(f"Error generating STRICT quiz for lesson {lesson_id}: {type(e).__name__}: {str(e)}", exc_info=True)
        return JsonResponse({
            'success': False,
            'error': f'Error generating quiz: {str(e)}',
            'content_type': getattr(lesson, 'content_type', 'unknown') if 'lesson' in locals() else 'unknown'
        }, status=500)


@login_required(login_url='login')
@instructor_required
def view_quiz_questions(request, quiz_id):
    """
    View and manage quiz questions
    Shows all questions with options for editing
    """
    from .models import Quiz, Question, QuestionOption
    
    try:
        quiz = get_object_or_404(Quiz, id=quiz_id, lesson__course__instructor=request.user)
        questions = quiz.questions.all().order_by('order')
        
        context = {
            'quiz': quiz,
            'questions': questions,
            'lesson': quiz.lesson,
            'course': quiz.lesson.course,
        }
        
        return render(request, 'courses/view_quiz_questions.html', context)
        
    except Quiz.DoesNotExist:
        messages.error(request, 'Quiz not found')
        return redirect('instructor_dashboard')
    except Exception as e:
        messages.error(request, f'Error loading quiz: {str(e)}')
        return redirect('instructor_dashboard')


@login_required(login_url='login')
@student_required
def view_certificate(request, certificate_id):
    """View a specific certificate"""
    from courses.models import Certificate
    
    certificate = get_object_or_404(
        Certificate, 
        id=certificate_id, 
        student=request.user
    )
    
    context = {
        'certificate': certificate,
        'course': certificate.course,
        'student': certificate.student,
    }
    
    return render(request, 'courses/certificate_view.html', context)


@login_required(login_url='login')
@student_required
def student_certificates(request):
    """List all certificates for the student"""
    from courses.models import Certificate
    
    certificates = Certificate.objects.filter(
        student=request.user
    ).select_related('course', 'enrollment').order_by('-issued_at')
    
    context = {
        'certificates': certificates,
        'page_title': 'My Certificates',
    }
    
    return render(request, 'courses/student_certificates.html', context)

@login_required(login_url='login')
def debug_courses(request):
    """Debug view to list all courses and their slugs"""
    courses = Course.objects.all()
    
    context = {
        'courses': courses,
        'total_courses': courses.count(),
    }
    
    return render(request, 'courses/debug_courses.html', context)

@login_required(login_url='login')
@instructor_required
def debug_quiz_generation(request, lesson_id):
    """Debug endpoint to test quiz generation components"""
    from django.http import JsonResponse
    from django.conf import settings
    
    lesson = get_object_or_404(Lesson, id=lesson_id, course__instructor=request.user)
    
    debug_info = {
        'lesson_id': lesson_id,
        'lesson_title': lesson.title,
        'content_type': lesson.content_type,
        'api_key_configured': bool(getattr(settings, 'GEMINI_API_KEY', None)),
        'api_key_length': len(getattr(settings, 'GEMINI_API_KEY', '')) if getattr(settings, 'GEMINI_API_KEY', None) else 0,
    }
    
    # Check content availability
    if lesson.content_type == 'video':
        debug_info['description_length'] = len(lesson.description) if lesson.description else 0
        debug_info['description_preview'] = lesson.description[:100] if lesson.description else "No description"
        debug_info['content_sufficient'] = bool(lesson.description and len(lesson.description.strip()) >= 100)
    elif lesson.content_type == 'text':
        debug_info['text_content_length'] = len(lesson.text_content) if lesson.text_content else 0
        debug_info['text_preview'] = lesson.text_content[:100] if lesson.text_content else "No text content"
        debug_info['content_sufficient'] = bool(lesson.text_content and len(lesson.text_content.strip()) >= 200)
    elif lesson.content_type == 'pdf':
        debug_info['has_pdf_file'] = bool(lesson.pdf_file)
        debug_info['pdf_filename'] = lesson.pdf_file.name if lesson.pdf_file else "No PDF file"
        debug_info['content_sufficient'] = bool(lesson.pdf_file)
    
    # Test Google AI library
    try:
        import google.generativeai as genai
        debug_info['google_ai_library'] = 'installed'
        
        # Test API connection if key is available
        if debug_info['api_key_configured']:
            try:
                genai.configure(api_key=settings.GEMINI_API_KEY)
                model = genai.GenerativeModel('gemini-pro')
                test_response = model.generate_content("Hello")
                debug_info['api_connection'] = 'working'
                debug_info['test_response_length'] = len(test_response.text) if hasattr(test_response, 'text') else 0
            except Exception as e:
                debug_info['api_connection'] = f'failed: {str(e)}'
        else:
            debug_info['api_connection'] = 'no_api_key'
            
    except ImportError:
        debug_info['google_ai_library'] = 'not_installed'
        debug_info['api_connection'] = 'library_missing'
    
    return JsonResponse(debug_info, json_dumps_params={'indent': 2})



@login_required(login_url='login')
@student_required
@require_http_methods(["POST"])
def complete_course(request, slug):
    """
    Mark course as ready for completion - redirects to review & quiz page
    Only available when progress is 100%
    """
    course = get_object_or_404(Course, slug=slug, status='published')
    enrollment = get_object_or_404(Enrollment, student=request.user, course=course)
    
    # Verify all lessons are completed
    if enrollment.progress_percentage < 100:
        messages.error(request, 'Please complete all lessons before finishing the course.')
        return redirect('course_detail', slug=slug)
    
    # Redirect to completion page (review & quiz)
    return redirect('course_completion', slug=slug)


@login_required(login_url='login')
@student_required
def course_completion(request, slug):
    """
    Course completion page - Review & Quiz
    Shows review form and final quiz (quiz hidden until review submitted)
    """
    from courses.models import Review, Quiz, QuizAttempt
    
    course = get_object_or_404(Course, slug=slug, status='published')
    enrollment = get_object_or_404(Enrollment, student=request.user, course=course)
    
    # Verify all lessons are completed
    if enrollment.progress_percentage < 100:
        messages.warning(request, 'Please complete all lessons first.')
        return redirect('course_detail', slug=slug)
    
    # Check if review exists
    try:
        review = Review.objects.get(student=request.user, course=course)
        has_review = True
    except Review.DoesNotExist:
        review = None
        has_review = False
    
    # Get final quiz (if exists)
    final_quiz = Quiz.objects.filter(course=course, quiz_type='final').first()
    
    # Check quiz status
    has_passed_quiz = False
    quiz_score = None
    quiz_attempts = 0
    best_score = None
    
    if final_quiz:
        # Get best passing attempt
        best_attempt = QuizAttempt.objects.filter(
            student=request.user,
            quiz=final_quiz,
            is_passed=True
        ).order_by('-score').first()
        
        if best_attempt:
            has_passed_quiz = True
            quiz_score = best_attempt.score
        
        # Count all attempts
        quiz_attempts = QuizAttempt.objects.filter(
            student=request.user,
            quiz=final_quiz
        ).count()
        
        # Get best score (even if not passed)
        best_attempt_any = QuizAttempt.objects.filter(
            student=request.user,
            quiz=final_quiz
        ).order_by('-score').first()
        
        if best_attempt_any:
            best_score = best_attempt_any.score
    
    context = {
        'course': course,
        'enrollment': enrollment,
        'has_review': has_review,
        'review': review,
        'final_quiz': final_quiz,
        'has_passed_quiz': has_passed_quiz,
        'quiz_score': quiz_score,
        'quiz_attempts': quiz_attempts,
        'best_score': best_score,
    }
    
    return render(request, 'courses/course_completion.html', context)


@login_required(login_url='login')
@student_required
@require_http_methods(["POST"])
def submit_completion_review(request, course_id):
    """
    Submit review from course completion page
    Redirects back to completion page to unlock quiz
    """
    from courses.models import Review
    from django.db import IntegrityError
    
    course = get_object_or_404(Course, id=course_id, status='published')
    enrollment = get_object_or_404(Enrollment, student=request.user, course=course)
    
    # Verify course is ready for completion
    if enrollment.progress_percentage < 100:
        messages.error(request, 'Please complete all lessons first.')
        return redirect('course_detail', slug=course.slug)
    
    # Get rating and comment
    rating = request.POST.get('rating')
    comment = request.POST.get('comment', '').strip()
    
    # Validate rating
    try:
        rating = int(rating)
        if rating < 1 or rating > 5:
            raise ValueError
    except (ValueError, TypeError):
        messages.error(request, 'Please select a valid rating (1-5 stars).')
        return redirect('course_completion', slug=course.slug)
    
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
        
        messages.success(request, '✅ Thank you for your review! You can now take the final quiz.')
        return redirect('course_completion', slug=course.slug)
    
    except IntegrityError:
        messages.error(request, 'You have already reviewed this course.')
        return redirect('course_completion', slug=course.slug)
    except ValueError as e:
        messages.error(request, str(e))
        return redirect('course_completion', slug=course.slug)



@login_required(login_url='login')
@student_required
def take_final_quiz(request, slug):
    """
    Take the final quiz for course completion
    Redirects to regular quiz taking view
    """
    from courses.models import Quiz
    
    course = get_object_or_404(Course, slug=slug, status='published')
    enrollment = get_object_or_404(Enrollment, student=request.user, course=course)
    
    # Verify review is submitted
    try:
        from courses.models import Review
        Review.objects.get(student=request.user, course=course)
    except Review.DoesNotExist:
        messages.error(request, 'Please submit your review first to unlock the final quiz.')
        return redirect('course_completion', slug=slug)
    
    # Get final quiz
    final_quiz = Quiz.objects.filter(course=course, quiz_type='final').first()
    
    if not final_quiz:
        messages.error(request, 'No final quiz available for this course.')
        return redirect('course_completion', slug=slug)
    
    # Redirect to quiz taking view (we'll need to modify take_quiz to support final quizzes)
    return redirect('take_final_quiz_direct', quiz_id=final_quiz.id)



@login_required(login_url='login')
@student_required
@require_http_methods(["POST"])
def mark_course_complete(request, slug):
    """
    Mark course as completed when student clicks 'Mark Complete' button
    Only available when progress is 100%
    """
    from django.utils import timezone
    
    course = get_object_or_404(Course, slug=slug, status='published')
    enrollment = get_object_or_404(Enrollment, student=request.user, course=course)
    
    # Verify all lessons are completed (100% progress)
    if enrollment.progress_percentage < 100:
        return JsonResponse({
            'success': False,
            'message': 'Please complete all lessons first. Current progress: {}%'.format(enrollment.progress_percentage)
        }, status=400)
    
    # Check if already completed
    if enrollment.status == 'completed':
        return JsonResponse({
            'success': True,
            'message': 'Course already marked as complete',
            'already_completed': True
        })
    
    # Mark as completed
    enrollment.status = 'completed'
    enrollment.completed_at = timezone.now()
    enrollment.save()
    
    # Generate certificate if eligible
    from courses.models import Certificate
    certificate, created = Certificate.objects.get_or_create(
        student=request.user,
        course=course,
        enrollment=enrollment
    )
    
    return JsonResponse({
        'success': True,
        'message': 'Course marked as complete successfully!',
        'certificate_id': certificate.id if certificate else None,
        'completed_at': enrollment.completed_at.isoformat() if enrollment.completed_at else None
    })
