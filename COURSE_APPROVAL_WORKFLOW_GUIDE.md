# Course Approval Workflow - Complete Guide

## Overview
This guide explains the complete course approval workflow from course creation to publication.

## Workflow States

### 1. **Draft** (Initial State)
- **Badge Color**: Gray/Secondary
- **When**: Course is first created
- **Instructor Actions**:
  - Add/edit lessons
  - Build curriculum
  - Cannot be seen by students
  - Can submit for review when ready
- **Visibility**: Only visible to instructor and admin

### 2. **Pending Approval** (Under Review)
- **Badge Color**: Yellow/Warning
- **Badge Text**: "Under Review"
- **When**: Instructor clicks "Submit for Review"
- **Instructor Actions**:
  - Cannot edit course while under review
  - Wait for admin decision
  - Receive notification when reviewed
- **Admin Actions**:
  - Review course content
  - Approve or reject with reason
- **Visibility**: Only visible to instructor and admin

### 3. **Published** (Approved)
- **Badge Color**: Green/Success
- **When**: Admin approves the course
- **Instructor Actions**:
  - Can edit course
  - Can view analytics
  - Receives notification of approval
- **Visibility**: Visible to all students

### 4. **Rejected**
- **Badge Color**: Red/Danger
- **When**: Admin rejects the course
- **Instructor Actions**:
  - View rejection reason
  - Edit course to address issues
  - Resubmit for approval
- **Visibility**: Only visible to instructor and admin

## Step-by-Step Workflow

### For Instructors

#### Step 1: Create Course
1. Navigate to Instructor Dashboard
2. Click "Create Course" button
3. Fill in course details (title, description, category, price)
4. Course is created with status = **Draft**

#### Step 2: Build Curriculum
1. Click "Manage Curriculum" on the course
2. Add lessons (video, text, or PDF)
3. Optionally generate AI quizzes
4. Course remains in **Draft** status

#### Step 3: Submit for Review
1. On the "Manage Curriculum" page, find the sidebar
2. Look for the "Submit for Review" button
3. **Requirements**:
   - Must have at least 1 lesson
   - Button is disabled if no lessons exist
4. Click "Submit for Review"
5. Confirm the submission
6. Course status changes to **Pending** (Under Review)
7. Admin receives notification

#### Step 4: Wait for Review
- Course badge shows "Under Review" (Yellow)
- Cannot edit course while pending
- Check notifications for admin decision

#### Step 5A: If Approved
- Receive notification: "Course Approved!"
- Course status changes to **Published**
- Course is now visible to students
- Badge shows "Published" (Green)

#### Step 5B: If Rejected
- Receive notification with rejection reason
- Course status changes to **Rejected**
- Badge shows "Rejected" (Red)
- Click "View Reason" to see admin feedback
- Edit course to address issues
- Resubmit for approval (returns to Step 3)

### For Admins

#### Step 1: View Pending Courses
1. Navigate to Admin Portal
2. Click "Course Approvals" in sidebar
3. See list of all courses with status = **Pending**

#### Step 2: Review Course
1. Click on course title to view details
2. Review:
   - Course content
   - Lesson quality
   - Compliance with platform policies
   - Instructor credentials

#### Step 3A: Approve Course
1. Click "Approve" button
2. Course status changes to **Published**
3. Instructor receives notification
4. Course becomes visible to students

#### Step 3B: Reject Course
1. Click "Reject" button
2. Enter rejection reason (required)
3. Course status changes to **Rejected**
4. Instructor receives notification with reason
5. Instructor can address issues and resubmit

## UI Components

### Manage Curriculum Page (Instructor)
**Location**: `/courses/<course_id>/curriculum/`

**Sidebar - Course Status Section**:
```
┌─────────────────────────────────┐
│ Curriculum Summary              │
├─────────────────────────────────┤
│ Total Lessons: 5                │
│ Total Duration: 120 min         │
│                                 │
│ Course Status:                  │
│ [Draft] or [Under Review]      │
│                                 │
│ [Submit for Review Button]     │
│ (Only shown for Draft/Rejected) │
│                                 │
│ Rejection Reason (if rejected): │
│ [Alert box with reason]         │
└─────────────────────────────────┘
```

### Instructor Dashboard
**Location**: `/instructor/dashboard/`

**Course Table - Status Column**:
- **Draft**: Gray badge + "Not submitted yet"
- **Pending**: Yellow badge + "Waiting for admin approval"
- **Published**: Green badge
- **Rejected**: Red badge + "View Reason" button

**Actions Column**:
- Draft/Rejected courses show "Submit" button (send icon)
- All courses show Edit, Manage, Delete buttons

