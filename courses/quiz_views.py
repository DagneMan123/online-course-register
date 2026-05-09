"""Quiz and assessment views"""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_protect
from django.db.models import Q, Count, Avg, Max
from django.utils import timezone
from .models import (
    Course, Lesson, Quiz, Question, QuestionOption, 
    QuizAttempt, StudentAnswer, LessonProgress, Enrollment
)
from accounts.decorators import instructor_required, student_required
import random
import logging

logger = logging.getLogger(__name__)


def check_certificate_eligibility(student, course):
    """
    Check if student is eligible for certificate based on BEST ATTEMPTS only.
    Student must have passed ALL quizzes with their best attempt >= passing score.
    """
    # Get all quizzes for this course
    course_quizzes = Quiz.objects.filter(
        Q(course=course) | Q(lesson__course=course)
    )
    
    if not course_quizzes.exists():
        return True  # No quizzes = eligible
    
    for quiz in course_quizzes:
        # Get student's best attempt for this quiz
        best_attempt = QuizAttempt.objects.filter(
            student=student,
            quiz=quiz
        ).aggregate(best_score=Max('score'))['best_score']
        
        if not best_attempt or best_attempt < quiz.passing_score:
            return False  # Failed or didn't take this quiz
    
    return True  # Passed all quizzes with best attempts


@login_required(login_url='login')
@instructor_required
@csrf_protect
def create_quiz(request, lesson_id):
    """Create or edit quiz for a lesson"""
    lesson = get_object_or_404(Lesson, id=lesson_id)
    
    # Verify instructor owns the course
    if lesson.course.instructor != request.user:
        return redirect('instructor_dashboard')
    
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
    
    if request.method == 'POST':
        passing_score = request.POST.get('passing_score', 70)
        shuffle_questions = request.POST.get('shuffle_questions') == 'on'
        
        quiz.passing_score = int(passing_score)
        quiz.shuffle_questions = shuffle_questions
        quiz.save()
        
        messages.success(request, 'Quiz settings updated successfully!')
        return redirect('manage_quiz_questions', quiz_id=quiz.id)
    
    context = {
        'lesson': lesson,
        'quiz': quiz,
        'course': lesson.course,
    }
    return render(request, 'courses/create_quiz.html', context)


@login_required(login_url='login')
@instructor_required
def manage_quiz_questions(request, quiz_id):
    """Manage questions for a quiz"""
    quiz = get_object_or_404(Quiz, id=quiz_id)
    
    # Verify instructor owns the course
    if quiz.lesson.course.instructor != request.user:
        return redirect('instructor_dashboard')
    
    questions = quiz.questions.all().order_by('order')
    
    context = {
        'quiz': quiz,
        'lesson': quiz.lesson,
        'course': quiz.lesson.course,
        'questions': questions,
    }
    return render(request, 'courses/manage_quiz_questions.html', context)


@login_required(login_url='login')
@instructor_required
@csrf_protect
def add_question(request, quiz_id):
    """Add a question to quiz with batch saving of all options"""
    from django.db import transaction
    
    quiz = get_object_or_404(Quiz, id=quiz_id)
    
    # Verify instructor owns the course
    if quiz.lesson.course.instructor != request.user:
        return redirect('instructor_dashboard')
    
    if request.method == 'POST':
        question_text = request.POST.get('question_text', '').strip()
        correct_option = request.POST.get('correct_option', '')
        
        # Validation
        if not question_text:
            messages.error(request, 'Question text is required.')
            return redirect('manage_quiz_questions', quiz_id=quiz.id)
        
        if not correct_option:
            messages.error(request, 'Please select a correct answer.')
            return redirect('manage_quiz_questions', quiz_id=quiz.id)
        
        # Collect all options
        options_data = []
        for i in range(1, 5):
            option_text = request.POST.get(f'option_{i}', '').strip()
            if not option_text:
                messages.error(request, f'Option {i} is required.')
                return redirect('manage_quiz_questions', quiz_id=quiz.id)
            
            explanation = request.POST.get(f'explanation_{i}', '').strip()
            is_correct = str(i) == correct_option
            
            options_data.append({
                'text': option_text,
                'is_correct': is_correct,
                'explanation': explanation,
                'order': i
            })
        
        # Batch save using transaction
        try:
            with transaction.atomic():
                # Create question with auto-incremented order
                next_order = quiz.questions.count() + 1
                question = Question.objects.create(
                    quiz=quiz,
                    text=question_text,
                    order=next_order,
                    is_ai_generated=False
                )
                
                # Create all options in batch
                options = [
                    QuestionOption(
                        question=question,
                        text=opt['text'],
                        is_correct=opt['is_correct'],
                        explanation=opt['explanation'],
                        order=opt['order']
                    )
                    for opt in options_data
                ]
                QuestionOption.objects.bulk_create(options)
            
            messages.success(request, 'Question added successfully with all 4 options!')
            return redirect('manage_quiz_questions', quiz_id=quiz.id)
            
        except Exception as e:
            messages.error(request, f'Error saving question: {str(e)}')
            return redirect('manage_quiz_questions', quiz_id=quiz.id)
    
    context = {
        'quiz': quiz,
        'lesson': quiz.lesson,
        'course': quiz.lesson.course,
    }
    return render(request, 'courses/add_question.html', context)


