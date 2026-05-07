#!/usr/bin/env python
"""
Script to apply the Quiz Advanced Features migration
Adds teacher_feedback to QuizAttempt and time_spent to StudentAnswer
"""

import os
import sys
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'EduFlow.settings')
django.setup()

from django.core.management import call_command
from django.db import connection

def check_field_exists(table_name, field_name):
    """Check if a field exists in a table"""
    with connection.cursor() as cursor:
        cursor.execute(f"PRAGMA table_info({table_name})")
        columns = [row[1] for row in cursor.fetchall()]
        return field_name in columns

def main():
    print("=" * 60)
    print("Quiz Advanced Features Migration")
    print("=" * 60)
    print()
    
    # Check current state
    print("Checking current database state...")
    
    has_teacher_feedback = check_field_exists('courses_quizattempt', 'teacher_feedback')
    has_time_spent = check_field_exists('courses_studentanswer', 'time_spent')
    
    print(f"✓ QuizAttempt.teacher_feedback exists: {has_teacher_feedback}")
    print(f"✓ StudentAnswer.time_spent exists: {has_time_spent}")
    print()
    
    if has_teacher_feedback and has_time_spent:
        print("✅ All fields already exist! No migration needed.")
        return
    
    # Apply migration
    print("Applying migration 0016_add_feedback_and_time_tracking...")
    try:
        call_command('migrate', 'courses', verbosity=2)
        print()
        print("✅ Migration applied successfully!")
        print()
        
        # Verify
        print("Verifying changes...")
        has_teacher_feedback = check_field_exists('courses_quizattempt', 'teacher_feedback')
        has_time_spent = check_field_exists('courses_studentanswer', 'time_spent')
        
        if has_teacher_feedback and has_time_spent:
            print("✅ All fields verified successfully!")
            print()
            print("New Features Available:")
            print("  1. Teacher's Feedback Box - Instructors can provide personalized feedback")
            print("  2. Time Tracking - Track how long students spend on each question")
            print()
            print("Next Steps:")
            print("  1. Visit the Quiz Drill-down page as an instructor")
            print("  2. Try adding feedback to a student's quiz attempt")
            print("  3. Have students take quizzes to see time tracking in action")
        else:
            print("⚠️  Warning: Fields may not have been created properly")
            print("   Please check the migration manually")
    
    except Exception as e:
        print(f"❌ Error applying migration: {str(e)}")
        sys.exit(1)

if __name__ == '__main__':
    main()
