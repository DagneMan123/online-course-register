# Audit Log Deletion - Quick Start Guide

## 🚀 Quick Overview

This feature allows **superusers** to delete audit logs directly from the Activity Log UI.

## 📋 Prerequisites

- User must have `is_superuser=True` status
- Access to Admin Dashboard → Audit Logs page

## 🎯 Features

### 1️⃣ Delete Single Log
**Location**: Each row in the audit logs table

**How to Use**:
1. Navigate to **Admin Dashboard** → **Audit Logs**
2. Find the log entry you want to delete
3. Click the **trash icon** (🗑️) in the "Actions" column
4. Confirm deletion in the popup dialog
5. ✅ Log is deleted and row disappears

**What Happens**:
- Log is permanently deleted from database
- Row fades out and is removed from table
- Success notification appears
- Deletion action is logged

---

### 2️⃣ Clear All Logs
**Location**: Top of the Audit Logs page (Filters section)

**How to Use**:
1. Navigate to **Admin Dashboard** → **Audit Logs**
2. Click the **"Clear All Logs"** button (red button at top)
3. Confirm in **FIRST** dialog
4. Confirm in **SECOND** dialog (extra safety)
5. ✅ All logs are deleted and page reloads

**What Happens**:
- ALL audit logs are permanently deleted
- Page reloads to show empty state
- Success notification shows count of deleted logs
- Clear action is logged

---

## 🔒 Security

### Who Can Delete Logs?
- **Only superusers** (`is_superuser=True`)
- Regular admins **cannot** see or use delete buttons
- Backend validates permissions on every request

### Safety Features
- ✅ Confirmation dialogs before deletion
- ✅ TWO confirmations for "Clear All"
- ✅ All deletions are logged
- ✅ CSRF protection enabled
- ✅ Permission checks at UI and backend levels

---

## 💡 Usage Tips

### Before Deleting
1. **Export logs first**: Click "Export CSV" to backup
2. **Review carefully**: Deletion cannot be undone
3. **Check compliance**: Ensure no retention requirements

### When to Delete
- ✅ Regular cleanup of old logs
- ✅ Remove test data after development
- ✅ Privacy compliance requirements
- ✅ Database performance optimization

### When NOT to Delete
- ❌ During active security investigations
- ❌ When logs are needed for compliance
- ❌ During legal proceedings
- ❌ Before exporting important data

---

## 🎨 UI Elements

### Delete Single Log Button
```
┌─────────────────────────────────────────┐
│ Timestamp │ User │ Action │ ... │ 🗑️   │
└─────────────────────────────────────────┘
```
- **Icon**: Red trash icon
- **Location**: Last column of each row
- **Hover**: Button scales up slightly
- **Click**: Shows confirmation dialog

### Clear All Logs Button
```
┌─────────────────────────────────────────┐
│ Filters & Search        [🗑️ Clear All] │
└─────────────────────────────────────────┘
```
- **Color**: Red (danger)
- **Location**: Top right of Filters section
- **Text**: "Clear All Logs"
- **Click**: Shows TWO confirmation dialogs

---

## 📊 Visual Feedback

### Success
- ✅ Green notification: "Audit log deleted successfully"
- ✅ Row fades out smoothly
- ✅ Auto-dismisses after 5 seconds

### Error
- ❌ Red notification: Error message
- ❌ Button returns to normal state
- ❌ Row remains in table

### Loading
- ⏳ Button shows hourglass icon
- ⏳ Button is disabled during request
- ⏳ Prevents double-clicks

---

## 🧪 Testing Checklist

### Test Delete Single Log
- [ ] Log in as superuser
- [ ] Navigate to Audit Logs
- [ ] Verify trash icon is visible
- [ ] Click trash icon
- [ ] Confirm deletion
- [ ] Verify row disappears
- [ ] Check success notification
- [ ] Verify log is deleted from database

### Test Clear All Logs
- [ ] Log in as superuser
- [ ] Navigate to Audit Logs
- [ ] Verify "Clear All Logs" button is visible
- [ ] Click button
- [ ] Confirm in first dialog
- [ ] Confirm in second dialog
- [ ] Verify success notification
- [ ] Verify page reloads
- [ ] Check all logs are deleted

### Test Permissions
- [ ] Log in as regular admin (not superuser)
- [ ] Navigate to Audit Logs
- [ ] Verify delete buttons are NOT visible
- [ ] Verify "Clear All" button is NOT visible

---

## 🔧 Troubleshooting

### Problem: Delete buttons not visible
**Solution**: Check user is superuser
```python
# Django shell
from accounts.models import CustomUser
user = CustomUser.objects.get(username='your_username')
print(user.is_superuser)  # Should be True
```

### Problem: 403 Forbidden error
**Solution**: User lacks superuser permission
- Only superusers can delete logs
- Contact system administrator

### Problem: Notification not appearing
**Solution**: Check browser console
- Press F12 to open developer tools
- Look for JavaScript errors
- Ensure Bootstrap is loaded

### Problem: CSRF token error
**Solution**: Clear browser cache and cookies
- Logout and login again
- Ensure cookies are enabled

---

## 📞 Support

### Need Help?
1. Check the full documentation: `AUDIT_LOG_DELETION_GUIDE.md`
2. Review error messages in browser console (F12)
3. Check Django logs for backend errors
4. Contact system administrator

### Report Issues
- Provide error message
- Include browser console logs
- Specify user role and permissions
- Describe steps to reproduce

---

## 🎓 Quick Commands

### Make User Superuser (Django Shell)
```python
from accounts.models import CustomUser
user = CustomUser.objects.get(username='admin')
user.is_superuser = True
user.save()
```

### Check Audit Log Count
```python
from accounts.models import AuditLog
print(f"Total logs: {AuditLog.objects.count()}")
```

### Export Logs Before Deletion
1. Go to Audit Logs page
2. Click "Export CSV" button
3. Save file to safe location
4. Then proceed with deletion

---

## ✨ Summary

| Feature | Permission | Confirmation | Undo? |
|---------|-----------|--------------|-------|
| Delete Single Log | Superuser | 1 dialog | ❌ No |
| Clear All Logs | Superuser | 2 dialogs | ❌ No |

**Remember**: 
- 🔒 Only superusers can delete
- ⚠️ Deletions are permanent
- 💾 Export before clearing
- 📝 All deletions are logged

---

## 🚦 Status Indicators

### Button States
- **Normal**: Red trash icon, clickable
- **Hover**: Slightly larger, shadow effect
- **Loading**: Hourglass icon, disabled
- **Success**: Row fades out, notification appears
- **Error**: Returns to normal, error notification

### Notification Types
- 🟢 **Success**: Green background, checkmark icon
- 🔴 **Error**: Red background, warning icon
- 🔵 **Info**: Blue background, info icon

---

**Last Updated**: 2026-05-07
**Version**: 1.0
**Status**: ✅ Production Ready
