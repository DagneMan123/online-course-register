from django.core.management.base import BaseCommand
from courses.models import Course

class Command(BaseCommand):
    help = 'List all courses with their slugs and status'

    def handle(self, *args, **options):
        courses = Course.objects.all().order_by('created_at')
        
        if not courses.exists():
            self.stdout.write(self.style.WARNING('No courses found in database.'))
            self.stdout.write('\nTo create a sample course, run:')
            self.stdout.write('python manage.py create_sample_course --title "Python Programming"')
            return
        
        self.stdout.write(f'Found {courses.count()} courses:\n')
        
        for course in courses:
            status_color = self.style.SUCCESS if course.status == 'published' else self.style.WARNING
            
            self.stdout.write(
                f'• {course.title}\n'
                f'  ID: {course.id}\n'
                f'  Slug: {course.slug}\n'
                f'  Status: {status_color(course.status)}\n'
                f'  Instructor: {course.instructor.get_full_name() or course.instructor.username}\n'
                f'  URL: /courses/course/{course.slug}/\n'
                f'  Lessons: {course.lessons.count()}\n'
            )
        
        self.stdout.write('\n' + '='*50)
        self.stdout.write('To access courses:')
        self.stdout.write('• Visit /courses/debug/ for web interface')
        self.stdout.write('• Use URLs shown above')
        self.stdout.write('• Only published courses are accessible to students')