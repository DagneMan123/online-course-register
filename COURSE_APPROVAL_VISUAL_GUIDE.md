# Course Approval System - Visual Guide

## Workflow Diagram

```
┌─────────────────────────────────────────────────────────────────────┐
│                     COURSE APPROVAL WORKFLOW                        │
└─────────────────────────────────────────────────────────────────────┘

INSTRUCTOR CREATES COURSE
         │
         ▼
    ┌─────────┐
    │  DRAFT  │ ◄──────────────────────────┐
    │  (Gray) │                            │
    └────┬────┘                            │
         │                                 │
         │ Instructor adds lessons         │
         │                                 │
         ▼                                 │
    ┌─────────────────────┐               │
    │ Manage Curriculum   │               │
    │ Page                │               │
    │                     │               │
    │ [Submit for Review] │               │
    │      Button         │               │
    └──────────┬──────────┘               │
               │                           │
               │ Click Submit              │
               │                           │
               ▼                           │
    ┌──────────────────┐                  │
    │  PENDING         │                  │
    │  (Yellow)        │                  │
    │  "Under Review"  │                  │
    └────┬─────────────┘                  │
         │                                 │
         │ Admin reviews                   │
         │                                 │
    ┌────┴────────┐                       │
    │             │                       │
    ▼             ▼                       │
┌─────────┐  ┌──────────┐                │
│APPROVED │  │ REJECTED │                │
│ (Green) │  │  (Red)   │                │
└─────────┘  └────┬─────┘                │
                  │                       │
                  │ Instructor fixes      │
                  │ issues                │
                  │                       │
                  └───────────────────────┘
                  Resubmit for approval
```

## UI Components

### 1. Manage Curriculum Page - Sidebar

```
┌────────────────────────────────────────┐
│  📊 Curriculum Summary                 │
├────────────────────────────────────────┤
│                                        │
│  Total Lessons: 5                      │
│  Total Duration: 120 min               │
│                                        │
│  Course Status:                        │
│  ┌──────────────────────────────────┐ │
│  │ 📄 Draft                         │ │  ← Gray badge
│  └──────────────────────────────────┘ │
│                                        │
│  ┌──────────────────────────────────┐ │
│  │ ✉️  Submit for Review            │ │  ← Green button
│  └──────────────────────────────────┘ │
│                                        │
│  ℹ️  Course will be reviewed by admin  │
│                                        │
├────────────────────────────────────────┤
│  🎯 AI Quiz Generator                  │
│  ...                                   │
└────────────────────────────────────────┘
```

**When course has NO lessons:**
```
┌────────────────────────────────────────┐
│  Course Status:                        │
│  ┌──────────────────────────────────┐ │
│  │ 📄 Draft                         │ │
│  └──────────────────────────────────┘ │
│                                        │
│  ┌──────────────────────────────────┐ │
│  │ ✉️  Submit for Review  [DISABLED]│ │  ← Disabled button
│  └──────────────────────────────────┘ │
│                                        │
│  ⚠️  Add lessons first                 │  ← Warning message
└────────────────────────────────────────┘
```

**When course is PENDING:**
```
┌────────────────────────────────────────┐
│  Course Status:                        │
│  ┌──────────────────────────────────┐ │
│  │ 🕐 Under Review                  │ │  ← Yellow badge
│  └──────────────────────────────────┘ │
│                                        │
│  (No submit button - already pending) │
│                                        │
├────────────────────────────────────────┤
```

**When course is REJECTED:**
```
┌────────────────────────────────────────┐
│  Course Status:                        │
│  ┌──────────────────────────────────┐ │
│  │ ❌ Rejected                       │ │  ← Red badge
│  └──────────────────────────────────┘ │
│                                        │
│  ┌──────────────────────────────────┐ │
│  │ ⚠️  Rejection Reason:             │ │
│  │                                  │ │
│  │  "Course content needs more      │ │  ← Alert box
│  │   detailed explanations in       │ │
│  │   lessons 2 and 3."              │ │
│  └──────────────────────────────────┘ │
│                                        │
│  ┌──────────────────────────────────┐ │
│  │ ✉️  Submit for Review            │ │  ← Button enabled again
│  └──────────────────────────────────┘ │
│                                        │
│  ℹ️  Course will be reviewed by admin  │
└────────────────────────────────────────┘
```

### 2. Instructor Dashboard - Course Table

