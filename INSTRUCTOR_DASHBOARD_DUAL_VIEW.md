# Instructor Dashboard - Dual View Implementation

## Overview

The Instructor Dashboard now has **TWO SEPARATE SECTIONS** for quiz data:

1. **Quiz Performance List** - Shows BEST scores (mastery view)
2. **Recent Activity Feed** - Shows ALL attempts (monitoring view)

This provides both **strategic insights** (best scores) and **real-time monitoring** (all attempts).

---

## ✅ Current Implementation Status

### 1. Analytics Cards (BEST SCORES) ✅
- **Average Class Score**: Calculated from MAX scores per student per course
- **Pass Rate**: Based on students with best score ≥70%
- **Total Attempts**: Count of all attempts

### 2. Recent Activity Feed (ALL ATTEMPTS) ✅
- Shows every single attempt chronologically
- Includes failing scores (20%, 40%, etc.)
- Shows attempt count for each student
- Displays best score for context

---

## Data Structure

### Current `quiz_analytics` Context:

```python
quiz_analytics = {
    'average_score': 90.0,        # From BEST scores
    'pass_rate': 100.0,           # From BEST scores
    'total_attempts': 6,          # All attempts
    'recent_attempts': [          # ALL attempts (not grouped)
        {
            'attempt': QuizAttempt,
            'student': User,
            'course': Course,
            'quiz': Quiz,
            'score': 20,          # Actual score (could be failing)
            'is_passed': False,
            'attempted_at': datetime,
            'attempt_count': 4,   # How many times student tried this course
            'best_score': 100     # Their best score for context
        },
        {
            'attempt': QuizAttempt,
            'score': 100,         # Another attempt
            'attempt_count': 4,
            'best_score': 100
        },
        # ... more attempts
    ]
}
```

---

## What You Need: Quiz Performance List

You need a **SEPARATE** section that shows BEST scores per student per course. Let me add this to the view:

### Updated View Logic

Add this to `instructor_dashboard()` function in `accounts/views.py`:

```python
# After calculating recent_attempts, add this:

# Quiz Performance List - BEST SCORES per student per course
# This is different from Recent Activity which shows all attempts
quiz_performance_list = []

for entry in best_scores_per_student_per_course:
    student_id = entry['student_id']
    course_id = entry['course_id']
    best_score = entry['best_score']
    
    # Get student and course objects
    student_attempts = instructor_quiz_attempts.filter(
        student_id=student_id,
        quiz__lesson__course_id=course_id
    )
    
    if student_attempts.exists():
        first_attempt = student_attempts.first()
        attempt_count = student_attempts.count()
        
        quiz_performance_list.append({
            'student': first_attempt.student,
            'course': first_attempt.quiz.lesson.course,
            'best_score': best_score,
            'attempt_count': attempt_count,
            'is_passed': best_score >= 70,  # Passed if ≥70%
            'status': 'Passed' if best_score >= 70 else 'Failed'
        })

# Sort by best score (highest first)
quiz_performance_list.sort(key=lambda x: x['best_score'], reverse=True)

# Add to context
quiz_analytics['performance_list'] = quiz_performance_list
```

---

## Complete Implementation

Here's the full updated section for `instructor_dashboard()`:

```python
# Quiz Analytics for Dashboard
quiz_analytics = {
    'average_score': 0,
    'total_attempts': 0,
    'pass_rate': 0,
    'recent_attempts': [],
    'performance_list': []  # NEW: Best scores per student per course
}

try:
    from courses.models import QuizAttempt
    from django.db.models import Max
    from collections import defaultdict
    
    # Get all quiz attempts for instructor's courses
    instructor_quiz_attempts = QuizAttempt.objects.filter(
        quiz__lesson__course__instructor=request.user
    ).select_related('student', 'quiz', 'quiz__lesson', 'quiz__lesson__course')
    
    if instructor_quiz_attempts.exists():
        # STEP 1: Calculate BEST SCORES per student per course (for analytics)
        student_course_scores = defaultdict(list)
        
        for attempt in instructor_quiz_attempts:
            key = (attempt.student.id, attempt.quiz.lesson.course.id)
            student_course_scores[key].append(attempt.score)
        
        best_scores_per_student_per_course = []
        for (student_id, course_id), scores in student_course_scores.items():
            best_score = max(scores)
            best_scores_per_student_per_course.append({
                'student_id': student_id,
                'course_id': course_id,
                'best_score': best_score
            })
        
        # STEP 2: Calculate Analytics Cards (from BEST scores)
        if best_scores_per_student_per_course:
            num_entries = len(best_scores_per_student_per_course)
            
            # Average Class Score
            total_best_scores = sum(entry['best_score'] for entry in best_scores_per_student_per_course)
            quiz_analytics['average_score'] = round(total_best_scores / num_entries, 1)
            
            # Pass Rate
            passed_entries = sum(1 for entry in best_scores_per_student_per_course if entry['best_score'] >= 70)
            quiz_analytics['pass_rate'] = round((passed_entries * 100 / num_entries), 1)
        
        # Total attempts
        quiz_analytics['total_attempts'] = instructor_quiz_attempts.count()
        
        # STEP 3: Build Quiz Performance List (BEST scores per student per course)
        quiz_performance_list = []
        
        for entry in best_scores_per_student_per_course:
            student_id = entry['student_id']
            course_id = entry['course_id']
            best_score = entry['best_score']
            
            # Get student and course objects
            student_attempts = instructor_quiz_attempts.filter(
                student_id=student_id,
                quiz__lesson__course_id=course_id
            )
            
            if student_attempts.exists():
                first_attempt = student_attempts.first()
                attempt_count = student_attempts.count()
                
                quiz_performance_list.append({
                    'student': first_attempt.student,
                    'course': first_attempt.quiz.lesson.course,
                    'best_score': best_score,
                    'attempt_count': attempt_count,
                    'is_passed': best_score >= 70,
                    'status': 'Passed' if best_score >= 70 else 'Failed'
                })
        
        # Sort by best score (highest first)
        quiz_performance_list.sort(key=lambda x: x['best_score'], reverse=True)
        quiz_analytics['performance_list'] = quiz_performance_list
        
        # STEP 4: Build Recent Activity Feed (ALL attempts chronologically)
        all_recent_attempts = instructor_quiz_attempts.order_by('-attempted_at')[:20]
        
        recent_activity = []
        for attempt in all_recent_attempts:
            # Count attempts for this student in this course
            student_course_attempt_count = instructor_quiz_attempts.filter(
                student=attempt.student,
                quiz__lesson__course=attempt.quiz.lesson.course
            ).count()
            
            # Get best score for context
            student_course_attempts = instructor_quiz_attempts.filter(
                student=attempt.student,
                quiz__lesson__course=attempt.quiz.lesson.course
            )
            best_score_for_course = student_course_attempts.aggregate(Max('score'))['score__max']
            
            recent_activity.append({
                'attempt': attempt,
                'student': attempt.student,
                'course': attempt.quiz.lesson.course,
                'quiz': attempt.quiz,
                'score': attempt.score,
                'is_passed': attempt.is_passed,
                'attempted_at': attempt.attempted_at,
                'attempt_count': student_course_attempt_count,
                'best_score': best_score_for_course,
            })
        
        quiz_analytics['recent_attempts'] = recent_activity

except ImportError:
    pass
```

---

## Template Implementation

### 1. Analytics Cards (Already Working)

