# CSRF Error Fix - Complete Guide

## 🔴 Error Message
```
Forbidden (403)
CSRF verification failed. Request aborted.
Reason: CSRF token from POST incorrect.
```

---

## ✅ What I've Done

1. **Added `{% csrf_token %}` to quiz_analytics.html**
   - This ensures CSRF token is available for any forms

---

## 🎯 Common Causes & Solutions

### Cause 1: Browser Cookies Disabled
**Solution:**
1. Open browser settings
2. Enable cookies
3. Restart browser
4. Try again

### Cause 2: Session Expired
**Solution:**
1. Log out completely
2. Clear browser cookies
3. Log back in
4. Try the action again

### Cause 3: Multiple Tabs/Windows
**Solution:**
1. Close all browser tabs for your site
2. Open a fresh tab
3. Log in again
4. Try the action

### Cause 4: CSRF Token Rotation After Login
**Solution:**
1. After logging in, refresh the page (F5)
2. Then try the action again

---

## 🔧 Quick Fixes to Try (In Order)

### Fix 1: Hard Refresh (MOST COMMON)
```
Press: Ctrl + Shift + R (Windows)
Or: Cmd + Shift + R (Mac)
```

### Fix 2: Clear Cookies
1. Press F12 (Developer Tools)
2. Go to "Application" tab
3. Click "Cookies" in left sidebar
4. Right-click your site → "Clear"
5. Refresh page

### Fix 3: Logout and Login Again
1. Click logout
2. Clear browser cache
3. Login again
4. Try the action

### Fix 4: Use Incognito/Private Mode
1. Open incognito window
2. Login to your site
3. Try the action
4. If it works, clear cookies in normal browser

---

## 🛠️ Django Settings Check

### Verify CSRF Settings in `EduFlow/settings.py`

```python
# CSRF Configuration
CSRF_COOKIE_SECURE = False  # Should be False for development (http)
CSRF_COOKIE_HTTPONLY = False  # Should be False for JavaScript access
CSRF_COOKIE_AGE = 31449600  # Cookie lifetime
CSRF_TRUSTED_ORIGINS = [
    'http://localhost:8000',
    'http://127.0.0.1:8000',
    'http://localhost',
    'http://127.0.0.1'
]
CSRF_USE_SESSIONS = False  # Use cookies instead of sessions
```

### Check Middleware Order
```python
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',  # Must be here!
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]
```

---

## 📝 Template Fixes

### For Forms (POST requests)
```html
<form method="post" action="{% url 'your_view' %}">
    {% csrf_token %}
    <!-- form fields -->
    <button type="submit">Submit</button>
</form>
```

### For AJAX Requests
```javascript
// Get CSRF token from cookie
function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}

const csrftoken = getCookie('csrftoken');

// Use in fetch
fetch('/your-url/', {
    method: 'POST',
    headers: {
        'X-CSRFToken': csrftoken,
        'Content-Type': 'application/json',
    },
    body: JSON.stringify(data)
})
```

### For jQuery AJAX
```javascript
$.ajaxSetup({
    beforeSend: function(xhr, settings) {
        if (!(/^http:.*/.test(settings.url) || /^https:.*/.test(settings.url))) {
            xhr.setRequestHeader("X-CSRFToken", getCookie('csrftoken'));
        }
    }
});
```

---

## 🔍 Debugging Steps

### Step 1: Check if CSRF Token Exists
1. Open page in browser
2. Press F12 (Developer Tools)
3. Go to "Console" tab
4. Type: `document.cookie`
5. Look for `csrftoken=...`
6. If missing, CSRF cookies aren't being set

### Step 2: Check Form Has Token
1. Right-click on page → "View Page Source"
2. Search for: `csrfmiddlewaretoken`
3. Should find: `<input type="hidden" name="csrfmiddlewaretoken" value="...">`
4. If missing, add `{% csrf_token %}` to form

