from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from courses.models import Course, Enrollment

User = get_user_model()

class Command(BaseCommand):
    help = 'Debug enrollment counts for instructors'

    def add_arguments(self, parser):
        parser.add_argument(
            '--instructor-email',
            type=str,
            help='Specific instructor email to debug',
        )

    def handle(self, *args, **options):
        instructor_email = options.get('instructor_email')
        
        if instructor_email:
            try:
                instructors = [User.objects.get(email=instructor_email, role='instructor')]
            except User.DoesNotExist:
                self.stdout.write(self.style.ERROR(f'Instructor with email {instructor_email} not found'))
                return
        else:
            instructors = User.objects.filter(role='instructor')
        
        if not instructors:
            self.stdout.write(self.style.WARNING('No instructors found.'))
            return
        
        for instructor in instructors:
            self.stdout.write(f'\n{"="*60}')
            self.stdout.write(f'INSTRUCTOR: {instructor.get_full_name() or instructor.username} ({instructor.email})')
            self.stdout.write(f'{"="*60}')
            
            # Get instructor's courses
            courses = Course.objects.filter(instructor=instructor)
            self.stdout.write(f'Total Courses: {courses.count()}')
            
            # Get all enrollments for instructor's courses
            all_enrollments = Enrollment.objects.filter(course__instructor=instructor)
            self.stdout.write(f'Total Enrollments: {all_enrollments.count()}')
            
            # Get unique students
            unique_students = all_enrollments.values('student').distinct().count()
            self.stdout.write(f'Unique Students: {unique_students}')
            
            # Show enrollment details
            if all_enrollments.exists():
                self.stdout.write(f'\nENROLLMENT DETAILS:')
                for enrollment in all_enrollments:
                    self.stdout.write(
                        f'  • {enrollment.student.email} → {enrollment.course.title} '
                        f'(Status: {enrollment.status}, Progress: {enrollment.progress_percentage}%)'
                    )
            
            # Show course-by-course breakdown
            self.stdout.write(f'\nCOURSE BREAKDOWN:')
            for course in courses:
                course_enrollments = course.enrollment_set.count()
                self.stdout.write(
                    f'  • "{course.title}" → {course_enrollments} enrollment(s) '
                    f'(Status: {course.status})'
                )
            
            # Test the exact logic from views.py
            test_total = Enrollment.objects.filter(
                course__instructor=instructor
            ).values('student').distinct().count()
            
            self.stdout.write(f'\nTEST LOGIC RESULT:')
            self.stdout.write(f'  Enrollment.objects.filter(course__instructor=instructor).values("student").distinct().count() = {test_total}')
            
            if test_total != unique_students:
                self.stdout.write(self.style.ERROR('  ❌ MISMATCH! Logic error detected.'))
            else:
                self.stdout.write(self.style.SUCCESS('  ✅ Logic matches expected result.'))
        
        self.stdout.write(f'\n{"="*60}')
        self.stdout.write('SUMMARY:')
        self.stdout.write('If counts are 0 but enrollments exist, check:')
        self.stdout.write('1. Instructor role assignment')
        self.stdout.write('2. Course ownership (instructor field)')
        self.stdout.write('3. Enrollment course relationships')
        self.stdout.write('4. Database integrity')