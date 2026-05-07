# Grouped Recent Quiz Activity with History Dropdown

## Overview
The Recent Quiz Activity section now groups quiz attempts by **student and course**, showing only one row per student per course with expandable history.

---

## Features

### 1. **Grouped Display**
- Each student appears **once per course** (not once per quiz attempt)
- Shows the **latest score** as the main display
- Displays **course title** instead of individual quiz titles

### 2. **History Dropdown**
- **History (X)** button shows total number of attempts
- Clicking expands to show all historical attempts
- Each historical attempt shows:
  - Quiz title
  - Date and time
  - Score with pass/fail badge
  - Star icon (⭐) for best score

### 3. **Summary Statistics**
- **Latest Score**: Most recent attempt score
- **Best Score**: Highest score achieved across all attempts
- **Average Score**: Average of all attempts (shown in history dropdown)
- **History Count**: Total number of attempts

---

## View Logic (Django)

### File: `accounts/views.py`
**Function:** `instructor_dashboard()` - Quiz Analytics Section

```python
# Recent quiz attempts - GROUPED by student and course with history
# Step 1: Get all attempts ordered by most recent
all_attempts = instructor_quiz_attempts.order_by('-attempted_at')

# Step 2: Group by (student, course) and collect attempts
grouped_attempts = defaultdict(list)
for attempt in all_attempts:
    key = (attempt.student.id, attempt.quiz.lesson.course.id)
    grouped_attempts[key].append(attempt)

# Step 3: Build recent activity list with latest attempt and history
recent_activity = []
for (student_id, course_id), attempts in grouped_attempts.items():
    # Sort attempts by date (most recent first)
    attempts_sorted = sorted(attempts, key=lambda x: x.attempted_at, reverse=True)
    
    # Latest attempt is the first one
    latest_attempt = attempts_sorted[0]
    
    # All attempts for history
    history_attempts = attempts_sorted  # All attempts including latest
    
    recent_activity.append({
        'student': latest_attempt.student,
        'course': latest_attempt.quiz.lesson.course,
        'latest_attempt': latest_attempt,
        'history_count': len(history_attempts),
        'history_attempts': history_attempts,
        'best_score': max(att.score for att in history_attempts),
        'average_score': round(sum(att.score for att in history_attempts) / len(history_attempts), 1),
    })

# Step 4: Sort by latest attempt date and take top 10
recent_activity.sort(key=lambda x: x['latest_attempt'].attempted_at, reverse=True)
quiz_analytics['recent_attempts'] = recent_activity[:10]
```

### Data Structure
Each item in `quiz_analytics['recent_attempts']` contains:

```python
{
    'student': User object,
    'course': Course object,
    'latest_attempt': QuizAttempt object (most recent),
    'history_count': int (total attempts),
    'history_attempts': [QuizAttempt, ...] (all attempts, sorted newest first),
    'best_score': int (highest score),
    'average_score': float (average of all scores)
}
```

---

## Template Code (Bootstrap 5)

### File: `templates/accounts/instructor_dashboard_professional.html`