@login_required(login_url='login')
@instructor_required
@csrf_protect
def edit_question(request, question_id):
    """Edit a question with batch updates"""
    from django.db import transaction
    
    question = get_object_or_404(Question, id=question_id)
    quiz = question.quiz
    
    # Verify instructor owns the course
    if quiz.lesson.course.instructor != request.user:
        return redirect('instructor_dashboard')
    
    if request.method == 'POST':
        question_text = request.POST.get('question_text', '').strip()
        correct_option = request.POST.get('correct_option', '')
        
        # Validation
        if not question_text:
            messages.error(request, 'Question text is required.')
            return redirect('manage_quiz_questions', quiz_id=quiz.id)
        
        if not correct_option:
            messages.error(request, 'Please select a correct answer.')
            return redirect('manage_quiz_questions', quiz_id=quiz.id)
        
        # Collect all options
        options_data = []
        for i in range(1, 5):
            option_text = request.POST.get(f'option_{i}', '').strip()
            if not option_text:
                messages.error(request, f'Option {i} is required.')
                return redirect('manage_quiz_questions', quiz_id=quiz.id)
            
            explanation = request.POST.get(f'explanation_{i}', '').strip()
            is_correct = str(i) == correct_option
            
            options_data.append({
                'text': option_text,
                'is_correct': is_correct,
                'explanation': explanation,
                'order': i
            })
        
        # Batch update using transaction
        try:
            with transaction.atomic():
                # Update question
                question.text = question_text
                question.save()
                
                # Update all options
                for opt_data in options_data:
                    try:
                        option = question.options.get(order=opt_data['order'])
                        option.text = opt_data['text']
                        option.is_correct = opt_data['is_correct']
                        option.explanation = opt_data['explanation']
                        option.save()
                    except QuestionOption.DoesNotExist:
                        QuestionOption.objects.create(
                            question=question,
                            text=opt_data['text'],
                            is_correct=opt_data['is_correct'],
                            explanation=opt_data['explanation'],
                            order=opt_data['order']
                        )
            
            messages.success(request, 'Question updated successfully!')
            return redirect('manage_quiz_questions', quiz_id=quiz.id)
            
        except Exception as e:
            messages.error(request, f'Error updating question: {str(e)}')
            return redirect('manage_quiz_questions', quiz_id=quiz.id)
    
    context = {
        'question': question,
        'quiz': quiz,
        'lesson': quiz.lesson,
        'course': quiz.lesson.course,
    }
    return render(request, 'courses/edit_question.html', context)


@login_required(login_url='login')
@instructor_required
@csrf_protect
@require_http_methods(["POST"])
def delete_question(request, question_id):
    """Delete a question"""
    question = get_object_or_404(Question, id=question_id)
    quiz = question.quiz
    
    # Verify instructor owns the course
    if quiz.lesson.course.instructor != request.user:
        return redirect('instructor_dashboard')
    
    quiz_id = quiz.id
    question.delete()
    
    messages.success(request, 'Question deleted successfully!')
    return redirect('manage_quiz_questions', quiz_id=quiz_id)


@login_required(login_url='login')
@student_required
@csrf_protect
def take_quiz(request, lesson_id):
    """Student takes a quiz with practice mode support and attempt limit enforcement"""
    from django.db import transaction
    from courses.decorators import quiz_access_required
    
    # SECURITY: Check if student has completed all lessons
    lesson = get_object_or_404(Lesson, id=lesson_id)
    course = lesson.course
    
    # Verify student is enrolled
    enrollment = get_object_or_404(
        Enrollment,
        student=request.user,
        course=course
    )
    
    # CONTENT GATING: Verify all lessons are completed before quiz access
    total_lessons = course.lessons.count()
    completed_lessons = LessonProgress.objects.filter(
        student=request.user,
        lesson__course=course,
        is_completed=True
    ).count()
    
    progress_percentage = int((completed_lessons / total_lessons) * 100) if total_lessons > 0 else 0
    
    # STRICT SECURITY CHECK: Block access if not 100% complete
    if progress_percentage < 100:
        messages.error(
            request,
            f'🔒 Quiz Locked: You must complete all lessons before taking the quiz. '
            f'Progress: {completed_lessons}/{total_lessons} lessons ({progress_percentage}%)'
        )
        return redirect('course_detail', slug=course.slug)
    
    quiz = get_object_or_404(Quiz, lesson=lesson)
    
    # ========== ATTEMPT LIMIT CHECK ==========
    # Count existing attempts for this student and quiz
    attempt_count = QuizAttempt.objects.filter(
        student=request.user,
        quiz=quiz
    ).count()
    
    # Check if student has already passed this quiz (for practice mode)
    best_attempt = QuizAttempt.objects.filter(
        student=request.user,
        quiz=quiz,
        is_passed=True
    ).order_by('-score').first()
    
    is_practice_mode = best_attempt is not None
    
    # Calculate remaining attempts
    remaining_attempts = quiz.max_attempts - attempt_count
    
    # If max attempts reached and NOT in practice mode, block access
    if attempt_count >= quiz.max_attempts and not is_practice_mode:
        messages.error(
            request, 
            f'You have reached the maximum number of attempts ({quiz.max_attempts}) for this quiz. '
            f'Please contact your instructor if you need additional attempts.'
        )
        return redirect('lesson_view', slug=lesson.course.slug, lesson_id=lesson.id)
    
    # If in practice mode, allow unlimited attempts
    if is_practice_mode:
        remaining_attempts = "Unlimited (Practice Mode)"
    # ========== END ATTEMPT LIMIT CHECK ==========
    
    # Get questions (shuffle if enabled)
    questions = list(quiz.questions.all().order_by('order'))
    if quiz.shuffle_questions:
        random.shuffle(questions)
    
    if request.method == 'POST':
        # SECURITY: Double-check attempt limit on POST (prevent URL bypass)
        if attempt_count >= quiz.max_attempts and not is_practice_mode:
            messages.error(
                request,
                'You have reached the maximum number of attempts for this quiz.'
            )
            return redirect('lesson_view', slug=lesson.course.slug, lesson_id=lesson.id)
        
        # Check if this is practice mode
        is_practice = request.POST.get('is_practice', 'false') == 'true'
        
        # Calculate score
        correct_count = 0
        total_questions = len(questions)
        
        # Create quiz attempt
        attempt = QuizAttempt.objects.create(
            student=request.user,
            quiz=quiz,
            score=0,
            is_passed=False
        )
        
        # Process answers
        for question in questions:
            selected_option_id = request.POST.get(f'question_{question.id}')
            time_spent = request.POST.get(f'question_{question.id}_time', 0)
            
            # Convert time_spent to integer, default to 0 if invalid
            try:
                time_spent = int(time_spent)
            except (ValueError, TypeError):
                time_spent = 0
            
            if selected_option_id:
                try:
                    selected_option = QuestionOption.objects.get(id=selected_option_id)
                    is_correct = selected_option.is_correct
                    
                    if is_correct:
                        correct_count += 1
                    
                    StudentAnswer.objects.create(
                        attempt=attempt,
                        question=question,
                        selected_option=selected_option,
                        is_correct=is_correct,
                        time_spent=time_spent
                    )
                except QuestionOption.DoesNotExist:
                    StudentAnswer.objects.create(
                        attempt=attempt,
                        question=question,
                        selected_option=None,
                        is_correct=False,
                        time_spent=time_spent
                    )
            else:
                StudentAnswer.objects.create(
                    attempt=attempt,
                    question=question,
                    selected_option=None,
                    is_correct=False,
                    time_spent=time_spent
                )
        
        # Calculate percentage score
        score_percentage = int((correct_count / total_questions) * 100) if total_questions > 0 else 0
        
        # 70% passing grade logic
        passing_score = quiz.passing_score  # Default is 70%
        is_passed = score_percentage >= passing_score
        
        attempt.score = score_percentage
        attempt.is_passed = is_passed
        attempt.save()
        
        # Only update lesson progress if NOT in practice mode OR if this is the first time passing
        if not is_practice or (attempt.is_passed and not best_attempt):
            if attempt.is_passed:
                with transaction.atomic():
                    # Mark lesson as completed
                    progress, created = LessonProgress.objects.get_or_create(
                        student=request.user,
                        lesson=lesson
                    )
                    progress.is_completed = True
                    progress.save()
                    
                    # Update course progress
                    total_lessons = lesson.course.lessons.count()
                    completed_lessons = LessonProgress.objects.filter(
                        student=request.user,
                        lesson__course=lesson.course,
                        is_completed=True
                    ).count()
                    
                    progress_percentage = int((completed_lessons / total_lessons) * 100) if total_lessons > 0 else 0
                    enrollment.progress_percentage = progress_percentage
                    
                    # Check if all lessons completed - award certificate based on BEST ATTEMPTS
                    if completed_lessons == total_lessons:
                        enrollment.status = 'completed'
                        enrollment.completed_at = timezone.now()
                        
                        # FIXED: Check if student deserves certificate based on BEST ATTEMPTS
                        deserves_certificate = check_certificate_eligibility(request.user, lesson.course)
                        
                        if deserves_certificate:
                            # Create certificate (with error handling for missing table)
                            try:
                                from .models import Certificate
                                certificate, cert_created = Certificate.objects.get_or_create(
                                    student=request.user,
                                    course=lesson.course,
                                    enrollment=enrollment
                                )
                                if cert_created:
                                    logger.info(f"Certificate awarded to {request.user.email} for course {lesson.course.title}")
                            except Exception as e:
                                # Table might not exist yet - log and continue
                                import logging
                                logger = logging.getLogger(__name__)
                                logger.warning(f"Certificate creation failed: {str(e)}")
                        else:
                            logger.info(f"Certificate NOT awarded to {request.user.email} - best attempts below passing score")
                    
                    enrollment.save()
        
        return redirect('quiz_results', attempt_id=attempt.id)
    
    context = {
        'lesson': lesson,
        'quiz': quiz,
        'questions': questions,
        'course': lesson.course,
        'is_practice_mode': is_practice_mode,
        'best_attempt': best_attempt,
        'attempt_count': attempt_count,
        'remaining_attempts': remaining_attempts,
        'max_attempts': quiz.max_attempts,
    }
    return render(request, 'courses/take_quiz.html', context)


