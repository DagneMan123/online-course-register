# Instructor Dashboard - Quiz Performance List Testing Guide

## Quick Test: Verify Best Scores Display

### Your Test Case:
**Student A's Quiz Attempts:**
- Node.js: 20% (latest), 40%, 100% (best)
- React: 80% (best and latest)

---

## Test 1: Check Average Badge

**Navigate to:** Instructor Dashboard

**Find:** Analytics Cards section (top of page)

**Expected Result:**
- Average Class Score badge shows: **90%** ✅
- Calculation: (100 + 80) / 2 = 90%

---

## Test 2: Check Quiz Performance List

**Navigate to:** Scroll down to "Quiz Performance (Best Scores)" section

**Expected Display:**

| Student | Course | Best Score | Attempts | Status |
|---------|--------|------------|----------|--------|
| Student A | Node.js | **100%** ✅ | 3 | Passed ✅ |
| Student A | React | **80%** ✅ | 1 | Passed ✅ |

**Verify:**
- ✅ Node.js shows **100%** (NOT 20%)
- ✅ React shows **80%**
- ✅ Both show "Passed" status (green badge)
- ✅ Node.js shows "3" attempts
- ✅ React shows "1" attempt

---

## Test 3: Check Consistency

**Compare:**
1. Average Badge: **90%**
2. Performance List: **100%** and **80%**
3. Manual Calculation: (100 + 80) / 2 = **90%**

**Expected:**
- ✅ All three match
- ✅ List uses best scores (same as average)

---

## Test 4: Check Recent Activity History

**Navigate to:** "Recent Quiz Activity" section (right side)

**Find:** Student A's Node.js entry

**Expected Main Row:**
- Shows: **100%** (best score) ✅
- Badge color: Green (passed) ✅
- History button: "History (3)" ✅

**Click:** "History (3)" button

**Expected Dropdown:**
- Shows all 3 attempts:
  1. **100%** with star icon ⭐ (best)
  2. 40%
  3. 20%
- All attempts listed with dates
- Best score highlighted

---

## Test 5: Verify Footer Summary

**Navigate to:** Bottom of "Quiz Performance (Best Scores)" card

**Expected Footer:**
- "Showing best scores per student per course"
- Average: **90%**
- Pass Rate: **100%** (both students passed)

---

## Visual Verification

### Performance List Should Look Like:

```
┌─────────────────────────────────────────────────────────────────┐
│ 🏆 Quiz Performance (Best Scores)              [2 Combinations] │
├─────────────────────────────────────────────────────────────────┤
│ Student      │ Course   │ Best Score │ Attempts │ Status        │
├─────────────────────────────────────────────────────────────────┤
│ Student A    │ Node.js  │   100% ✅   │    3     │ ✅ Passed    │
│ Student A    │ React    │    80% ✅   │    1     │ ✅ Passed    │
└─────────────────────────────────────────────────────────────────┘
   Average: 90% | Pass Rate: 100%
```

### Recent Activity Should Look Like:

```
┌──────────────────────────────────┐
│ 🕐 Recent Quiz Activity          │
├──────────────────────────────────┤
│ Student A              100% ✅   │
│ node.js                          │
│         [History (3) ▼]          │
│                                  │
│ ┌─ History Dropdown ──────────┐ │
│ │ All Attempts: 3 total        │ │
│ │ Best: 100%                   │ │
│ │                              │ │
│ │ • 100% ⭐ (best)             │ │
│ │ • 40%                        │ │
│ │ • 20%                        │ │
│ └──────────────────────────────┘ │
└──────────────────────────────────┘
```

---

## Common Issues and Solutions

### Issue 1: Performance List shows 20% instead of 100%
**Cause:** Template displaying wrong field
**Check:** Verify template uses `{{ perf.best_score }}` not `{{ perf.latest_score }}`
**Solution:** Template should already be fixed to use `best_score`

### Issue 2: Performance List section not visible
**Cause:** No quiz attempts in database
**Check:** Verify `quiz_analytics.performance_list` has data
**Solution:** Ensure students have taken quizzes

### Issue 3: Average doesn't match list
**Cause:** Different calculation logic
**Check:** Both should use best scores per (student, course)
**Solution:** Backend already uses correct logic

---

## Database Verification

### Check Best Scores in Database:

```python
# In Django shell
from courses.models import QuizAttempt
from collections import defaultdict

# Get all attempts for instructor's courses
attempts = QuizAttempt.objects.filter(
    quiz__lesson__course__instructor__username='instructor_username'
)

# Group by (student, course)
student_course_scores = defaultdict(list)
for attempt in attempts:
    key = (attempt.student.username, attempt.quiz.lesson.course.title)
    student_course_scores[key].append(attempt.score)

# Print best scores
for (student, course), scores in student_course_scores.items():
    best = max(scores)
    print(f"{student} - {course}: Best={best}%, All={scores}")
```

**Expected Output:**
```
Student A - Node.js: Best=100%, All=[20, 40, 100]
Student A - React: Best=80%, All=[80]
```

---

## Success Criteria

✅ Average Badge shows **90%**  
✅ Performance List shows **100%** for Node.js (not 20%)  
✅ Performance List shows **80%** for React  
✅ Both entries show "Passed" status  
✅ Node.js shows 3 attempts  
✅ History dropdown shows all attempts (100%, 40%, 20%)  
✅ Best score (100%) has star icon in history  
✅ Footer shows correct average and pass rate  

---

## Quick Debug Commands

### Check if performance_list exists:
```python
# In Django shell
from accounts.views import instructor_dashboard
# Or check in template:
{{ quiz_analytics.performance_list|length }}
```

### Check best scores calculation:
```python
# In view function (add logging)
logger.info(f"Performance List: {quiz_analytics['performance_list']}")
```

### Check template rendering:
```html
<!-- Add to template for debugging -->
<pre>{{ quiz_analytics.performance_list|pprint }}</pre>
```

---

## URL for Testing

```
http://localhost:8000/instructor/dashboard/
```

---

## Summary

Your Instructor Dashboard now shows:

1. **Quiz Performance List** (NEW)
   - Displays **best scores** per student per course
   - Shows **100%** for Node.js (not 20%)
   - Consistent with average badge

2. **Recent Activity**
   - Main row shows **best score** (100%)
   - History dropdown shows **all attempts** (20%, 40%, 100%)

3. **Analytics Cards**
   - Average calculated from **best scores**
   - Pass rate based on **best scores ≥70%**

**Result:** List and average are now **consistent** - both use best scores! ✅

🎉 **Testing Complete - Verify Your Dashboard Shows 100% for Node.js!**
