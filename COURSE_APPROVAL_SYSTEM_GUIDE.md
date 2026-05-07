# Professional Course Approval System - Implementation Guide

## Overview
A complete course approval workflow where instructors submit courses for review, admins approve/reject them, and only published courses are visible to students.

## Features Implemented

### 1. **Updated Course Model**
- ✅ Status field updated with new choices:
  - `draft` - Initial state when course is created
  - `pending` - Submitted for admin approval
  - `published` - Approved and visible to students
  - `rejected` - Rejected with reason
  - `archived` - Archived courses

- ✅ New fields added:
  - `rejection_reason` - Text field for admin to explain rejection
  - `reviewed_by` - Foreign key to admin who reviewed
  - `reviewed_at` - Timestamp of review

### 2. **Admin Course Approval Page**
**URL:** `/admin/course-approvals/`

**Features:**
- Lists only courses with `status='pending'`
- Shows course details: title, instructor, category, price, submission date
- Statistics cards: Pending, Published, Rejected counts
- Two action buttons per course:
  - **Approve** - Sets status to `published`, notifies instructor
  - **Reject** - Opens modal to enter rejection reason, notifies instructor
- Preview button to view course before approving
- Pagination for large lists

**Template:** `templates/accounts/admin/course_approvals.html`

### 3. **Instructor Dashboard Updates**
**Enhanced Status Display:**
- ✅ **Draft** - Gray badge with file icon
- ✅ **Pending Approval** - Yellow badge with clock icon + "Waiting for admin review" text
- ✅ **Rejected** - Red badge with X icon + "View Reason" button
- ✅ **Published** - Green badge with check icon

**Rejection Reason Modal:**
- Shows detailed rejection feedback from admin
- Displays reviewer name and review date
- "Edit Course" button to fix issues
- Helpful "Next Steps" guidance

**Submit for Approval Button:**
- Visible only for `draft` and `rejected` courses
- Green button with send icon
- Validates course has at least one lesson
- Changes status to `pending`

### 4. **Instructor Notifications**
When admin approves a course:
```
Title: "Course Approved!"
Message: "Your course '[Course Title]' has been approved and is now published."
Type: course_approved
```

When admin rejects a course:
```
Title: "Course Rejected"
Message: "Your course '[Course Title]' has been rejected. Reason: [Admin's reason]"
Type: course_rejected
```

### 5. **Visibility Guards**
**Student Views Protected:**
- ✅ `student_dashboard` - Filters `Course.objects.filter(status='published')`
- ✅ `student_course_catalog` - Filters `Course.objects.filter(status='published')`
- ✅ Course detail pages - Only published courses accessible

**Result:** Students can ONLY see published courses. Draft, pending, and rejected courses are hidden.

### 6. **Course Creation Flow**
**Old Flow:**
1. Instructor creates course → Status = `published` (immediate)
2. Course visible to students immediately

**New Flow:**
1. Instructor creates course → Status = `draft`
2. Instructor adds lessons and content
3. Instructor clicks "Submit for Approval" → Status = `pending`
4. Admin reviews course
5. Admin approves → Status = `published` (now visible to students)
   OR
   Admin rejects → Status = `rejected` (instructor can fix and resubmit)

## Database Migration

**File:** `courses/migrations/0014_course_approval_system.py`

**Changes:**
- Updates `status` field choices
- Adds `rejection_reason` TextField
- Adds `reviewed_by` ForeignKey
- Adds `reviewed_at` DateTimeField

**To Apply:**
```bash
python manage.py migrate courses
```

## URL Routes Added

### Admin Routes
```python
path('admin/course-approvals/', views.admin_course_approvals, name='admin_course_approvals')
path('admin/course/<int:course_id>/approve/', views.approve_course, name='approve_course')
path('admin/course/<int:course_id>/reject/', views.reject_course, name='reject_course')
```

### Instructor Routes
```python
path('<int:course_id>/submit-for-approval/', submit_course_for_approval, name='submit_course_for_approval')
```

## Views Added

### 1. `admin_course_approvals(request)`
**Location:** `accounts/views.py`
- Lists pending courses
- Shows statistics
- Pagination support

### 2. `approve_course(request, course_id)`
**Location:** `accounts/views.py`
- POST only
- Sets status to `published`
- Records reviewer and timestamp
- Creates instructor notification
- Logs action in audit log