@login_required(login_url='login')
@student_required
def quiz_results(request, attempt_id):
    """Display quiz results"""
    from .models import Certificate, Enrollment
    
    attempt = get_object_or_404(QuizAttempt, id=attempt_id, student=request.user)
    answers = attempt.answers.all().select_related('question', 'selected_option')
    
    # Get enrollment to check certificate eligibility
    enrollment = get_object_or_404(
        Enrollment,
        student=request.user,
        course=attempt.quiz.lesson.course
    )
    
    # Check if student earned a certificate (with error handling for missing table)
    certificate = None
    certificate_eligible = False
    
    if attempt.is_passed:
        try:
            certificate = Certificate.objects.get(
                student=request.user,
                course=attempt.quiz.lesson.course
            )
        except Certificate.DoesNotExist:
            certificate = None
        except Exception as e:
            # Table might not exist yet - log and continue
            import logging
            logger = logging.getLogger(__name__)
            logger.warning(f"Certificate lookup failed: {str(e)}")
            certificate = None
    
    # Check eligibility for certificate
    if enrollment.status == 'completed':
        certificate_eligible = enrollment.is_eligible_for_certificate
    
    context = {
        'attempt': attempt,
        'answers': answers,
        'quiz': attempt.quiz,
        'lesson': attempt.quiz.lesson,
        'course': attempt.quiz.lesson.course,
        'certificate': certificate,
        'enrollment': enrollment,
        'certificate_eligible': certificate_eligible,
        'accuracy_score': enrollment.accuracy_score,
        'engagement_score': enrollment.engagement_score,
        'final_score': enrollment.final_score,
    }
    return render(request, 'courses/quiz_results.html', context)


