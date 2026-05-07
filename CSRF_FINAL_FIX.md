# CSRF Login Error - FINAL FIX

## 🔴 Current Status
CSRF error persists on login page despite having `{% csrf_token %}` in the form.

## ✅ What I Just Fixed

### 1. Added CSRF Decorators to Login View
```python
@ensure_csrf_cookie  # Forces Django to set CSRF cookie
@csrf_protect        # Protects the view from CSRF attacks
@require_http_methods(["GET", "POST"])
def login_view(request):
    # ... login logic
```

### 2. Updated CSRF Settings
```python
CSRF_COOKIE_SAMESITE = 'Lax'  # Allows same-site navigation
SESSION_COOKIE_SAMESITE = 'Lax'
```

---

## 🚀 MANDATORY STEPS (Do ALL of These)

### Step 1: Restart Django Server
```bash
# Stop server
Ctrl + C

# Start server
python manage.py runserver
```

### Step 2: Clear Browser Data COMPLETELY
**This is CRITICAL - must clear EVERYTHING:**

#### Chrome/Edge:
```
1. Press: Ctrl + Shift + Delete
2. Time range: "All time"
3. Check ALL boxes:
   ✓ Browsing history
   ✓ Cookies and other site data
   ✓ Cached images and files
4. Click "Clear data"
5. Close ALL browser windows
6. Wait 5 seconds
7. Open NEW browser window
```

#### Firefox:
```
1. Press: Ctrl + Shift + Delete
2. Time range: "Everything"
3. Check ALL boxes:
   ✓ Browsing & Download History
   ✓ Cookies
   ✓ Cache
4. Click "Clear Now"
5. Close ALL browser windows
6. Wait 5 seconds
7. Open NEW browser window
```

### Step 3: Test in Incognito FIRST
```
1. Open Incognito window (Ctrl + Shift + N)
2. Go to: http://127.0.0.1:8000/login/
3. Open DevTools (F12)
4. Go to Console tab
5. Type: document.cookie
6. You should see: csrftoken=...
7. Try logging in
```

---

## 🔍 Debug Steps

### Check 1: Verify CSRF Cookie is Set
```
1. Go to login page
2. Press F12
3. Console tab
4. Type: document.cookie
5. Look for: csrftoken=
```

**If NO csrftoken:**
- Server isn't setting the cookie
- Check Django terminal for errors
- Verify middleware is enabled

### Check 2: Verify Form Has Token
```
1. On login page
2. Right-click → "View Page Source"
3. Ctrl + F → Search: csrfmiddlewaretoken
4. Should find: <input type="hidden" name="csrfmiddlewaretoken" value="...">
```

**If NO token in form:**
- Template rendering issue
- Check that `{% csrf_token %}` is inside `<form>` tag

### Check 3: Compare Tokens
```
1. Get cookie token:
   - F12 → Console → document.cookie
   - Copy the csrftoken value

2. Get form token:
   - F12 → Elements tab
   - Find: <input name="csrfmiddlewaretoken">
   - Copy the value

3. Compare them - they should be DIFFERENT
   - Cookie token is the master token
   - Form token is derived from cookie token
```

---

## 🛠️ Advanced Debugging

### Enable CSRF Debug Logging

Add to `settings.py`:
```python
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {
        'console': {
            'level': 'DEBUG',
            'class': 'logging.StreamHandler',
        },
    },
    'loggers': {
        'django.security.csrf': {
            'handlers': ['console'],
            'level': 'DEBUG',
            'propagate': False,
        },
    },
}
```

Restart Django and watch terminal for CSRF debug messages.

---

## 🔥 Nuclear Option (Last Resort)

### Option 1: Use Django Admin Login
```
1. Go to: http://127.0.0.1:8000/django-admin/
2. Try logging in there
3. If it works → Problem is with custom login page
4. If it fails → Problem is system-wide
```

