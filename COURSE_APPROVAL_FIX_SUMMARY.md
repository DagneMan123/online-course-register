# Course Approval Workflow - Fix Summary

## Problem
Instructors couldn't submit courses for admin approval. Courses stayed in 'Draft' status and didn't appear on the Admin Approval page.

## Solution Implemented

### 1. Added "Submit for Review" Button
**Location**: Manage Curriculum page (`/courses/<course_id>/curriculum/`)

**Features**:
- Button appears in the sidebar for Draft and Rejected courses
- Disabled if course has no lessons (with helpful message)
- Shows confirmation dialog before submission
- Changes course status from 'draft' → 'pending'

**Visual Feedback**:
- Draft courses: Gray badge "Draft" + enabled button
- Rejected courses: Red badge "Rejected" + rejection reason alert + enabled button
- Pending courses: Yellow badge "Under Review" + no button (can't resubmit while pending)
- Published courses: Green badge "Published" + no button

### 2. Updated Instructor Dashboard Status Display
**Location**: Instructor Dashboard (`/instructor/dashboard/`)

**Status Badges**:
- **Draft**: Gray badge + "Not submitted yet" text
- **Pending**: Yellow badge "Under Review" + "Waiting for admin approval" text
- **Published**: Green badge
- **Rejected**: Red badge + "View Reason" button

**Actions**:
- Draft/Rejected courses show "Submit" button (send icon) in actions column
- Pending courses don't show submit button (already submitted)

### 3. Enhanced Submit for Approval Logic
**File**: `courses/submit_for_approval_view.py`

**Improvements**:
- Added `@require_http_methods(["POST"])` for security
- Added `@instructor_required` decorator
- Clears previous review data (reviewed_by, reviewed_at) on resubmission
- Creates notifications for all admins when course is submitted
- Better error messages with ✓ success icon

**Validation**:
- Only allows submission if status is 'draft' or 'rejected'
- Requires at least 1 lesson
- Prevents duplicate submissions

### 4. Admin Visibility Confirmed
**Location**: Admin Course Approvals page (`/admin/course-approvals/`)

**Functionality**:
- Correctly filters courses where `status == 'pending'`
- Shows course details, instructor, lessons count
- Approve/Reject buttons with proper status transitions
- Notifications sent to instructors on approval/rejection

## Files Modified

1. **templates/courses/manage_curriculum.html**
   - Added dynamic status badge display
   - Added "Submit for Review" button with validation
   - Added rejection reason alert box
   - Button disabled if no lessons exist

2. **templates/accounts/instructor_dashboard.html**
   - Changed "Pending Approval" to "Under Review" (Yellow badge)
   - Added "Not submitted yet" text for draft courses
   - Improved status column layout

3. **courses/submit_for_approval_view.py**
   - Added POST-only restriction
   - Added instructor_required decorator
   - Clear previous review data on resubmission
   - Create admin notifications
   - Enhanced error handling

## Testing Instructions

### Test 1: Submit Draft Course
1. Login as instructor
2. Create a new course (will be Draft)
3. Go to "Manage Curriculum"
4. Try clicking "Submit for Review" → Should show error "Add lessons first"
5. Add at least 1 lesson
6. Click "Submit for Review" → Confirm dialog
7. ✓ Course status should change to "Under Review" (Yellow badge)
8. ✓ Button should disappear (can't resubmit while pending)

### Test 2: Admin Approval Page
1. Login as admin
2. Go to Admin Portal → Course Approvals
3. ✓ Should see the course submitted in Test 1
4. ✓ Course should show status "Pending"
5. Click "Approve" → Course becomes Published
6. ✓ Instructor receives notification

### Test 3: Rejection and Resubmission
1. Admin rejects a course with reason
2. Instructor sees "Rejected" badge (Red)
3. Click "View Reason" → See admin feedback
4. Edit course to fix issues
5. Go to "Manage Curriculum"
6. ✓ "Submit for Review" button should be visible again
7. Click button → Course returns to "Under Review"
8. ✓ Previous rejection reason cleared

### Test 4: Edge Cases
1. Try to submit already pending course → Should fail
2. Try to submit published course → Should fail
3. Try to submit without lessons → Should fail with helpful message
4. Resubmit rejected course → Should work and clear old review data

## Visual Changes

### Before
- No way to submit draft courses for approval
- Courses stayed in draft forever
- Admin page showed no pending courses

### After
- Clear "Submit for Review" button on Manage Curriculum page
- Status badges with color coding:
  - Draft = Gray
  - Under Review = Yellow
  - Published = Green
  - Rejected = Red
- Helpful messages and validation
- Admin page shows all pending courses

## Database Changes
No new migrations required. Uses existing fields:
- `status` (already has 'pending' choice)
- `rejection_reason` (already exists)
- `reviewed_by` (already exists)
- `reviewed_at` (already exists)

## Next Steps for User

1. **Test the workflow**:
   - Create a test course as instructor
   - Add lessons
   - Submit for review
   - Login as admin and approve/reject

2. **Check notifications**:
   - Verify instructors receive approval/rejection notifications
   - Verify admins receive submission notifications

3. **Verify UI**:
   - Check badge colors match the design
   - Confirm buttons appear/disappear correctly
   - Test rejection reason display

## Troubleshooting

**Issue**: Button not appearing
- Check course status is 'draft' or 'rejected'
- Clear browser cache
- Verify template changes applied

**Issue**: Course not on admin page
- Check course status is exactly 'pending'
- Verify admin view filters correctly
- Check database: `SELECT status FROM courses_course WHERE id=X;`

**Issue**: Error on submission
- Check course has at least 1 lesson
- Verify user is instructor of the course
- Check server logs for detailed error

## Success Criteria ✓

- [x] "Submit for Review" button added to Manage Curriculum page
- [x] Button changes course status from 'draft' to 'pending'
- [x] Admin Approval page shows courses with status='pending'
- [x] Instructor dashboard shows "Under Review" badge (Yellow) for pending courses
- [x] Button disabled if no lessons exist
- [x] Rejection reason displayed for rejected courses
- [x] Resubmission works for rejected courses
- [x] Notifications sent to admins on submission
- [x] Previous review data cleared on resubmission

## Documentation Created

1. **COURSE_APPROVAL_WORKFLOW_GUIDE.md** - Complete workflow documentation
2. **COURSE_APPROVAL_FIX_SUMMARY.md** - This file (implementation summary)

Both files provide comprehensive guidance for understanding and testing the course approval system.