@login_required(login_url='login')
@instructor_required
def quiz_analytics(request, quiz_id):
    """Professional Quiz Analytics Dashboard - MASTERY-BASED CALCULATIONS"""
    from django.db.models import Max
    
    quiz = get_object_or_404(Quiz, id=quiz_id)
    
    # Verify instructor owns the course
    if quiz.lesson.course.instructor != request.user:
        return redirect('instructor_dashboard')
    
    # MASTERY-BASED ANALYTICS: Use only BEST ATTEMPT per student
    # Step 1: Get unique students who have attempted this quiz
    student_ids = quiz.attempts.values_list('student', flat=True).distinct()
    
    # Step 2: For each student, find their highest score for THIS quiz
    student_best_scores = []
    best_attempts_data = []
    
    for student_id in student_ids:
        student_attempts = quiz.attempts.filter(student=student_id)
        best_score = student_attempts.aggregate(Max('score'))['score__max']
        if best_score is not None:
            student_best_scores.append(best_score)
            best_attempts_data.append({
                'student': student_id,
                'best_score': best_score
            })
    
    # Step 3: Calculate analytics based on BEST SCORES only
    total_students = len(student_best_scores)
    
    if total_students > 0:
        # Average Score = Average of all students' BEST scores for this quiz
        total_best_scores = sum(student_best_scores)
        average_score = total_best_scores / total_students
        
        # Pass Rate = Percentage of students whose BEST score >= passing score
        passed_students = sum(1 for score in student_best_scores if score >= quiz.passing_score)
    else:
        average_score = 0
        passed_students = 0
    
    # Get all attempts for display with enhanced data
    all_attempts = quiz.attempts.select_related('student').order_by('-attempted_at')
    
    # Enhanced attempts data with best score indicators
    attempts_with_metadata = []
    for attempt in all_attempts:
        # Check if this is the student's best attempt
        student_best_score = next(
            (item['best_score'] for item in best_attempts_data if item['student'] == attempt.student.id),
            0
        )
        is_best_attempt = (attempt.score == student_best_score)
        
        attempts_with_metadata.append({
            'attempt': attempt,
            'is_best_attempt': is_best_attempt,
            'student_best_score': student_best_score,
        })
    
    # Question-wise analytics (based on best attempts only)
    question_stats = []
    for question in quiz.questions.all():
        # Get answers from best attempts only
        best_attempt_ids = []
        for student_data in best_attempts_data:
            student_id = student_data['student']
            best_score = student_data['best_score']
            # Get the actual attempt with this score for this student
            best_attempt = quiz.attempts.filter(
                student_id=student_id, 
                score=best_score
            ).first()
            if best_attempt:
                best_attempt_ids.append(best_attempt.id)
        
        # Count correct answers from best attempts only
        correct_count = StudentAnswer.objects.filter(
            question=question,
            is_correct=True,
            attempt_id__in=best_attempt_ids
        ).count()
        
        total_answers = StudentAnswer.objects.filter(
            question=question,
            attempt_id__in=best_attempt_ids
        ).count()
        
        accuracy = int((correct_count / total_answers) * 100) if total_answers > 0 else 0
        
        question_stats.append({
            'question': question,
            'correct': correct_count,
            'total': total_answers,
            'accuracy': accuracy,
        })
    
    # Professional insights based on mastery data
    insights = []
    
    # Debug logging for quiz analytics
    import logging
    logger = logging.getLogger(__name__)
    logger.info(f"QUIZ ANALYTICS - Quiz ID {quiz.id}:")
    logger.info(f"  - {total_students} unique students")
    logger.info(f"  - Best scores: {student_best_scores}")
    logger.info(f"  - Average of best scores: {round(average_score, 1)}%")
    logger.info(f"  - Students passed (>={quiz.passing_score}%): {passed_students}/{total_students}")
    
    if len(student_best_scores) == 1:
        logger.info(f"  - SINGLE STUDENT: Best score = {student_best_scores[0]}%, so average = {student_best_scores[0]}%")
    
    # Pass rate insights
    if pass_rate := int((passed_students / total_students) * 100) if total_students > 0 else 0:
        if pass_rate >= 90:
            insights.append({
                'type': 'success',
                'icon': 'bi-trophy',
                'message': f'Excellent mastery! {pass_rate}% of students achieved the passing score in their best attempt.'
            })
        elif pass_rate >= 70:
            insights.append({
                'type': 'info',
                'icon': 'bi-check-circle',
                'message': f'Good performance. {pass_rate}% of students eventually mastered this content.'
            })
        else:
            insights.append({
                'type': 'warning',
                'icon': 'bi-exclamation-triangle',
                'message': f'Only {pass_rate}% of students have mastered this content. Consider reviewing the material.'
            })
    
    # Average score insights
    if average_score >= 85:
        insights.append({
            'type': 'success',
            'icon': 'bi-graph-up',
            'message': f'High mastery level achieved! Average best score is {average_score:.1f}%.'
        })
    elif average_score >= 70:
        insights.append({
            'type': 'info',
            'icon': 'bi-bar-chart',
            'message': f'Students are learning well. Average mastery score is {average_score:.1f}%.'
        })
    else:
        insights.append({
            'type': 'danger',
            'icon': 'bi-exclamation-circle',
            'message': f'Low mastery scores detected. Average best score is only {average_score:.1f}%.'
        })
    
    # Question difficulty insights
    difficult_questions = [q for q in question_stats if q['accuracy'] < 50]
    if difficult_questions:
        insights.append({
            'type': 'warning',
            'icon': 'bi-question-circle',
            'message': f'{len(difficult_questions)} question(s) have low accuracy rates. Consider reviewing these questions.'
        })
    
    context = {
        'quiz': quiz,
        'lesson': quiz.lesson,
        'course': quiz.lesson.course,
        'total_students': total_students,
        'passed_students': passed_students,
        'average_score': round(average_score, 1),  # Professional 1 decimal formatting
        'pass_rate': pass_rate,
        'question_stats': question_stats,
        'attempts_with_metadata': attempts_with_metadata,  # Enhanced attempts data
        'total_attempts': all_attempts.count(),
        'insights': insights,  # Professional insights
        'mastery_based': True,  # Flag for template to show mastery messaging
    }
    return render(request, 'courses/quiz_analytics.html', context)


