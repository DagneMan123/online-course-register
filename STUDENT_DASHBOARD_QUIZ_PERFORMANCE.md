# Student Dashboard - Quiz Performance with Best Scores

## Problem Statement
The Student Dashboard was showing the **latest score** (e.g., 20%) instead of the **best score** (e.g., 100%), making the Average Quiz Score (90%) look inconsistent with the displayed scores.

### Example of the Problem:
**Student's Quiz Attempts:**
- Node.js: 40%, 60%, 100%
- React: 60%, 80%

**Old Display (if it showed latest):**
- Node.js: 100% (latest) ✓
- React: 80% (latest) ✓
- Average: 90% ✓

**But if student retook and got lower:**
- Node.js: 40%, 60%, 100%, 20% (latest = 20%) ❌
- React: 60%, 80%, 50% (latest = 50%) ❌
- Average: 90% (but list shows 20% and 50%) ❌ **INCONSISTENT!**

---

## Solution Implemented

### Key Features:

1. **Display BEST SCORE per Course**
   - Shows the highest score achieved in each course
   - Matches the average calculation logic

2. **Average Quiz Score**
   - Calculated from best scores only
   - Formula: `(Best Score Course 1 + Best Score Course 2 + ...) / Number of Courses`

3. **Course-by-Course Breakdown**
   - Lists each course with quizzes
   - Shows best score for that course
   - Displays attempt count
   - Pass/Fail indicator (≥70% = Pass)

---

## Implementation Details

### Django View: `student_dashboard()`

#### File: `accounts/views.py`

```python
@login_required(login_url='login')
@student_required
def student_dashboard(request):
    """Student dashboard with course discovery and enrollment"""
    
    # ... existing code ...
    
    # Quiz Performance Analytics - MASTERY LOGIC: Use BEST SCORES per course
    quiz_performance = {
        'average_score': 0,
        'total_attempts': 0,
        'courses_with_quizzes': []
    }
    
    try:
        from courses.models import QuizAttempt
        from collections import defaultdict
        
        # Get all quiz attempts for this student
        student_quiz_attempts = QuizAttempt.objects.filter(
            student=request.user
        ).select_related('quiz', 'quiz__lesson', 'quiz__lesson__course')
        
        if student_quiz_attempts.exists():
            # Step 1: Group attempts by course and get best score per course
            course_scores = defaultdict(list)
            
            for attempt in student_quiz_attempts:
                course_id = attempt.quiz.lesson.course.id
                course_scores[course_id].append({
                    'score': attempt.score,
                    'course': attempt.quiz.lesson.course,
                    'attempt': attempt
                })
            
            # Step 2: For each course, get the BEST score
            best_scores_per_course = []
            courses_with_quizzes = []
            
            for course_id, attempts_data in course_scores.items():
                # Get best score for this course
                best_score = max(att['score'] for att in attempts_data)
                course = attempts_data[0]['course']
                attempt_count = len(attempts_data)
                
                # Find the attempt with best score
                best_attempt = next(att['attempt'] for att in attempts_data if att['score'] == best_score)
                
                best_scores_per_course.append(best_score)
                courses_with_quizzes.append({
                    'course': course,
                    'best_score': best_score,
                    'attempt_count': attempt_count,
                    'is_passed': best_score >= 70,
                    'best_attempt': best_attempt
                })
            
            # Step 3: Calculate average from BEST SCORES only
            if best_scores_per_course:
                average_score = round(sum(best_scores_per_course) / len(best_scores_per_course), 1)
                quiz_performance['average_score'] = average_score
            
            # Total attempts (all attempts for reference)
            quiz_performance['total_attempts'] = student_quiz_attempts.count()
            
            # Sort courses by best score (highest first)
            courses_with_quizzes.sort(key=lambda x: x['best_score'], reverse=True)
            quiz_performance['courses_with_quizzes'] = courses_with_quizzes
            
    except ImportError:
        # Quiz system not available yet
        pass
    
    context = {
        # ... existing context ...
        'quiz_performance': quiz_performance,  # Add quiz performance to context
    }
    
    return render(request, 'accounts/student_dashboard.html', context)
```

### Data Structure

The `quiz_performance` dictionary contains:

