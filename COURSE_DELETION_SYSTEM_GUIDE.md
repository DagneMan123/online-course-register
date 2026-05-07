# Professional Course Deletion System - Implementation Guide

## Overview
This document explains the implementation of a professional course deletion system for instructors with validation logic, confirmation popups, and automatic cascade cleanup.

---

## Features Implemented

### ✅ 1. Delete Button with Visual Feedback
- **Red trash icon** in the course management table
- **Enabled state**: When course has 0 enrolled students
- **Disabled state**: When course has enrolled students (with visual indicator)

### ✅ 2. Smart Validation Logic
- **Check before delete**: System checks enrolled student count
- **If 0 students**: Allow deletion with confirmation popup
- **If > 0 students**: Prevent deletion and show error message

### ✅ 3. Confirmation Popup
- **Modal dialog** with "Are you sure?" message
- **Course name display** for clarity
- **Warning message** about permanent deletion
- **Cancel and Confirm buttons**

### ✅ 4. Error Prevention Modal
- **Cannot delete modal** when students are enrolled
- **Clear message**: "You cannot delete a course with active students"
- **Alternative suggestion**: "Please unpublish it instead"
- **Student count display**: Shows exact number of enrolled students

### ✅ 5. Cascade Cleanup
- **Automatic deletion** of all related content:
  - ✅ Lessons
  - ✅ Quizzes
  - ✅ Questions
  - ✅ Quiz Attempts
  - ✅ Student Answers
- **Database-level CASCADE** ensures data integrity

---

## Implementation Details

### Backend Logic (courses/views.py)

```python
@login_required(login_url='login')
@instructor_required
@csrf_protect
@require_http_methods(["POST"])
def delete_course(request, course_id):
    """Delete a course with professional validation logic"""
    course = get_object_or_404(Course, id=course_id, instructor=request.user)
    course_title = course.title
    
    # Check if course has any enrolled students
    from .models import Enrollment
    enrolled_students_count = Enrollment.objects.filter(course=course).count()
    
    if enrolled_students_count > 0:
        # Prevent deletion if students are enrolled
        messages.error(
            request, 
            f'You cannot delete a course with active students. '
            f'"{course_title}" has {enrolled_students_count} enrolled student{"s" if enrolled_students_count != 1 else ""}. '
            f'Please unpublish it instead to stop new enrollments.'
        )
        return redirect('instructor_my_courses')
    
    # If no students enrolled, proceed with deletion
    try:
        # Django's CASCADE will automatically delete related lessons, quizzes, etc.
        course.delete()
        messages.success(
            request, 
            f'Course "{course_title}" has been permanently deleted. '
            f'All related lessons and quizzes have been removed.'
        )
    except Exception as e:
        messages.error(request, f'Error deleting course: {str(e)}')
    
    return redirect('instructor_my_courses')
```

**Key Points:**
1. **Security**: Only course instructor can delete their own courses
2. **Validation**: Checks enrolled student count before deletion
3. **Error Handling**: Try-catch block for safe deletion
4. **User Feedback**: Clear success/error messages
5. **Redirect**: Returns to course management page

---

### Frontend UI (templates/accounts/instructor/my_courses.html)

#### Delete Button Logic

```html
{% if course.students.count == 0 %}
    <!-- Delete button enabled (no students enrolled) -->
    <button type="button" 
            class="btn btn-sm btn-danger" 
            onclick="confirmDelete('{{ course.id }}', '{{ course.title|escapejs }}')"
            title="Delete Course">
        <i class="bi bi-trash"></i> Delete
    </button>
{% else %}
    <!-- Delete button disabled (students enrolled) -->
    <button type="button" 
            class="btn btn-sm btn-danger delete-btn-disabled" 
            onclick="showCannotDeleteMessage('{{ course.title|escapejs }}', {{ course.students.count }})"
            title="Cannot delete - {{ course.students.count }} student{{ course.students.count|pluralize }} enrolled">
        <i class="bi bi-trash"></i> Delete
    </button>
{% endif %}
```

**Key Points:**
1. **Conditional rendering**: Different buttons based on student count
2. **Visual feedback**: Disabled button has different styling
3. **Tooltip**: Shows reason why deletion is disabled
4. **JavaScript functions**: Different handlers for enabled/disabled states

---

#### Confirmation Modal

