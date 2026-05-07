# Mastery Analytics Implementation Guide

## Overview
This document describes the implementation of 4 new mastery analytics features for the Instructor Analytics page:

1. **Time Tracking** - Total time spent by students
2. **Quiz Drill-down** - Detailed correct vs wrong answers analysis
3. **Export Report** - CSV download functionality
4. **Last Active** - Last accessed timestamp for students

---

## 1. Time Tracking Feature

### Implementation
**Location:** `accounts/views.py` → `instructor_analytics()` function

**Logic:**
```python
# Calculate total time spent (sum of completed lesson durations)
total_time_spent = 0
for enrollment in student_enrollments:
    # Get all completed lessons for this enrollment
    completed_lessons = LessonProgress.objects.filter(
        student=student,
        lesson__course=enrollment.course,
        is_completed=True
    ).select_related('lesson')
    
    # Sum the duration_minutes from the Lesson model
    for progress in completed_lessons:
        total_time_spent += progress.lesson.duration_minutes
```

**Key Points:**
- Uses `Lesson.duration_minutes` (not `LessonProgress.time_spent_minutes`)
- Only counts **completed lessons** (`is_completed=True`)
- Aggregates across all courses for each student
- Displayed in the student header stats section

**Display:**
- Shows total minutes in the student stats area
- Format: `{{ student_data.total_time_spent }}` minutes

---

## 2. Last Active Feature

### Implementation
**Location:** `accounts/views.py` → `instructor_analytics()` function

**Logic:**
```python
# Get last active timestamp (most recent LessonProgress update)
last_active = LessonProgress.objects.filter(
    student=student,
    lesson__course__instructor=request.user
).order_by('-updated_at').first()

last_active_date = last_active.updated_at if last_active else None
```

**Key Points:**
- Uses `LessonProgress.updated_at` field
- Finds the most recent activity across all instructor's courses
- Returns `None` if student has never accessed any lessons
- Automatically updates when student views lessons

**Display:**
- Shows "X time ago" format using Django's `timesince` filter
- Shows "Never" if no activity recorded
- Format: `{{ student_data.last_active|timesince }} ago`

---

## 3. CSV Export Feature

### Implementation
**Location:** `accounts/views.py` → `export_analytics_csv()` function

**URL:** `/instructor/analytics/export/`

**CSV Columns:**
1. Student Name
2. Email
3. Course Title
4. Progress (%)
5. Status
6. Enrolled Date
7. Total Time Spent (minutes)
8. Last Active
9. Completed Courses

**Logic:**
```python
# Create CSV response
response = HttpResponse(content_type='text/csv')
response['Content-Disposition'] = f'attachment; filename="student_analytics_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv"'

writer = csv.writer(response)

# Write header
writer.writerow(['Student Name', 'Email', 'Course Title', ...])

# Write data rows (one row per enrollment)
for enrollment in enrollments:
    writer.writerow([
        student.get_full_name() or student.username,
        student.email,
        enrollment.course.title,
        enrollment.progress_percentage,
        enrollment.status.title(),
        enrollment.enrolled_at.strftime('%Y-%m-%d'),
        total_time_spent,
        last_active_str,
        completed_courses,
    ])
```

**Key Points:**
- Filename includes timestamp: `student_analytics_20260506_143022.csv`
- One row per enrollment (students with multiple courses appear multiple times)
- Includes all calculated metrics (time spent, last active, etc.)
- Respects current search/filter settings (exports filtered data)

**Button Location:**
- Top-right of analytics page
- Green button with download icon
- Template: `templates/accounts/instructor/analytics.html`

---

## 4. Quiz Drill-down Feature

### Implementation
**Location:** `accounts/views.py` → `quiz_drilldown()` function

**URL:** `/instructor/analytics/quiz-drilldown/<student_id>/<course_id>/`

**Template:** `templates/accounts/instructor/quiz_drilldown.html`

**Logic:**
```python
# Get all quiz attempts for this student in this course
quiz_attempts = QuizAttempt.objects.filter(
    student=student,
    quiz__lesson__course=course
).select_related('quiz', 'quiz__lesson').prefetch_related('answers__question', 'answers__selected_option')

# Group by quiz and get best score
quiz_data = defaultdict(list)
for attempt in quiz_attempts:
    quiz_data[attempt.quiz.id].append(attempt)

# For each quiz, get the best attempt
best_attempt = max(attempts, key=lambda x: x.score)

# Get all answers for the best attempt
answers = StudentAnswer.objects.filter(
    attempt=best_attempt
).select_related('question', 'selected_option').order_by('question__order')
```

**Data Displayed:**
1. **Quiz Overview:**
   - Best score percentage
   - Pass/Fail status (70% threshold)
   - Total attempts made
   - Correct vs wrong count

2. **Question-by-Question Analysis:**
   - Question text
   - Student's selected answer
   - Correct/Wrong indicator
   - Correct answer (if student was wrong)
   - Visual color coding (green for correct, red for wrong)

3. **Attempt Metadata:**
   - Date and time of best attempt
   - Lesson order and title

**Key Points:**
- Shows **best attempt** only (mastery-based approach)
- Groups all attempts by quiz
- Color-coded cards: Green border for passed, Red for failed
- Question numbers in circular badges
- Correct answers highlighted in green background
- Wrong answers highlighted in red background

**Access:**
- Click the bar chart icon (📊) in the Actions column
- Available for each enrollment in the analytics table

---

## Template Updates

### Analytics Template (`templates/accounts/instructor/analytics.html`)

**1. Export Button Added:**
```html
<a href="{% url 'export_analytics_csv' %}" class="btn btn-success me-2">
    <i class="bi bi-download"></i> Download CSV Report
</a>
```

