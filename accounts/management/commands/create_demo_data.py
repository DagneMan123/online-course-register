from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from courses.models import Category, Course, Lesson

User = get_user_model()


class Command(BaseCommand):
    help = 'Create demo data for EduFlow'

    def handle(self, *args, **options):
        # Create demo users
        if not User.objects.filter(email='student@eduflow.com').exists():
            User.objects.create_user(
                username='student',
                email='student@eduflow.com',
                password='password123',
                first_name='John',
                last_name='Learner',
                role='student'
            )
            self.stdout.write(self.style.SUCCESS('Created student user'))

        if not User.objects.filter(email='instructor@eduflow.com').exists():
            User.objects.create_user(
                username='instructor',
                email='instructor@eduflow.com',
                password='password123',
                first_name='Jane',
                last_name='Teacher',
                role='instructor',
                is_verified=True
            )
            self.stdout.write(self.style.SUCCESS('Created instructor user'))

        if not User.objects.filter(email='admin@eduflow.com').exists():
            User.objects.create_superuser(
                username='admin',
                email='admin@eduflow.com',
                password='password123',
                role='admin'
            )
            self.stdout.write(self.style.SUCCESS('Created admin user'))

        # Create categories
        categories_data = [
            {'name': 'Programming', 'icon': 'code'},
            {'name': 'Design', 'icon': 'palette'},
            {'name': 'Business', 'icon': 'briefcase'},
            {'name': 'Art', 'icon': 'palette2'},
            {'name': 'Science', 'icon': 'flask'},
        ]

        for cat_data in categories_data:
            Category.objects.get_or_create(
                name=cat_data['name'],
                defaults={'icon': cat_data['icon']}
            )

        self.stdout.write(self.style.SUCCESS('Created categories'))

        # Create demo course
        instructor = User.objects.get(email='instructor@eduflow.com')
        category = Category.objects.first()

        if not Course.objects.filter(title='Python for Beginners').exists():
            course = Course.objects.create(
                title='Python for Beginners',
                description='Learn Python programming from scratch. This comprehensive course covers all the basics you need to start your programming journey.',
                instructor=instructor,
                category=category,
                price_type='free',
                status='published'
            )

            # Add lessons
            lessons_data = [
                {
                    'title': 'Introduction to Python',
                    'description': 'Get started with Python basics',
                    'content_type': 'text',
                    'text_content': '# Introduction to Python\n\nPython is a high-level programming language known for its simplicity and readability.',
                    'duration_minutes': 15,
                    'order': 1
                },
                {
                    'title': 'Variables and Data Types',
                    'description': 'Learn about variables and different data types',
                    'content_type': 'text',
                    'text_content': '# Variables and Data Types\n\nVariables are containers for storing data values.',
                    'duration_minutes': 20,
                    'order': 2
                },
                {
                    'title': 'Control Flow',
                    'description': 'Master if statements and loops',
                    'content_type': 'text',
                    'text_content': '# Control Flow\n\nControl flow statements allow you to control the execution of your program.',
                    'duration_minutes': 25,
                    'order': 3
                },
            ]

            for lesson_data in lessons_data:
                Lesson.objects.get_or_create(
                    course=course,
                    title=lesson_data['title'],
                    defaults={
                        'description': lesson_data['description'],
                        'content_type': lesson_data['content_type'],
                        'text_content': lesson_data['text_content'],
                        'duration_minutes': lesson_data['duration_minutes'],
                        'order': lesson_data['order']
                    }
                )

            self.stdout.write(self.style.SUCCESS('Created demo course with lessons'))

        self.stdout.write(self.style.SUCCESS('Demo data created successfully!'))
