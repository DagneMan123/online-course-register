#!/usr/bin/env python
"""
Helper script to apply the wishlist migration
Run this to create the courses_wishlist table
"""

import os
import django
import sys

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'EduFlow.settings')
django.setup()

from django.core.management import call_command
from django.db import connection

def check_table_exists():
    """Check if wishlist table already exists"""
    with connection.cursor() as cursor:
        cursor.execute("""
            SELECT name FROM sqlite_master 
            WHERE type='table' AND name='courses_wishlist'
        """)
        return cursor.fetchone() is not None

def main():
    print("=" * 60)
    print("WISHLIST MIGRATION - APPLY")
    print("=" * 60)
    print()
    
    # Check if table already exists
    if check_table_exists():
        print("✅ courses_wishlist table already exists!")
        print("   No migration needed.")
        print()
        return
    
    print("📋 Checking migrations...")
    print()
    
    try:
        # Show migration status
        print("Current migration status:")
        call_command('showmigrations', 'courses', verbosity=1)
        print()
        
        # Apply migrations
        print("Applying migrations...")
        call_command('migrate', 'courses', verbosity=2)
        print()
        
        # Verify table was created
        if check_table_exists():
            print("=" * 60)
            print("✅ SUCCESS!")
            print("=" * 60)
            print()
            print("The courses_wishlist table has been created successfully.")
            print()
            print("Next steps:")
            print("1. Restart your Django server")
            print("2. Go to http://127.0.0.1:8000/student/wishlist/")
            print("3. Test adding courses to wishlist")
            print()
        else:
            print("❌ ERROR: Table was not created")
            print("   Please check the migration file exists:")
            print("   courses/migrations/0004_wishlist.py")
            print()
    
    except Exception as e:
        print("=" * 60)
        print("❌ ERROR DURING MIGRATION")
        print("=" * 60)
        print()
        print(f"Error: {str(e)}")
        print()
        print("Troubleshooting:")
        print("1. Check that courses/migrations/0004_wishlist.py exists")
        print("2. Try running: python manage.py migrate courses")
        print("3. Check for any syntax errors in the migration file")
        print()
        sys.exit(1)

if __name__ == '__main__':
    main()
