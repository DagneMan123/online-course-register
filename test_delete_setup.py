#!/usr/bin/env python
"""
Test script to verify audit log deletion setup
Run with: python test_delete_setup.py
"""

import os
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'EduFlow.settings')
django.setup()

from accounts.models import CustomUser, AuditLog
from django.urls import reverse, resolve

def test_setup():
    print("=" * 60)
    print("🔍 AUDIT LOG DELETION SETUP TEST")
    print("=" * 60)
    print()
    
    # Test 1: Check if view exists
    print("✓ Test 1: Checking if delete_audit_log view exists...")
    try:
        from accounts.views import delete_audit_log
        print("  ✅ View function exists")
    except ImportError as e:
        print(f"  ❌ View function NOT found: {e}")
        return False
    
    # Test 2: Check URL configuration
    print("\n✓ Test 2: Checking URL configuration...")
    try:
        url = reverse('delete_audit_log', kwargs={'log_id': 1})
        print(f"  ✅ URL pattern exists: {url}")
        
        # Verify it resolves to correct view
        resolved = resolve(url)
        if resolved.func.__name__ == 'delete_audit_log':
            print(f"  ✅ URL resolves to correct view")
        else:
            print(f"  ❌ URL resolves to wrong view: {resolved.func.__name__}")
    except Exception as e:
        print(f"  ❌ URL configuration error: {e}")
        return False
    
    # Test 3: Check for superusers
    print("\n✓ Test 3: Checking for superuser accounts...")
    superusers = CustomUser.objects.filter(is_superuser=True)
    if superusers.exists():
        print(f"  ✅ Found {superusers.count()} superuser(s):")
        for user in superusers:
            print(f"     - {user.username} ({user.email})")
    else:
        print("  ⚠️  No superusers found!")
        print("     Run: python manage.py createsuperuser")
    
    # Test 4: Check current user (if username provided)
    print("\n✓ Test 4: Checking specific user...")
    username = input("  Enter your username (or press Enter to skip): ").strip()
    if username:
        try:
            user = CustomUser.objects.get(username=username)
            print(f"  User: {user.username}")
            print(f"  Email: {user.email}")
            print(f"  Is Superuser: {'✅ YES' if user.is_superuser else '❌ NO'}")
            print(f"  Is Staff: {'✅ YES' if user.is_staff else '❌ NO'}")
            print(f"  Is Active: {'✅ YES' if user.is_active else '❌ NO'}")
            
            if not user.is_superuser:
                make_super = input("\n  Make this user a superuser? (yes/no): ").strip().lower()
                if make_super == 'yes':
                    user.is_superuser = True
                    user.is_staff = True
                    user.save()
                    print(f"  ✅ {user.username} is now a superuser!")
        except CustomUser.DoesNotExist:
            print(f"  ❌ User '{username}' not found")
    
    # Test 5: Check audit logs
    print("\n✓ Test 5: Checking audit logs...")
    log_count = AuditLog.objects.count()
    print(f"  Total audit logs: {log_count}")
    
    if log_count > 0:
        print("  Recent logs:")
        for log in AuditLog.objects.order_by('-timestamp')[:5]:
            print(f"     - ID {log.id}: {log.get_action_type_display()} - {log.object_name}")
    else:
        print("  ⚠️  No audit logs found (nothing to delete)")
    
    # Test 6: Check template
    print("\n✓ Test 6: Checking template file...")
    template_path = "templates/accounts/admin/audit_logs.html"
    if os.path.exists(template_path):
        print(f"  ✅ Template exists: {template_path}")
        
        # Check for delete button
        with open(template_path, 'r', encoding='utf-8') as f:
            content = f.read()
            if 'delete-log-btn' in content:
                print("  ✅ Delete button found in template")
            else:
                print("  ❌ Delete button NOT found in template")
            
            if 'deleteAuditLog' in content:
                print("  ✅ JavaScript function found in template")
            else:
                print("  ❌ JavaScript function NOT found in template")
            
            if 'getCsrfToken' in content:
                print("  ✅ CSRF token function found in template")
            else:
                print("  ❌ CSRF token function NOT found in template")
    else:
        print(f"  ❌ Template NOT found: {template_path}")
    
    # Summary
    print("\n" + "=" * 60)
    print("📊 SUMMARY")
    print("=" * 60)
    print()
    
    if superusers.exists() and log_count > 0:
        print("✅ Setup looks good!")
        print()
        print("Next steps:")
        print("1. Start Django server: python manage.py runserver")
        print("2. Login as a superuser")
        print("3. Go to: http://localhost:8000/accounts/admin/audit-logs/")
        print("4. Click a trash icon to test deletion")
        print()
        print("If delete still doesn't work:")
        print("- Open browser console (F12)")
        print("- Look for JavaScript errors")
        print("- Check TROUBLESHOOT_DELETE_NOT_WORKING.md")
    else:
        print("⚠️  Setup incomplete:")
        if not superusers.exists():
            print("  - Create a superuser: python manage.py createsuperuser")
        if log_count == 0:
            print("  - No audit logs to delete (use the system to generate some)")
    
    print()
    print("=" * 60)

if __name__ == '__main__':
    try:
        test_setup()
    except Exception as e:
        print(f"\n❌ Error running tests: {e}")
        import traceback
        traceback.print_exc()
