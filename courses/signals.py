"""
Django signals for automatic course completion and certificate generation
"""
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone
from .models import LessonProgress, Enrollment, Certificate, QuizAttempt
import logging

logger = logging.getLogger(__name__)


@receiver(post_save, sender=LessonProgress)
def check_course_completion(sender, instance, created, **kwargs):
    """
    Signal to check if a student has completed all lessons in a course.
    Automatically marks course as completed when:
    1. All lessons are completed (100% progress)
    2. Either no quiz exists OR quiz is passed (accuracy >= 70%)
    """
    # Only process when a lesson is marked as completed
    if not instance.is_completed:
        return
    
    try:
        student = instance.student
        course = instance.lesson.course
        
        # Get the enrollment for this student and course
        try:
            enrollment = Enrollment.objects.get(student=student, course=course)
        except Enrollment.DoesNotExist:
            logger.warning(f"No enrollment found for student {student.username} in course {course.title}")
            return
        
        # Skip if already completed
        if enrollment.status == 'completed':
            return
        
        # Get total lessons in the course
        total_lessons = course.lessons.count()
        
        if total_lessons == 0:
            logger.warning(f"Course {course.title} has no lessons")
            return
        
        # Get completed lessons for this student in this course
        completed_lessons = LessonProgress.objects.filter(
            student=student,
            lesson__course=course,
            is_completed=True
        ).count()
        
        # Calculate progress percentage
        progress_percentage = int((completed_lessons / total_lessons) * 100)
        
        # Update enrollment progress
        enrollment.progress_percentage = progress_percentage
        enrollment.save()
        
        # Check if all lessons are completed
        if progress_percentage >= 100:
            # All lessons done - now check quiz requirement
            
            # Check if course has any quizzes
            from .models import Quiz
            course_has_quiz = Quiz.objects.filter(lesson__course=course).exists()
            
            if not course_has_quiz:
                # No quiz required - mark as completed immediately
                enrollment.status = 'completed'
                enrollment.completed_at = timezone.now()
                enrollment.save()
                logger.info(f"✅ Course completed (no quiz): {student.username} - {course.title}")
                
                # Generate certificate
                generate_certificate(student, course, enrollment)
            else:
                # Quiz exists - check if passed
                accuracy = enrollment.accuracy_score
                
                if accuracy >= 70:
                    # Quiz passed - mark as completed
                    enrollment.status = 'completed'
                    enrollment.completed_at = timezone.now()
                    enrollment.save()
                    logger.info(f"✅ Course completed (quiz passed): {student.username} - {course.title} (Accuracy: {accuracy}%)")
                    
                    # Generate certificate
                    generate_certificate(student, course, enrollment)
                else:
                    # Quiz not passed yet or not attempted
                    logger.info(f"⏳ Waiting for quiz: {student.username} - {course.title} (Accuracy: {accuracy}%)")
        else:
            logger.info(f"Progress update: {student.username} - {course.title}: {progress_percentage}%")
    
    except Exception as e:
        logger.error(f"Error in check_course_completion signal: {str(e)}", exc_info=True)


def generate_certificate(student, course, enrollment):
    """
    Generate a certificate for a completed course.
    
    CRITICAL CHECKS (MUST ALL PASS):
    1. Course must be marked as completed (100% lessons done)
    2. Student must have taken the quiz (accuracy_score > 0)
    3. Accuracy score must be >= 70%
    4. Final score must be >= 70%
    
    If ANY check fails, NO certificate is issued.
    """
    try:
        # Check if certificate already exists
        existing_certificate = Certificate.objects.filter(
            student=student,
            course=course
        ).first()
        
        if existing_certificate:
            logger.info(f"Certificate already exists for {student.username} - {course.title}")
            return existing_certificate
        
        # CRITICAL CHECK 1: Course must be completed
        if enrollment.status != 'completed':
            logger.warning(
                f"Certificate DENIED for {student.username} - {course.title}: "
                f"Course not marked as completed (status={enrollment.status})"
            )
            return None
        
        # CRITICAL CHECK 2: Student must have taken the quiz (accuracy > 0)
        accuracy = enrollment.accuracy_score
        if accuracy == 0:
            logger.warning(
                f"Certificate DENIED for {student.username} - {course.title}: "
                f"No quiz attempts found (accuracy=0%)"
            )
            return None
        
        # CRITICAL CHECK 3: Accuracy must be >= 70%
        if accuracy < 70:
            logger.warning(
                f"Certificate DENIED for {student.username} - {course.title}: "
                f"Accuracy score too low (accuracy={accuracy}%, minimum 70% required)"
            )
            return None
        
        # CRITICAL CHECK 4: Final score must be >= 70%
        final_score = enrollment.final_score
        if final_score < 70:
            logger.warning(
                f"Certificate DENIED for {student.username} - {course.title}: "
                f"Final score too low (final_score={final_score}%, minimum 70% required)"
            )
            return None
        
        # ALL CHECKS PASSED - Create certificate
        certificate = Certificate.objects.create(
            student=student,
            course=course,
            enrollment=enrollment
        )
        
        logger.info(
            f"✅ Certificate ISSUED: {certificate.certificate_number} for {student.username} - {course.title} "
            f"(Accuracy: {accuracy}%, Final Score: {final_score}%)"
        )
        return certificate
    
    except Exception as e:
        logger.error(f"Error generating certificate: {str(e)}", exc_info=True)
        return None


