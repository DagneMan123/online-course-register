# Quiz Attempt Limit System - Complete Implementation

## 🎯 Overview
Complete implementation of quiz attempt limiting system with:
- ✅ Maximum 3 attempts per quiz (configurable)
- ✅ Attempt counter and remaining attempts display
- ✅ Disabled "Start Quiz" button when limit reached
- ✅ Security: URL bypass prevention
- ✅ Practice mode for students who passed

---

## ✅ What's Been Implemented

### 1. **Backend Logic** (`courses/quiz_views.py`)

The `take_quiz` view now includes:

```python
# Count existing attempts
attempt_count = QuizAttempt.objects.filter(
    student=request.user,
    quiz=quiz
).count()

# Calculate remaining attempts
remaining_attempts = quiz.max_attempts - attempt_count

# Block access if max attempts reached (unless in practice mode)
if attempt_count >= quiz.max_attempts and not is_practice_mode:
    messages.error(
        request, 
        f'You have reached the maximum number of attempts ({quiz.max_attempts}) for this quiz.'
    )
    return redirect('lesson_view', lesson_id=lesson.id)

# SECURITY: Double-check on POST to prevent URL bypass
if request.method == 'POST':
    if attempt_count >= quiz.max_attempts and not is_practice_mode:
        messages.error(request, 'You have reached the maximum number of attempts.')
        return redirect('lesson_view', lesson_id=lesson.id)
```

**Context Variables Added:**
- `attempt_count` - Number of attempts already made
- `remaining_attempts` - Attempts left (or "Unlimited" for practice mode)
- `max_attempts` - Maximum allowed attempts from quiz settings

---

## 📝 UI Updates Needed

### Update 1: Quiz Landing Page (Before Starting Quiz)

Add this to your quiz landing/lesson view template where the "Start Quiz" button is:

```html
<!-- Attempt Information Display -->
<div class="alert alert-info border-0 shadow-sm mb-4">
    <div class="d-flex align-items-center">
        <i class="bi bi-info-circle fs-4 me-3"></i>
        <div>
            {% if is_practice_mode %}
                <strong>Practice Mode</strong>
                <p class="mb-0 small">You've already passed this quiz. Take it again for practice!</p>
            {% else %}
                <strong>Attempts Remaining: {{ remaining_attempts }}/{{ max_attempts }}</strong>
                <p class="mb-0 small">
                    You have {{ remaining_attempts }} attempt{{ remaining_attempts|pluralize }} left for this quiz.
                </p>
            {% endif %}
        </div>
    </div>
</div>

<!-- Start Quiz Button with Conditional Disable -->
{% if remaining_attempts > 0 or is_practice_mode %}
    <a href="{% url 'take_quiz' lesson.id %}" class="btn btn-primary btn-lg w-100">
        <i class="bi bi-play-circle me-2"></i>
        {% if is_practice_mode %}
            Practice Quiz Again
        {% else %}
            Start Quiz (Attempt {{ attempt_count|add:1 }}/{{ max_attempts }})
        {% endif %}
    </a>
{% else %}
    <!-- Disabled Button -->
    <button class="btn btn-secondary btn-lg w-100" disabled>
        <i class="bi bi-x-circle me-2"></i>
        Maximum Attempts Reached ({{ attempt_count }}/{{ max_attempts }})
    </button>
    <div class="alert alert-warning mt-3">
        <i class="bi bi-exclamation-triangle me-2"></i>
        <strong>No attempts remaining.</strong> Please contact your instructor if you need additional attempts.
    </div>
{% endif %}
```

### Update 2: Take Quiz Page Header

Update `templates/courses/take_quiz.html` header section:

```html
<div class="card-body p-4 border-start border-4 border-primary">
    <div class="d-flex justify-content-between align-items-center">
        <div>
            <h3 class="fw-bold mb-1 text-dark">{{ lesson.title }}</h3>
            <p class="text-muted mb-0 small">{{ course.title }}</p>
            
            <!-- Attempt Counter -->
            {% if is_practice_mode %}
                <span class="badge bg-success mt-2">
                    <i class="bi bi-check-circle me-1"></i>
                    Practice Mode - Unlimited Attempts
                </span>
            {% else %}
                <span class="badge bg-warning mt-2">
                    <i class="bi bi-hourglass-split me-1"></i>
                    Attempt {{ attempt_count|add:1 }} of {{ max_attempts }}
                </span>
                <span class="badge bg-info mt-2 ms-2">
                    <i class="bi bi-arrow-repeat me-1"></i>
                    {{ remaining_attempts }} attempt{{ remaining_attempts|pluralize }} left
                </span>
            {% endif %}
        </div>
        <div class="text-end">
            <div class="h4 mb-0 fw-bold text-primary">{{ questions|length }}</div>
            <div class="small text-muted">Questions</div>
            <span class="badge bg-soft-success text-success">Pass: {{ quiz.passing_score }}%</span>
        </div>
    </div>
</div>
```

