# Developer Quick Fix Guide

## 🚀 Quick Reference for Common Issues

This guide helps you quickly identify and fix common code issues in the EduFlow LMS.

---

## 1. Duplicate Decorators

### ❌ WRONG
```python
@login_required(login_url='login')
@login_required(login_url='login')  # Duplicate!
@student_required
def my_view(request):
    pass
```

### ✅ CORRECT
```python
@login_required(login_url='login')
@student_required
def my_view(request):
    pass
```

### Rule
Each decorator should appear **only once** per function.

---

## 2. Decorator Order

### ✅ CORRECT ORDER
```python
@login_required(login_url='login')      # 1. Authentication
@student_required                        # 2. Authorization
@require_http_methods(["POST"])         # 3. HTTP method
@csrf_protect                           # 4. Security
def my_view(request):
    pass
```

### Why?
- Authentication must happen first
- Authorization checks user role
- HTTP method validation
- CSRF protection last

---

## 3. Import Organization

### ✅ CORRECT
```python
# Django imports
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse

# Third-party imports
from reportlab.pdfgen import canvas

# Local imports
from .models import Course, Lesson
from accounts.decorators import student_required
```

### Rule
1. Django imports first
2. Third-party imports second
3. Local imports last
4. Alphabetical within each group

---

## 4. Model Imports

### ❌ WRONG
```python
def my_view(request):
    # Importing at top level might cause circular imports
    from courses.models import Certificate
```

### ✅ CORRECT (for avoiding circular imports)
```python
def my_view(request):
    # Import inside function when needed
    from courses.models import Certificate
    certificate = Certificate.objects.get(id=1)
```

### When to use?
- Use function-level imports to avoid circular dependencies
- Use top-level imports for frequently used models

---

## 5. Error Handling

### ❌ WRONG
```python
def my_view(request):
    certificate = Certificate.objects.get(id=1)  # Might crash!
```

### ✅ CORRECT
```python
def my_view(request):
    try:
        certificate = Certificate.objects.get(id=1)
    except Certificate.DoesNotExist:
        messages.error(request, 'Certificate not found.')
        return redirect('student_dashboard')
```

### Better
```python
def my_view(request):
    certificate = get_object_or_404(Certificate, id=1)
```

---

## 6. URL Pattern Naming

### ✅ CORRECT
```python
urlpatterns = [
    path('course/<int:course_id>/', views.course_detail, name='course_detail'),
    path('course/<slug:slug>/', views.course_detail_slug, name='course_detail_slug'),
]
```

### Rule
- Use descriptive names
- Use underscores, not hyphens
- Match view function name when possible

---

## 7. Template Context

### ❌ WRONG
```python
def my_view(request):
    return render(request, 'template.html', {
        'course': course,
        'course': course,  # Duplicate key!
    })
```

### ✅ CORRECT
```python
def my_view(request):
    context = {
        'course': course,
        'lessons': lessons,
        'enrollment': enrollment,
    }
    return render(request, 'template.html', context)
```

---

## 8. Database Queries

### ❌ WRONG (N+1 Query Problem)
```python
courses = Course.objects.all()
for course in courses:
    print(course.instructor.name)  # Queries DB each time!
```

### ✅ CORRECT
```python
courses = Course.objects.select_related('instructor').all()
for course in courses:
    print(course.instructor.name)  # No extra queries!
```

### Rule
- Use `select_related()` for ForeignKey
- Use `prefetch_related()` for ManyToMany

---

## 9. Form Validation

### ❌ WRONG
```python
def my_view(request):
    if request.method == 'POST':
        title = request.POST.get('title')
        # No validation!
        Course.objects.create(title=title)
```

### ✅ CORRECT
```python
def my_view(request):
    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        
        if not title:
            messages.error(request, 'Title is required.')
            return redirect('create_course')
        
        Course.objects.create(title=title)
```

---

## 10. AJAX Responses

### ❌ WRONG
```python
def my_ajax_view(request):
    return JsonResponse({'success': True})  # Missing status code
```

### ✅ CORRECT
```python
def my_ajax_view(request):
    try:
        # Process request
        return JsonResponse({
            'success': True,
            'message': 'Operation successful'
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=400)
```

---

## 🔍 Quick Diagnostic Commands

### Check for Errors
```bash
# Django system check
python manage.py check

# Check specific app
python manage.py check courses

# Check for migration issues
python manage.py makemigrations --dry-run
```

### Run Tests
```bash
# Run all tests
python manage.py test

# Run specific app tests
python manage.py test courses

# Run with verbose output
python manage.py test --verbosity=2
```

### Code Quality
```bash
# Check Python syntax
python -m py_compile courses/views.py

# Check for unused imports (requires pylint)
pylint courses/views.py

# Format code (requires black)
black courses/views.py
```

---

## 📋 Pre-Commit Checklist

Before committing code, verify:

- [ ] No duplicate decorators
- [ ] Proper decorator order
- [ ] All imports organized correctly
- [ ] No syntax errors (`python manage.py check`)
- [ ] No migration issues (`python manage.py makemigrations --dry-run`)
- [ ] All tests pass (`python manage.py test`)
- [ ] No console.log in templates
- [ ] No TODO/FIXME comments
- [ ] Proper error handling
- [ ] Descriptive commit message

---

## 🆘 Common Error Messages

### "Duplicate decorator"
**Fix:** Remove duplicate `@login_required` or other decorators

### "No module named 'X'"
**Fix:** Check imports, install missing package with `pip install X`

### "No reverse match for 'X'"
**Fix:** Check URL name in `urls.py` matches template usage

### "DoesNotExist"
**Fix:** Use `get_object_or_404()` or try-except block

### "CSRF verification failed"
**Fix:** Add `{% csrf_token %}` in form, or use `@csrf_exempt` for API

---

## 📚 Additional Resources

- Django Documentation: https://docs.djangoproject.com/
- Django Best Practices: https://django-best-practices.readthedocs.io/
- Python Style Guide (PEP 8): https://pep8.org/

---

**Last Updated:** May 7, 2026
**Maintained by:** EduFlow Development Team