```html
<div class="modal fade" id="deleteConfirmModal" tabindex="-1">
    <div class="modal-dialog">
        <div class="modal-content">
            <div class="modal-header bg-danger text-white">
                <h5 class="modal-title">
                    <i class="bi bi-exclamation-triangle"></i> Confirm Deletion
                </h5>
                <button type="button" class="btn-close btn-close-white" data-bs-dismiss="modal"></button>
            </div>
            <div class="modal-body">
                <p>Are you sure you want to permanently delete this course?</p>
                <div class="alert alert-warning">
                    <strong>Course:</strong> <span id="courseToDelete"></span>
                </div>
                <p class="text-danger">
                    <i class="bi bi-exclamation-circle"></i> 
                    <strong>Warning:</strong> This action cannot be undone. 
                    All lessons, quizzes, and related content will be permanently removed.
                </p>
            </div>
            <div class="modal-footer">
                <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">
                    <i class="bi bi-x-circle"></i> Cancel
                </button>
                <form id="deleteForm" method="POST">
                    {% csrf_token %}
                    <button type="submit" class="btn btn-danger">
                        <i class="bi bi-trash"></i> Yes, Delete Permanently
                    </button>
                </form>
            </div>
        </div>
    </div>
</div>
```

**Features:**
- ✅ Red header for danger indication
- ✅ Course name display
- ✅ Warning about permanent deletion
- ✅ Cancel and Confirm buttons
- ✅ CSRF protection

---

#### Cannot Delete Modal

```html
<div class="modal fade" id="cannotDeleteModal" tabindex="-1">
    <div class="modal-dialog">
        <div class="modal-content">
            <div class="modal-header bg-warning">
                <h5 class="modal-title">
                    <i class="bi bi-exclamation-triangle"></i> Cannot Delete Course
                </h5>
                <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
            </div>
            <div class="modal-body">
                <p>You cannot delete "<strong id="cannotDeleteCourseName"></strong>" 
                   because it has <strong id="studentCount"></strong> enrolled student<span id="studentPlural">s</span>.</p>
                <div class="alert alert-info">
                    <i class="bi bi-info-circle"></i> 
                    <strong>Alternative:</strong> Please unpublish or hide the course instead 
                    to stop new enrollments while preserving existing student data.
                </div>
            </div>
            <div class="modal-footer">
                <button type="button" class="btn btn-primary" data-bs-dismiss="modal">
                    <i class="bi bi-check-circle"></i> Understood
                </button>
            </div>
        </div>
    </div>
</div>
```

**Features:**
- ✅ Warning header (yellow)
- ✅ Course name and student count display
- ✅ Alternative suggestion (unpublish)
- ✅ Informative message
- ✅ Single "Understood" button

---

#### JavaScript Functions

```javascript
function confirmDelete(courseId, courseTitle) {
    // Set course title in modal
    document.getElementById('courseToDelete').textContent = courseTitle;
    
    // Set form action URL
    const deleteForm = document.getElementById('deleteForm');
    deleteForm.action = `/courses/${courseId}/delete/`;
    
    // Show modal
    const modal = new bootstrap.Modal(document.getElementById('deleteConfirmModal'));
    modal.show();
}

function showCannotDeleteMessage(courseTitle, studentCount) {
    // Set course name and student count
    document.getElementById('cannotDeleteCourseName').textContent = courseTitle;
    document.getElementById('studentCount').textContent = studentCount;
    
    // Handle plural
    if (studentCount === 1) {
        document.getElementById('studentPlural').textContent = '';
    } else {
        document.getElementById('studentPlural').textContent = 's';
    }
    
    // Show modal
    const modal = new bootstrap.Modal(document.getElementById('cannotDeleteModal'));
    modal.show();
}
```

**Key Points:**
1. **Dynamic content**: Course name and student count injected into modals
2. **Plural handling**: Correct grammar for "student" vs "students"
3. **Form action**: Delete URL set dynamically based on course ID
4. **Bootstrap modals**: Uses Bootstrap 5 modal API

---

## Database CASCADE Configuration

### Course → Lesson Relationship

```python
class Lesson(models.Model):
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,  # ← Automatic deletion
        related_name='lessons',
        help_text='Parent course'
    )
```

**Effect:** When a course is deleted, all its lessons are automatically deleted.

---

### Lesson → Quiz Relationship

```python
class Quiz(models.Model):
    lesson = models.OneToOneField(
        Lesson,
        on_delete=models.CASCADE,  # ← Automatic deletion
        related_name='quiz',
        help_text='Associated lesson',
        null=True,
        blank=True
    )
    
    course = models.ForeignKey(
        'Course',
        on_delete=models.CASCADE,  # ← Automatic deletion
        related_name='quizzes',
        help_text='Associated course',
        null=True,
        blank=True
    )
```

