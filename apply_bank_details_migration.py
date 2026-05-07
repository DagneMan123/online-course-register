#!/usr/bin/env python
"""
Script to apply the bank details migration.
Run this from the project root directory:
    python apply_bank_details_migration.py
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'EduFlow.settings')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

django.setup()

from django.core.management import call_command

print("=" * 70)
print("Applying Bank Details Migration")
print("=" * 70)

try:
    # Show current migration status
    print("\n📋 Current migration status:")
    call_command('showmigrations', 'accounts')
    
    # Apply the migration
    print("\n🔄 Applying migration...")
    call_command('migrate', 'accounts')
    
    print("\n✅ Migration applied successfully!")
    print("\n📊 New columns added to accounts_customuser table:")
    print("   - bank_name")
    print("   - bank_account_holder")
    print("   - bank_account_number")
    print("   - bank_routing_number")
    
    print("\n🎉 You can now access the Admin Payout Requests page!")
    
except Exception as e:
    print(f"\n❌ Error applying migration: {e}")
    sys.exit(1)