### Option 2: Create Test User via Shell
```bash
python manage.py shell

# In shell:
from accounts.models import CustomUser
user = CustomUser.objects.create_user(
    username='testuser',
    email='test@test.com',
    password='test123',
    is_student=True
)
print("User created!")
exit()
```

Then try logging in with: test@test.com / test123

### Option 3: Temporarily Exempt Login View (TESTING ONLY!)
```python
from django.views.decorators.csrf import csrf_exempt

@csrf_exempt  # TEMPORARY - REMOVE AFTER TESTING!
@require_http_methods(["GET", "POST"])
def login_view(request):
    # ... login logic
```

**⚠️ WARNING: Remove @csrf_exempt immediately after testing!**

---

## 📝 Checklist Before Trying Again

- [ ] Django server restarted
- [ ] ALL browser data cleared (not just cookies)
- [ ] ALL browser windows closed
- [ ] Waited 5 seconds
- [ ] Opened NEW browser window
- [ ] Tried in Incognito mode first
- [ ] Checked CSRF cookie exists (F12 → Console → document.cookie)
- [ ] Checked form has token (View Source → search csrfmiddlewaretoken)
- [ ] No other tabs of the site open

---

## 🎯 Expected Behavior

### When Working Correctly:
1. Visit login page
2. CSRF cookie is set automatically
3. Form renders with hidden CSRF token
4. Submit form
5. Django validates token
6. Login succeeds
7. Redirect to dashboard

### Current Problem:
- Step 5 fails: "CSRF token from POST incorrect"
- This means token mismatch between cookie and form

---

## 💡 Common Causes

1. **Browser Cache**: Old token cached
2. **Cookie Domain**: Cookie not being sent with request
3. **Middleware Order**: CSRF middleware in wrong position
4. **Session Issues**: Session not being created
5. **HTTPS/HTTP Mismatch**: Cookie secure flag incorrect

---

## 🔧 Quick Test Commands

### Test 1: Check Middleware
```bash
python manage.py shell

from django.conf import settings
print(settings.MIDDLEWARE)
# Should include: 'django.middleware.csrf.CsrfViewMiddleware'
```

### Test 2: Check CSRF Settings
```bash
python manage.py shell

from django.conf import settings
print(f"CSRF_COOKIE_SECURE: {settings.CSRF_COOKIE_SECURE}")
print(f"CSRF_COOKIE_HTTPONLY: {settings.CSRF_COOKIE_HTTPONLY}")
print(f"CSRF_COOKIE_SAMESITE: {settings.CSRF_COOKIE_SAMESITE}")
# All should print without errors
```

### Test 3: Manual CSRF Token Generation
```bash
python manage.py shell

from django.middleware.csrf import get_token
from django.test import RequestFactory

factory = RequestFactory()
request = factory.get('/login/')
token = get_token(request)
print(f"Generated token: {token}")
# Should print a long token string
```

---

## 📞 If Still Failing

### Provide This Information:

1. **Browser Console Output**:
   ```
   F12 → Console tab → Copy all errors
   ```

2. **Django Terminal Output**:
   ```
   Copy the CSRF error lines from terminal
   ```

3. **Cookie Value**:
   ```
   F12 → Console → document.cookie
   Copy the output
   ```

4. **Form Token**:
   ```
   View Source → Search: csrfmiddlewaretoken
   Copy the value attribute
   ```

5. **Browser & Version**:
   ```
   Chrome 120? Firefox 121? Edge 120?
   ```

---

## ✅ Success Indicators

You'll know it's fixed when:
- ✅ Login page loads
- ✅ No console errors
- ✅ Can enter credentials
- ✅ Click "Sign In"
- ✅ No 403 error
- ✅ Redirects to dashboard
- ✅ Shows "Welcome back" message

---

**CRITICAL: You MUST clear ALL browser data and restart Django server for changes to take effect!**

**Version:** 2.0 (Final Fix)  
**Last Updated:** May 7, 2026  
**Status:** ✅ CSRF Decorators Added + Debug Instructions Provided