### 3. `reject_course(request, course_id)`
**Location:** `accounts/views.py`
- POST only
- Requires rejection reason
- Sets status to `rejected`
- Records reviewer and timestamp
- Creates instructor notification
- Logs action in audit log

### 4. `submit_course_for_approval(request, course_id)`
**Location:** `courses/submit_for_approval_view.py`
- GET request
- Validates course has lessons
- Changes status from `draft`/`rejected` to `pending`
- Clears previous rejection reason

## Admin Sidebar Navigation

Added new link in `templates/base.html`:
```html
<a href="{% url 'admin_course_approvals' %}" class="sidebar-nav-link">
    <i class="bi bi-check-square"></i>
    <span>Course Approvals</span>
</a>
```

## Testing Checklist

### As Instructor:
1. ✅ Create a new course → Should be `draft` status
2. ✅ Add at least one lesson
3. ✅ Click "Submit for Approval" → Status changes to `pending`
4. ✅ Check dashboard → Should show "Pending Approval" badge
5. ✅ Course should NOT be visible to students

### As Admin:
1. ✅ Go to `/admin/course-approvals/`
2. ✅ See pending course in list
3. ✅ Click "Preview" to view course
4. ✅ Click "Approve" → Course status changes to `published`
5. ✅ Verify instructor receives notification

### As Admin (Rejection):
1. ✅ Click "Reject" button
2. ✅ Enter rejection reason (e.g., "Poor video quality")
3. ✅ Submit → Course status changes to `rejected`
4. ✅ Verify instructor receives notification with reason

### As Instructor (After Rejection):
1. ✅ Check dashboard → Should show "Rejected" badge
2. ✅ Click "View Reason" → Modal shows rejection details
3. ✅ Click "Edit Course" → Fix issues
4. ✅ Click "Submit for Approval" again → Status changes to `pending`

### As Student:
1. ✅ Go to course catalog
2. ✅ Should ONLY see `published` courses
3. ✅ Should NOT see draft, pending, or rejected courses

## Security Considerations

1. **Authorization:**
   - Only admins can approve/reject courses
   - Only course owner can submit for approval
   - Students cannot access non-published courses

2. **Validation:**
   - Course must have at least one lesson before submission
   - Rejection requires a reason
   - Only draft/rejected courses can be submitted

3. **Audit Trail:**
   - All approvals/rejections logged in audit log
   - Reviewer and timestamp recorded
   - Rejection reasons preserved

## Future Enhancements

1. **Email Notifications:**
   - Send email when course is approved/rejected
   - Reminder emails for pending courses

2. **Bulk Actions:**
   - Approve multiple courses at once
   - Bulk rejection with same reason

3. **Review Comments:**
   - Allow admins to add private notes
   - Track revision history

4. **Auto-Approval:**
   - Trusted instructors bypass approval
   - Auto-approve after X successful courses

5. **Review Checklist:**
   - Quality checklist for admins
   - Minimum requirements validation

## Troubleshooting

### Issue: "Course not showing in pending list"
**Solution:** Check course status is exactly `'pending'` (not `'pending_review'`)

### Issue: "Submit button not showing"
**Solution:** Verify course status is `'draft'` or `'rejected'`

### Issue: "Students can see draft courses"
**Solution:** Check all course queries filter by `status='published'`

### Issue: "Migration fails"
**Solution:** 
```bash
python manage.py makemigrations courses
python manage.py migrate courses
```

## Code Locations

- **Models:** `courses/models.py` (Course model)
- **Migration:** `courses/migrations/0014_course_approval_system.py`
- **Admin Views:** `accounts/views.py` (lines 3093-3250)
- **Instructor View:** `courses/submit_for_approval_view.py`
- **Admin Template:** `templates/accounts/admin/course_approvals.html`
- **Instructor Template:** `templates/accounts/instructor_dashboard.html`
- **URLs:** `accounts/urls.py` and `courses/urls.py`
- **Sidebar:** `templates/base.html`

## Summary

The Professional Course Approval System ensures quality control by requiring admin approval before courses go live. Instructors receive clear feedback on rejections, and students only see approved content. The system includes proper notifications, audit logging, and a user-friendly interface for all roles.
