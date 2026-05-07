"""
Diagnostic script to check student accounts and identify login issues
Run with: python manage.py shell < check_student_accounts.py
"""

from accounts.models import CustomUser
from django.contrib.auth import authenticate

print("=" * 70)
print("STUDENT ACCOUNT DIAGNOSTIC TOOL")
print("=" * 70)
print()

# Get all student accounts
students = CustomUser.objects.filter(role='student')
print(f"📊 Total Student Accounts: {students.count()}")
print()

if students.count() == 0:
    print("⚠️  NO STUDENT ACCOUNTS FOUND!")
    print("   Create a student account first.")
    print()
else:
    print("📋 Student Account Details:")
    print("-" * 70)
    
    for student in students:
        print(f"\n👤 Student: {student.email}")
        print(f"   Username: {student.username}")
        print(f"   Full Name: {student.get_full_name() or 'Not set'}")
        print(f"   Role: {student.role}")
        print(f"   Is Active: {student.is_active}")
        print(f"   Is Staff: {student.is_staff}")
        print(f"   Is Superuser: {student.is_superuser}")
        print(f"   Has Usable Password: {student.has_usable_password()}")
        
        # Check role properties
        print(f"\n   Role Properties:")
        print(f"   - is_student: {student.is_student}")
        print(f"   - is_instructor: {student.is_instructor}")
        print(f"   - is_admin_user: {student.is_admin_user}")
        
        # Try to authenticate
        print(f"\n   🔐 Authentication Test:")
        # Note: You'll need to know the password to test this
        # For demo accounts, password is usually 'password123'
        test_password = 'password123'
        auth_result = authenticate(username=student.username, password=test_password)
        
        if auth_result:
            print(f"   ✅ Authentication SUCCESSFUL with password '{test_password}'")
        else:
            print(f"   ❌ Authentication FAILED with password '{test_password}'")
            print(f"   Try different password or check if password is set correctly")
        
        print("-" * 70)

print()
print("=" * 70)
print("RECOMMENDATIONS:")
print("=" * 70)

# Check for common issues
inactive_students = students.filter(is_active=False)
if inactive_students.exists():
    print(f"\n⚠️  Found {inactive_students.count()} INACTIVE student account(s):")
    for student in inactive_students:
        print(f"   - {student.email} (is_active=False)")
    print("\n   FIX: Activate these accounts:")
    print("   >>> from accounts.models import CustomUser")
    print("   >>> CustomUser.objects.filter(role='student', is_active=False).update(is_active=True)")

students_without_password = [s for s in students if not s.has_usable_password()]
if students_without_password:
    print(f"\n⚠️  Found {len(students_without_password)} student(s) without usable password:")
    for student in students_without_password:
        print(f"   - {student.email}")
    print("\n   FIX: Set password for these accounts:")
    print("   >>> user = CustomUser.objects.get(email='student@example.com')")
    print("   >>> user.set_password('newpassword123')")
    print("   >>> user.save()")

print()
print("=" * 70)
print("QUICK FIX COMMANDS:")
print("=" * 70)
print()
print("# Activate all student accounts:")
print("CustomUser.objects.filter(role='student').update(is_active=True)")
print()
print("# Create a test student account:")
print("user = CustomUser.objects.create_user(")
print("    username='teststudent',")
print("    email='student@test.com',")
print("    password='test123',")
print("    first_name='Test',")
print("    last_name='Student',")
print("    role='student',")
print("    is_active=True")
print(")")
print()
print("=" * 70)
