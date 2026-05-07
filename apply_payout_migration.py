#!/usr/bin/env python
"""
Script to apply the PayoutRequest migration
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'EduFlow.settings')
django.setup()

from django.core.management import call_command

print("Applying PayoutRequest migration...")
call_command('migrate', 'accounts', '0007_add_payout_request')
print("Migration applied successfully!")