```python
{
    'average_score': 90.0,  # Average of best scores
    'total_attempts': 5,     # Total number of attempts across all courses
    'courses_with_quizzes': [
        {
            'course': Course object,
            'best_score': 100,
            'attempt_count': 3,
            'is_passed': True,
            'best_attempt': QuizAttempt object
        },
        {
            'course': Course object,
            'best_score': 80,
            'attempt_count': 2,
            'is_passed': True,
            'best_attempt': QuizAttempt object
        }
    ]
}
```

---

## Template Implementation

### File: `templates/accounts/student_dashboard.html`

Add this section after the Learning Analytics Cards:

```html
{% if quiz_performance.courses_with_quizzes %}
<div class="row mb-5">
    <div class="col-12">
        <div class="card border-0 shadow-sm">
            <div class="card-header bg-light">
                <div class="d-flex justify-content-between align-items-center">
                    <h5 class="mb-0">
                        <i class="bi bi-clipboard-data"></i> Quiz Performance
                    </h5>
                    <div>
                        <span class="badge bg-primary">{{ quiz_performance.total_attempts }} Total Attempts</span>
                        <span class="badge bg-info">{{ quiz_performance.average_score }}% Average</span>
                    </div>
                </div>
            </div>
            <div class="card-body">
                <!-- Average Score Card -->
                <div class="alert alert-info mb-4">
                    <div class="d-flex align-items-center">
                        <div class="flex-grow-1">
                            <h6 class="mb-1">
                                <i class="bi bi-trophy"></i> Your Average Quiz Score
                            </h6>
                            <h2 class="mb-0">{{ quiz_performance.average_score }}%</h2>
                            <small class="text-muted">Based on your best scores in each course</small>
                        </div>
                        <div style="font-size: 3rem; opacity: 0.2;">
                            <i class="bi bi-graph-up-arrow"></i>
                        </div>
                    </div>
                </div>

                <!-- Course Quiz List -->
                <h6 class="mb-3">Performance by Course</h6>
                <div class="list-group">
                    {% for course_quiz in quiz_performance.courses_with_quizzes %}
                        <div class="list-group-item">
                            <div class="d-flex justify-content-between align-items-start">
                                <div class="flex-grow-1">
                                    <h6 class="mb-1">{{ course_quiz.course.title }}</h6>
                                    <small class="text-muted">
                                        <i class="bi bi-clock-history"></i> {{ course_quiz.attempt_count }} attempt{{ course_quiz.attempt_count|pluralize }}
                                    </small>
                                </div>
                                <div class="text-end">
                                    <span class="badge {% if course_quiz.is_passed %}bg-success{% else %}bg-danger{% endif %}" style="font-size: 1rem; padding: 8px 16px;">
                                        {{ course_quiz.best_score }}%
                                    </span>
                                    <br>
                                    <small class="text-muted mt-1 d-block">
                                        {% if course_quiz.is_passed %}
                                            <i class="bi bi-check-circle-fill text-success"></i> Passed
                                        {% else %}
                                            <i class="bi bi-x-circle-fill text-danger"></i> Not Passed
                                        {% endif %}
                                    </small>
                                </div>
                            </div>
                        </div>
                    {% endfor %}
                </div>
            </div>
        </div>
    </div>
</div>
{% endif %}
```

---

## Example Scenarios

### Scenario 1: Student with Multiple Attempts

**Data:**
- Node.js: 40%, 60%, 100%, 20% (4 attempts)
- React: 60%, 80% (2 attempts)

**Display:**
```
┌─────────────────────────────────────────────────┐
│ 🏆 Your Average Quiz Score                     │
│ 90%                                             │
│ Based on your best scores in each course       │
└─────────────────────────────────────────────────┘

Performance by Course:
┌─────────────────────────────────────────────────┐
│ Node.js Fundamentals                   100% ✓   │
│ 🕐 4 attempts                    ✓ Passed       │
└─────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────┐
│ React Basics                            80% ✓   │
│ 🕐 2 attempts                    ✓ Passed       │
└─────────────────────────────────────────────────┘
```

**Calculation:**
- Average = (100 + 80) / 2 = **90%** ✓
- List shows: 100% and 80% ✓
- **CONSISTENT!**

