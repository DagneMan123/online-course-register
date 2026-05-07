from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from courses.models import Course, Category, Lesson
from django.utils.text import slugify

User = get_user_model()

class Command(BaseCommand):
    help = 'Create a sample course for testing'

    def add_arguments(self, parser):
        parser.add_argument('--title', type=str, default='Python Programming', help='Course title')
        parser.add_argument('--instructor-email', type=str, help='Instructor email (optional)')

    def handle(self, *args, **options):
        title = options['title']
        instructor_email = options.get('instructor_email')
        
        # Get or create instructor
        if instructor_email:
            try:
                instructor = User.objects.get(email=instructor_email, role='instructor')
            except User.DoesNotExist:
                self.stdout.write(self.style.ERROR(f'Instructor with email {instructor_email} not found'))
                return
        else:
            # Get first instructor or create one
            instructor = User.objects.filter(role='instructor').first()
            if not instructor:
                instructor = User.objects.create_user(
                    username='instructor1',
                    email='instructor@example.com',
                    password='password123',
                    first_name='John',
                    last_name='Instructor',
                    role='instructor'
                )
                self.stdout.write(self.style.SUCCESS(f'Created instructor: {instructor.email}'))
        
        # Create course
        course = Course.objects.create(
            title=title,
            description=f'Learn {title} from basics to advanced level. This is a comprehensive course covering all essential topics.',
            instructor=instructor,
            status='published',
            price_type='free'
        )
        
        # Create a sample lesson
        lesson = Lesson.objects.create(
            course=course,
            title='Introduction',
            description='Welcome to the course! This lesson covers the basics.',
            content_type='video',
            video_url='https://www.youtube.com/watch?v=dQw4w9WgXcQ',
            duration_minutes=15,
            order=1
        )
        
        self.stdout.write(
            self.style.SUCCESS(
                f'Successfully created course:\n'
                f'- Title: {course.title}\n'
                f'- Slug: {course.slug}\n'
                f'- URL: /courses/course/{course.slug}/\n'
                f'- Instructor: {instructor.get_full_name() or instructor.username}\n'
                f'- Lessons: {course.lessons.count()}'
            )
        )