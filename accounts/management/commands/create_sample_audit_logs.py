from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from accounts.models import AuditLog
from datetime import datetime, timedelta
import random

User = get_user_model()

class Command(BaseCommand):
    help = 'Create sample audit logs for testing filters'

    def add_arguments(self, parser):
        parser.add_argument(
            '--count',
            type=int,
            default=50,
            help='Number of sample logs to create (default: 50)'
        )

    def handle(self, *args, **options):
        count = options['count']
        
        self.stdout.write(f'Creating {count} sample audit logs...')
        
        # Get or create sample users
        users = []
        
        # Admin user
        admin_user, created = User.objects.get_or_create(
            username='sample_admin',
            defaults={
                'email': 'admin@sample.com',
                'first_name': 'Sample',
                'last_name': 'Admin',
                'role': 'admin'
            }
        )
        if created:
            admin_user.set_password('samplepass123')
            admin_user.save()
        users.append(admin_user)
        
        # Instructor users
        for i in range(3):
            instructor, created = User.objects.get_or_create(
                username=f'sample_instructor_{i+1}',
                defaults={
                    'email': f'instructor{i+1}@sample.com',
                    'first_name': f'Instructor',
                    'last_name': f'User{i+1}',
                    'role': 'instructor'
                }
            )
            if created:
                instructor.set_password('samplepass123')
                instructor.save()
            users.append(instructor)
        
        # Student users
        for i in range(5):
            student, created = User.objects.get_or_create(
                username=f'sample_student_{i+1}',
                defaults={
                    'email': f'student{i+1}@sample.com',
                    'first_name': f'Student',
                    'last_name': f'User{i+1}',
                    'role': 'student'
                }
            )
            if created:
                student.set_password('samplepass123')
                student.save()
            users.append(student)
        
        # Sample data for logs
        action_types = [choice[0] for choice in AuditLog.ACTION_TYPES]
        object_types = ['User', 'Course', 'Lesson', 'Enrollment', 'Quiz']
        ip_addresses = [
            '192.168.1.100', '192.168.1.101', '192.168.1.102',
            '10.0.0.50', '10.0.0.51', '172.16.0.10',
            '203.0.113.1', '198.51.100.1', '192.0.2.1'
        ]
        
        sample_objects = [
            'Course: Python Programming',
            'Course: Web Development',
            'Course: Data Science',
            'User: John Doe',
            'User: Jane Smith',
            'Lesson: Introduction to Variables',
            'Lesson: Functions and Methods',
            'Quiz: Python Basics',
            'Quiz: HTML Fundamentals'
        ]
        
        sample_details = [
            'User successfully logged into the system',
            'New course created and published',
            'Student enrolled in course',
            'Instructor verification completed',
            'Course content updated',
            'User profile information modified',
            'Quiz results submitted',
            'Course completion certificate generated',
            'Moderation action taken on content',
            'System backup completed'
        ]
        
        # Create sample logs
        created_logs = 0
        base_time = datetime.now() - timedelta(days=30)
        
        for i in range(count):
            # Random timestamp within last 30 days
            random_days = random.randint(0, 30)
            random_hours = random.randint(0, 23)
            random_minutes = random.randint(0, 59)
            timestamp = base_time + timedelta(
                days=random_days,
                hours=random_hours,
                minutes=random_minutes
            )
            
            log_data = {
                'user': random.choice(users),
                'action_type': random.choice(action_types),
                'object_name': random.choice(sample_objects),
                'object_type': random.choice(object_types),
                'object_id': random.randint(1, 100),
                'details': random.choice(sample_details),
                'ip_address': random.choice(ip_addresses),
                'user_agent': 'Mozilla/5.0 (Sample Browser)',
            }
            
            # Create the log with custom timestamp
            log = AuditLog(**log_data)
            log.timestamp = timestamp
            log.save()
            
            created_logs += 1
        
        self.stdout.write(
            self.style.SUCCESS(
                f'Successfully created {created_logs} sample audit logs!'
            )
        )
        
        # Show summary
        self.stdout.write('\nSample Data Summary:')
        self.stdout.write(f'- Users created: {len(users)}')
        self.stdout.write(f'- Action types: {len(action_types)}')
        self.stdout.write(f'- IP addresses: {len(ip_addresses)}')
        self.stdout.write(f'- Time range: Last 30 days')
        
        self.stdout.write('\nTest the filters at: /admin/audit-logs/')