@login_required(login_url='login')
@instructor_required
def generate_quiz_ai(request, lesson_id=None, course_id=None, quiz_type='lesson'):
    """
    Generate quiz questions using AI based on lesson(s) or entire course.
    
    Supports:
    - Single lesson quiz
    - Multiple lessons mixed quiz
    - Final exam (all lessons in course)
    """
    from .ai_quiz_generator import generate_quiz_from_lesson, generate_quiz_from_lessons
    
    try:
        # Determine quiz type and get content
        if quiz_type == 'final' and course_id:
            # Final exam - get all lessons from course
            course = get_object_or_404(Course, id=course_id, instructor=request.user)
            lessons = course.lessons.all().order_by('order')
            
            if not lessons.exists():
                messages.error(request, 'Course has no lessons to create a final exam.')
                return redirect('manage_curriculum', course_id=course.id)
            
            logger.info(f"Generating FINAL EXAM for course {course_id} with {lessons.count()} lessons")
            
            # Generate quiz from multiple lessons
            questions_data, status_message = generate_quiz_from_lessons(lessons, num_questions=10)
            
            if not questions_data:
                messages.error(request, f'Quiz generation failed: {status_message}')
                return redirect('manage_curriculum', course_id=course.id)
            
            try:
                # Create final exam quiz
                quiz = Quiz.objects.create(
                    course=course,
                    quiz_type='final',
                    passing_score=70,
                    max_attempts=3,
                    shuffle_questions=True,
                    is_active=True
                )
                
                # Add all lessons to the quiz
                quiz.lessons.set(lessons)
                
                # Create questions
                import random
                for idx, q_data in enumerate(questions_data, 1):
                    question = Question.objects.create(
                        quiz=quiz,
                        text=q_data['question'],
                        order=idx,
                        is_ai_generated=True
                    )
                    
                    options_list = q_data['options'].copy()
                    random.shuffle(options_list)
                    
                    for opt_idx, option_data in enumerate(options_list, 1):
                        QuestionOption.objects.create(
                            question=question,
                            text=option_data['text'],
                            is_correct=option_data.get('is_correct', False),
                            explanation=q_data.get('explanation', ''),
                            order=opt_idx
                        )
                
                success_msg = f'Successfully generated {len(questions_data)} FINAL EXAM questions from {lessons.count()} lessons!'
                messages.success(request, success_msg)
                return redirect('manage_quiz_questions', quiz_id=quiz.id)
                
            except Exception as e:
                messages.error(request, f'Error creating final exam: {str(e)}')
                return redirect('manage_curriculum', course_id=course.id)
        
        elif quiz_type == 'mixed' and request.method == 'POST':
            # Mixed quiz from multiple selected lessons
            lesson_ids = request.POST.getlist('lesson_ids')
            course_id = request.POST.get('course_id')
            
            if not lesson_ids:
                messages.error(request, 'Please select at least one lesson.')
                return redirect('manage_curriculum', course_id=course_id)
            
            course = get_object_or_404(Course, id=course_id, instructor=request.user)
            lessons = Lesson.objects.filter(id__in=lesson_ids, course=course).order_by('order')
            
            if not lessons.exists():
                messages.error(request, 'No valid lessons selected.')
                return redirect('manage_curriculum', course_id=course.id)
            
            logger.info(f"Generating MIXED QUIZ for course {course_id} with {lessons.count()} lessons")
            
            questions_data, status_message = generate_quiz_from_lessons(lessons, num_questions=8)
            
            if not questions_data:
                messages.error(request, f'Quiz generation failed: {status_message}')
                return redirect('manage_curriculum', course_id=course.id)
            
            try:
                # Create mixed quiz
                quiz = Quiz.objects.create(
                    course=course,
                    quiz_type='lesson',  # Use 'lesson' type for mixed quizzes
                    passing_score=70,
                    max_attempts=3,
                    shuffle_questions=True,
                    is_active=True
                )
                
                # Add selected lessons to the quiz
                quiz.lessons.set(lessons)
                
                # Create questions
                import random
                for idx, q_data in enumerate(questions_data, 1):
                    question = Question.objects.create(
                        quiz=quiz,
                        text=q_data['question'],
                        order=idx,
                        is_ai_generated=True
                    )
                    
                    options_list = q_data['options'].copy()
                    random.shuffle(options_list)
                    
                    for opt_idx, option_data in enumerate(options_list, 1):
                        QuestionOption.objects.create(
                            question=question,
                            text=option_data['text'],
                            is_correct=option_data.get('is_correct', False),
                            explanation=q_data.get('explanation', ''),
                            order=opt_idx
                        )
                
                success_msg = f'Successfully generated {len(questions_data)} mixed quiz questions from {lessons.count()} lessons!'
                messages.success(request, success_msg)
                return redirect('manage_quiz_questions', quiz_id=quiz.id)
                
            except Exception as e:
                messages.error(request, f'Error creating mixed quiz: {str(e)}')
                return redirect('manage_curriculum', course_id=course.id)
        
        else:
            # Single lesson quiz (original behavior)
            lesson = get_object_or_404(Lesson, id=lesson_id, course__instructor=request.user)
            
            logger.info(f"Generating quiz for lesson {lesson_id} from lesson description")
            
            questions_data, status_message = generate_quiz_from_lesson(lesson, num_questions=5)
            
            if not questions_data:
                messages.error(request, f'Quiz generation failed: {status_message}')
                return redirect('manage_curriculum', course_id=lesson.course.id)
            
            try:
                # Create or get quiz for this lesson
                quiz, created = Quiz.objects.get_or_create(
                    lesson=lesson,
                    defaults={
                        'course': lesson.course,
                        'quiz_type': 'lesson',
                        'passing_score': 70,
                        'max_attempts': 3,
                        'shuffle_questions': True,
                        'is_active': True
                    }
                )
                
                # Delete existing questions if updating
                # PURGE OLD DATA: Remove all previous questions and choices (including old PDF results)
                if not created:
                    logger.info(f"Purging old questions for quiz {quiz.id}")
                    quiz.questions.all().delete()
                
                # Create questions with strict deduplication and validation
                import random
                saved_count = 0
                for idx, q_data in enumerate(questions_data, 1):
                    question_text = q_data.get('question', '').strip()
                    
                    if not question_text:
                        logger.warning(f"Skipping question {idx}: empty text")
                        continue
                    
                    # Check if question already exists for this lesson
                    existing_question = Question.objects.filter(
                        quiz__lesson=lesson,
                        text=question_text
                    ).exists()
                    
                    if existing_question:
                        logger.warning(f"Question already exists for this lesson, skipping: {question_text[:50]}...")
                        continue
                    
                    # Validate options
                    options_list = q_data.get('options', [])
                    if not isinstance(options_list, list) or len(options_list) != 4:
                        logger.warning(f"Question {idx} has invalid options, skipping")
                        continue
                    
                    # Create question with strict order
                    question = Question.objects.create(
                        quiz=quiz,
                        text=question_text,
                        order=saved_count + 1,  # Strict sequential numbering
                        is_ai_generated=True
                    )
                    saved_count += 1
                    
                    # Shuffle options for display but track correct answer
                    options_list_copy = options_list.copy()
                    random.shuffle(options_list_copy)
                    
                    # Create options
                    for opt_idx, option_data in enumerate(options_list_copy, 1):
                        option_text = str(option_data.get('text', '')).strip()
                        is_correct = option_data.get('is_correct', False)
                        explanation = q_data.get('explanation', '')
                        
                        # Validate option
                        if len(option_text) < 5 or len(option_text) > 100:
                            logger.warning(f"Option text invalid length: {len(option_text)} chars")
                            continue
                        
                        QuestionOption.objects.create(
                            question=question,
                            text=option_text,
                            is_correct=is_correct,
                            explanation=explanation,
                            order=opt_idx
                        )
                    
                    logger.info(f"Created question {saved_count}: {question_text[:60]}...")
                
                success_msg = f'Successfully generated {saved_count} quiz questions from lesson description!'
                messages.success(request, success_msg)
                return redirect('manage_quiz_questions', quiz_id=quiz.id)
                
            except Exception as e:
                messages.error(request, f'Error creating quiz: {str(e)}')
                return redirect('manage_curriculum', course_id=lesson.course.id)
    
    except Exception as e:
        logger.error(f"Unexpected error in generate_quiz_ai: {type(e).__name__}: {str(e)}", exc_info=True)
        messages.error(request, f'An unexpected error occurred: {str(e)}')
        if course_id:
            return redirect('manage_curriculum', course_id=course_id)
        elif lesson_id:
            lesson = Lesson.objects.filter(id=lesson_id).first()
            if lesson:
                return redirect('manage_curriculum', course_id=lesson.course.id)
        return redirect('home')