### Main Display (Always Visible)
```html
<div class="list-group-item">
    <div class="d-flex justify-content-between align-items-start mb-2">
        <div class="flex-grow-1">
            <!-- Student Avatar & Name -->
            <div class="d-flex align-items-center mb-1">
                <div class="avatar-circle-sm me-2">
                    {{ activity.student.first_name|first }}
                </div>
                <strong class="small">{{ activity.student.get_full_name }}</strong>
            </div>
            
            <!-- Course Title -->
            <div class="small text-muted mb-1">
                <i class="bi bi-book"></i> {{ activity.course.title }}
            </div>
            
            <!-- Time Since Last Attempt -->
            <div class="small text-muted">
                <i class="bi bi-clock"></i> {{ activity.latest_attempt.attempted_at|timesince }} ago
            </div>
        </div>
        
        <div class="text-end">
            <!-- Latest Score Badge -->
            <span class="badge {% if activity.latest_attempt.is_passed %}bg-success{% else %}bg-danger{% endif %}">
                {{ activity.latest_attempt.score }}%
                <i class="bi bi-check-circle"></i>
            </span>
            <br>
            <!-- Best Score -->
            <small class="text-muted">
                <i class="bi bi-trophy"></i> Best: {{ activity.best_score }}%
            </small>
        </div>
    </div>
    
    <!-- History Button & Dropdown -->
    {% if activity.history_count > 1 %}
        <button class="btn btn-sm btn-outline-secondary w-100" 
                data-bs-toggle="collapse" 
                data-bs-target="#history-{{ activity.student.id }}-{{ activity.course.id }}">
            <i class="bi bi-clock-history"></i> History ({{ activity.history_count }})
            <i class="bi bi-chevron-down"></i>
        </button>
        
        <!-- Collapsible History -->
        <div class="collapse mt-2" id="history-{{ activity.student.id }}-{{ activity.course.id }}">
            <div class="card card-body p-2 bg-light">
                <!-- Summary Stats -->
                <small class="text-muted mb-2">
                    <strong>All Attempts:</strong> Avg: {{ activity.average_score }}% | Best: {{ activity.best_score }}%
                </small>
                
                <!-- Historical Attempts List -->
                {% for hist_attempt in activity.history_attempts %}
                    <div class="list-group-item p-2 bg-white mb-1 rounded">
                        <div class="d-flex justify-content-between">
                            <div>
                                <small>{{ hist_attempt.quiz.title }}</small><br>
                                <small class="text-muted">
                                    <i class="bi bi-calendar"></i> {{ hist_attempt.attempted_at|date:"M d, Y H:i" }}
                                </small>
                            </div>
                            <span class="badge {% if hist_attempt.is_passed %}bg-success{% else %}bg-danger{% endif %}">
                                {{ hist_attempt.score }}%
                                {% if hist_attempt.score == activity.best_score %}
                                    <i class="bi bi-star-fill"></i>
                                {% endif %}
                            </span>
                        </div>
                    </div>
                {% endfor %}
            </div>
        </div>
    {% else %}
        <small class="text-muted">
            <i class="bi bi-info-circle"></i> First attempt
        </small>
    {% endif %}
</div>
```

---

## Visual Examples

### Example 1: Student with Multiple Attempts
```
┌─────────────────────────────────────────────────┐
│ 👤 John Doe                          80% ✓      │
│ 📚 Node.js Fundamentals              🏆 Best: 100%│
│ 🕐 2 hours ago                                  │
│                                                 │
│ [📜 History (4) ▼]                             │
└─────────────────────────────────────────────────┘

When expanded:
┌─────────────────────────────────────────────────┐
│ All Attempts: Avg: 70% | Best: 100%            │
│                                                 │
│ ┌─────────────────────────────────────────┐   │
│ │ Quiz 1: Variables                 100% ⭐│   │
│ │ 📅 May 6, 2026 14:30                    │   │
│ └─────────────────────────────────────────┘   │
│                                                 │
│ ┌─────────────────────────────────────────┐   │
│ │ Quiz 1: Variables                  80% ✓│   │
│ │ 📅 May 6, 2026 12:15                    │   │
│ └─────────────────────────────────────────┘   │
│                                                 │
│ ┌─────────────────────────────────────────┐   │
│ │ Quiz 1: Variables                  60% ✗│   │
│ │ 📅 May 5, 2026 18:45                    │   │
│ └─────────────────────────────────────────┘   │
│                                                 │
│ ┌─────────────────────────────────────────┐   │
│ │ Quiz 1: Variables                  40% ✗│   │
│ │ 📅 May 5, 2026 16:20                    │   │
│ └─────────────────────────────────────────┘   │
└─────────────────────────────────────────────────┘
```

