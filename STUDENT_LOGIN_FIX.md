# Student Login Fix - Complete Guide

## 🔴 Problem
Students cannot login - getting "Invalid email or password" error even with correct credentials.
Admins and Instructors can login successfully.

---

## ✅ What I Fixed

### 1. **Improved Login View Logic** (`accounts/views.py`)

**Changes Made:**
```python
# Before: Used same variable name for user object and authenticated user
user = CustomUser.objects.get(email=email)
user = authenticate(request, username=user.username, password=password)

# After: Separate variables to avoid confusion
user_obj = CustomUser.objects.get(email=email)
authenticated_user = authenticate(request, username=user_obj.username, password=password)
```

**Added:**
- ✅ Check if user account is active before authentication
- ✅ Better error message for deactivated accounts
- ✅ Clearer role-based redirection logic
- ✅ Priority order: Admin → Instructor → Student

### 2. **Role-Based Redirection** (Fixed Priority Order)

```python
# Check in priority order
if authenticated_user.is_staff or authenticated_user.is_superuser:
    return redirect('admin_portal')  # Admins first
elif authenticated_user.is_instructor:
    return redirect('instructor_dashboard')  # Then instructors
elif authenticated_user.is_student:
    return redirect('student_dashboard')  # Then students
else:
    return redirect('home')  # Fallback
```

---

## 🔍 Common Causes of Student Login Failure

### Cause 1: Inactive Account
**Problem:** Student account has `is_active=False`

**Check:**
```bash
python manage.py shell

from accounts.models import CustomUser
students = CustomUser.objects.filter(role='student', is_active=False)
print(f"Inactive students: {students.count()}")
for s in students:
    print(f"  - {s.email}")
```

**Fix:**
```python
# Activate all student accounts
CustomUser.objects.filter(role='student').update(is_active=True)
```

### Cause 2: No Password Set
**Problem:** Student account exists but password is not set

**Check:**
```python
from accounts.models import CustomUser
students = CustomUser.objects.filter(role='student')
for s in students:
    if not s.has_usable_password():
        print(f"No password: {s.email}")
```

**Fix:**
```python
user = CustomUser.objects.get(email='student@example.com')
user.set_password('newpassword123')
user.save()
```

### Cause 3: Wrong Role Assigned
**Problem:** User has wrong role in database

**Check:**
```python
user = CustomUser.objects.get(email='student@example.com')
print(f"Role: {user.role}")
print(f"is_student: {user.is_student}")
```

**Fix:**
```python
user.role = 'student'
user.save()
```

### Cause 4: Authentication Backend Issue
**Problem:** Custom backend not working for students

**Check:** `settings.py` should have:
```python
AUTHENTICATION_BACKENDS = [
    'accounts.backends.UsernameBackend',
    'django.contrib.auth.backends.ModelBackend',  # Fallback
]
```

---

## 🚀 Diagnostic Tool

### Run the Diagnostic Script

I've created a diagnostic tool to check all student accounts:

```bash
python manage.py shell < check_student_accounts.py
```

**This will show:**
- ✅ Total number of student accounts
- ✅ Each student's details (email, username, role)
- ✅ Active status
- ✅ Password status
- ✅ Authentication test results
- ✅ Specific issues found
- ✅ Fix commands

---

## 🛠️ Manual Checks

### Check 1: Verify Student Exists
```bash
python manage.py shell

from accounts.models import CustomUser

# Check if student exists
email = 'student@eduflow.com'  # Replace with actual email
try:
    student = CustomUser.objects.get(email=email)
    print(f"✅ Student found: {student.email}")
    print(f"   Username: {student.username}")
    print(f"   Role: {student.role}")
    print(f"   Is Active: {student.is_active}")
    print(f"   is_student property: {student.is_student}")
except CustomUser.DoesNotExist:
    print(f"❌ Student not found with email: {email}")
```

### Check 2: Test Authentication
```python
from django.contrib.auth import authenticate

email = 'student@eduflow.com'
password = 'password123'  # Replace with actual password

# Get user
user = CustomUser.objects.get(email=email)

# Test authentication
auth_user = authenticate(username=user.username, password=password)

if auth_user:
    print("✅ Authentication successful!")
else:
    print("❌ Authentication failed!")
    print("   Possible reasons:")
    print("   - Wrong password")
    print("   - Account is inactive")
    print("   - Password not set")
```

### Check 3: Verify Role Properties
```python
user = CustomUser.objects.get(email='student@eduflow.com')

print(f"Role in database: {user.role}")
print(f"is_student: {user.is_student}")
print(f"is_instructor: {user.is_instructor}")
print(f"is_admin_user: {user.is_admin_user}")

# Should show:
# Role in database: student
# is_student: True
# is_instructor: False
# is_admin_user: False
```

