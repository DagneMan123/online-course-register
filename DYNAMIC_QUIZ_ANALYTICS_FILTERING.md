# Dynamic Quiz Analytics with Filtering

## Overview
The Quiz Results & Analytics page now has **dynamic metrics** that update based on filters. When you filter by course, student, or date range, the Average Class Score and Pass Rate recalculate automatically.

---

## Key Features

### 1. **Dynamic Metrics**
Metrics at the top of the page update based on active filters:
- **Average Class Score**: Recalculates using best scores per student per course
- **Pass Rate**: Updates to show percentage of students who passed (≥70%)
- **Total Attempts**: Shows count of filtered attempts
- **Top Students**: Updates to show top performers in filtered data

### 2. **Per-Course Best Score Logic**
When filtering by "React" course:
- Groups attempts by (student, course)
- Takes BEST score for each student in React
- Calculates average from those best scores
- **Example**: If Student A got 80% and 100% in React, uses 100%

### 3. **Available Filters**
- **Course Filter**: Filter by specific course (e.g., "React", "Node.js")
- **Search**: Search by student name, email, or username
- **Date Range**: Filter by today, last week, or last month

---

## Implementation Details

### Django View: `instructor_quiz_results()`

#### File: `accounts/views.py`

```python
@login_required(login_url='login')
@instructor_required
def instructor_quiz_results(request):
    """Quiz results page showing all quiz attempts for instructor's courses"""
    from django.core.paginator import Paginator
    from django.db.models import Q, Max
    from courses.models import QuizAttempt
    from collections import defaultdict
    
    # Get filter parameters from request.GET
    search_query = request.GET.get('search', '').strip()
    course_filter = request.GET.get('course', '')
    date_filter = request.GET.get('date_range', '')
    
    # Get all quiz attempts for instructor's courses
    quiz_attempts = QuizAttempt.objects.filter(
        quiz__lesson__course__instructor=request.user
    ).select_related(
        'student', 
        'quiz', 
        'quiz__lesson', 
        'quiz__lesson__course'
    ).order_by('-attempted_at')
    
    # Apply search filter (student name or email)
    if search_query:
        quiz_attempts = quiz_attempts.filter(
            Q(student__first_name__icontains=search_query) |
            Q(student__last_name__icontains=search_query) |
            Q(student__email__icontains=search_query) |
            Q(student__username__icontains=search_query)
        )
    
    # Apply course filter
    if course_filter:
        quiz_attempts = quiz_attempts.filter(quiz__lesson__course_id=course_filter)
    
    # Apply date filter
    if date_filter:
        from datetime import timedelta
        from django.utils import timezone
        
        today = timezone.now().date()
        if date_filter == 'today':
            quiz_attempts = quiz_attempts.filter(attempted_at__date=today)
        elif date_filter == 'week':
            week_ago = today - timedelta(days=7)
            quiz_attempts = quiz_attempts.filter(attempted_at__date__gte=week_ago)
        elif date_filter == 'month':
            month_ago = today - timedelta(days=30)
            quiz_attempts = quiz_attempts.filter(attempted_at__date__gte=month_ago)
    
    # Calculate statistics with MASTERY LOGIC (Best Score per Student per Course)
    total_attempts = quiz_attempts.count()
    
    if total_attempts > 0:
        # Step 1: Build a dictionary: {(student_id, course_id): [scores]}
        student_course_scores = defaultdict(list)
        
        for attempt in quiz_attempts:
            key = (attempt.student.id, attempt.quiz.lesson.course.id)
            student_course_scores[key].append(attempt.score)
        
        # Step 2: For each (student, course) pair, get the BEST score
        best_scores_per_student_per_course = []
        for (student_id, course_id), scores in student_course_scores.items():
            best_score = max(scores)
            best_scores_per_student_per_course.append({
                'student_id': student_id,
                'course_id': course_id,
                'best_score': best_score
            })
        
        # Step 3: Calculate analytics from BEST SCORES PER COURSE
        if best_scores_per_student_per_course:
            num_entries = len(best_scores_per_student_per_course)
            
            # Average Class Score = Average of all (student, course) best scores
            total_best_scores = sum(entry['best_score'] for entry in best_scores_per_student_per_course)
            average_score = round(total_best_scores / num_entries, 1)
            
            # Pass Rate = Percentage of (student, course) pairs where best score >= 70%
            passed_entries = sum(1 for entry in best_scores_per_student_per_course if entry['best_score'] >= 70)
            pass_rate = round((passed_entries * 100 / num_entries), 1)
        else:
            average_score = 0
            pass_rate = 0
    else:
        average_score = 0
        pass_rate = 0
    
    context = {
        'quiz_attempts': page_obj,
        'instructor_courses': instructor_courses,
        'search_query': search_query,
        'course_filter': course_filter,
        'date_filter': date_filter,
        'total_attempts': total_attempts,
        'average_score': average_score,
        'pass_rate': pass_rate,
        'top_students': top_students,
        'course_performance': course_performance,
    }
    
    return render(request, 'accounts/instructor/quiz_results.html', context)
```