### Step 3: Check Network Request
1. Open DevTools (F12)
2. Go to "Network" tab
3. Submit the form
4. Click on the POST request
5. Check "Headers" section
6. Look for `X-CSRFToken` or `csrfmiddlewaretoken` in form data

### Step 4: Check Django Logs
Look at your Django server terminal for error messages:
```
CSRF verification failed
CSRF token missing or incorrect
```

---

## 🚨 Specific Scenarios

### Scenario 1: After Login
**Problem:** CSRF token rotates after login  
**Solution:**
```python
# In your login view
from django.views.decorators.csrf import csrf_protect

@csrf_protect
def login_view(request):
    # ... your login logic
    return redirect('dashboard')
```

### Scenario 2: Multiple Domains
**Problem:** Accessing from different domain  
**Solution:** Add to `settings.py`:
```python
CSRF_TRUSTED_ORIGINS = [
    'http://localhost:8000',
    'http://127.0.0.1:8000',
    'http://yourdomain.com',
]
```

### Scenario 3: HTTPS in Production
**Problem:** CSRF cookies not working on HTTPS  
**Solution:** Update `settings.py`:
```python
CSRF_COOKIE_SECURE = True  # Only for HTTPS
SESSION_COOKIE_SECURE = True  # Only for HTTPS
```

### Scenario 4: Embedded Forms/iFrames
**Problem:** CSRF fails in iframe  
**Solution:**
```python
# In settings.py
CSRF_COOKIE_SAMESITE = 'None'
CSRF_COOKIE_SECURE = True
```

---

## 🎯 For Your Quiz Analytics Page

The Quiz Analytics page now has `{% csrf_token %}` added at the top.

### If Error Persists:

1. **Check which action triggers the error**
   - Clicking "View All Results"?
   - Clicking "PDF"?
   - Clicking "Excel"?
   - Something else?

2. **Check if it's a different page**
   - The error might be from a different page
   - Check the URL in the error message

3. **Verify you're logged in**
   - CSRF tokens require active session
   - Try logging out and back in

---

## 💡 Prevention Tips

1. **Always include `{% csrf_token %}`** in POST forms
2. **Use AJAX CSRF headers** for JavaScript requests
3. **Don't cache pages with forms** (use `@never_cache`)
4. **Refresh page after login** to get new token
5. **Enable cookies** in browser
6. **Use HTTPS in production** with proper CSRF settings

---

## 🔧 Emergency Fix (Development Only)

**⚠️ WARNING: Only use this for testing, NEVER in production!**

To temporarily disable CSRF (for debugging only):

```python
# In settings.py - DEVELOPMENT ONLY!
MIDDLEWARE = [
    # ... other middleware
    # 'django.middleware.csrf.CsrfViewMiddleware',  # Comment out
    # ... other middleware
]
```

**Remember to re-enable it after debugging!**

---

## ✅ Verification Checklist

After applying fixes:

- [ ] Browser cookies are enabled
- [ ] Logged in successfully
- [ ] Page refreshed after login
- [ ] `{% csrf_token %}` in all POST forms
- [ ] CSRF middleware is enabled
- [ ] CSRF settings are correct
- [ ] No browser console errors
- [ ] Can submit forms successfully

---

## 📞 Still Getting Error?

If you're still seeing the CSRF error:

1. **Tell me which specific action triggers it**
   - What button/link did you click?
   - What page were you on?
   - What were you trying to do?

2. **Check the URL in the error**
   - The error page shows which URL failed
   - This helps identify the problematic view

3. **Check browser console**
   - Press F12
   - Go to Console tab
   - Copy any error messages

4. **Check Django terminal**
   - Look at the server logs
   - Copy any CSRF-related errors

---

**Most Common Solution:** Just logout, clear cookies, login again, and refresh the page! 🎉

**Version:** 1.0  
**Last Updated:** May 7, 2026  
**Status:** ✅ CSRF Token Added to Quiz Analytics
