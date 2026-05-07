"""
Management command to set up moderation features
"""
from django.core.management.base import BaseCommand
from django.core.management import call_command
from django.db import connection


class Command(BaseCommand):
    help = 'Set up moderation features by running necessary migrations'

    def handle(self, *args, **options):
        self.stdout.write('Setting up moderation features...')
        
        # Check current migration status
        self.stdout.write('Checking migration status...')
        
        try:
            # Run migrations for accounts app (AuditLog)
            self.stdout.write('Running accounts migrations...')
            call_command('migrate', 'accounts', verbosity=1)
            
            # Run migrations for courses app (ModerationFlag)
            self.stdout.write('Running courses migrations...')
            call_command('migrate', 'courses', verbosity=1)
            
            # Verify tables were created
            table_names = connection.introspection.table_names()
            
            if 'accounts_auditlog' in table_names:
                self.stdout.write(
                    self.style.SUCCESS('✓ AuditLog table created successfully')
                )
            else:
                self.stdout.write(
                    self.style.WARNING('⚠ AuditLog table not found')
                )
            
            if 'courses_moderationflag' in table_names:
                self.stdout.write(
                    self.style.SUCCESS('✓ ModerationFlag table created successfully')
                )
            else:
                self.stdout.write(
                    self.style.WARNING('⚠ ModerationFlag table not found')
                )
            
            self.stdout.write(
                self.style.SUCCESS('Moderation features setup complete!')
            )
            
            self.stdout.write('\nNext steps:')
            self.stdout.write('1. Visit /admin/moderation/ to test the moderation interface')
            self.stdout.write('2. Visit /admin/audit-logs/ to view audit logs')
            self.stdout.write('3. Try flagging or hiding a course to test functionality')
            
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Error setting up moderation features: {str(e)}')
            )
            self.stdout.write('\nTry running migrations manually:')
            self.stdout.write('python manage.py migrate accounts')
            self.stdout.write('python manage.py migrate courses')