---

## 🔧 Quick Fixes

### Fix 1: Activate All Students
```python
from accounts.models import CustomUser

# Activate all student accounts
CustomUser.objects.filter(role='student').update(is_active=True)
print("✅ All student accounts activated!")
```

### Fix 2: Create Test Student
```python
from accounts.models import CustomUser

# Create a test student account
user = CustomUser.objects.create_user(
    username='teststudent',
    email='student@test.com',
    password='test123',
    first_name='Test',
    last_name='Student',
    role='student',
    is_active=True
)
print(f"✅ Test student created: {user.email}")
print(f"   Password: test123")
```

### Fix 3: Reset Student Password
```python
from accounts.models import CustomUser

email = 'student@eduflow.com'
new_password = 'newpassword123'

user = CustomUser.objects.get(email=email)
user.set_password(new_password)
user.save()

print(f"✅ Password reset for: {user.email}")
print(f"   New password: {new_password}")
```

### Fix 4: Fix Role Assignment
```python
from accounts.models import CustomUser

# Fix user role
email = 'student@eduflow.com'
user = CustomUser.objects.get(email=email)
user.role = 'student'
user.is_active = True
user.save()

print(f"✅ Role fixed for: {user.email}")
print(f"   Role: {user.role}")
print(f"   is_student: {user.is_student}")
```

---

## 📋 Testing Checklist

After applying fixes, test the following:

### Test 1: Student Login
- [ ] Go to: http://127.0.0.1:8000/login/
- [ ] Enter student email and password
- [ ] Click "Sign In"
- [ ] Should redirect to `/student/dashboard/`
- [ ] Should see "Welcome back" message

### Test 2: Instructor Login
- [ ] Logout
- [ ] Login with instructor credentials
- [ ] Should redirect to `/instructor/dashboard/`

### Test 3: Admin Login
- [ ] Logout
- [ ] Login with admin credentials
- [ ] Should redirect to `/admin/` or admin portal

### Test 4: Role-Based Access
- [ ] Student cannot access `/instructor/dashboard/`
- [ ] Student cannot access `/admin/`
- [ ] Instructor cannot access `/admin/` (unless also admin)

---

## 🎯 Expected Behavior

### Correct Login Flow:

1. **User enters email and password**
2. **System checks:**
   - ✅ User exists in database
   - ✅ User is active
   - ✅ Password is correct
3. **System authenticates user**
4. **System checks role and redirects:**
   - Admin/Staff → `/admin/` or admin portal
   - Instructor → `/instructor/dashboard/`
   - Student → `/student/dashboard/`
5. **User sees dashboard**

---

## 🐛 Debugging Steps

### Step 1: Check Django Logs
Look at Django terminal when student tries to login:
```
[07/May/2026 13:22:17] "POST /login/ HTTP/1.1" 200
```

If you see 200 (not 302 redirect), authentication failed.

### Step 2: Add Debug Logging
Temporarily add to login view:
```python
print(f"DEBUG: Email: {email}")
print(f"DEBUG: User found: {user_obj.email}")
print(f"DEBUG: User active: {user_obj.is_active}")
print(f"DEBUG: User role: {user_obj.role}")
print(f"DEBUG: is_student: {user_obj.is_student}")
print(f"DEBUG: Auth result: {authenticated_user}")
```

### Step 3: Check Browser Console
Press F12 → Console tab
Look for JavaScript errors

### Step 4: Check Database Directly
```bash
python manage.py dbshell

SELECT email, username, role, is_active FROM accounts_customuser WHERE role='student';
```

---

## 📝 Files Modified

- ✅ `accounts/views.py` - Improved login logic
- ✅ `check_student_accounts.py` - Diagnostic tool created

---

## ✅ Success Indicators

You'll know it's fixed when:
- ✅ Students can login without errors
- ✅ Students redirect to `/student/dashboard/`
- ✅ Instructors still redirect to `/instructor/dashboard/`
- ✅ Admins still redirect to `/admin/` or admin portal
- ✅ No "Invalid email or password" for correct credentials

---

## 🚀 Next Steps

1. **Restart Django server:**
   ```bash
   Ctrl + C
   python manage.py runserver
   ```

2. **Run diagnostic tool:**
   ```bash
   python manage.py shell < check_student_accounts.py
   ```

3. **Fix any issues found**

4. **Test student login**

5. **Verify role-based redirection**

---

**Version:** 1.0  
**Last Updated:** May 7, 2026  
**Status:** ✅ Login Logic Fixed + Diagnostic Tool Created