**Effect:** When a lesson or course is deleted, all associated quizzes are automatically deleted.

---

### Quiz → Question Relationship

```python
class Question(models.Model):
    quiz = models.ForeignKey(
        Quiz,
        on_delete=models.CASCADE,  # ← Automatic deletion
        related_name='questions',
        help_text='Parent quiz'
    )
```

**Effect:** When a quiz is deleted, all its questions are automatically deleted.

---

### Question → QuestionOption Relationship

```python
class QuestionOption(models.Model):
    question = models.ForeignKey(
        Question,
        on_delete=models.CASCADE,  # ← Automatic deletion
        related_name='options',
        help_text='Parent question'
    )
```

**Effect:** When a question is deleted, all its options are automatically deleted.

---

### Quiz → QuizAttempt Relationship

```python
class QuizAttempt(models.Model):
    quiz = models.ForeignKey(
        Quiz,
        on_delete=models.CASCADE,  # ← Automatic deletion
        related_name='attempts',
        help_text='Quiz'
    )
```

**Effect:** When a quiz is deleted, all student attempts are automatically deleted.

---

### QuizAttempt → StudentAnswer Relationship

```python
class StudentAnswer(models.Model):
    attempt = models.ForeignKey(
        QuizAttempt,
        on_delete=models.CASCADE,  # ← Automatic deletion
        related_name='answers',
        help_text='Quiz attempt'
    )
```

**Effect:** When a quiz attempt is deleted, all student answers are automatically deleted.

---

## Cascade Deletion Flow

```
Course (Deleted)
  ↓
  ├─ Lesson 1 (Auto-deleted)
  │   ├─ Quiz 1 (Auto-deleted)
  │   │   ├─ Question 1 (Auto-deleted)
  │   │   │   ├─ Option A (Auto-deleted)
  │   │   │   ├─ Option B (Auto-deleted)
  │   │   │   └─ Option C (Auto-deleted)
  │   │   ├─ Question 2 (Auto-deleted)
  │   │   │   └─ Options... (Auto-deleted)
  │   │   ├─ QuizAttempt 1 (Auto-deleted)
  │   │   │   ├─ StudentAnswer 1 (Auto-deleted)
  │   │   │   └─ StudentAnswer 2 (Auto-deleted)
  │   │   └─ QuizAttempt 2 (Auto-deleted)
  │   │       └─ StudentAnswers... (Auto-deleted)
  │   └─ LessonProgress records (Auto-deleted)
  │
  ├─ Lesson 2 (Auto-deleted)
  │   └─ Related content... (Auto-deleted)
  │
  ├─ Enrollment records (Auto-deleted)
  ├─ Certificate records (Auto-deleted)
  ├─ Review records (Auto-deleted)
  └─ Wishlist records (Auto-deleted)
```

**Total Cleanup:** Everything related to the course is removed in a single operation.

---

## User Experience Flow

### Scenario 1: Course with 0 Students (Deletion Allowed)

1. **Instructor clicks Delete button** (red, enabled)
2. **Confirmation modal appears**
   - Shows course name
   - Warns about permanent deletion
   - Shows "Cancel" and "Yes, Delete Permanently" buttons
3. **Instructor clicks "Yes, Delete Permanently"**
4. **Backend validates** (0 students check passes)
5. **Course is deleted** (CASCADE removes all related content)
6. **Success message displayed**: "Course has been permanently deleted. All related lessons and quizzes have been removed."
7. **Page redirects** to course management

---

### Scenario 2: Course with Students (Deletion Prevented)

1. **Instructor clicks Delete button** (red, but disabled styling)
2. **Cannot delete modal appears**
   - Shows course name
   - Shows student count (e.g., "5 enrolled students")
   - Suggests alternative: "Please unpublish it instead"
3. **Instructor clicks "Understood"**
4. **Modal closes**, no deletion occurs
5. **Course remains intact**

---

### Scenario 3: Instructor Tries to Delete via Direct URL

1. **Instructor sends POST request** to `/courses/{id}/delete/`
2. **Backend checks student count**
3. **If students enrolled**: Error message displayed, redirect to course management
4. **If no students**: Course deleted successfully

**Security:** Backend validation prevents deletion even if frontend is bypassed.

---

## Error Messages

