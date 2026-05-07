from django.core.management.base import BaseCommand
from courses.models import Course, Lesson

class Command(BaseCommand):
    help = 'Debug lesson navigation and fix order issues'

    def add_arguments(self, parser):
        parser.add_argument(
            '--course-id',
            type=int,
            help='Specific course ID to debug',
        )
        parser.add_argument(
            '--fix-orders',
            action='store_true',
            help='Fix lesson order numbering (1, 2, 3, etc.)',
        )

    def handle(self, *args, **options):
        course_id = options.get('course_id')
        fix_orders = options.get('fix_orders')
        
        if course_id:
            courses = Course.objects.filter(id=course_id)
        else:
            courses = Course.objects.all()
        
        if not courses.exists():
            self.stdout.write(self.style.WARNING('No courses found.'))
            return
        
        for course in courses:
            self.stdout.write(f'\n{"="*60}')
            self.stdout.write(f'COURSE: {course.title} (ID: {course.id})')
            self.stdout.write(f'{"="*60}')
            
            lessons = course.lessons.all().order_by('order', 'id')
            
            if not lessons.exists():
                self.stdout.write(self.style.WARNING('  No lessons found in this course.'))
                continue
            
            self.stdout.write(f'  Total lessons: {lessons.count()}')
            self.stdout.write(f'  Lessons ordered by "order" field:')
            
            # Show current lesson order
            for i, lesson in enumerate(lessons, 1):
                status = "✅" if lesson.order == i else "❌"
                self.stdout.write(
                    f'    {status} Lesson {i}: "{lesson.title}" '
                    f'(ID: {lesson.id}, Order: {lesson.order})'
                )
            
            # Check for navigation issues
            navigation_issues = []
            for lesson in lessons:
                next_lesson = course.lessons.filter(order__gt=lesson.order).order_by('order').first()
                prev_lesson = course.lessons.filter(order__lt=lesson.order).order_by('-order').first()
                
                expected_next = lessons.filter(order__gt=lesson.order).first()
                expected_prev = lessons.filter(order__lt=lesson.order).last()
                
                if next_lesson != expected_next:
                    navigation_issues.append(f'Next lesson mismatch for "{lesson.title}"')
                if prev_lesson != expected_prev:
                    navigation_issues.append(f'Previous lesson mismatch for "{lesson.title}"')
            
            if navigation_issues:
                self.stdout.write(self.style.ERROR('  NAVIGATION ISSUES FOUND:'))
                for issue in navigation_issues:
                    self.stdout.write(f'    ❌ {issue}')
            else:
                self.stdout.write(self.style.SUCCESS('  ✅ Navigation looks good!'))
            
            # Fix orders if requested
            if fix_orders:
                self.stdout.write(f'\n  FIXING LESSON ORDERS...')
                for i, lesson in enumerate(lessons, 1):
                    if lesson.order != i:
                        old_order = lesson.order
                        lesson.order = i
                        lesson.save()
                        self.stdout.write(
                            f'    Fixed: "{lesson.title}" order {old_order} → {i}'
                        )
                
                self.stdout.write(self.style.SUCCESS('  ✅ Lesson orders fixed!'))
            
            # Show navigation test
            self.stdout.write(f'\n  NAVIGATION TEST:')
            for lesson in lessons:
                next_lesson = course.lessons.filter(order__gt=lesson.order).order_by('order').first()
                prev_lesson = course.lessons.filter(order__lt=lesson.order).order_by('-order').first()
                
                next_info = f'Next: "{next_lesson.title}"' if next_lesson else 'Next: None (last lesson)'
                prev_info = f'Prev: "{prev_lesson.title}"' if prev_lesson else 'Prev: None (first lesson)'
                
                self.stdout.write(f'    "{lesson.title}" → {next_info}, {prev_info}')
        
        if not fix_orders:
            self.stdout.write(f'\n{"="*60}')
            self.stdout.write('To fix lesson order issues, run:')
            self.stdout.write('python manage.py debug_lesson_navigation --fix-orders')
            if course_id:
                self.stdout.write(f'python manage.py debug_lesson_navigation --course-id {course_id} --fix-orders')