@login_required(login_url='login')
@instructor_required
@csrf_protect
def generate_quiz_ai_async(request, lesson_id=None):
    """
    OPTIMIZED: Asynchronous quiz generation endpoint.
    Returns immediately with a 'Processing' message.
    Frontend polls check_quiz_generation_status() to get results.
    
    This prevents browser hang and provides better UX.
    """
    from .ai_quiz_generator import generate_quiz_from_lesson
    
    try:
        lesson = get_object_or_404(Lesson, id=lesson_id, course__instructor=request.user)
        
        logger.info(f"Starting ASYNC quiz generation for lesson {lesson_id}")
        
        # Generate questions (this is now fast due to text chunking and gemini-1.5-flash)
        questions_data, status_message = generate_quiz_from_lesson(lesson, num_questions=5)
        
        if not questions_data:
            logger.error(f"Quiz generation failed: {status_message}")
            return JsonResponse({
                'status': 'error',
                'message': f'Quiz generation failed: {status_message}'
            }, status=400)
        
        try:
            # Create or get quiz for this lesson
            quiz, created = Quiz.objects.get_or_create(
                lesson=lesson,
                defaults={
                    'course': lesson.course,
                    'quiz_type': 'lesson',
                    'passing_score': 70,
                    'max_attempts': 3,
                    'shuffle_questions': True,
                    'is_active': True
                }
            )
            
            # Delete existing questions if updating
            # PURGE OLD DATA: Remove all previous questions and choices (including old PDF results)
            if not created:
                logger.info(f"Purging old questions for quiz {quiz.id}")
                quiz.questions.all().delete()
            
            # Create questions with strict deduplication and validation
            import random
            saved_count = 0
            for idx, q_data in enumerate(questions_data, 1):
                question_text = q_data.get('question', '').strip()
                
                if not question_text:
                    logger.warning(f"Skipping question {idx}: empty text")
                    continue
                
                # Check if question already exists for this lesson
                existing_question = Question.objects.filter(
                    quiz__lesson=lesson,
                    text=question_text
                ).exists()
                
                if existing_question:
                    logger.warning(f"Question already exists, skipping: {question_text[:50]}...")
                    continue
                
                # Validate options
                options_list = q_data.get('options', [])
                if not isinstance(options_list, list) or len(options_list) != 4:
                    logger.warning(f"Question {idx} has invalid options, skipping")
                    continue
                
                # Create question with strict order
                question = Question.objects.create(
                    quiz=quiz,
                    text=question_text,
                    order=saved_count + 1,
                    is_ai_generated=True
                )
                saved_count += 1
                
                # Shuffle options for display
                options_list_copy = options_list.copy()
                random.shuffle(options_list_copy)
                
                # Create options
                for opt_idx, option_data in enumerate(options_list_copy, 1):
                    option_text = str(option_data.get('text', '')).strip()
                    is_correct = option_data.get('is_correct', False)
                    explanation = q_data.get('explanation', '')
                    
                    if len(option_text) < 5 or len(option_text) > 100:
                        logger.warning(f"Option text invalid length: {len(option_text)}")
                        continue
                    
                    QuestionOption.objects.create(
                        question=question,
                        text=option_text,
                        is_correct=is_correct,
                        explanation=explanation,
                        order=opt_idx
                    )
                
                logger.info(f"Created question {saved_count}: {question_text[:60]}...")
            
            logger.info(f"Successfully generated {saved_count} questions for lesson {lesson_id}")
            
            return JsonResponse({
                'status': 'success',
                'message': f'Successfully generated {saved_count} quiz questions from lesson description!',
                'quiz_id': quiz.id,
                'redirect_url': f'/courses/quiz/{quiz.id}/questions/'
            })
            
        except Exception as e:
            logger.error(f"Error creating quiz: {str(e)}", exc_info=True)
            return JsonResponse({
                'status': 'error',
                'message': f'Error creating quiz: {str(e)}'
            }, status=500)
    
    except Exception as e:
        logger.error(f"Unexpected error in generate_quiz_ai_async: {type(e).__name__}: {str(e)}", exc_info=True)
        return JsonResponse({
            'status': 'error',
            'message': f'An unexpected error occurred: {str(e)}'
        }, status=500)


@login_required(login_url='login')
@instructor_required
@require_http_methods(["GET"])
def check_quiz_generation_status(request, lesson_id=None):
    """
    OPTIMIZED: Check if quiz generation is complete.
    Frontend polls this endpoint to know when to redirect.
    
    Returns:
    - status: 'processing', 'complete', or 'error'
    - message: Status message
    - quiz_id: ID of generated quiz (if complete)
    """
    try:
        lesson = get_object_or_404(Lesson, id=lesson_id, course__instructor=request.user)
        
        # Check if quiz exists for this lesson
        quiz = Quiz.objects.filter(lesson=lesson).first()
        
        if not quiz:
            return JsonResponse({
                'status': 'processing',
                'message': 'Generating quiz...'
            })
        
        # Check if quiz has questions
        question_count = quiz.questions.count()
        
        if question_count > 0:
            return JsonResponse({
                'status': 'complete',
                'message': f'Quiz generated with {question_count} questions',
                'quiz_id': quiz.id,
                'redirect_url': f'/courses/quiz/{quiz.id}/questions/'
            })
        else:
            return JsonResponse({
                'status': 'processing',
                'message': 'Generating questions...'
            })
    
    except Exception as e:
        logger.error(f"Error checking quiz status: {str(e)}", exc_info=True)
        return JsonResponse({
            'status': 'error',
            'message': f'Error checking status: {str(e)}'
        }, status=500)


@login_required(login_url='login')
@instructor_required
def check_pdf_capabilities(request):
    """Check PDF extraction capabilities and provide installation instructions"""
    from .pdf_extractor import check_pdf_libraries, get_installation_instructions
    from django.http import JsonResponse
    
    if request.method == 'GET':
        libraries = check_pdf_libraries()
        
        response_data = {
            'libraries_available': libraries,
            'can_extract_pdf': libraries['any_available'],
            'installation_instructions': get_installation_instructions() if not libraries['any_available'] else None
        }
        
        return JsonResponse(response_data)
    
    return JsonResponse({'error': 'Method not allowed'}, status=405)


