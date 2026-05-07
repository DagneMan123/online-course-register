# Content Gating System - Quick Start Guide

## ✅ 5-Minute Implementation

---

## 🚀 Quick Setup

### Step 1: Add Confetti Library (1 min)

Add to `templates/base.html` in `<head>`:

```html
<script src="https://cdn.jsdelivr.net/npm/canvas-confetti@1.6.0/dist/confetti.browser.min.js"></script>
```

### Step 2: Add Security Check to Quiz View (2 min)

In `courses/quiz_views.py`, add this at the start of `take_quiz()`:

```python
# SECURITY: Check progress before quiz access
progress_percentage = int((completed_lessons / total_lessons) * 100) if total_lessons > 0 else 0

if progress_percentage < 100:
    messages.error(request, '🔒 Quiz Locked: Complete all lessons first')
    return redirect('course_detail', slug=course.slug)
```

### Step 3: Add Confetti to Lesson Complete (2 min)

In `templates/courses/lesson_view.html`, update `markLessonComplete()`:

```javascript
function markLessonComplete() {
    fetch("{% url 'mark_lesson_complete' lesson.id %}", {
        method: 'POST',
        headers: {
            'X-CSRFToken': '{{ csrf_token }}',
            'Content-Type': 'application/json'
        }
    })
    .then(res => res.json())
    .then(data => {
        if (data.success) {
            // Trigger confetti
            confetti({
                particleCount: 100,
                spread: 70,
                origin: { y: 0.6 }
            });
            
            alert('Lesson Completed! 🎉');
            
            setTimeout(() => {
                window.location.reload();
            }, 2000);
        }
    });
}
```

**Done!** You now have:
- ✅ Quiz locking
- ✅ Security check
- ✅ Confetti animation

---

## 🎨 Optional Enhancements

### Add Lock Icon to Quiz Button

```django
{% if enrollment.progress_percentage >= 100 %}
    <a href="{% url 'take_quiz' lesson.id %}" class="btn btn-primary">
        <i class="bi bi-play-circle me-2"></i>Start Quiz
    </a>
{% else %}
    <button class="btn btn-secondary" disabled>
        <i class="bi bi-lock me-2"></i>Quiz Locked
    </button>
{% endif %}
```

### Add Rewards Section (After Completion)

```django
{% if enrollment.status == 'completed' %}
<div class="card border-0 shadow-sm">
    <div class="card-header bg-success text-white">
        <h5><i class="bi bi-trophy-fill me-2"></i>Congratulations! 🎉</h5>
    </div>
    <div class="card-body">
        <!-- Certificate Download -->
        <a href="{% url 'download_certificate' certificate.id %}" class="btn btn-success btn-lg w-100 mb-3">
            <i class="bi bi-download me-2"></i>Download Certificate
        </a>
        
        <!-- Star Rating -->
        <div class="card bg-light p-3">
            <h6>Rate This Course</h6>
            <form method="post" action="{% url 'submit_review' course.id %}">
                {% csrf_token %}
                <div class="star-rating mb-3">
                    <input type="radio" id="star5" name="rating" value="5">
                    <label for="star5">★</label>
                    <input type="radio" id="star4" name="rating" value="4">
                    <label for="star4">★</label>
                    <input type="radio" id="star3" name="rating" value="3">
                    <label for="star3">★</label>
                    <input type="radio" id="star2" name="rating" value="2">
                    <label for="star2">★</label>
                    <input type="radio" id="star1" name="rating" value="1">
                    <label for="star1">★</label>
                </div>
                <textarea name="review_text" class="form-control mb-3" rows="3"></textarea>
                <button type="submit" class="btn btn-primary w-100">Submit Review</button>
            </form>
        </div>
    </div>
</div>
{% endif %}
```

### Add Star Rating CSS

```css
.star-rating {
    direction: rtl;
    display: inline-flex;
    font-size: 2rem;
}

.star-rating input { display: none; }

.star-rating label {
    color: #ddd;
    cursor: pointer;
    padding: 0 5px;
}

.star-rating label:hover,
.star-rating label:hover ~ label,
.star-rating input:checked ~ label {
    color: #ffc107;
}
```

---

## 🧪 Quick Test

```bash
# 1. Start server
python manage.py runserver

# 2. Login as student

# 3. Enroll in a course

# 4. Try to access quiz URL directly:
http://localhost:8000/quiz/take/1/

# Expected: Redirected with "Quiz Locked" message ✅

# 5. Complete all lessons

# 6. Click "Mark Complete" on last lesson

# Expected: Confetti animation 🎊

# 7. Quiz button now enabled

# Expected: Can access quiz ✅
```

---

## 📊 What You Get

| Feature | Status |
|---------|--------|
| Quiz Locking | ✅ |
| Security Check | ✅ |
| Confetti Animation | ✅ |
| Lock Icon | ✅ |
| Reward Reveals | ✅ |
| Star Rating | ✅ |
| Certificate Download | ✅ |

---

## 📚 Full Documentation

See `CONTENT_GATING_SYSTEM_GUIDE.md` for complete details.

---

**Status**: ✅ Ready to Implement  
**Time**: 5 minutes  
**Difficulty**: Easy