---

### Scenario 2: Student with Failing Scores

**Data:**
- Python: 40%, 60% (2 attempts, best = 60%)
- JavaScript: 50%, 55% (2 attempts, best = 55%)

**Display:**
```
┌─────────────────────────────────────────────────┐
│ 🏆 Your Average Quiz Score                     │
│ 57.5%                                           │
│ Based on your best scores in each course       │
└─────────────────────────────────────────────────┘

Performance by Course:
┌─────────────────────────────────────────────────┐
│ Python Basics                           60% ✗   │
│ 🕐 2 attempts                    ✗ Not Passed   │
└─────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────┐
│ JavaScript Fundamentals                 55% ✗   │
│ 🕐 2 attempts                    ✗ Not Passed   │
└─────────────────────────────────────────────────┘
```

**Calculation:**
- Average = (60 + 55) / 2 = **57.5%** ✓
- List shows: 60% and 55% ✓
- **CONSISTENT!**

---

### Scenario 3: Student Improves Over Time

**Data:**
- Node.js: 40% (May 1), 60% (May 2), 80% (May 3), 100% (May 4)

**Display:**
```
┌─────────────────────────────────────────────────┐
│ Node.js Fundamentals                   100% ✓   │
│ 🕐 4 attempts                    ✓ Passed       │
└─────────────────────────────────────────────────┘
```

Shows **100%** (best score), not 40% (first) or any other attempt.

---

### Scenario 4: Student Regresses

**Data:**
- React: 80% (May 1), 100% (May 2), 60% (May 3), 20% (May 4)

**Display:**
```
┌─────────────────────────────────────────────────┐
│ React Basics                           100% ✓   │
│ 🕐 4 attempts                    ✓ Passed       │
└─────────────────────────────────────────────────┘
```

Shows **100%** (best score), not 20% (latest).

**This is the key fix!** The student sees their **mastery level** (100%), not their most recent performance (20%).

---

## Benefits

### 1. **Consistency**
✅ Average score matches the scores in the list  
✅ No confusion about where the average comes from  
✅ Professional, accurate display

### 2. **Mastery-Based**
✅ Shows what the student **can achieve**  
✅ Encourages retaking quizzes to improve  
✅ Reflects true capability, not temporary setbacks

### 3. **Motivational**
✅ Students see their best performance  
✅ Positive reinforcement for improvement  
✅ Clear indication of pass/fail status

### 4. **Transparent**
✅ Shows attempt count for each course  
✅ Clear labeling: "Based on your best scores"  
✅ Easy to understand calculation

---

## Visual Design

### Color Coding:
- **Green Badge (≥70%)**: Passed ✓
- **Red Badge (<70%)**: Not Passed ✗
- **Blue Badge**: Average score
- **Primary Badge**: Total attempts

### Icons:
- 🏆 Trophy: Average score
- 📊 Graph: Performance trend
- 🕐 Clock: Attempt count
- ✓ Check: Passed
- ✗ X: Not passed

---

## Technical Notes

### Performance Optimization:
- Uses `select_related()` to minimize database queries
- Groups data in Python using `defaultdict`
- Single query fetches all attempts
- Efficient sorting and filtering

### Edge Cases Handled:
1. **No quiz attempts**: Section doesn't display
2. **Single attempt**: Uses that score as best
3. **Multiple courses**: Groups by course correctly
4. **Same score multiple times**: Uses first occurrence

---

## Integration Steps

1. **Update View** ✅ - Already done in `accounts/views.py`
2. **Add Template Section** - Copy from `STUDENT_QUIZ_PERFORMANCE_TEMPLATE.html`
3. **Test with Data** - Create quiz attempts and verify display
4. **Style Adjustments** - Customize colors/layout as needed

---

## Summary

✅ **Best Score Display** - Shows highest score per course  
✅ **Consistent Average** - Matches displayed scores  
✅ **Mastery-Based** - Reflects true capability  
✅ **Clear Breakdown** - Course-by-course performance  
✅ **Pass/Fail Indicators** - Easy to understand status  
✅ **Attempt Tracking** - Shows number of tries  

The Student Dashboard now provides an **accurate, motivational view** of quiz performance that encourages improvement and reflects true mastery!
