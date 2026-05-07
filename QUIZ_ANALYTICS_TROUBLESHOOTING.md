# Quiz Analytics Premium Header - Troubleshooting Guide

## ❌ Problem: Changes Not Showing in Browser

The template has been updated successfully, but you're not seeing the changes. This is a common Django/browser caching issue.

---

## ✅ Solution Steps (Try in Order)

### Step 1: Hard Refresh Browser (MOST COMMON FIX)
**Windows/Linux:**
- Press `Ctrl + F5`
- OR Press `Ctrl + Shift + R`

**Mac:**
- Press `Cmd + Shift + R`

This forces the browser to reload all resources without using cache.

---

### Step 2: Clear Browser Cache Completely
1. Open your browser's Developer Tools (Press `F12`)
2. Right-click on the refresh button (while DevTools is open)
3. Select **"Empty Cache and Hard Reload"**
4. OR go to Settings → Clear browsing data → Cached images and files

---

### Step 3: Restart Django Development Server
1. Stop the current server (Press `Ctrl + C` in the terminal)
2. Restart it:
   ```bash
   python manage.py runserver
   ```
3. Wait for "Starting development server at http://127.0.0.1:8000/"
4. Refresh your browser

---

### Step 4: Check Django Template Settings
Verify that Django is not caching templates in development:

**In `EduFlow/settings.py`, ensure:**
```python
DEBUG = True  # Should be True for development

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                # ... your context processors
            ],
            # Make sure this is NOT set in development:
            # 'loaders': [
            #     ('django.template.loaders.cached.Loader', [...]),
            # ],
        },
    },
]
```

---

### Step 5: Verify File Was Saved
Check that the file was actually saved:

```bash
# View the first 80 lines of the template
head -n 80 templates/courses/quiz_analytics.html
```

You should see:
```html
<!-- Premium Header Section -->
<div class="mb-5">
    <!-- Title and Export Buttons Row -->
    <div class="d-flex justify-content-between align-items-center mb-4">
```

---

### Step 6: Check for Syntax Errors
Run Django's template check:
```bash
python manage.py check
```

If there are errors, they will be displayed.

---

### Step 7: Try Incognito/Private Mode
Open your browser in incognito/private mode:
- **Chrome**: `Ctrl + Shift + N`
- **Firefox**: `Ctrl + Shift + P`
- **Edge**: `Ctrl + Shift + N`

This ensures no cached data is used.

---

### Step 8: Check the Correct URL
Make sure you're viewing the Quiz Analytics page, not a different page:

**Correct URL pattern:**
```
http://127.0.0.1:8000/courses/quiz-analytics/<quiz_id>/
```

**NOT:**
- Instructor Dashboard
- Course Detail Page
- Quiz Results Page

---

### Step 9: Verify Template Inheritance
Check that `base.html` is loading properly:

1. Open Developer Tools (F12)
2. Go to "Network" tab
3. Refresh the page
4. Look for any 404 errors or failed resources
5. Check that Bootstrap Icons CSS is loading

---

### Step 10: Manual Template Reload (Advanced)
If Django is still caching, try this:

```python
# In your Django shell
python manage.py shell

# Then run:
from django.template import engines
engines.all()[0].engine.template_loaders[0].reset()
```

---

## 🔍 Verification Checklist

After trying the solutions above, verify these elements appear:

### ✅ What You Should See:

1. **Three Metric Cards** in a horizontal row:
   - Average Class Score (Blue background)
   - Pass Rate (Green background)
   - Total Attempts (Purple background)

2. **Three Ghost Buttons** in the top-right:
   - "View All Results" (Blue border)
   - "PDF" (Red border)
   - "Excel" (Green border)

3. **Hover Effects**:
   - Cards lift up when you hover
   - Buttons fill with color when you hover

4. **Large Numbers**:
   - Numbers should be 32px (2rem) and bold
   - Colored gradient backgrounds behind numbers

---

## 🐛 Common Issues

### Issue 1: "Template Does Not Exist" Error
**Solution:** Check that the file is in the correct location:
```
templates/courses/quiz_analytics.html
```

### Issue 2: CSS Not Applied
**Solution:** Check that the `<style>` block is inside the template (at the bottom before `{% endblock %}`)

### Issue 3: Bootstrap Icons Not Showing
**Solution:** Verify `base.html` includes Bootstrap Icons:
```html
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.0/font/bootstrap-icons.css">
```

### Issue 4: Buttons Not Clickable
**Solution:** Check browser console (F12) for JavaScript errors

### Issue 5: Cards Stacking Vertically on Desktop
**Solution:** Check that `.premium-metrics-container` has `display: flex` in the CSS

---

## 📱 Mobile Testing

To test responsive design:
1. Open Developer Tools (F12)
2. Click the device toolbar icon (or press `Ctrl + Shift + M`)
3. Select a mobile device (e.g., iPhone 12)
4. Verify cards stack vertically
5. Verify button text is hidden (icons only)

---

## 🔧 Quick Debug Commands

```bash
# Check if template file exists
ls -la templates/courses/quiz_analytics.html

# View the template content
cat templates/courses/quiz_analytics.html | head -n 100

# Check Django settings
python manage.py diffsettings | grep TEMPLATE

# Run Django checks
python manage.py check

# Clear Python cache
find . -type d -name __pycache__ -exec rm -r {} +
find . -type f -name "*.pyc" -delete
```

---

## 💡 Pro Tips

1. **Always use Hard Refresh** when developing templates
2. **Keep Developer Tools open** to see network requests
3. **Check Console tab** for JavaScript errors
4. **Use Incognito mode** for clean testing
5. **Restart server** after major changes

---

## 📞 Still Not Working?

If you've tried all the above and it's still not working:

1. **Take a screenshot** of what you're seeing
2. **Check browser console** (F12 → Console tab) for errors
3. **Verify the URL** you're visiting
4. **Check Django logs** in the terminal for errors
5. **Try a different browser** (Chrome, Firefox, Edge)

---

## ✅ Success Indicators

You'll know it's working when you see:

- ✅ Three cards with colored gradient backgrounds
- ✅ Large bold numbers (80.0%, 100.0%, 10)
- ✅ Three ghost buttons with colored borders
- ✅ Smooth hover animations
- ✅ Professional Inter font
- ✅ Proper spacing and alignment

---

**Most Common Fix:** Just press `Ctrl + Shift + R` (hard refresh) in your browser! 🎉

**Version:** 1.0  
**Last Updated:** May 7, 2026
