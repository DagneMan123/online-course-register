# Admin View As Mode - Quick Reference

## ✅ Problem Solved

**Before**: Superusers forced back to admin dashboard when accessing student/instructor pages  
**After**: Superusers can access any dashboard + "View As" mode for testing

---

## 🚀 Quick Usage

### Method 1: Direct URL Access

Just type the URL directly:

```
http://localhost:8000/dashboard/student/
http://localhost:8000/dashboard/instructor/
http://localhost:8000/instructor/my-courses/
http://localhost:8000/student/my-learning/
```

**Result**: Page loads without redirect ✅

---

### Method 2: View As Mode

**Enable**:
1. Go to Admin Dashboard
2. Click "View as Student" or "View as Instructor"
3. Test the UI

**Exit**:
- Click "Exit View As Mode" button in banner

---

## 📁 Files Changed

| File | Change |
|------|--------|
| `accounts/decorators.py` | Allow superusers/staff in `@student_required` and `@instructor_required` |
| `accounts/views.py` | Added `view_as_student()`, `view_as_instructor()`, `exit_view_as()` |
| `accounts/urls.py` | Added 3 new URL patterns for View As mode |
| `accounts/view_as_middleware.py` | Created middleware for role override |
| `accounts/context_processors.py` | Added `view_as_mode()` context processor |
| `EduFlow/settings.py` | Added middleware and context processor |

---

## 🎨 Add UI Controls

### Admin Dashboard (View As Buttons)

Add to `templates/accounts/admin_portal.html`:

```html
<div class="card border-0 shadow-sm mb-4">
    <div class="card-header bg-white py-3">
        <h5 class="mb-0"><i class="bi bi-eye me-2"></i>View As Mode</h5>
    </div>
    <div class="card-body">
        <form method="post" action="{% url 'view_as_student' %}" class="d-inline">
            {% csrf_token %}
            <button type="submit" class="btn btn-primary me-2">
                <i class="bi bi-person me-2"></i>View as Student
            </button>
        </form>
        
        <form method="post" action="{% url 'view_as_instructor' %}" class="d-inline">
            {% csrf_token %}
            <button type="submit" class="btn btn-success">
                <i class="bi bi-person-badge me-2"></i>View as Instructor
            </button>
        </form>
    </div>
</div>
```

### Base Template (Exit Banner)

Add to `templates/base.html` (top of page):

```html
{% if is_viewing_as %}
<div class="alert alert-warning mb-0" style="border-radius: 0;">
    <div class="container d-flex justify-content-between align-items-center">
        <span>
            <i class="bi bi-eye me-2"></i>
            <strong>View As Mode:</strong> Viewing as 
            <span class="badge bg-dark">{{ viewing_as_role|title }}</span>
        </span>
        <form method="post" action="{% url 'exit_view_as' %}" class="d-inline">
            {% csrf_token %}
            <button type="submit" class="btn btn-sm btn-dark">
                <i class="bi bi-x-circle me-1"></i>Exit View As Mode
            </button>
        </form>
    </div>
</div>
{% endif %}
```

---

## 🔧 How It Works

### Direct Access:
```
Superuser → Student Dashboard URL
    ↓
Decorator checks: is_superuser? → Yes
    ↓
Allow access ✅
```

### View As Mode:
```
Admin clicks "View as Student"
    ↓
Set session['view_as_role'] = 'student'
    ↓
Middleware overrides user.is_student = True
    ↓
User sees student UI
    ↓
Click "Exit" → Clear session → Back to admin
```

---

## 🧪 Quick Test

```bash
# 1. Login as superuser
# 2. Navigate to:
http://localhost:8000/dashboard/student/

# Expected: Student dashboard loads ✅

# 3. Navigate to:
http://localhost:8000/dashboard/instructor/

# Expected: Instructor dashboard loads ✅

# 4. Go to admin dashboard
# 5. Click "View as Student"
# Expected: See student UI with exit banner ✅

# 6. Click "Exit View As Mode"
# Expected: Back to admin dashboard ✅
```

---

## 📊 Comparison

| Feature | Direct Access | View As Mode |
|---------|---------------|--------------|
| **Method** | Type URL | Click button |
| **Role Override** | No | Yes |
| **Best For** | Quick checks | Full testing |
| **Exit** | Navigate away | Click button |

---

## 🔒 Security

- ✅ Only superusers/staff can use
- ✅ Session-based (not permanent)
- ✅ No database changes
- ✅ Safe for production

---

## 📚 Full Documentation

See `ADMIN_VIEW_AS_MODE_GUIDE.md` for complete details.

---

**Status**: ✅ Complete  
**Date**: May 7, 2026
