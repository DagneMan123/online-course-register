"""
Management command to fix enrollments that have 100% progress but status is not 'completed'.

Usage:
    python manage.py fix_completed_enrollments
    python manage.py fix_completed_enrollments --dry-run  (preview changes without saving)
"""
from django.core.management.base import BaseCommand
from django.utils import timezone
from courses.models import Enrollment, Quiz, Certificate
import logging

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Fix enrollments with 100% progress but status not marked as completed'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Preview changes without actually updating the database',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        
        if dry_run:
            self.stdout.write(self.style.WARNING('DRY RUN MODE - No changes will be saved'))
        
        self.stdout.write('=' * 70)
        self.stdout.write('Fixing Completed Enrollments')
        self.stdout.write('=' * 70)
        
        # Get all enrollments with 100% progress but not marked as completed
        enrollments_to_fix = Enrollment.objects.filter(
            progress_percentage=100,
            status='active'  # Not completed yet
        ).select_related('student', 'course')
        
        total_enrollments = enrollments_to_fix.count()
        
        if total_enrollments == 0:
            self.stdout.write(self.style.SUCCESS('✅ No enrollments need fixing!'))
            return
        
        self.stdout.write(f'\nFound {total_enrollments} enrollment(s) with 100% progress but not completed\n')
        
        fixed_count = 0
        skipped_quiz_count = 0
        certificate_generated_count = 0
        
        for enrollment in enrollments_to_fix:
            student = enrollment.student
            course = enrollment.course
            
            self.stdout.write(f'\n[{enrollment.id}] {student.username} - {course.title}')
            self.stdout.write(f'  Progress: {enrollment.progress_percentage}%')
            self.stdout.write(f'  Current Status: {enrollment.status}')
            
            # Check if course has quizzes
            course_has_quiz = Quiz.objects.filter(lesson__course=course).exists()
            
            if course_has_quiz:
                # Course has quiz - check if passed
                accuracy = enrollment.accuracy_score
                self.stdout.write(f'  Quiz Accuracy: {accuracy}%')
                
                if accuracy >= 70:
                    # Quiz passed - mark as completed
                    self.stdout.write(self.style.SUCCESS(f'  ✅ Quiz passed - Marking as completed'))
                    
                    if not dry_run:
                        enrollment.status = 'completed'
                        enrollment.completed_at = timezone.now()
                        enrollment.save()
                        
                        # Check if certificate exists
                        certificate = Certificate.objects.filter(
                            student=student,
                            course=course
                        ).first()
                        
                        if not certificate:
                            # Generate certificate
                            from courses.signals import generate_certificate
                            cert = generate_certificate(student, course, enrollment)
                            if cert:
                                certificate_generated_count += 1
                                self.stdout.write(self.style.SUCCESS(f'  📜 Certificate generated: {cert.certificate_number}'))
                        else:
                            self.stdout.write(f'  📜 Certificate already exists: {certificate.certificate_number}')
                    
                    fixed_count += 1
                else:
                    # Quiz not passed
                    self.stdout.write(self.style.WARNING(
                        f'  ⏳ Quiz not passed (Accuracy: {accuracy}%, minimum 70% required) - Skipping'
                    ))
                    skipped_quiz_count += 1
            else:
                # No quiz - mark as completed immediately
                self.stdout.write(self.style.SUCCESS(f'  ✅ No quiz required - Marking as completed'))
                
                if not dry_run:
                    enrollment.status = 'completed'
                    enrollment.completed_at = timezone.now()
                    enrollment.save()
                    
                    # Check if certificate exists
                    certificate = Certificate.objects.filter(
                        student=student,
                        course=course
                    ).first()
                    
                    if not certificate:
                        # Generate certificate
                        from courses.signals import generate_certificate
                        cert = generate_certificate(student, course, enrollment)
                        if cert:
                            certificate_generated_count += 1
                            self.stdout.write(self.style.SUCCESS(f'  📜 Certificate generated: {cert.certificate_number}'))
                    else:
                        self.stdout.write(f'  📜 Certificate already exists: {certificate.certificate_number}')
                
                fixed_count += 1
        
        # Summary
        self.stdout.write('\n' + '=' * 70)
        self.stdout.write('SUMMARY')
        self.stdout.write('=' * 70)
        self.stdout.write(f'Total enrollments checked: {total_enrollments}')
        self.stdout.write(self.style.SUCCESS(f'Fixed (marked as completed): {fixed_count}'))
        self.stdout.write(self.style.SUCCESS(f'Certificates generated: {certificate_generated_count}'))
        self.stdout.write(self.style.WARNING(f'Skipped (quiz not passed): {skipped_quiz_count}'))
        
        if dry_run:
            self.stdout.write('\n' + self.style.WARNING('DRY RUN - No changes were saved to database'))
            self.stdout.write('Run without --dry-run to apply changes')
        else:
            self.stdout.write('\n' + self.style.SUCCESS('✅ Database updated successfully!'))
        
        self.stdout.write('=' * 70)
