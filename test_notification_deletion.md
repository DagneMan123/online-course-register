# Testing Guide: Notification Deletion System

## Quick Test Steps

### 1. Create a Test Notification
Run this in Django shell or create via admin:
```python
python manage.py shell

from accounts.models import InstructorNotification, CustomUser

# Get an instructor user
instructor = CustomUser.objects.filter(role='instructor').first()

# Create a test notification
notification = InstructorNotification.objects.create(
    instructor=instructor,
    notification_type='general',
    title='Test Notification',
    message='This is a test notification to verify deletion works.',
    is_read=False
)

print(f"Created notification ID: {notification.id}")
```

### 2. Verify Notification Appears
1. Log in as the instructor
2. Go to instructor dashboard
3. You should see the notification banner with the test notification
4. Button should say "Dismiss" with a trash icon (red button)

### 3. Test Deletion
1. Click the "Dismiss" button
2. Button should change to "Removing..." with loading icon
3. Notification should fade out smoothly
4. Notification count should update
5. If it was the last notification, entire banner should disappear

### 4. Verify Permanent Deletion
1. Refresh the page (F5)
2. Notification should NOT reappear
3. Check database to confirm deletion:

```python
python manage.py shell

from accounts.models import InstructorNotification

# Try to find the notification (should return None)
notification = InstructorNotification.objects.filter(id=YOUR_NOTIFICATION_ID).first()
print(f"Notification exists: {notification is not None}")  # Should print: False
```

### 5. Test Error Handling
1. Try to delete the same notification again (use browser console):
```javascript
fetch('/accounts/instructor/notification/999999/read/', {
    method: 'POST',
    headers: {
        'X-CSRFToken': document.querySelector('[name=csrfmiddlewaretoken]').value,
        'Content-Type': 'application/json'
    }
})
.then(response => response.json())
.then(data => console.log(data));
```

Expected response:
```json
{
    "success": false,
    "message": "Notification not found or already deleted"
}
```

## Expected Behavior Summary

✅ **Button Appearance**: Red "Dismiss" button with trash icon
✅ **Loading State**: Shows "Removing..." during deletion
✅ **Animation**: Smooth fade-out effect
✅ **Count Update**: Notification count decreases automatically
✅ **Banner Removal**: Banner disappears when no notifications left
✅ **Permanent Deletion**: Notification doesn't reappear on refresh
✅ **Database Cleanup**: Notification is deleted from database
✅ **Cache Cleared**: Cache is cleared to ensure fresh data
✅ **Error Handling**: Shows error message if deletion fails

## Common Issues and Solutions

### Issue: Notification reappears after refresh
**Cause**: Cache not cleared properly
**Solution**: Check that `cache.delete()` is called in backend

### Issue: Button doesn't respond to clicks
**Cause**: JavaScript not loaded or CSRF token missing
**Solution**: Check browser console for errors, verify CSRF token exists

### Issue: 404 error when clicking button
**Cause**: URL pattern not matching
**Solution**: Verify URL in `accounts/urls.py` matches the fetch URL

### Issue: Permission denied error
**Cause**: User is not an instructor or not logged in
**Solution**: Verify user has `role='instructor'` and is authenticated

## Manual Database Check

To manually verify deletion:
```sql
-- Check if notification exists
SELECT * FROM accounts_instructornotification WHERE id = YOUR_NOTIFICATION_ID;

-- Should return 0 rows after deletion
```

Or using Django ORM:
```python
from accounts.models import InstructorNotification

# Count notifications for instructor
count = InstructorNotification.objects.filter(instructor_id=INSTRUCTOR_ID).count()
print(f"Total notifications: {count}")

# List all notifications
notifications = InstructorNotification.objects.filter(instructor_id=INSTRUCTOR_ID)
for n in notifications:
    print(f"ID: {n.id}, Title: {n.title}, Read: {n.is_read}")
```

## Success Criteria

The implementation is successful if:
1. ✅ Clicking "Dismiss" removes notification from UI
2. ✅ Notification is deleted from database (not just marked as read)
3. ✅ Notification doesn't reappear on page refresh
4. ✅ Notification count updates correctly
5. ✅ Banner disappears when no notifications left
6. ✅ Error messages display correctly for failed deletions
7. ✅ Cache is cleared after deletion
8. ✅ Only the notification owner can delete their notifications

## Performance Notes

- **Database Query**: Single SELECT + DELETE query per notification
- **Cache Operation**: Single cache.delete() call
- **Frontend**: Smooth animation with no page reload
- **Network**: Single AJAX request per deletion

## Security Verification

Verify these security measures are in place:
1. ✅ CSRF token required for POST request
2. ✅ User must be authenticated (@login_required)
3. ✅ User must be instructor (@instructor_required)
4. ✅ Backend verifies notification belongs to requesting user
5. ✅ POST method only (no GET requests allowed)

---

**Test Status**: Ready for testing
**Last Updated**: May 6, 2026