**2. Student Stats Updated:**
```html
<div class="text-center">
    <div class="fw-bold text-warning">{{ student_data.total_time_spent }}</div>
    <small class="text-muted">Minutes</small>
</div>
<div class="text-center">
    <div class="fw-bold text-secondary">
        {% if student_data.last_active %}
            {{ student_data.last_active|timesince }} ago
        {% else %}
            Never
        {% endif %}
    </div>
    <small class="text-muted">Last Active</small>
</div>
```

**3. Quiz Drill-down Button Added:**
```html
<a href="{% url 'quiz_drilldown' enrollment.student.id enrollment.course.id %}" 
   class="btn btn-outline-success" 
   title="Quiz Drill-down">
    <i class="bi bi-bar-chart-line"></i>
</a>
```

---

## URL Routes

### Updated Routes (`accounts/urls.py`)

```python
# CSV Export
path('instructor/analytics/export/', views.export_analytics_csv, name='export_analytics_csv'),

# Quiz Drill-down
path('instructor/analytics/quiz-drilldown/<int:student_id>/<int:course_id>/', views.quiz_drilldown, name='quiz_drilldown'),
```

---

## Database Queries

### Models Used:
1. **LessonProgress** - For time tracking and last active
2. **QuizAttempt** - For quiz performance data
3. **StudentAnswer** - For question-by-question analysis
4. **Enrollment** - For student-course relationships

### Query Optimization:
- Uses `select_related()` for foreign keys
- Uses `prefetch_related()` for reverse foreign keys
- Filters at database level (not in Python)
- Orders by relevant fields for efficiency

---

## Security

### Access Control:
- All views require `@login_required` decorator
- All views require `@instructor_required` decorator
- Quiz drill-down verifies course ownership:
  ```python
  course = get_object_or_404(Course, id=course_id, instructor=request.user)
  ```

### Data Privacy:
- Instructors can only see their own students
- CSV export respects instructor ownership
- No cross-instructor data leakage

---

## Testing Checklist

### Time Tracking:
- [ ] Verify time shows 0 for students with no completed lessons
- [ ] Verify time increases when lessons are marked complete
- [ ] Verify time aggregates across multiple courses
- [ ] Verify only completed lessons are counted

### Last Active:
- [ ] Verify shows "Never" for new students
- [ ] Verify updates when student views lessons
- [ ] Verify shows correct "X time ago" format
- [ ] Verify aggregates across all instructor's courses

### CSV Export:
- [ ] Verify CSV downloads with correct filename
- [ ] Verify all columns are present
- [ ] Verify data matches on-screen analytics
- [ ] Verify respects search/filter settings
- [ ] Verify one row per enrollment

### Quiz Drill-down:
- [ ] Verify shows best attempt only
- [ ] Verify correct/wrong answers are accurate
- [ ] Verify color coding (green/red) works
- [ ] Verify shows correct answer for wrong questions
- [ ] Verify pass/fail badge matches 70% threshold
- [ ] Verify only instructor's courses are accessible

---

## User Experience

### Visual Indicators:
- **Time Spent:** Yellow/warning color badge
- **Last Active:** Gray/secondary color with relative time
- **Quiz Drill-down:** Green button with bar chart icon
- **Export CSV:** Green button with download icon

### Responsive Design:
- All features work on mobile devices
- Stats wrap on smaller screens
- Tables scroll horizontally on mobile
- Buttons stack vertically on mobile

---

## Future Enhancements

### Potential Additions:
1. **Time Tracking:**
   - Add time spent per course breakdown
   - Add average time per lesson metric
   - Add time-based engagement score

2. **Quiz Drill-down:**
   - Add attempt history timeline
   - Add question difficulty analysis
   - Add comparison with class average

3. **Export:**
   - Add PDF export option
   - Add Excel format option
   - Add scheduled email reports

4. **Last Active:**
   - Add activity heatmap calendar
   - Add inactive student alerts
   - Add engagement trend graph

---

## Troubleshooting

### Common Issues:

**1. Time Tracking shows 0:**
- Ensure lessons have `duration_minutes` set
- Verify `LessonProgress.is_completed = True`
- Check that lessons belong to instructor's courses

**2. Last Active shows "Never":**
- Student hasn't viewed any lessons yet
- `LessonProgress` records not created
- Check that student is enrolled in courses

**3. CSV Export is empty:**
- No enrollments exist for instructor
- Search/filter settings too restrictive
- Check instructor ownership of courses

**4. Quiz Drill-down shows 404:**
- Course doesn't belong to instructor
- Student ID or Course ID invalid
- Check URL parameters

---

## Code Locations Summary

| Feature | File | Function/Section |
|---------|------|------------------|
| Time Tracking | `accounts/views.py` | `instructor_analytics()` line ~1920 |
| Last Active | `accounts/views.py` | `instructor_analytics()` line ~1935 |
| CSV Export | `accounts/views.py` | `export_analytics_csv()` line ~2010 |
| Quiz Drill-down | `accounts/views.py` | `quiz_drilldown()` line ~2080 |
| Analytics Template | `templates/accounts/instructor/analytics.html` | Lines 120-350 |
| Drill-down Template | `templates/accounts/instructor/quiz_drilldown.html` | Full file |
| URL Routes | `accounts/urls.py` | Lines 28-29 |

---

## Conclusion

All 4 mastery analytics features have been successfully implemented:

✅ **Time Tracking** - Shows total minutes from completed lessons  
✅ **Last Active** - Shows last lesson access timestamp  
✅ **CSV Export** - Downloads comprehensive analytics report  
✅ **Quiz Drill-down** - Shows detailed question-by-question analysis  

The implementation follows Django best practices, includes proper security checks, and provides a professional user experience for instructors to track student mastery and engagement.