### Example 2: Student with First Attempt
```
┌─────────────────────────────────────────────────┐
│ 👤 Jane Smith                        90% ✓      │
│ 📚 React Basics                      🏆 Best: 90%│
│ 🕐 1 day ago                                    │
│                                                 │
│ ℹ️ First attempt                                │
└─────────────────────────────────────────────────┘
```

---

## Key Benefits

### 1. **Cleaner Interface**
- Reduces clutter by grouping related attempts
- Shows only the most relevant information upfront
- Expandable history keeps details accessible

### 2. **Better Insights**
- Instructors can quickly see latest performance
- Best score shows student's mastery level
- History reveals learning progression

### 3. **Professional Design**
- Bootstrap 5 collapse component for smooth animations
- Color-coded badges (green = pass, red = fail)
- Star icon highlights best performance
- Responsive layout works on all devices

### 4. **Performance Optimized**
- Groups data in Python (not database)
- Efficient sorting and filtering
- Minimal template logic

---

## Bootstrap Components Used

### 1. **Collapse Component**
```html
<button data-bs-toggle="collapse" data-bs-target="#history-123-456">
    History (4)
</button>
<div class="collapse" id="history-123-456">
    <!-- Content -->
</div>
```

### 2. **Badges**
```html
<span class="badge bg-success">80% ✓</span>
<span class="badge bg-danger">40% ✗</span>
```

### 3. **List Groups**
```html
<div class="list-group list-group-flush">
    <div class="list-group-item">...</div>
</div>
```

### 4. **Cards**
```html
<div class="card card-body p-2 bg-light">
    <!-- History content -->
</div>
```

---

## Testing Scenarios

### Scenario 1: Multiple Students, Multiple Courses
**Setup:**
- Student A: Node.js (3 attempts), React (2 attempts)
- Student B: Node.js (1 attempt)

**Expected Display:**
- 3 rows total (not 6)
- Student A - Node.js: Latest score, History (3)
- Student A - React: Latest score, History (2)
- Student B - Node.js: Latest score, "First attempt"

### Scenario 2: Same Quiz, Multiple Attempts
**Setup:**
- Student takes "Variables Quiz" 4 times: 40%, 60%, 80%, 100%

**Expected Display:**
- 1 row showing:
  - Latest: 100%
  - Best: 100%
  - History (4) with all 4 attempts
  - Star icon on 100% attempt

### Scenario 3: Different Quizzes, Same Course
**Setup:**
- Student takes 3 different quizzes in Node.js course

**Expected Display:**
- 1 row for Node.js course
- History (3) shows all 3 quiz attempts
- Each attempt shows different quiz title

---

## Customization Options

### Change History Button Style
```html
<!-- Outline style (current) -->
<button class="btn btn-sm btn-outline-secondary">History (4)</button>

<!-- Solid style -->
<button class="btn btn-sm btn-secondary">History (4)</button>

<!-- Link style -->
<button class="btn btn-sm btn-link">History (4)</button>
```

### Change Badge Colors
```html
<!-- Success/Danger (current) -->
{% if is_passed %}bg-success{% else %}bg-danger{% endif %}

<!-- Info/Warning -->
{% if is_passed %}bg-info{% else %}bg-warning{% endif %}
```

### Change Collapse Animation
```css
/* Add to your CSS for slower animation */
.collapse {
    transition: height 0.5s ease;
}
```

---

## Summary

✅ **Grouped by student and course** - One row per student per course  
✅ **Latest score displayed** - Most recent attempt shown prominently  
✅ **History dropdown** - Expandable to show all attempts  
✅ **Best score highlighted** - Star icon marks best performance  
✅ **Average score calculated** - Shows overall performance  
✅ **Bootstrap 5 collapse** - Smooth animations and responsive design  
✅ **Professional UI** - Clean, intuitive, and informative  

The Recent Quiz Activity section now provides a **professional, organized view** of student quiz performance with easy access to historical data!
