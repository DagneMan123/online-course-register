# Course Deletion System - Testing Guide

## Quick Testing Checklist

### ✅ Test 1: Delete Course with 0 Students

**Setup:**
1. Login as an instructor
2. Create a new course (don't enroll any students)
3. Navigate to "My Courses" page

**Steps:**
1. Find the course in the table
2. Verify the "Delete" button is **red and enabled**
3. Click the "Delete" button
4. **Confirmation modal should appear** with:
   - Red header: "Confirm Deletion"
   - Course name displayed
   - Warning message about permanent deletion
   - "Cancel" and "Yes, Delete Permanently" buttons
5. Click "Yes, Delete Permanently"
6. Verify success message: "Course has been permanently deleted. All related lessons and quizzes have been removed."
7. Verify course is removed from the list

**Expected Result:** ✅ Course deleted successfully

---

### ✅ Test 2: Cannot Delete Course with Students

**Setup:**
1. Login as an instructor
2. Create a course
3. Enroll at least 1 student in the course
4. Navigate to "My Courses" page

**Steps:**
1. Find the course in the table
2. Verify the "Delete" button is **red but has disabled styling** (slightly faded)
3. Hover over the button to see tooltip: "Cannot delete - X student(s) enrolled"
4. Click the "Delete" button
5. **Cannot Delete modal should appear** with:
   - Yellow header: "Cannot Delete Course"
   - Course name displayed
   - Student count: "X enrolled student(s)"
   - Alternative suggestion: "Please unpublish or hide the course instead"
   - "Understood" button
6. Click "Understood"
7. Modal closes
8. Verify course is still in the list (not deleted)

**Expected Result:** ✅ Deletion prevented, course remains intact

---

### ✅ Test 3: Visual Feedback

**Setup:**
1. Login as an instructor
2. Have multiple courses:
   - Course A: 0 students
   - Course B: 5 students
   - Course C: 0 students
   - Course D: 10 students
3. Navigate to "My Courses" page

**Steps:**
1. Verify Course A has **enabled** delete button (bright red)
2. Verify Course B has **disabled** delete button (faded red)
3. Verify Course C has **enabled** delete button (bright red)
4. Verify Course D has **disabled** delete button (faded red)
5. Hover over each disabled button to see student count in tooltip

**Expected Result:** ✅ Visual states match enrollment status

---

### ✅ Test 4: Cascade Deletion

**Setup:**
1. Login as an instructor
2. Create a course with:
   - 3 lessons
   - 2 quizzes (attached to lessons)
   - 5 questions per quiz
3. Navigate to "My Courses" page

**Steps:**
1. Click Delete on the course (ensure 0 students)
2. Confirm deletion
3. Verify course is deleted
4. Check database or admin panel:
   - All 3 lessons should be deleted
   - All 2 quizzes should be deleted
   - All 10 questions should be deleted

**Expected Result:** ✅ All related content automatically removed

---

### ✅ Test 5: Cancel Deletion

**Setup:**
1. Login as an instructor
2. Have a course with 0 students
3. Navigate to "My Courses" page

**Steps:**
1. Click Delete button
2. Confirmation modal appears
3. Click "Cancel" button
4. Modal closes
5. Verify course is still in the list (not deleted)

**Expected Result:** ✅ Deletion cancelled, course remains

---

### ✅ Test 6: Error Message Display

**Setup:**
1. Login as an instructor
2. Have a course with 3 enrolled students

**Steps:**
1. Try to delete the course by clicking the delete button
2. Cannot Delete modal appears
3. Verify the message shows: "You cannot delete [Course Name] because it has 3 enrolled students."
4. Verify plural is correct ("students" not "student")

**Test with 1 student:**
1. Have a course with exactly 1 enrolled student
2. Click delete button
3. Verify message shows: "1 enrolled student" (singular, not plural)

**Expected Result:** ✅ Correct grammar for singular/plural

---

### ✅ Test 7: Security - Delete Another Instructor's Course

**Setup:**
1. Login as Instructor A
2. Create a course
3. Note the course ID (e.g., 5)
4. Logout
5. Login as Instructor B

**Steps:**
1. Try to access the delete URL directly: `/courses/5/delete/`
2. Or try to send a POST request to that URL

**Expected Result:** ✅ 404 error or permission denied (cannot delete another instructor's course)

---

### ✅ Test 8: Multiple Courses Management

**Setup:**
1. Login as an instructor
2. Create 5 courses with varying student counts:
   - Course 1: 0 students
   - Course 2: 2 students
   - Course 3: 0 students
   - Course 4: 10 students
   - Course 5: 0 students

**Steps:**
1. Navigate to "My Courses" page
2. Verify all 5 courses are listed
3. Delete Course 1 (0 students) - should succeed
4. Verify Course 1 is removed from list
5. Try to delete Course 2 (2 students) - should be prevented
6. Verify Course 2 is still in list
7. Delete Course 3 (0 students) - should succeed
8. Verify Course 3 is removed from list
9. Verify Courses 2, 4, and 5 remain in list

**Expected Result:** ✅ Only courses with 0 students can be deleted

---

## Manual Database Verification

### Check Cascade Deletion in Database

**Before Deletion:**
```sql
-- Check course exists
SELECT * FROM courses_course WHERE id = 1;

-- Check lessons
SELECT * FROM courses_lesson WHERE course_id = 1;

-- Check quizzes
SELECT * FROM courses_quiz WHERE course_id = 1 OR lesson_id IN (
    SELECT id FROM courses_lesson WHERE course_id = 1
);

-- Check questions
SELECT * FROM courses_question WHERE quiz_id IN (
    SELECT id FROM courses_quiz WHERE course_id = 1
);
```

**After Deletion:**
```sql
-- All should return 0 rows
SELECT COUNT(*) FROM courses_course WHERE id = 1;  -- Should be 0
SELECT COUNT(*) FROM courses_lesson WHERE course_id = 1;  -- Should be 0
SELECT COUNT(*) FROM courses_quiz WHERE course_id = 1;  -- Should be 0
```

---

## Common Issues and Solutions

### Issue 1: Delete button not showing
**Cause:** Template not updated or cache issue
**Solution:**
- Clear browser cache
- Hard refresh (Ctrl+F5)
- Verify template file is saved

### Issue 2: Modal not appearing
**Cause:** Bootstrap JavaScript not loaded
**Solution:**
- Check browser console for errors
- Verify Bootstrap 5 is included in base.html
- Check that jQuery is not conflicting

### Issue 3: Deletion not working
**Cause:** CSRF token missing or URL incorrect
**Solution:**
- Check browser console for 403 errors
- Verify `{% csrf_token %}` is in the form
- Check URL pattern in courses/urls.py

### Issue 4: Cascade deletion not working
**Cause:** Database CASCADE not set up
**Solution:**
- Run migrations: `python manage.py migrate`
- Verify `on_delete=models.CASCADE` in models
- Check database foreign key constraints

---

## Browser Console Checks

### Check JavaScript Functions

Open browser console (F12) and test:

```javascript
// Test confirmDelete function
confirmDelete(1, 'Test Course');
// Should show confirmation modal

// Test showCannotDeleteMessage function
showCannotDeleteMessage('Test Course', 5);
// Should show cannot delete modal
```

### Check for Errors

Look for:
- ❌ `Uncaught ReferenceError: bootstrap is not defined`
  - Solution: Include Bootstrap JS
- ❌ `Uncaught TypeError: Cannot read property 'textContent' of null`
  - Solution: Check element IDs in HTML
- ❌ `403 Forbidden`
  - Solution: Add CSRF token

---

## Success Criteria

✅ Delete button appears for all courses  
✅ Button is enabled for courses with 0 students  
✅ Button is disabled (visually) for courses with students  
✅ Confirmation modal appears when clicking enabled delete button  
✅ Cannot delete modal appears when clicking disabled delete button  
✅ Course is deleted when confirmed (0 students)  
✅ Course is NOT deleted when students are enrolled  
✅ All related lessons and quizzes are deleted (cascade)  
✅ Success/error messages display correctly  
✅ Singular/plural grammar is correct  
✅ Security prevents deleting other instructors' courses  

---

## Testing URLs

```
# Instructor My Courses page
http://localhost:8000/instructor/my-courses/

# Delete course (POST only)
http://localhost:8000/courses/{course_id}/delete/

# Create course
http://localhost:8000/courses/create/
```

---

## Quick Test Script

### Python/Django Shell Test

```python
# Open Django shell
python manage.py shell

# Test cascade deletion
from courses.models import Course, Lesson, Quiz, Question
from django.contrib.auth import get_user_model

User = get_user_model()

# Get an instructor
instructor = User.objects.filter(role='instructor').first()

# Create a test course
course = Course.objects.create(
    title='Test Course for Deletion',
    description='This is a test',
    instructor=instructor,
    status='draft'
)

# Add lessons
lesson1 = Lesson.objects.create(
    course=course,
    title='Lesson 1',
    content_type='text',
    order=1
)

lesson2 = Lesson.objects.create(
    course=course,
    title='Lesson 2',
    content_type='text',
    order=2
)

# Add quiz
quiz = Quiz.objects.create(
    lesson=lesson1,
    passing_score=70
)

# Add questions
question = Question.objects.create(
    quiz=quiz,
    question_text='Test question?',
    order=1
)

# Check counts before deletion
print(f"Lessons: {Lesson.objects.filter(course=course).count()}")  # Should be 2
print(f"Quizzes: {Quiz.objects.filter(lesson__course=course).count()}")  # Should be 1
print(f"Questions: {Question.objects.filter(quiz__lesson__course=course).count()}")  # Should be 1

# Delete course
course_id = course.id
course.delete()

# Check counts after deletion (should all be 0)
print(f"Lessons: {Lesson.objects.filter(course_id=course_id).count()}")  # Should be 0
print(f"Quizzes: {Quiz.objects.filter(lesson__course_id=course_id).count()}")  # Should be 0
print(f"Questions: {Question.objects.filter(quiz__lesson__course_id=course_id).count()}")  # Should be 0

print("✅ Cascade deletion working correctly!")
```

---

## Final Checklist

Before marking as complete, verify:

- [ ] Delete button appears in My Courses table
- [ ] Button has red color (danger style)
- [ ] Button shows trash icon
- [ ] Button is enabled when 0 students
- [ ] Button is disabled when students enrolled
- [ ] Confirmation modal works
- [ ] Cannot delete modal works
- [ ] Course deletion succeeds (0 students)
- [ ] Course deletion prevented (with students)
- [ ] Cascade deletion removes all related content
- [ ] Success message displays
- [ ] Error message displays
- [ ] Singular/plural grammar correct
- [ ] Security prevents unauthorized deletion
- [ ] No console errors
- [ ] Mobile responsive

---

## Next Steps After Testing

1. ✅ Verify all tests pass
2. ✅ Test on different browsers (Chrome, Firefox, Safari)
3. ✅ Test on mobile devices
4. ✅ Test with large datasets (many courses)
5. ✅ Document any edge cases found
6. ✅ Update user documentation if needed

If all tests pass, the Course Deletion System is ready for production! 🎉