```html
<div class="row mb-4">
    <div class="col-md-4">
        <div class="card">
            <div class="card-body">
                <h6>Average Class Score</h6>
                <h2>{{ quiz_analytics.average_score }}%</h2>
                <small class="text-info">Best scores only</small>
            </div>
        </div>
    </div>
    
    <div class="col-md-4">
        <div class="card">
            <div class="card-body">
                <h6>Pass Rate</h6>
                <h2>{{ quiz_analytics.pass_rate }}%</h2>
                <small class="text-success">≥70% threshold</small>
            </div>
        </div>
    </div>
    
    <div class="col-md-4">
        <div class="card">
            <div class="card-body">
                <h6>Total Attempts</h6>
                <h2>{{ quiz_analytics.total_attempts }}</h2>
                <small class="text-primary">All history</small>
            </div>
        </div>
    </div>
</div>
```

---

### 2. Quiz Performance List (NEW - Shows BEST Scores)

```html
<div class="row mb-4">
    <div class="col-12">
        <div class="card">
            <div class="card-header">
                <h5><i class="bi bi-trophy"></i> Quiz Performance (Best Scores)</h5>
            </div>
            <div class="card-body">
                <div class="table-responsive">
                    <table class="table table-hover">
                        <thead>
                            <tr>
                                <th>Student</th>
                                <th>Course</th>
                                <th>Best Score</th>
                                <th>Attempts</th>
                                <th>Status</th>
                            </tr>
                        </thead>
                        <tbody>
                            {% for perf in quiz_analytics.performance_list %}
                                <tr>
                                    <td>
                                        <div class="d-flex align-items-center">
                                            <div class="avatar-circle-sm me-2">
                                                {{ perf.student.first_name|first|upper }}
                                            </div>
                                            <strong>{{ perf.student.get_full_name }}</strong>
                                        </div>
                                    </td>
                                    <td>{{ perf.course.title }}</td>
                                    <td>
                                        <span class="badge {% if perf.is_passed %}bg-success{% else %}bg-danger{% endif %}" style="font-size: 1rem;">
                                            {{ perf.best_score }}%
                                        </span>
                                    </td>
                                    <td>
                                        <span class="badge bg-secondary">
                                            {{ perf.attempt_count }} attempt{{ perf.attempt_count|pluralize }}
                                        </span>
                                    </td>
                                    <td>
                                        {% if perf.is_passed %}
                                            <span class="badge bg-success">
                                                <i class="bi bi-check-circle-fill"></i> Passed
                                            </span>
                                        {% else %}
                                            <span class="badge bg-danger">
                                                <i class="bi bi-x-circle-fill"></i> Failed
                                            </span>
                                        {% endif %}
                                    </td>
                                </tr>
                            {% endfor %}
                        </tbody>
                    </table>
                </div>
            </div>
        </div>
    </div>
</div>
```

---

### 3. Recent Activity Feed (Shows ALL Attempts)

```html
<div class="row">
    <div class="col-lg-4">
        <div class="card">
            <div class="card-header">
                <h6><i class="bi bi-clock-history"></i> Recent Activity</h6>
            </div>
            <div class="card-body p-0">
                <div class="list-group list-group-flush">
                    {% for activity in quiz_analytics.recent_attempts %}
                        <div class="list-group-item">
                            <div class="d-flex justify-content-between align-items-start">
                                <div class="flex-grow-1">
                                    <div class="d-flex align-items-center mb-1">
                                        <div class="avatar-circle-sm me-2">
                                            {{ activity.student.first_name|first|upper }}
                                        </div>
                                        <strong class="small">{{ activity.student.get_full_name }}</strong>
                                    </div>
                                    <div class="small text-muted mb-1">
                                        {{ activity.course.title|truncatechars:30 }}
                                    </div>
                                    <div class="small text-muted">
                                        <i class="bi bi-clock"></i> {{ activity.attempted_at|timesince }} ago
                                    </div>
                                    <div class="small text-muted">
                                        <i class="bi bi-hash"></i> Attempt {{ activity.attempt_count }}
                                        {% if activity.best_score != activity.score %}
                                            | Best: {{ activity.best_score }}%
                                        {% endif %}
                                    </div>
                                </div>
                                <div class="text-end">
                                    <span class="badge {% if activity.is_passed %}bg-success{% else %}bg-danger{% endif %}">
                                        {{ activity.score }}%
                                    </span>
                                </div>
                            </div>
                        </div>
                    {% endfor %}
                </div>
            </div>
        </div>
    </div>
</div>
```