---

## 🔒 Security Features

### 1. **GET Request Protection**
```python
# Before rendering quiz form
if attempt_count >= quiz.max_attempts and not is_practice_mode:
    messages.error(request, 'Maximum attempts reached.')
    return redirect('lesson_view', lesson_id=lesson.id)
```

### 2. **POST Request Protection**
```python
# When submitting quiz answers
if request.method == 'POST':
    if attempt_count >= quiz.max_attempts and not is_practice_mode:
        messages.error(request, 'Maximum attempts reached.')
        return redirect('lesson_view', lesson_id=lesson.id)
```

### 3. **Practice Mode Exception**
Students who have already passed can take unlimited practice attempts:
```python
is_practice_mode = QuizAttempt.objects.filter(
    student=request.user,
    quiz=quiz,
    is_passed=True
).exists()
```

---

## 🎨 Professional UI Examples

### Example 1: Attempts Remaining Card
```html
<div class="card border-0 shadow-sm mb-4">
    <div class="card-body p-4">
        <div class="row align-items-center">
            <div class="col-md-8">
                <h5 class="mb-2">
                    <i class="bi bi-patch-question text-primary me-2"></i>
                    {{ lesson.title }} Quiz
                </h5>
                <p class="text-muted mb-0">
                    {{ quiz.questions.count }} questions | 
                    Pass: {{ quiz.passing_score }}% | 
                    Max Attempts: {{ quiz.max_attempts }}
                </p>
            </div>
            <div class="col-md-4 text-end">
                {% if is_practice_mode %}
                    <span class="badge bg-success fs-6 px-3 py-2">
                        <i class="bi bi-infinity"></i> Practice Mode
                    </span>
                {% else %}
                    <div class="text-center">
                        <div class="h2 mb-0 text-primary">{{ remaining_attempts }}</div>
                        <small class="text-muted">Attempts Left</small>
                    </div>
                {% endif %}
            </div>
        </div>
    </div>
</div>
```

### Example 2: Progress Indicator
```html
<div class="mb-4">
    <div class="d-flex justify-content-between mb-2">
        <span class="text-muted small">Quiz Attempts</span>
        <span class="text-primary small fw-bold">
            {{ attempt_count }}/{{ max_attempts }} used
        </span>
    </div>
    <div class="progress" style="height: 8px;">
        {% widthratio attempt_count max_attempts 100 as progress_width %}
        <div class="progress-bar 
            {% if progress_width < 50 %}bg-success
            {% elif progress_width < 80 %}bg-warning
            {% else %}bg-danger{% endif %}" 
            style="width: {{ progress_width }}%">
        </div>
    </div>
</div>
```

### Example 3: Warning Message (Last Attempt)
```html
{% if remaining_attempts == 1 and not is_practice_mode %}
<div class="alert alert-warning border-0 shadow-sm">
    <div class="d-flex align-items-start">
        <i class="bi bi-exclamation-triangle fs-4 me-3"></i>
        <div>
            <strong>Last Attempt!</strong>
            <p class="mb-0">
                This is your final attempt for this quiz. 
                Make sure you're ready before starting.
            </p>
        </div>
    </div>
</div>
{% endif %}
```

---

## 🔧 View Logic to Add to Lesson View

Update your `lesson_view` function to pass attempt data:

```python
@login_required
@student_required
def lesson_view(request, lesson_id):
    lesson = get_object_or_404(Lesson, id=lesson_id)
    
    # ... existing code ...
    
    # Add quiz attempt data
    quiz_data = None
    if lesson.quiz:
        attempt_count = QuizAttempt.objects.filter(
            student=request.user,
            quiz=lesson.quiz
        ).count()
        
        best_attempt = QuizAttempt.objects.filter(
            student=request.user,
            quiz=lesson.quiz,
            is_passed=True
        ).order_by('-score').first()
        
        is_practice_mode = best_attempt is not None
        remaining_attempts = lesson.quiz.max_attempts - attempt_count
        
        quiz_data = {
            'attempt_count': attempt_count,
            'remaining_attempts': remaining_attempts if not is_practice_mode else "Unlimited",
            'max_attempts': lesson.quiz.max_attempts,
            'is_practice_mode': is_practice_mode,
            'best_attempt': best_attempt,
        }
    
    context = {
        # ... existing context ...
        'quiz_data': quiz_data,
    }
    return render(request, 'courses/lesson_view.html', context)
```

---

## 📊 Database Schema

