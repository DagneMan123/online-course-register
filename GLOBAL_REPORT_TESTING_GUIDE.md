# Global Performance Report - Testing Guide

## Quick Testing Checklist

### Test 1: Verify Overall System Pass Rate

**Your Test Data:**
- 2 students enrolled
- 2 certificates issued

**Expected Results:**
- ✅ **Overall System Pass Rate**: 100% (not 0.0%)
- ✅ **Total Students Enrolled**: 2
- ✅ **Total Certificates Issued**: 2

**How to Test:**
1. Navigate to Admin Dashboard → Global Performance Report
2. Check the metric cards at the top
3. Verify Pass Rate shows **100%** (2 students with certificates / 2 total students)

---

### Test 2: Verify Monthly Certificate Trend Chart

**Expected Behavior:**
- Chart displays last 12 months
- Each month shows certificate count
- Missing months show 0 (not gaps)
- Chart updates when filters are applied

**How to Test:**
1. Scroll to the "Certificate Growth Trend" chart
2. Verify it shows 12 months of data
3. Check that months with certificates show correct counts
4. Verify months without certificates show 0

**Chart.js Verification:**
```javascript
// In browser console
console.log(certificateGrowthChart.data.labels);  // Should show 12 months
console.log(certificateGrowthChart.data.datasets[0].data);  // Should show counts
```

---

### Test 3: Verify Top Courses by Completion Rate

**Expected Ranking:**
- Courses ranked by (Students Passed / Students Enrolled) × 100
- Top 3 courses displayed
- Shows completion rate percentage

**Example Data:**
- Node.js: 10 enrolled, 9 passed → 90%
- React: 20 enrolled, 15 passed → 75%
- Python: 5 enrolled, 5 passed → 100%

**Expected Top 3:**
1. Python (100%)
2. Node.js (90%)
3. React (75%)

**How to Test:**
1. Check the "Top Courses" section
2. Verify courses are sorted by completion rate (highest first)
3. Verify completion rate calculation is correct

---

### Test 4: Test Category Filter

**Steps:**
1. Select a category from the "Filter by Category" dropdown
2. Click "Apply Filters"
3. Verify:
   - ✅ Pass Rate updates (only students in that category)
   - ✅ Total Certificates updates (only certificates from that category)
   - ✅ Chart updates (only certificates from that category)
   - ✅ Table shows only courses from that category
   - ✅ Top Courses shows only courses from that category

**Example:**
- Filter by "Programming"
- Only Programming courses should appear
- Metrics should reflect only Programming data

---

### Test 5: Test Instructor Search Filter