### Admin Course Approvals Page
**Location**: `/admin/course-approvals/`

**Features**:
- Lists only courses with status = 'pending'
- Shows course details, instructor, submission date
- Approve button (green)
- Reject button (red) with reason modal
- Statistics: Total Pending, Published, Rejected

## Database Schema

### Course Model Fields
```python
status = models.CharField(
    max_length=20,
    choices=[
        ('draft', 'Draft'),
        ('pending', 'Pending Approval'),
        ('published', 'Published'),
        ('rejected', 'Rejected'),
        ('archived', 'Archived'),
    ],
    default='draft'
)
rejection_reason = models.TextField(blank=True, null=True)
reviewed_by = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True)
reviewed_at = models.DateTimeField(null=True, blank=True)
```

## API Endpoints

### Submit for Approval
- **URL**: `/courses/<course_id>/submit-for-approval/`
- **Method**: POST
- **Auth**: Instructor only
- **Validation**:
  - Course must be draft or rejected
  - Must have at least 1 lesson
- **Action**: Changes status to 'pending'

### Approve Course
- **URL**: `/admin/course/<course_id>/approve/`
- **Method**: POST
- **Auth**: Admin only
- **Validation**: Course must be pending
- **Action**: Changes status to 'published'

### Reject Course
- **URL**: `/admin/course/<course_id>/reject/`
- **Method**: POST
- **Auth**: Admin only
- **Validation**: 
  - Course must be pending
  - Rejection reason required
- **Action**: Changes status to 'rejected'

## Notifications

### Instructor Notifications
1. **Course Approved**:
   - Type: `course_approved`
   - Title: "Course Approved!"
   - Message: "Your course '[Title]' has been approved and is now published."

2. **Course Rejected**:
   - Type: `course_rejected`
   - Title: "Course Rejected"
   - Message: "Your course '[Title]' has been rejected. Reason: [reason]"

### Admin Notifications
1. **Course Submitted**:
   - Type: `course_submitted`
   - Title: "New Course Submitted for Review"
   - Message: "Instructor [Name] has submitted '[Title]' for approval."

## Testing Checklist

### Instructor Flow
- [ ] Create new course (should be Draft)
- [ ] Try to submit without lessons (should fail)
- [ ] Add at least 1 lesson
- [ ] Submit for review (should change to Pending)
- [ ] Verify "Under Review" badge appears
- [ ] Check notification received after admin action

### Admin Flow
- [ ] View pending courses page
- [ ] Verify only pending courses appear
- [ ] Approve a course
- [ ] Verify instructor receives notification
- [ ] Verify course is now published
- [ ] Reject a course with reason
- [ ] Verify instructor receives rejection notification

### Edge Cases
- [ ] Try to submit already pending course (should fail)
- [ ] Try to submit published course (should fail)
- [ ] Try to approve non-pending course (should fail)
- [ ] Try to reject without reason (should fail)
- [ ] Resubmit rejected course (should work)

## Troubleshooting

### Issue: "Submit for Review" button not appearing
**Solution**: Check that:
1. Course status is 'draft' or 'rejected'
2. Template is using updated manage_curriculum.html
3. URL pattern for submit_course_for_approval exists

### Issue: Course not appearing on admin approval page
**Solution**: Check that:
1. Course status is exactly 'pending' (not 'draft')
2. Admin view filters by status='pending'
3. Database migration applied correctly

### Issue: Badge shows wrong color
**Solution**: Check that:
1. Template uses correct badge classes
2. Status field matches exactly ('pending', not 'Pending')
3. Browser cache cleared

## Files Modified

1. **templates/courses/manage_curriculum.html**
   - Added "Submit for Review" button
   - Added status badge display
   - Added rejection reason alert

2. **templates/accounts/instructor_dashboard.html**
   - Updated status badge to show "Under Review" for pending
   - Added "Not submitted yet" text for draft

3. **courses/submit_for_approval_view.py**
   - Added @require_http_methods(["POST"])
   - Added @instructor_required decorator
   - Clear reviewed_by and reviewed_at on resubmission
   - Create admin notifications

4. **accounts/views.py**
   - admin_course_approvals: Filters by status='pending'
   - approve_course: Sets status to 'published'
   - reject_course: Sets status to 'rejected'

## Summary

The course approval workflow ensures quality control by requiring admin review before courses are published to students. The workflow is:

**Draft → Submit → Pending → Approve/Reject → Published/Rejected**

Instructors can resubmit rejected courses after addressing admin feedback, creating a continuous improvement loop.