```
┌──────────────────────────────────────────────────────────────────────────────┐
│  My Courses                                                                  │
├──────────────┬────────────────────┬──────────┬─────────┬─────────┬──────────┤
│ Course Title │ Status             │ Students │ Lessons │ Revenue │ Actions  │
├──────────────┼────────────────────┼──────────┼─────────┼─────────┼──────────┤
│ Python 101   │ 📄 Draft           │    0     │    5    │  $0.00  │ ✏️ 📋 ✉️ 🗑️│
│              │ Not submitted yet  │          │         │         │          │
├──────────────┼────────────────────┼──────────┼─────────┼─────────┼──────────┤
│ Web Dev      │ 🕐 Under Review    │    0     │    8    │  $0.00  │ ✏️ 📋 🗑️  │
│              │ Waiting for admin  │          │         │         │          │
│              │ approval           │          │         │         │          │
├──────────────┼────────────────────┼──────────┼─────────┼─────────┼──────────┤
│ Django Pro   │ ✅ Published       │   25     │   12    │ $499.75 │ ✏️ 📋 🗑️  │
├──────────────┼────────────────────┼──────────┼─────────┼─────────┼──────────┤
│ React Basics │ ❌ Rejected        │    0     │    6    │  $0.00  │ ✏️ 📋 ✉️ 🗑️│
│              │ [View Reason]      │          │         │         │          │
└──────────────┴────────────────────┴──────────┴─────────┴─────────┴──────────┘

Legend:
✏️ = Edit    📋 = Manage Curriculum    ✉️ = Submit for Review    🗑️ = Delete
```

### 3. Admin Course Approvals Page

```
┌────────────────────────────────────────────────────────────────────────────┐
│  📋 Course Approvals                                                       │
├────────────────────────────────────────────────────────────────────────────┤
│                                                                            │
│  Statistics:                                                               │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐                   │
│  │ Pending: 3   │  │ Published: 45│  │ Rejected: 2  │                   │
│  └──────────────┘  └──────────────┘  └──────────────┘                   │
│                                                                            │
├────────────────────────────────────────────────────────────────────────────┤
│  Pending Courses (3)                                                       │
├────────────────────────────────────────────────────────────────────────────┤
│                                                                            │
│  1. Web Development Fundamentals                                           │
│     Instructor: John Doe (john@example.com)                               │
│     Submitted: 2 hours ago                                                │
│     Lessons: 8 | Duration: 240 min                                        │
│                                                                            │
│     [👁️ View Course]  [✅ Approve]  [❌ Reject]                            │
│                                                                            │
├────────────────────────────────────────────────────────────────────────────┤
│                                                                            │
│  2. Advanced Python Programming                                            │
│     Instructor: Jane Smith (jane@example.com)                             │
│     Submitted: 1 day ago                                                  │
│     Lessons: 12 | Duration: 360 min                                       │
│                                                                            │
│     [👁️ View Course]  [✅ Approve]  [❌ Reject]                            │
│                                                                            │
└────────────────────────────────────────────────────────────────────────────┘
```

## Status Badge Colors

### Visual Reference

```
┌─────────────────────────────────────────────────────────────┐
│  Status Badges                                              │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  ┌──────────────────┐                                      │
│  │ 📄 Draft         │  ← Gray background (#6c757d)         │
│  └──────────────────┘     Secondary color                  │
│                                                             │
│  ┌──────────────────┐                                      │
│  │ 🕐 Under Review  │  ← Yellow background (#ffc107)       │
│  └──────────────────┘     Warning color, dark text         │
│                                                             │
│  ┌──────────────────┐                                      │
│  │ ✅ Published     │  ← Green background (#28a745)        │
│  └──────────────────┘     Success color                    │
│                                                             │
│  ┌──────────────────┐                                      │
│  │ ❌ Rejected      │  ← Red background (#dc3545)          │
│  └──────────────────┘     Danger color                     │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

## Button States

### Submit for Review Button

```
ENABLED (Draft/Rejected with lessons):
┌────────────────────────────────┐
│ ✉️  Submit for Review          │  ← Green button (btn-success)
└────────────────────────────────┘
   Cursor: pointer
   Hover: Darker green

DISABLED (No lessons):
┌────────────────────────────────┐
│ ✉️  Submit for Review          │  ← Gray button (btn-secondary)
└────────────────────────────────┘
   Cursor: not-allowed
   Opacity: 0.65