---

## How Filtering Works

### 1. **No Filters Applied (All Data)**

**URL**: `/instructor/quiz-results/`

**Data:**
- Student A: React (80%, 100%), Node.js (60%, 90%)
- Student B: React (70%), Node.js (50%, 80%)

**Calculation:**
- Student A - React: Best = 100%
- Student A - Node.js: Best = 90%
- Student B - React: Best = 70%
- Student B - Node.js: Best = 80%

**Average Score**: (100 + 90 + 70 + 80) / 4 = **85%**

---

### 2. **Filter by React Course**

**URL**: `/instructor/quiz-results/?course=1` (where 1 is React's ID)

**Filtered Data:**
- Student A: React (80%, 100%)
- Student B: React (70%)

**Calculation:**
- Student A - React: Best = 100%
- Student B - React: Best = 70%

**Average Score**: (100 + 70) / 2 = **85%**

**Pass Rate**: 2 passed / 2 total = **100%**

---

### 3. **Filter by Node.js Course**

**URL**: `/instructor/quiz-results/?course=2` (where 2 is Node.js's ID)

**Filtered Data:**
- Student A: Node.js (60%, 90%)
- Student B: Node.js (50%, 80%)

**Calculation:**
- Student A - Node.js: Best = 90%
- Student B - Node.js: Best = 80%

**Average Score**: (90 + 80) / 2 = **85%**

**Pass Rate**: 2 passed / 2 total = **100%**

---

### 4. **Filter by Student Name**

**URL**: `/instructor/quiz-results/?search=John`

**Filtered Data:**
- Only shows attempts by students named "John"
- Calculates metrics based on John's best scores per course

---

### 5. **Filter by Date Range**

**URL**: `/instructor/quiz-results/?date_range=week`

**Filtered Data:**
- Only shows attempts from last 7 days
- Calculates metrics based on those attempts only

---

### 6. **Combined Filters**

**URL**: `/instructor/quiz-results/?course=1&date_range=week&search=John`

**Filtered Data:**
- Course: React only
- Date: Last 7 days only
- Student: John only

**Metrics**: Calculated from John's React attempts in the last week

---

## Template Usage

### Filter Form

```html
<form method="get" class="row g-3">
    <!-- Course Filter -->
    <div class="col-md-4">
        <select name="course" class="form-select">
            <option value="">All Courses</option>
            {% for course in instructor_courses %}
                <option value="{{ course.id }}" {% if course_filter == course.id|stringformat:"s" %}selected{% endif %}>
                    {{ course.title }}
                </option>
            {% endfor %}
        </select>
    </div>
    
    <!-- Date Range Filter -->
    <div class="col-md-3">
        <select name="date_range" class="form-select">
            <option value="">All Time</option>
            <option value="today" {% if date_filter == 'today' %}selected{% endif %}>Today</option>
            <option value="week" {% if date_filter == 'week' %}selected{% endif %}>Last Week</option>
            <option value="month" {% if date_filter == 'month' %}selected{% endif %}>Last Month</option>
        </select>
    </div>
    
    <!-- Search Filter -->
    <div class="col-md-3">
        <input type="text" name="search" class="form-control" 
               placeholder="Search students..." 
               value="{{ search_query }}">
    </div>
    
    <!-- Submit Button -->
    <div class="col-md-2">
        <button type="submit" class="btn btn-primary w-100">
            <i class="bi bi-funnel"></i> Filter
        </button>
    </div>
</form>
```

### Display Metrics

```html
<!-- Metrics Cards -->
<div class="row mb-4">
    <div class="col-md-3">
        <div class="card">
            <div class="card-body">
                <h6 class="text-muted">Average Class Score</h6>
                <h3>{{ average_score }}%</h3>
                <small class="text-info">Best scores only</small>
            </div>
        </div>
    </div>
    
    <div class="col-md-3">
        <div class="card">
            <div class="card-body">
                <h6 class="text-muted">Pass Rate</h6>
                <h3>{{ pass_rate }}%</h3>
                <small class="text-success">≥70% threshold</small>
            </div>
        </div>
    </div>
    
    <div class="col-md-3">
        <div class="card">
            <div class="card-body">
                <h6 class="text-muted">Total Attempts</h6>
                <h3>{{ total_attempts }}</h3>
                <small class="text-primary">All history</small>
            </div>
        </div>
    </div>
    
    <div class="col-md-3">
        <div class="card">
            <div class="card-body">
                <h6 class="text-muted">Active Filters</h6>
                <h3>
                    {% if course_filter or search_query or date_filter %}
                        <i class="bi bi-funnel-fill text-warning"></i>
                    {% else %}
                        <i class="bi bi-funnel text-muted"></i>
                    {% endif %}
                </h3>
                <small>
                    {% if course_filter or search_query or date_filter %}
                        <a href="{% url 'instructor_quiz_results' %}" class="text-danger">
                            Clear filters
                        </a>
                    {% else %}
                        No filters
                    {% endif %}
                </small>
            </div>
        </div>
    </div>
</div>
```

---

## Example Scenarios

### Scenario 1: Instructor Wants to See React Performance

**Action**: Select "React" from course dropdown, click Filter

**URL**: `/instructor/quiz-results/?course=1`

**Result:**
- Metrics show only React data
- Average Score: 85% (based on best scores in React)
- Pass Rate: 100% (all students passed React)
- Attempts table shows only React quiz attempts

---

### Scenario 2: Instructor Wants to See This Week's Activity

**Action**: Select "Last Week" from date range dropdown, click Filter

**URL**: `/instructor/quiz-results/?date_range=week`

**Result:**
- Metrics show only last 7 days
- Average Score: Calculated from recent attempts only
- Pass Rate: Based on students who took quizzes this week
- Attempts table shows only recent attempts

---

### Scenario 3: Instructor Wants to Check Specific Student

**Action**: Type "John Doe" in search box, click Filter

**URL**: `/instructor/quiz-results/?search=John`

**Result:**
- Metrics show only John's data
- Average Score: John's average best score across courses
- Pass Rate: Whether John passed (100% or 0%)
- Attempts table shows only John's attempts

---

### Scenario 4: Combined Filters

**Action**: 
1. Select "React" course
2. Select "Last Week" date range
3. Type "John" in search
4. Click Filter

**URL**: `/instructor/quiz-results/?course=1&date_range=week&search=John`

**Result:**
- Shows John's React attempts from last week only
- Metrics calculated from that specific subset
- Very focused view for targeted analysis

---

## Key Benefits

### 1. **Dynamic Metrics**
✅ Metrics update automatically based on filters  
✅ No need to manually calculate filtered data  
✅ Real-time insights into specific subsets

### 2. **Accurate Calculations**
✅ Uses best score per student per course  
✅ Reflects true mastery, not average performance  
✅ Consistent with dashboard analytics

### 3. **Flexible Analysis**
✅ Filter by course to compare course performance  
✅ Filter by date to track recent trends  
✅ Filter by student to monitor individual progress  
✅ Combine filters for deep analysis

### 4. **Professional UI**
✅ Clear filter controls  
✅ Visual indication of active filters  
✅ Easy to clear filters and reset view  
✅ Responsive design works on all devices

---

## Technical Notes

### Performance Optimization
- Uses `select_related()` to minimize database queries
- Filters applied at database level before calculations
- Efficient grouping using `defaultdict`
- Pagination for large result sets (20 per page)

### Edge Cases Handled
1. **No attempts**: Shows 0% for all metrics
2. **Single attempt**: Uses that score as best score
3. **Multiple courses**: Groups by (student, course) pair
4. **Invalid filter values**: Ignores invalid parameters

---

## URL Parameters

| Parameter | Type | Values | Description |
|-----------|------|--------|-------------|
| `course` | Integer | Course ID | Filter by specific course |
| `search` | String | Any text | Search student name/email |
| `date_range` | String | `today`, `week`, `month` | Filter by date range |
| `page` | Integer | Page number | Pagination |

---

## Summary

✅ **Dynamic Metrics** - Update based on active filters  
✅ **Per-Course Logic** - Best score per student per course  
✅ **Multiple Filters** - Course, date, student search  
✅ **Accurate Calculations** - Mastery-based approach  
✅ **Professional UI** - Clean, intuitive filtering  
✅ **Flexible Analysis** - Combine filters for deep insights  

The Quiz Results & Analytics page now provides **dynamic, filter-aware metrics** that help instructors analyze student performance from any angle!