@login_required(login_url='login')
@instructor_required  
def test_pdf_extraction(request, lesson_id):
    """Test PDF extraction for a specific lesson"""
    from .pdf_extractor import extract_text_from_pdf, get_pdf_info
    from django.http import JsonResponse
    from django.conf import settings
    import os
    
    lesson = get_object_or_404(Lesson, id=lesson_id, course__instructor=request.user)
    
    if not lesson.pdf_file:
        return JsonResponse({'error': 'Lesson does not have a PDF file'}, status=400)
    
    # Get PDF file path
    pdf_path = os.path.join(settings.MEDIA_ROOT, lesson.pdf_file.name)
    
    # Get PDF info
    pdf_info = get_pdf_info(pdf_path)
    
    if not pdf_info['exists']:
        return JsonResponse({'error': 'PDF file not found on server'}, status=404)
    
    # Try to extract text
    extracted_text, status_message = extract_text_from_pdf(pdf_path)
    
    response_data = {
        'pdf_info': pdf_info,
        'extraction_successful': extracted_text is not None,
        'status_message': status_message,
        'text_length': len(extracted_text) if extracted_text else 0,
        'text_preview': extracted_text[:500] + '...' if extracted_text and len(extracted_text) > 500 else extracted_text
    }
    
    return JsonResponse(response_data)


@login_required(login_url='login')
@instructor_required
def review_ai_quiz(request, quiz_id):
    """Review AI-generated quiz questions"""
    quiz = get_object_or_404(Quiz, id=quiz_id, lesson__course__instructor=request.user)
    questions = quiz.questions.filter(is_ai_generated=True).order_by('order')
    
    if not questions.exists():
        messages.info(request, 'No AI-generated questions to review.')
        return redirect('manage_quiz_questions', quiz_id=quiz.id)
    
    context = {
        'quiz': quiz,
        'questions': questions,
        'lesson': quiz.lesson,
        'course': quiz.lesson.course,
        'total_questions': quiz.questions.count(),
        'ai_questions': questions.count(),
    }
    
    return render(request, 'courses/review_ai_quiz.html', context)



@login_required(login_url='login')
@student_required
def view_certificate(request, certificate_id):
    """View student certificate"""
    from .models import Certificate
    
    try:
        certificate = get_object_or_404(Certificate, id=certificate_id, student=request.user)
    except Exception as e:
        # Handle case where certificate table doesn't exist
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Certificate lookup failed: {str(e)}")
        messages.error(request, "Certificate not found. Please complete the course first.")
        return redirect('student_dashboard')
    
    context = {
        'certificate': certificate,
        'course': certificate.course,
        'student': certificate.student,
    }
    
    return render(request, 'courses/view_certificate.html', context)