HIDDEN (Pending/Published):
   Button not displayed at all
```

## User Journey Examples

### Example 1: First-Time Course Submission

```
Step 1: Instructor creates course
   Status: Draft (Gray)
   Action: Add lessons

Step 2: Instructor adds 5 lessons
   Status: Draft (Gray)
   Action: Click "Submit for Review"

Step 3: Confirmation dialog appears
   Message: "Submit this course for admin approval? 
            You will not be able to edit it until it is reviewed."
   Action: Click "OK"

Step 4: Course submitted
   Status: Under Review (Yellow)
   Message: "✓ Course 'Python 101' has been submitted for approval!"
   Button: Disappears (can't resubmit)

Step 5: Admin reviews and approves
   Status: Published (Green)
   Notification: "Your course 'Python 101' has been approved!"
   Visibility: Now visible to all students
```

### Example 2: Rejected Course Resubmission

```
Step 1: Admin rejects course
   Status: Rejected (Red)
   Reason: "Lesson 3 needs more detailed code examples"
   Notification: Instructor receives rejection notification

Step 2: Instructor views rejection
   Dashboard: Shows red badge + "View Reason" button
   Manage Curriculum: Shows rejection reason in alert box
   Action: Click "Edit Course"

Step 3: Instructor fixes issues
   Action: Edit Lesson 3, add code examples
   Status: Still Rejected (Red)

Step 4: Instructor resubmits
   Action: Click "Submit for Review" on Manage Curriculum page
   Confirmation: "Submit this course for admin approval?"
   Click: "OK"

Step 5: Course resubmitted
   Status: Under Review (Yellow)
   Previous rejection reason: Cleared
   Previous reviewer: Cleared
   Message: "✓ Course 'Python 101' has been submitted for approval!"

Step 6: Admin reviews again
   Status: Published (Green)
   Notification: "Your course 'Python 101' has been approved!"
```

## Notification Examples

### Instructor Notifications

```
┌────────────────────────────────────────────────────────┐
│  🔔 Notifications                                      │
├────────────────────────────────────────────────────────┤
│                                                        │
│  ✅ Course Approved!                                   │
│     Your course "Python 101" has been approved and    │
│     is now published.                                 │
│     2 hours ago                                       │
│                                                        │
├────────────────────────────────────────────────────────┤
│                                                        │
│  ❌ Course Rejected                                    │
│     Your course "Web Dev" has been rejected.          │
│     Reason: Lesson 3 needs more detailed examples     │
│     1 day ago                                         │
│                                                        │
└────────────────────────────────────────────────────────┘
```

### Admin Notifications

```
┌────────────────────────────────────────────────────────┐
│  🔔 Notifications                                      │
├────────────────────────────────────────────────────────┤
│                                                        │
│  📝 New Course Submitted for Review                    │
│     Instructor John Doe has submitted "Python 101"    │
│     for approval.                                     │
│     30 minutes ago                                    │
│                                                        │
└────────────────────────────────────────────────────────┘
```

## Mobile Responsive View

### Manage Curriculum Sidebar (Mobile)

```
┌─────────────────────────────┐
│  📊 Curriculum Summary      │
├─────────────────────────────┤
│  Lessons: 5                 │
│  Duration: 120 min          │
│                             │
│  Status:                    │
│  ┌───────────────────────┐ │
│  │ 📄 Draft             │ │
│  └───────────────────────┘ │
│                             │
│  ┌───────────────────────┐ │
│  │ ✉️  Submit for Review │ │
│  └───────────────────────┘ │
│                             │
│  ℹ️  Will be reviewed      │
└─────────────────────────────┘
```

## Accessibility Features

- **Color + Icon**: Status uses both color AND icon for colorblind users
- **ARIA Labels**: Buttons have descriptive aria-labels
- **Keyboard Navigation**: All buttons accessible via Tab key
- **Screen Reader**: Status changes announced to screen readers
- **Focus Indicators**: Clear focus outlines on interactive elements

## Summary

The course approval system provides:
- ✅ Clear visual feedback at every stage
- ✅ Intuitive button placement and states
- ✅ Helpful error messages and validation
- ✅ Color-coded status badges
- ✅ Smooth workflow from draft to published
- ✅ Easy resubmission for rejected courses
- ✅ Admin notifications for new submissions
- ✅ Instructor notifications for decisions