# Optional: Signal for when enrollment is manually marked as completed
@receiver(post_save, sender=Enrollment)
def enrollment_completion_handler(sender, instance, created, **kwargs):
    """
    Handle enrollment status changes - generate certificate if marked as completed
    """
    # Only process existing enrollments that are marked as completed
    if created or instance.status != 'completed':
        return
    
    try:
        # Check if certificate already exists
        existing_certificate = Certificate.objects.filter(
            student=instance.student,
            course=instance.course
        ).first()
        
        if not existing_certificate:
            # Generate certificate
            generate_certificate(instance.student, instance.course, instance)
    
    except Exception as e:
        logger.error(f"Error in enrollment_completion_handler: {str(e)}", exc_info=True)


# Signal to handle quiz completion and check if course should be marked as completed
@receiver(post_save, sender=QuizAttempt)
def check_course_completion_after_quiz(sender, instance, created, **kwargs):
    """
    After a quiz attempt is saved, check if:
    1. All lessons are completed (100% progress)
    2. Quiz is passed (accuracy >= 70%)
    
    If both conditions are met, mark course as completed and generate certificate.
    """
    if not created:
        return  # Only process new quiz attempts
    
    try:
        student = instance.student
        
        # Get the course from the quiz
        if hasattr(instance.quiz, 'lesson') and instance.quiz.lesson:
            course = instance.quiz.lesson.course
        elif hasattr(instance.quiz, 'course') and instance.quiz.course:
            course = instance.quiz.course
        else:
            logger.warning(f"Cannot determine course for quiz attempt {instance.id}")
            return
        
        # Get the enrollment
        try:
            enrollment = Enrollment.objects.get(student=student, course=course)
        except Enrollment.DoesNotExist:
            logger.warning(f"No enrollment found for student {student.username} in course {course.title}")
            return
        
        # Skip if already completed
        if enrollment.status == 'completed':
            return
        
        # Get total lessons in the course
        total_lessons = course.lessons.count()
        if total_lessons == 0:
            return
        
        # Get completed lessons for this student
        completed_lessons = LessonProgress.objects.filter(
            student=student,
            lesson__course=course,
            is_completed=True
        ).count()
        
        # Calculate progress
        progress_percentage = int((completed_lessons / total_lessons) * 100)
        
        # Update progress if needed
        if enrollment.progress_percentage != progress_percentage:
            enrollment.progress_percentage = progress_percentage
            enrollment.save()
        
        # Check if all lessons are completed
        if progress_percentage >= 100:
            # All lessons done - check quiz score
            accuracy = enrollment.accuracy_score
            
            if accuracy >= 70:
                # BOTH conditions met: All lessons done AND quiz passed
                enrollment.status = 'completed'
                enrollment.completed_at = timezone.now()
                enrollment.save()
                
                logger.info(
                    f"✅ Course marked as COMPLETED: {student.username} - {course.title} "
                    f"(All lessons done + Quiz passed with {accuracy}%)"
                )
                
                # Generate certificate
                generate_certificate(student, course, enrollment)
            else:
                logger.info(
                    f"⏳ Quiz not passed: {student.username} - {course.title} "
                    f"(Accuracy: {accuracy}%, minimum 70% required)"
                )
        else:
            logger.info(
                f"⏳ Quiz passed but not all lessons done: {student.username} - {course.title} "
                f"({completed_lessons}/{total_lessons} lessons, {progress_percentage}%)"
            )
    
    except Exception as e:
        logger.error(f"Error in check_course_completion_after_quiz: {str(e)}", exc_info=True)