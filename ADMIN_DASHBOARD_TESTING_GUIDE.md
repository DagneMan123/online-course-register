# Admin Dashboard Testing Guide

## Quick Testing Checklist

### Test 1: Verify System-wide Metrics

**Your Test Data:**
- Student A: Node.js (100%), React (80%)

**Expected Results:**
- ✅ **Pass Rate**: 100% (both courses passed with ≥70%)
- ✅ **Average Quiz Score**: 90% = (100 + 80) / 2
- ✅ **Total Certificates**: Count of all certificates issued

**How to Test:**
1. Navigate to Admin Dashboard → Student Performance
2. Check the three metric cards at the top
3. Verify Pass Rate shows **100%** (not 0.0%)
4. Verify Average Score shows **90%** (not 100%)

---

### Test 2: Verify Table Metrics

**Expected Table Data:**

| Course | Instructor | Avg Score | Completion Rate | Students |
|--------|-----------|-----------|-----------------|----------|
| Node.js | [Name] | 100% | [%] | [Count] |
| React | [Name] | 80% | [%] | [Count] |

**How to Test:**
1. Scroll down to the course performance table
2. Verify each course shows the correct average score
3. Check that completion rates are calculated correctly

---

### Test 3: Test Category Filter

**Steps:**
1. Select a category from the "Filter by Category" dropdown
2. Click "Apply Filters"
3. Verify:
   - Metric cards update to show only data from that category
   - Table shows only courses from that category
   - Pass Rate and Average Score recalculate correctly

**Example:**
- If you filter by "Programming" category
- Only Node.js and React courses should appear
- Metrics should reflect only those courses

---

### Test 4: Test Instructor Search

**Steps:**
1. Enter an instructor name in the "Search Instructor" field
2. Click "Apply Filters"
3. Verify:
   - Metric cards update to show only that instructor's courses
   - Table shows only that instructor's courses
   - Metrics recalculate correctly

---

### Test 5: Test Multiple Attempts Logic

**Scenario:**
- Student takes Node.js quiz 3 times: 20%, 40%, 100%

**Expected:**
- Only the **best score (100%)** should be used in calculations
- Pass Rate should count this as "passed"
- Average Score should use 100%, not 20% or 40%

**How to Verify:**
1. Check the Recent Activity section (if available)
2. Verify the main score shown is 100%
3. Check that metrics reflect the best score

---

## Common Issues and Solutions

### Issue 1: Pass Rate shows 0.0%
**Cause:** No quiz attempts in the system, or all scores < 70%
**Solution:** 
- Ensure students have taken quizzes
- Check that at least one student has a score ≥ 70%

### Issue 2: Average Score doesn't match expectations
**Cause:** Calculation might be using wrong grouping
**Solution:**
- Verify the view uses `values('student_id', 'quiz__lesson__course_id')`
- Check that it's grouping by BOTH student AND course

### Issue 3: Filters don't update metrics
**Cause:** Filters applied after metrics calculation
**Solution:**
- Ensure filters are applied BEFORE calculating metrics
- Check that `filtered_course_ids` is used in the query

---

## Database Queries to Verify Data

### Check Quiz Attempts:
```sql
SELECT 
    u.username,
    c.title as course,
    MAX(qa.score) as best_score
FROM courses_quizattempt qa
JOIN auth_user u ON qa.student_id = u.id
JOIN courses_quiz q ON qa.quiz_id = q.id
JOIN courses_lesson l ON q.lesson_id = l.id
JOIN courses_course c ON l.course_id = c.id
GROUP BY u.username, c.title
ORDER BY u.username, c.title;
```

### Check Pass Rate:
```sql
SELECT 
    COUNT(CASE WHEN best_score >= 70 THEN 1 END) * 100.0 / COUNT(*) as pass_rate
FROM (
    SELECT 
        qa.student_id,
        l.course_id,
        MAX(qa.score) as best_score
    FROM courses_quizattempt qa
    JOIN courses_quiz q ON qa.quiz_id = q.id
    JOIN courses_lesson l ON q.lesson_id = l.id
    GROUP BY qa.student_id, l.course_id
) as best_scores;
```

---

## Expected Behavior Summary

### ✅ Correct Behavior:
1. **Pass Rate** = (Number of student-course pairs with best score ≥70%) / (Total pairs)
2. **Average Score** = Average of all best scores per (student, course)
3. **Filters** update both metrics cards AND table
4. **Multiple attempts** only count the best score
5. **Per-course grouping** ensures accurate calculations

### ❌ Incorrect Behavior:
1. Pass Rate based on enrollments instead of quiz scores
2. Average Score using best score per student globally
3. Filters only affecting the table, not metrics
4. Using latest score instead of best score
5. Grouping by student only, ignoring courses

---

## Manual Calculation Example

**Given Data:**
- Student A: Node (100%), React (80%)
- Student B: Python (60%)

**Step 1: List all (student, course) pairs with best scores**
- (A, Node): 100%
- (A, React): 80%
- (B, Python): 60%

**Step 2: Calculate Pass Rate**
- Passed pairs (≥70%): (A, Node), (A, React) = 2
- Total pairs: 3
- Pass Rate = 2/3 = **66.7%**

**Step 3: Calculate Average Score**
- Sum of best scores: 100 + 80 + 60 = 240
- Number of pairs: 3
- Average = 240/3 = **80%**

---

## URL for Testing

```
http://localhost:8000/admin/student-performance/
http://localhost:8000/admin/student-performance/?category=1
http://localhost:8000/admin/student-performance/?instructor=john
```

---

## Success Criteria

✅ Pass Rate shows correct percentage based on best scores per course  
✅ Average Score shows correct average of all best scores  
✅ Category filter updates metrics dynamically  
✅ Instructor search updates metrics dynamically  
✅ Table shows accurate per-course statistics  
✅ Multiple attempts only count the best score  
✅ No database errors or performance issues  

---

## Next Steps After Testing

1. ✅ Verify all metrics are correct
2. ✅ Test all filter combinations
3. ✅ Check performance with large datasets
4. ✅ Verify pagination works correctly
5. ✅ Test edge cases (no data, single student, etc.)

If all tests pass, the Admin Dashboard is ready for production use! 🎉