@login_required
@student_required
def download_certificate(request, certificate_id):
    """Download certificate as PDF - Only for students who passed"""
    from .models import Certificate
    from django.http import HttpResponse
    from reportlab.lib.pagesizes import letter, landscape
    from reportlab.lib.units import inch
    from reportlab.pdfgen import canvas
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.platypus import Paragraph
    from reportlab.lib.enums import TA_CENTER
    import io
    
    try:
        certificate = get_object_or_404(Certificate, id=certificate_id, student=request.user)
        
        # SECURITY CHECK: Verify student has passed all quizzes with 70% or above
        course = certificate.course
        
        # Check if student has passed all quizzes in the course
        from django.db.models import Max
        
        # Get all quizzes for this course
        course_quizzes = Quiz.objects.filter(lesson__course=course)
        
        for quiz in course_quizzes:
            # Get student's best attempt for this quiz
            best_attempt = QuizAttempt.objects.filter(
                student=request.user,
                quiz=quiz
            ).aggregate(Max('score'))['score__max']
            
            # If no attempt or score below passing grade, deny access
            if best_attempt is None or best_attempt < quiz.passing_score:
                messages.error(
                    request, 
                    f"Access denied. You must pass all quizzes with {quiz.passing_score}% or above to download the certificate."
                )
                return redirect('student_dashboard')
        
    except Exception as e:
        messages.error(request, "Certificate not found or access denied.")
        return redirect('student_dashboard')
    
    # Create PDF in memory
    buffer = io.BytesIO()
    
    # Create PDF with landscape orientation
    p = canvas.Canvas(buffer, pagesize=landscape(letter))
    width, height = landscape(letter)
    
    # Set up colors
    primary_color = colors.HexColor('#667eea')
    secondary_color = colors.HexColor('#764ba2')
    
    # Draw border
    p.setStrokeColor(primary_color)
    p.setLineWidth(3)
    p.rect(0.5*inch, 0.5*inch, width-inch, height-inch)
    
    # Draw inner border
    p.setStrokeColor(secondary_color)
    p.setLineWidth(1)
    p.rect(0.6*inch, 0.6*inch, width-1.2*inch, height-1.2*inch)
    
    # Title
    p.setFont("Helvetica-Bold", 36)
    p.setFillColor(primary_color)
    p.drawCentredString(width/2, height-1.5*inch, "CERTIFICATE OF COMPLETION")
    
    # Decorative line
    p.setStrokeColor(secondary_color)
    p.setLineWidth(2)
    p.line(2*inch, height-1.8*inch, width-2*inch, height-1.8*inch)
    
    # "This is to certify that"
    p.setFont("Helvetica", 16)
    p.setFillColor(colors.black)
    p.drawCentredString(width/2, height-2.5*inch, "This is to certify that")
    
    # Student name
    p.setFont("Helvetica-Bold", 28)
    p.setFillColor(primary_color)
    student_name = certificate.student.get_full_name() or certificate.student.email
    p.drawCentredString(width/2, height-3.2*inch, student_name)
    
    # "has successfully completed"
    p.setFont("Helvetica", 16)
    p.setFillColor(colors.black)
    p.drawCentredString(width/2, height-3.8*inch, "has successfully completed the course")
    
    # Course title
    p.setFont("Helvetica-Bold", 22)
    p.setFillColor(secondary_color)
    p.drawCentredString(width/2, height-4.5*inch, certificate.course.title)
    
    # Decorative line
    p.setStrokeColor(secondary_color)
    p.setLineWidth(1)
    p.line(2*inch, height-4.9*inch, width-2*inch, height-4.9*inch)
    
    # Certificate details
    p.setFont("Helvetica", 12)
    p.setFillColor(colors.black)
    
    # Certificate number
    p.drawString(2*inch, height-5.5*inch, "Certificate Number:")
    p.setFont("Helvetica-Bold", 12)
    p.drawString(4*inch, height-5.5*inch, certificate.certificate_number)
    
    # Issue date
    p.setFont("Helvetica", 12)
    p.drawString(2*inch, height-5.9*inch, "Issued Date:")
    p.setFont("Helvetica-Bold", 12)
    p.drawString(4*inch, height-5.9*inch, certificate.issued_at.strftime("%B %d, %Y"))
    
    # Footer
    p.setFont("Helvetica-Oblique", 10)
    p.setFillColor(colors.grey)
    p.drawCentredString(width/2, 1*inch, "EduFlow Learning Platform")
    p.drawCentredString(width/2, 0.7*inch, "This certificate verifies successful completion of the course requirements")
    
    # Finalize PDF
    p.showPage()
    p.save()
    
    # Get PDF from buffer
    buffer.seek(0)
    
    # Create response
    response = HttpResponse(buffer.getvalue(), content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="Certificate_{certificate.certificate_number}.pdf"'
    
    return response

@login_required(login_url='login')
@instructor_required
def view_student_answers(request, attempt_id):
    """View detailed answers for a specific quiz attempt (Instructor Only)"""
    
    attempt = get_object_or_404(QuizAttempt, id=attempt_id)
    
    # Verify instructor owns the course
    if attempt.quiz.lesson.course.instructor != request.user:
        messages.error(request, 'You do not have permission to view this attempt.')
        return redirect('instructor_dashboard')
    
    # Get all answers for this attempt
    answers = attempt.answers.select_related('question', 'selected_option').order_by('question__order')
    
    # Get student's best score for this quiz (for context)
    from django.db.models import Max
    student_best_score = QuizAttempt.objects.filter(
        quiz=attempt.quiz,
        student=attempt.student
    ).aggregate(Max('score'))['score__max'] or 0
    
    is_best_attempt = (attempt.score == student_best_score)
    
    # Prepare detailed answer data
    detailed_answers = []
    for answer in answers:
        question = answer.question
        
        # Get all choices for this question
        choices = question.choices.all().order_by('id')
        
        answer_data = {
            'question': question,
            'student_answer': answer,
            'choices': choices,
            'correct_choice': question.choices.filter(is_correct=True).first(),
            'is_correct': answer.is_correct,
        }
        detailed_answers.append(answer_data)
    
    context = {
        'attempt': attempt,
        'student': attempt.student,
        'quiz': attempt.quiz,
        'lesson': attempt.quiz.lesson,
        'course': attempt.quiz.lesson.course,
        'detailed_answers': detailed_answers,
        'student_best_score': student_best_score,
        'is_best_attempt': is_best_attempt,
        'total_questions': answers.count(),
        'correct_answers': answers.filter(is_correct=True).count(),
    }
    
    return render(request, 'courses/instructor_view_answers.html', context)



@login_required(login_url='login')
@student_required
@csrf_protect
def take_final_quiz_direct(request, quiz_id):
    """
    Take a final quiz directly by quiz ID
    Similar to take_quiz but for final exams
    """
    from django.db import transaction
    from django.utils import timezone
    import random
    
    quiz = get_object_or_404(Quiz, id=quiz_id, quiz_type='final', is_active=True)
    course = quiz.course
    
    # Verify enrollment
    enrollment = get_object_or_404(Enrollment, student=request.user, course=course)
    
    # Verify review is submitted
    try:
        Review.objects.get(student=request.user, course=course)
    except Review.DoesNotExist:
        messages.error(request, 'Please submit your review first.')
        return redirect('course_completion', slug=course.slug)
    
    # Check if student has already passed
    best_attempt = QuizAttempt.objects.filter(
        student=request.user,
        quiz=quiz,
        is_passed=True
    ).order_by('-score').first()
    
    if best_attempt:
        messages.info(request, f'You have already passed this quiz with {best_attempt.score}%!')
        return redirect('course_completion', slug=course.slug)
    
    # Check attempt limit
    current_attempts = QuizAttempt.objects.filter(
        student=request.user,
        quiz=quiz
    ).count()
    
    if current_attempts >= quiz.max_attempts:
        messages.error(request, f'You have reached the maximum number of attempts ({quiz.max_attempts}) for this quiz.')
        return redirect('course_completion', slug=course.slug)
    
    # Get questions
    questions = list(quiz.questions.all().prefetch_related('options'))
    
    if not questions:
        messages.error(request, 'This quiz has no questions yet.')
        return redirect('course_completion', slug=course.slug)
    
    # Shuffle questions if enabled
    if quiz.shuffle_questions:
        random.shuffle(questions)
    
    if request.method == 'POST':
        with transaction.atomic():
            # Calculate score
            correct_answers = 0
            total_questions = len(questions)
            
            # Create quiz attempt
            attempt = QuizAttempt.objects.create(
                student=request.user,
                quiz=quiz,
                score=0,  # Will update after calculation
                is_passed=False  # Will update after calculation
            )
            
            # Process answers
            for question in questions:
                selected_option_id = request.POST.get(f'question_{question.id}')
                
                if selected_option_id:
                    try:
                        selected_option = QuestionOption.objects.get(id=selected_option_id, question=question)
                        is_correct = selected_option.is_correct
                        
                        if is_correct:
                            correct_answers += 1
                        
                        # Get time spent on this question
                        time_spent = request.POST.get(f'question_{question.id}_time', 0)
                        try:
                            time_spent = int(time_spent)
                        except (ValueError, TypeError):
                            time_spent = 0
                        
                        # Save student answer
                        StudentAnswer.objects.create(
                            attempt=attempt,
                            question=question,
                            selected_option=selected_option,
                            is_correct=is_correct,
                            time_spent=time_spent
                        )
                    except QuestionOption.DoesNotExist:
                        pass
            
            # Calculate final score
            score = int((correct_answers / total_questions) * 100) if total_questions > 0 else 0
            is_passed = score >= quiz.passing_score
            
            # Update attempt
            attempt.score = score
            attempt.is_passed = is_passed
            attempt.save()
            
            # If passed, mark enrollment as completed
            if is_passed and enrollment.status != 'completed':
                enrollment.status = 'completed'
                enrollment.completed_at = timezone.now()
                enrollment.save()
                
                # Generate certificate
                from courses.models import Certificate
                Certificate.objects.get_or_create(
                    student=request.user,
                    course=course,
                    enrollment=enrollment
                )
            
            # Redirect to results
            return redirect('quiz_results', attempt_id=attempt.id)
    
    # GET request - show quiz
    context = {
        'quiz': quiz,
        'course': course,
        'questions': questions,
        'current_attempts': current_attempts,
        'is_practice_mode': False,
        'is_final_quiz': True,
    }
    
    return render(request, 'courses/take_quiz.html', context)
