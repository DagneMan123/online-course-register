"""
Django management command to add verification fields to CustomUser model
Run with: python manage.py add_verification_fields
"""

from django.core.management.base import BaseCommand
from django.db import connection


class Command(BaseCommand):
    help = 'Add verification_status and admin_notes fields to CustomUser model'

    def handle(self, *args, **options):
        with connection.cursor() as cursor:
            try:
                # Check if columns already exist
                cursor.execute("PRAGMA table_info(accounts_customuser)")
                columns = [row[1] for row in cursor.fetchall()]
                
                if 'verification_status' not in columns:
                    self.stdout.write('Adding verification_status column...')
                    cursor.execute("""
                        ALTER TABLE accounts_customuser 
                        ADD COLUMN verification_status VARCHAR(20) DEFAULT 'pending'
                    """)
                    
                    # Update existing instructors
                    cursor.execute("""
                        UPDATE accounts_customuser 
                        SET verification_status = 'verified' 
                        WHERE role = 'instructor' AND is_verified = 1
                    """)
                    
                    cursor.execute("""
                        UPDATE accounts_customuser 
                        SET verification_status = 'pending' 
                        WHERE role = 'instructor' AND is_verified = 0
                    """)
                    
                    self.stdout.write(
                        self.style.SUCCESS('Successfully added verification_status column')
                    )
                else:
                    self.stdout.write('verification_status column already exists')
                
                if 'admin_notes' not in columns:
                    self.stdout.write('Adding admin_notes column...')
                    cursor.execute("""
                        ALTER TABLE accounts_customuser 
                        ADD COLUMN admin_notes TEXT
                    """)
                    self.stdout.write(
                        self.style.SUCCESS('Successfully added admin_notes column')
                    )
                else:
                    self.stdout.write('admin_notes column already exists')
                
                self.stdout.write(
                    self.style.SUCCESS('Verification fields setup complete!')
                )
                
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(f'Error adding verification fields: {str(e)}')
                )