**Steps:**
1. Enter an instructor name in the "Search Instructor" field
2. Click "Apply Filters"
3. Verify:
   - ✅ Pass Rate updates (only students in that instructor's courses)
   - ✅ Total Certificates updates (only certificates from that instructor)
   - ✅ Chart updates (only certificates from that instructor)
   - ✅ Table shows only that instructor's courses
   - ✅ Top Courses shows only that instructor's courses

---

### Test 6: Test Date Range Filter

**Steps:**
1. Select a date range (e.g., last month)
2. Click "Apply Filters"
3. Verify:
   - ✅ Pass Rate based on students enrolled in that period
   - ✅ Total Certificates shows only certificates issued in that period
   - ✅ Chart shows only certificates from that period
   - ✅ Table shows courses with enrollments in that period

**Example:**
- Date Range: February 1 - February 28
- Only enrollments and certificates from February should be counted

---

### Test 7: Test Combined Filters

**Steps:**
1. Apply multiple filters together:
   - Category: Programming
   - Instructor: John
   - Date Range: Last 3 months
2. Verify all metrics update consistently
3. Check that chart and table reflect all filters

---

### Test 8: Test Multiple Certificates per Student

**Scenario:**
- Student A: 2 certificates (Node.js, React)
- Student B: 1 certificate (Python)

**Expected Results:**
- Total Students Enrolled: 2
- Overall System Pass Rate: 100% (2 unique students with certificates / 2 total)
- Total Certificates Issued: 3 (all certificates counted)

**Key Point:**
- Pass Rate counts **unique students** with at least one certificate
- Total Certificates counts **all certificates** (including multiple per student)

---

## Database Queries for Verification

### Check Certificate Data:
```sql
SELECT 
    u.username,
    c.title as course,
    cert.issued_at
FROM courses_certificate cert
JOIN auth_user u ON cert.student_id = u.id
JOIN courses_course c ON cert.course_id = c.id
ORDER BY cert.issued_at DESC;
```

### Check Pass Rate Calculation:
```sql
-- Total students enrolled
SELECT COUNT(DISTINCT student_id) as total_students
FROM courses_enrollment;

-- Students with at least one certificate
SELECT COUNT(DISTINCT student_id) as students_with_certs
FROM courses_certificate;

-- Pass Rate = (students_with_certs / total_students) * 100
```

### Check Monthly Certificate Trend:
```sql
SELECT 
    DATE_TRUNC('month', issued_at) as month,
    COUNT(*) as cert_count
FROM courses_certificate
WHERE issued_at >= NOW() - INTERVAL '12 months'
GROUP BY DATE_TRUNC('month', issued_at)
ORDER BY month;
```

### Check Top Courses:
```sql
SELECT 
    c.title,
    COUNT(DISTINCT e.student_id) as total_enrolled,
    COUNT(DISTINCT cert.student_id) as students_passed,
    (COUNT(DISTINCT cert.student_id)::float / COUNT(DISTINCT e.student_id) * 100) as completion_rate
FROM courses_course c
LEFT JOIN courses_enrollment e ON c.id = e.course_id
LEFT JOIN courses_certificate cert ON c.id = cert.course_id
WHERE c.status = 'published'
GROUP BY c.id, c.title
HAVING COUNT(DISTINCT e.student_id) > 0
ORDER BY completion_rate DESC
LIMIT 3;
```

---

## Common Issues and Solutions

### Issue 1: Pass Rate shows 0.0%
**Cause:** No certificates issued, or query not finding certificates
**Solution:**
- Check that certificates exist: `Certificate.objects.count()`
- Verify certificate issuance logic in quiz completion
- Check that students have passed quizzes (score ≥ 70%)

### Issue 2: Chart shows no data
**Cause:** No certificates in last 12 months, or TruncMonth not working
**Solution:**
- Check certificate dates: `Certificate.objects.values('issued_at')`
- Verify TruncMonth import: `from django.db.models.functions import TruncMonth`
- Check that monthly_certificates list is populated

### Issue 3: Filters don't update metrics
**Cause:** Filters applied after metrics calculation
**Solution:**
- Verify filters are applied to `courses_filter_query` FIRST
- Check that `filtered_course_ids` is used in all queries
- Ensure certificates query uses `course_id__in=filtered_course_ids`

### Issue 4: Top Courses ranking incorrect
**Cause:** Ranking by enrollment count instead of completion rate
**Solution:**
- Verify sort key: `key=lambda x: x['completion_rate']`
- Check completion rate calculation uses certificates count
- Ensure `reverse=True` for descending order

---

## Manual Calculation Examples

### Example 1: Basic Pass Rate
**Given:**
- Student A: Enrolled, has 1 certificate
- Student B: Enrolled, has 1 certificate

**Calculation:**
- Total Enrolled: 2
- Students with Certificates: 2
- Pass Rate = 2/2 × 100 = **100%** ✅

### Example 2: Partial Pass Rate
**Given:**
- Student A: Enrolled, has 1 certificate
- Student B: Enrolled, has 0 certificates
- Student C: Enrolled, has 1 certificate

**Calculation:**
- Total Enrolled: 3
- Students with Certificates: 2 (A and C)
- Pass Rate = 2/3 × 100 = **66.7%** ✅

### Example 3: Multiple Certificates
**Given:**
- Student A: Enrolled, has 2 certificates (Node, React)
- Student B: Enrolled, has 1 certificate (Python)

**Calculation:**
- Total Enrolled: 2
- Students with Certificates: 2 (unique students)
- Total Certificates: 3 (all certificates)
- Pass Rate = 2/2 × 100 = **100%** ✅

### Example 4: Top Courses Ranking
**Given:**
- Course A: 10 enrolled, 9 certificates → 90%
- Course B: 20 enrolled, 15 certificates → 75%
- Course C: 5 enrolled, 5 certificates → 100%
- Course D: 8 enrolled, 7 certificates → 87.5%

**Ranking:**
1. Course C: 100%
2. Course A: 90%
3. Course D: 87.5%

(Top 3 only)

---

## Expected Behavior Summary

### ✅ Correct Behavior:
1. **Pass Rate** = (Unique students with ≥1 certificate / Total enrolled) × 100
2. **Total Certificates** = Count of all Certificate model entries
3. **Monthly Trend** uses `TruncMonth` for accurate grouping
4. **Top Courses** ranked by completion rate (passed / enrolled)
5. **All filters** update metrics, charts, and tables dynamically
6. **Multiple certificates** per student counted correctly

### ❌ Incorrect Behavior:
1. Pass Rate based on enrollment.final_score
2. Pass Rate counting certificates instead of unique students
3. Monthly trend with manual date calculations
4. Top courses ranked by enrollment count
5. Filters only affecting table, not metrics
6. Missing months in chart data

---

## URL for Testing

```
http://localhost:8000/admin/global-performance-report/
http://localhost:8000/admin/global-performance-report/?category=1
http://localhost:8000/admin/global-performance-report/?search=john
http://localhost:8000/admin/global-performance-report/?date_from=2026-01-01&date_to=2026-03-31
```

---

## Success Criteria

✅ Overall System Pass Rate shows correct percentage (not 0.0%)  
✅ Total Certificates Issued shows correct count  
✅ Monthly trend chart displays 12 months with accurate data  
✅ Top courses ranked by completion rate (highest first)  
✅ Category filter updates all metrics and charts  
✅ Instructor search updates all metrics and charts  
✅ Date range filter updates all metrics and charts  
✅ Multiple certificates per student handled correctly  
✅ No database errors or performance issues  

---

## Next Steps After Testing

1. ✅ Verify all metrics are correct
2. ✅ Test all filter combinations
3. ✅ Check chart displays correctly
4. ✅ Verify top courses ranking
5. ✅ Test with edge cases (no data, single student, etc.)
6. ✅ Verify export functionality (PDF/Excel) if implemented

If all tests pass, the Global Performance Report is ready for production use! 🎉

---

## Troubleshooting Tips

### Debug Pass Rate:
```python
# In Django shell
from courses.models import Certificate, Enrollment

total_enrolled = Enrollment.objects.values('student').distinct().count()
students_with_certs = Certificate.objects.values('student').distinct().count()
pass_rate = (students_with_certs / total_enrolled * 100) if total_enrolled > 0 else 0

print(f"Total Enrolled: {total_enrolled}")
print(f"Students with Certificates: {students_with_certs}")
print(f"Pass Rate: {pass_rate}%")
```

### Debug Monthly Trend:
```python
from django.db.models.functions import TruncMonth
from django.db.models import Count
from courses.models import Certificate

monthly_data = Certificate.objects.annotate(
    month=TruncMonth('issued_at')
).values('month').annotate(
    count=Count('id')
).order_by('month')

for item in monthly_data:
    print(f"{item['month']}: {item['count']} certificates")
```

### Debug Top Courses:
```python
from courses.models import Course, Certificate, Enrollment

for course in Course.objects.filter(status='published'):
    enrolled = course.enrollment_set.count()
    passed = Certificate.objects.filter(course=course).count()
    rate = (passed / enrolled * 100) if enrolled > 0 else 0
    print(f"{course.title}: {passed}/{enrolled} = {rate:.1f}%")
```
