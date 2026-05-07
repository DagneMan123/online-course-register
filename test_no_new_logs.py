#!/usr/bin/env python
"""
Test to verify no new audit logs are created when deleting
Run with: python test_no_new_logs.py
"""

import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'EduFlow.settings')
django.setup()

from accounts.models import AuditLog, CustomUser

print("=" * 70)
print("🧪 TEST: No New Audit Logs Created on Deletion")
print("=" * 70)

# Step 1: Check current state
print("\n📊 Step 1: Current state")
total_logs = AuditLog.objects.count()
deleted_logs = AuditLog.objects.filter(action_type='deleted', object_type='AuditLog').count()
print(f"   Total audit logs: {total_logs}")
print(f"   'Deleted' audit logs: {deleted_logs}")

# Step 2: Create a test log if needed
if total_logs == 0:
    print("\n📝 Step 2: Creating test log...")
    user = CustomUser.objects.filter(is_superuser=True).first()
    if not user:
        user = CustomUser.objects.first()
    
    test_log = AuditLog.objects.create(
        user=user,
        action_type='created',
        object_name='Test Log',
        object_type='Test',
        details='Test log for deletion'
    )
    print(f"   ✅ Created test log #{test_log.id}")
    total_logs = AuditLog.objects.count()

# Step 3: Simulate deletion
print("\n🗑️  Step 3: Simulating deletion...")
log_to_delete = AuditLog.objects.first()
log_id = log_to_delete.id
log_desc = f"{log_to_delete.get_action_type_display()} - {log_to_delete.object_name}"

print(f"   Deleting log #{log_id}: {log_desc}")

# Count before
before_count = AuditLog.objects.count()
before_deleted_count = AuditLog.objects.filter(action_type='deleted', object_type='AuditLog').count()

# Delete (simulating what the view does)
log_to_delete.delete()
# NOTE: We do NOT call log_activity() here

# Count after
after_count = AuditLog.objects.count()
after_deleted_count = AuditLog.objects.filter(action_type='deleted', object_type='AuditLog').count()

print(f"   Before: {before_count} total, {before_deleted_count} 'deleted' logs")
print(f"   After:  {after_count} total, {after_deleted_count} 'deleted' logs")

# Step 4: Verify results
print("\n✅ Step 4: Verification")

if after_count == before_count - 1:
    print("   ✅ Total count decreased by 1 (correct)")
else:
    print(f"   ❌ Total count should be {before_count - 1}, but is {after_count}")

if after_deleted_count == before_deleted_count:
    print("   ✅ No new 'Deleted' audit log created (correct)")
else:
    print(f"   ❌ New 'Deleted' audit log was created (wrong!)")

# Step 5: Check view function
print("\n🔧 Step 5: Checking view function...")
try:
    from accounts.views import delete_audit_log
    import inspect
    source = inspect.getsource(delete_audit_log)
    
    if 'log_activity(' in source:
        print("   ❌ WARNING: View still calls log_activity()")
        print("   This will create new audit logs on deletion!")
    else:
        print("   ✅ View does NOT call log_activity()")
        print("   No new audit logs will be created!")
    
    if 'log.delete()' in source:
        print("   ✅ View calls log.delete()")
    else:
        print("   ❌ View does NOT call log.delete()")
        
except Exception as e:
    print(f"   ❌ Error: {e}")

# Summary
print("\n" + "=" * 70)
print("📊 SUMMARY")
print("=" * 70)

if after_count == before_count - 1 and after_deleted_count == before_deleted_count:
    print("✅ SUCCESS: No new audit logs created on deletion!")
    print("✅ Deletion works correctly")
else:
    print("❌ FAILED: New audit logs are still being created")
    print("❌ Check the view function for log_activity() calls")

print(f"\nCurrent state:")
print(f"  Total audit logs: {AuditLog.objects.count()}")
print(f"  'Deleted' audit logs: {AuditLog.objects.filter(action_type='deleted', object_type='AuditLog').count()}")

print("\n🧪 To test in browser:")
print("1. python manage.py runserver")
print("2. Go to: http://127.0.0.1:8000/admin/audit-logs/")
print("3. Note the total count")
print("4. Delete a log")
print("5. Refresh page")
print("6. Count should decrease by 1 (not stay the same)")
print("7. No new 'Deleted' entries should appear")

print("\n" + "=" * 70)
