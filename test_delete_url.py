#!/usr/bin/env python
"""
Quick test to verify the delete URL is accessible
Run with: python test_delete_url.py
"""

import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'EduFlow.settings')
django.setup()

from django.urls import reverse, resolve

print("=" * 60)
print("🔍 Testing Delete Audit Log URL")
print("=" * 60)

try:
    # Test URL reverse
    url = reverse('delete_audit_log', kwargs={'log_id': 256})
    print(f"✅ URL reverse works: {url}")
    
    # Test URL resolve
    resolved = resolve(url)
    print(f"✅ URL resolves to: {resolved.func.__name__}")
    print(f"✅ View module: {resolved.func.__module__}")
    
    # Check if view function exists
    from accounts.views import delete_audit_log
    print(f"✅ View function exists: {delete_audit_log}")
    
    print("\n" + "=" * 60)
    print("✅ ALL TESTS PASSED!")
    print("=" * 60)
    print("\nThe URL should work now. Try these steps:")
    print("1. Restart Django server (Ctrl+C, then: python manage.py runserver)")
    print("2. Hard refresh browser (Ctrl+Shift+R)")
    print("3. Click a trash icon")
    print("\nExpected URL: http://127.0.0.1:8000/admin/audit-logs/delete/256/")
    
except Exception as e:
    print(f"\n❌ ERROR: {e}")
    import traceback
    traceback.print_exc()
