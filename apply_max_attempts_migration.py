#!/usr/bin/env python
"""
Manual migration script to add max_attempts field to Quiz model
Run this script to apply the migration: python apply_max_attempts_migration.py
"""

import os
import sys
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'EduFlow.settings')
django.setup()

from django.db import connection

def apply_migration():
    """Apply the max_attempts field migration manually"""
    
    with connection.cursor() as cursor:
        try:
            # Check if the column already exists
            cursor.execute("PRAGMA table_info(courses_quiz)")
            columns = [row[1] for row in cursor.fetchall()]
            
            if 'max_attempts' not in columns:
                print("Adding max_attempts column to courses_quiz table...")
                
                # Add the max_attempts column with default value
                cursor.execute("""
                    ALTER TABLE courses_quiz 
                    ADD COLUMN max_attempts INTEGER DEFAULT 3 NOT NULL
                """)
                
                print("✅ Successfully added max_attempts column!")
                print("✅ Migration applied successfully!")
                
                # Update existing quizzes to have the default value
                cursor.execute("""
                    UPDATE courses_quiz 
                    SET max_attempts = 3 
                    WHERE max_attempts IS NULL
                """)
                
                print("✅ Updated existing quizzes with default max_attempts value!")
                
            else:
                print("✅ max_attempts column already exists!")
                
        except Exception as e:
            print(f"❌ Error applying migration: {str(e)}")
            return False
    
    return True

if __name__ == '__main__':
    print("🚀 Applying max_attempts migration...")
    success = apply_migration()
    
    if success:
        print("\n🎉 Migration completed successfully!")
        print("You can now use the professional 70% passing grade system with attempt limits.")
    else:
        print("\n❌ Migration failed. Please check the error messages above.")
        sys.exit(1)