### Success Message
```
Course "{course_title}" has been permanently deleted. 
All related lessons and quizzes have been removed.
```

### Error Message (Students Enrolled)
```
You cannot delete a course with active students. 
"{course_title}" has {count} enrolled student(s). 
Please unpublish it instead to stop new enrollments.
```

### Error Message (Exception)
```
Error deleting course: {error_details}
```

---

## Security Considerations

### 1. **Authorization**
```python
@login_required(login_url='login')
@instructor_required
```
- Only logged-in instructors can access
- Only course owner can delete their own courses

### 2. **CSRF Protection**
```python
@csrf_protect
```
- Prevents cross-site request forgery attacks
- CSRF token required in form submission

### 3. **HTTP Method Restriction**
```python
@require_http_methods(["POST"])
```
- Only POST requests allowed
- Prevents accidental deletion via GET requests

### 4. **Ownership Verification**
```python
course = get_object_or_404(Course, id=course_id, instructor=request.user)
```
- Ensures instructor owns the course
- Returns 404 if course doesn't exist or belongs to another instructor

---

## Testing Scenarios

### Test 1: Delete Course with 0 Students
**Steps:**
1. Create a course with no enrollments
2. Navigate to "My Courses"
3. Click Delete button
4. Confirm deletion in modal
5. Verify course is deleted
6. Verify all lessons and quizzes are deleted

**Expected Result:** ✅ Course and all related content deleted successfully

---

### Test 2: Attempt to Delete Course with Students
**Steps:**
1. Create a course with 1+ enrollments
2. Navigate to "My Courses"
3. Click Delete button (should be disabled)
4. Verify "Cannot Delete" modal appears
5. Verify error message shows student count
6. Click "Understood"
7. Verify course still exists

**Expected Result:** ✅ Deletion prevented, course remains intact

---

### Test 3: Delete Button Visual States
**Steps:**
1. View course list with mixed enrollment counts
2. Verify courses with 0 students have enabled delete button
3. Verify courses with students have disabled delete button
4. Hover over disabled button to see tooltip

**Expected Result:** ✅ Visual feedback matches enrollment status

---

### Test 4: Cascade Deletion Verification
**Steps:**
1. Create a course with:
   - 3 lessons
   - 2 quizzes (one per lesson)
   - 5 questions per quiz
   - 3 quiz attempts
2. Delete the course
3. Verify in database:
   - Course deleted
   - All 3 lessons deleted
   - All 2 quizzes deleted
   - All 10 questions deleted
   - All quiz attempts deleted

**Expected Result:** ✅ All related records removed

---

### Test 5: Security - Delete Another Instructor's Course
**Steps:**
1. Login as Instructor A
2. Try to delete Instructor B's course via direct URL
3. Verify 404 error or permission denied

**Expected Result:** ✅ Deletion prevented, security maintained

---

## Alternative Actions for Courses with Students

### Option 1: Unpublish Course
```python
course.status = 'draft'
course.save()
```
**Effect:** Course hidden from public, no new enrollments, existing students retain access

### Option 2: Archive Course
```python
course.status = 'archived'
course.save()
```
**Effect:** Course marked as archived, can be restored later

### Option 3: Hide Course (Admin Action)
```python
course.status = 'hidden'
course.save()
```
**Effect:** Course hidden by admin, instructor can request review

---

## File Locations

- **Backend View**: `courses/views.py` → `delete_course()` (line ~513)
- **Frontend Template**: `templates/accounts/instructor/my_courses.html`
- **URL Configuration**: `courses/urls.py` → `path('<int:course_id>/delete/', ...)`
- **Models**: `courses/models.py` → `Course`, `Lesson`, `Quiz`, etc.

---

## Related Documentation

- `COURSE_MANAGEMENT_GUIDE.md` - Course creation and editing
- `QUIZ_CERTIFICATE_SYSTEM_GUIDE.md` - Quiz and certificate system
- `INSTRUCTOR_DASHBOARD_GUIDE.md` - Instructor dashboard features

---

## Summary

The Professional Course Deletion System provides:

✅ **Smart Validation** - Prevents deletion of courses with enrolled students  
✅ **User-Friendly UI** - Clear visual feedback and confirmation dialogs  
✅ **Cascade Cleanup** - Automatic removal of all related content  
✅ **Security** - Authorization and CSRF protection  
✅ **Error Prevention** - Multiple layers of validation  
✅ **Alternative Suggestions** - Guides instructors to unpublish instead  

This implementation ensures data integrity while providing a professional user experience for course management.