---

## Example Data Flow

### Input Data:
```
Student A:
- Node.js: 40%, 60%, 100%, 20%
- React: 60%, 80%
```

### Analytics Cards (BEST SCORES):
```
Average Score: 90%
Pass Rate: 100%
Total Attempts: 6
```

**Calculation:**
- Best scores: [100, 80]
- Average: (100 + 80) / 2 = 90%
- Pass rate: 2/2 = 100%

---

### Quiz Performance List (BEST SCORES):
```
┌──────────────────────────────────────────────────────┐
│ Student    │ Course  │ Best Score │ Attempts │ Status│
├──────────────────────────────────────────────────────┤
│ Student A  │ Node.js │ 100% ✓     │ 4        │Passed │
│ Student A  │ React   │ 80% ✓      │ 2        │Passed │
└──────────────────────────────────────────────────────┘
```

**Shows:** MAX scores only (100%, 80%)

---

### Recent Activity Feed (ALL ATTEMPTS):
```
┌──────────────────────────────────────────────────────┐
│ Student A - React                            80% ✓   │
│ 🕐 2 hours ago | Attempt 2 | Best: 80%              │
├──────────────────────────────────────────────────────┤
│ Student A - Node.js                          20% ✗   │
│ 🕐 3 hours ago | Attempt 4 | Best: 100%             │
├──────────────────────────────────────────────────────┤
│ Student A - Node.js                         100% ✓   │
│ 🕐 5 hours ago | Attempt 3 | Best: 100%             │
├──────────────────────────────────────────────────────┤
│ Student A - React                            60% ✗   │
│ 🕐 1 day ago | Attempt 1                            │
├──────────────────────────────────────────────────────┤
│ Student A - Node.js                          60% ✗   │
│ 🕐 1 day ago | Attempt 2 | Best: 100%              │
├──────────────────────────────────────────────────────┤
│ Student A - Node.js                          40% ✗   │
│ 🕐 2 days ago | Attempt 1 | Best: 100%             │
└──────────────────────────────────────────────────────┘
```

**Shows:** ALL attempts chronologically (including 20%, 40%, etc.)

---

## Key Differences

| Feature | Quiz Performance List | Recent Activity Feed |
|---------|----------------------|---------------------|
| **Purpose** | Strategic insights | Real-time monitoring |
| **Data** | BEST scores only | ALL attempts |
| **Grouping** | By student + course | Chronological |
| **Shows** | 100%, 80% | 20%, 40%, 60%, 80%, 100% |
| **Use Case** | Assess mastery | Track progress |
| **Status** | Passed/Failed | Pass/Fail per attempt |

---

## Benefits

### 1. **Dual View Approach**
✅ Strategic view (best scores) for assessment  
✅ Tactical view (all attempts) for monitoring  
✅ Complete picture of student performance

### 2. **Professional Insights**
✅ Average score matches performance list  
✅ Clear pass/fail indicators  
✅ Attempt count shows persistence

### 3. **Real-Time Monitoring**
✅ See every attempt as it happens  
✅ Track student improvement over time  
✅ Identify struggling students quickly

### 4. **Accurate Analytics**
✅ Mastery-based assessment  
✅ Consistent calculations  
✅ Professional presentation

---

## Summary

✅ **Analytics Cards**: Use BEST scores (90% average)  
✅ **Performance List**: Shows BEST scores (100%, 80%)  
✅ **Activity Feed**: Shows ALL attempts (20%, 40%, 60%, 80%, 100%)  
✅ **Status Badges**: "Passed" if ≥70%, "Failed" if <70%  
✅ **Attempt Count**: Shows how many times student tried  

**Result:** Professional, comprehensive instructor dashboard! 🎉
