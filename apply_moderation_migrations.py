#!/usr/bin/env python
"""
Simple script to apply the moderation system migrations
Run this to create the InstructorNotification table and update Course status choices
"""

import os
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'EduFlow.settings')
django.setup()

from django.core.management import execute_from_command_line
import sys

def main():
    print("🚀 Applying Course Moderation System Migrations...")
    print("=" * 50)
    
    try:
        print("\n1️⃣ Applying accounts migrations...")
        execute_from_command_line(['manage.py', 'migrate', 'accounts'])
        print("✅ Accounts migrations applied successfully!")
        
        print("\n2️⃣ Applying courses migrations...")
        execute_from_command_line(['manage.py', 'migrate', 'courses'])
        print("✅ Courses migrations applied successfully!")
        
        print("\n🎉 All migrations applied successfully!")
        print("The Course Moderation System is now ready to use.")
        
    except Exception as e:
        print(f"\n❌ Migration failed: {str(e)}")
        print("Please run the migrations manually:")
        print("  python manage.py migrate accounts")
        print("  python manage.py migrate courses")

if __name__ == '__main__':
    main()