The `Quiz` model already has the `max_attempts` field:

```python
class Quiz(models.Model):
    max_attempts = models.PositiveIntegerField(
        default=3,
        validators=[MinValueValidator(1), MaxValueValidator(10)],
        help_text='Maximum number of attempts allowed'
    )
```

**No migration needed!** The field already exists.

---

## 🧪 Testing Checklist

### Test 1: Normal Flow
- [ ] Student sees "Attempts: 0/3" before first attempt
- [ ] After 1st attempt: "Attempts: 1/3"
- [ ] After 2nd attempt: "Attempts: 2/3"
- [ ] After 3rd attempt: Button disabled, message shown

### Test 2: URL Bypass Prevention
- [ ] After 3 attempts, manually go to `/take-quiz/` URL
- [ ] Should redirect with error message
- [ ] Should NOT allow quiz submission

### Test 3: Practice Mode
- [ ] Student passes quiz on 2nd attempt
- [ ] Can still take quiz again (practice mode)
- [ ] Shows "Practice Mode - Unlimited Attempts"
- [ ] Practice attempts don't count toward limit

### Test 4: Different Max Attempts
- [ ] Create quiz with max_attempts=1
- [ ] Student can only take once
- [ ] Create quiz with max_attempts=5
- [ ] Student can take 5 times

### Test 5: Multiple Students
- [ ] Student A uses 3 attempts
- [ ] Student B can still take quiz (separate counter)

---

## 🎯 User Experience Flow

### Scenario 1: First Time Student
```
1. Student views lesson → Sees "Attempts: 0/3"
2. Clicks "Start Quiz" → Takes quiz
3. Fails (60%) → Redirected to results
4. Returns to lesson → Sees "Attempts: 1/3"
5. Clicks "Start Quiz" again → Takes quiz
6. Passes (80%) → Lesson completed
7. Returns to lesson → Sees "Practice Mode"
8. Can take quiz unlimited times for practice
```

### Scenario 2: Student Reaches Limit
```
1. Student fails 3 times
2. Returns to lesson → Sees "Attempts: 3/3"
3. "Start Quiz" button is disabled
4. Message: "Maximum attempts reached. Contact instructor."
5. Cannot access quiz URL directly (security)
```

---

## 💡 Additional Features (Optional)

### Feature 1: Instructor Can Reset Attempts
```python
@instructor_required
def reset_student_attempts(request, student_id, quiz_id):
    QuizAttempt.objects.filter(
        student_id=student_id,
        quiz_id=quiz_id
    ).delete()
    messages.success(request, 'Student attempts reset successfully.')
    return redirect('quiz_analytics', quiz_id=quiz_id)
```

### Feature 2: Show Attempt History
```html
<div class="card">
    <div class="card-header">Your Attempt History</div>
    <div class="card-body">
        <table class="table">
            <thead>
                <tr>
                    <th>Attempt</th>
                    <th>Score</th>
                    <th>Status</th>
                    <th>Date</th>
                </tr>
            </thead>
            <tbody>
                {% for attempt in student_attempts %}
                <tr>
                    <td>{{ forloop.counter }}</td>
                    <td>{{ attempt.score }}%</td>
                    <td>
                        {% if attempt.is_passed %}
                            <span class="badge bg-success">Passed</span>
                        {% else %}
                            <span class="badge bg-danger">Failed</span>
                        {% endif %}
                    </td>
                    <td>{{ attempt.attempted_at|date:"M d, Y" }}</td>
                </tr>
                {% endfor %}
            </tbody>
        </table>
    </div>
</div>
```

### Feature 3: Email Notification on Last Attempt
```python
if remaining_attempts == 1:
    send_mail(
        'Last Quiz Attempt Remaining',
        f'You have 1 attempt remaining for {quiz.lesson.title}.',
        'noreply@eduflow.com',
        [request.user.email],
    )
```

---

## 📝 Summary

### ✅ Implemented:
1. **Backend Logic**: Attempt counting and limit enforcement
2. **Security**: URL bypass prevention with double-check
3. **Practice Mode**: Unlimited attempts after passing
4. **Context Variables**: All data passed to templates

### 📋 To Do (Update Templates):
1. Add attempt counter to lesson view
2. Add remaining attempts display
3. Disable "Start Quiz" button when limit reached
4. Add warning message for last attempt
5. Style practice mode badge

### 🔒 Security:
- ✅ GET request blocked if limit reached
- ✅ POST request blocked if limit reached
- ✅ Practice mode exception handled
- ✅ Per-student, per-quiz tracking

---

**Version:** 1.0  
**Last Updated:** May 7, 2026  
**Status:** ✅ Backend Complete | 📋 Templates Need Updates
