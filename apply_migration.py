#!/usr/bin/env python
"""
Script to apply the Certificate migration
Run this from the project root: python apply_migration.py
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'EduFlow.settings')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

django.setup()

from django.core.management import call_command

print("=" * 60)
print("Applying Certificate Migration")
print("=" * 60)

try:
    # Apply the migration
    call_command('migrate', 'courses', verbosity=2)
    
    print("\n" + "=" * 60)
    print("✅ Migration Applied Successfully!")
    print("=" * 60)
    print("\nThe courses_certificate table has been created.")
    print("You can now:")
    print("  - Take quizzes")
    print("  - Auto-generate certificates on course completion")
    print("  - View certificates")
    
except Exception as e:
    print("\n" + "=" * 60)
    print("❌ Migration Failed!")
    print("=" * 60)
    print(f"\nError: {str(e)}")
    print("\nTroubleshooting:")
    print("1. Make sure you're in the project root directory")
    print("2. Make sure your virtual environment is activated")
    print("3. Check that db.sqlite3 exists")
    print("4. Try: python manage.py migrate courses")
    sys.exit(1)
