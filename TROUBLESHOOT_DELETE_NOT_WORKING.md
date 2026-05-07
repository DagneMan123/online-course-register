# Troubleshooting: Delete Button Not Working

## 🔍 Quick Diagnosis

Your code is **already fully implemented**! If the delete isn't working, follow these steps:

---

## Step 1: Verify You're a Superuser

The delete buttons **only work for superusers**. Check your user status:

### Option A: Django Shell
```bash
python manage.py shell
```

Then run:
```python
from accounts.models import CustomUser

# Replace 'DagneMan123' with your username
user = CustomUser.objects.get(username='DagneMan123')
print(f"Username: {user.username}")
print(f"Is Superuser: {user.is_superuser}")
print(f"Is Staff: {user.is_staff}")

# If is_superuser is False, make yourself a superuser:
if not user.is_superuser:
    user.is_superuser = True
    user.save()
    print("✅ You are now a superuser!")
```

### Option B: Django Admin
```bash
python manage.py createsuperuser
```

---

## Step 2: Check Browser Console for Errors

1. **Open your browser's Developer Tools**:
   - Press `F12` or `Ctrl+Shift+I` (Windows/Linux)
   - Or `Cmd+Option+I` (Mac)

2. **Go to the Console tab**

3. **Click a trash icon**

4. **Look for errors** (red text)

### Common Errors and Solutions:

#### Error: "getCsrfToken is not defined"
**Solution**: The JavaScript didn't load properly. Hard refresh the page:
- Press `Ctrl+Shift+R` (Windows/Linux)
- Or `Cmd+Shift+R` (Mac)

#### Error: "deleteAuditLog is not defined"
**Solution**: Same as above - hard refresh the page

#### Error: "403 Forbidden"
**Solution**: You're not a superuser. See Step 1.

#### Error: "CSRF token missing"
**Solution**: Clear cookies and login again

---

## Step 3: Test JavaScript Functions

Open browser console (F12) and paste this:

```javascript
// Test 1: Check if functions exist
console.log('deleteAuditLog exists:', typeof deleteAuditLog === 'function');
console.log('getCsrfToken exists:', typeof getCsrfToken === 'function');
console.log('showNotification exists:', typeof showNotification === 'function');

// Test 2: Check CSRF token
console.log('CSRF Token:', getCsrfToken());

// Test 3: Check delete buttons
const buttons = document.querySelectorAll('.delete-log-btn');
console.log('Number of delete buttons:', buttons.length);

// Test 4: Check button attributes
if (buttons.length > 0) {
    const firstButton = buttons[0];
    console.log('First button log ID:', firstButton.getAttribute('data-log-id'));
    console.log('First button description:', firstButton.getAttribute('data-log-description'));
}

// Test 5: Test notification
showNotification('success', 'Test notification - if you see this, notifications work!');
```

**Expected Output:**
```
deleteAuditLog exists: true
getCsrfToken exists: true
showNotification exists: true
CSRF Token: [some long string]
Number of delete buttons: [number]
First button log ID: [number]
First button description: [text]
```

If any of these return `false` or `undefined`, the JavaScript didn't load.

---

## Step 4: Manual Test Delete Request

If functions exist but delete still doesn't work, test the backend directly:

```javascript
// Get the first delete button
const button = document.querySelector('.delete-log-btn');
const logId = button.getAttribute('data-log-id');
const csrfToken = getCsrfToken();

// Manual fetch request
fetch(`/accounts/admin/audit-logs/delete/${logId}/`, {
    method: 'POST',
    headers: {
        'X-CSRFToken': csrfToken,
        'Content-Type': 'application/json',
    },
    credentials: 'same-origin'
})
.then(response => {
    console.log('Response status:', response.status);
    return response.json();
})
.then(data => {
    console.log('Response data:', data);
})
.catch(error => {
    console.error('Error:', error);
});
```

**Expected Response:**
```json
{
  "success": true,
  "message": "Audit log deleted successfully."
}
```

**If you get 403:**
```json
{
  "success": false,
  "error": "Only superusers can delete audit logs."
}
```
→ You're not a superuser. See Step 1.

---

## Step 5: Check Django Server Logs

Look at your Django server console for errors when you click delete.

**Common issues:**
- `DoesNotExist` error → Log ID doesn't exist
- `PermissionDenied` → User not authorized
- `CSRF Failed` → CSRF token issue

---

## Step 6: Verify URL Configuration

Test if the URL is accessible:

```bash
python manage.py show_urls | grep delete
```

Should show:
```
/accounts/admin/audit-logs/delete/<int:log_id>/    delete_audit_log
```

---

## Step 7: Clear Browser Cache

Sometimes old JavaScript is cached:

1. **Chrome/Edge**: `Ctrl+Shift+Delete` → Clear cached images and files
2. **Firefox**: `Ctrl+Shift+Delete` → Clear cache
3. **Safari**: `Cmd+Option+E`

Then **hard refresh**: `Ctrl+Shift+R` (or `Cmd+Shift+R` on Mac)

---

## Step 8: Check if Buttons Are Visible

The delete buttons only show for superusers. Check the HTML:

1. Right-click on the table
2. Select "Inspect Element"
3. Look for `<th>Actions</th>` column
4. Look for buttons with class `delete-log-btn`

**If you don't see them**, you're not a superuser.

---

## Quick Fix Script

Run this in Django shell to make yourself a superuser and test:

```python
from accounts.models import CustomUser, AuditLog

# Make yourself superuser
user = CustomUser.objects.get(username='DagneMan123')  # Your username
user.is_superuser = True
user.is_staff = True
user.save()
print(f"✅ {user.username} is now a superuser")

# Check audit logs exist
log_count = AuditLog.objects.count()
print(f"📊 Total audit logs: {log_count}")

if log_count > 0:
    first_log = AuditLog.objects.first()
    print(f"📝 First log ID: {first_log.id}")
    print(f"📝 First log: {first_log.get_action_type_display()} - {first_log.object_name}")
```

---

## Complete Checklist

Run through this checklist:

- [ ] **User is superuser** (`user.is_superuser = True`)
- [ ] **Logged in as that user**
- [ ] **Hard refreshed page** (`Ctrl+Shift+R`)
- [ ] **No JavaScript errors in console** (F12)
- [ ] **CSRF token exists** (check with `getCsrfToken()`)
- [ ] **Delete buttons visible** (check HTML)
- [ ] **Functions defined** (check with `typeof deleteAuditLog`)
- [ ] **Django server running**
- [ ] **No errors in Django console**

---

## Still Not Working?

### Last Resort: Re-add the JavaScript

If nothing works, the JavaScript might not be loading. Add this directly to your template:

Open `templates/accounts/admin/audit_logs.html` and add this at the very bottom, just before `{% endblock %}`:

```html
<script>
// Force reload of delete functionality
console.log('🔧 Loading delete functionality...');

document.addEventListener('DOMContentLoaded', function() {
    console.log('✅ DOM loaded');
    
    const deleteButtons = document.querySelectorAll('.delete-log-btn');
    console.log(`Found ${deleteButtons.length} delete buttons`);
    
    deleteButtons.forEach((button, index) => {
        console.log(`Attaching listener to button ${index + 1}`);
        button.addEventListener('click', function(e) {
            e.preventDefault();
            console.log('🗑️ Delete button clicked!');
            
            const logId = this.getAttribute('data-log-id');
            const logDescription = this.getAttribute('data-log-description');
            
            console.log(`Log ID: ${logId}`);
            console.log(`Description: ${logDescription}`);
            
            if (confirm(`Are you sure you want to delete this log?\n\n${logDescription}`)) {
                console.log('User confirmed deletion');
                deleteLog(logId, this);
            } else {
                console.log('User cancelled deletion');
            }
        });
    });
});

function deleteLog(logId, buttonElement) {
    console.log(`Deleting log ${logId}...`);
    
    // Get CSRF token
    const csrfToken = document.querySelector('[name=csrfmiddlewaretoken]')?.value || 
                      getCookie('csrftoken');
    
    console.log('CSRF Token:', csrfToken ? 'Found' : 'NOT FOUND');
    
    if (!csrfToken) {
        alert('CSRF token not found. Please refresh the page.');
        return;
    }
    
    // Disable button
    buttonElement.disabled = true;
    buttonElement.innerHTML = '<i class="bi bi-hourglass-split"></i>';
    
    // Send request
    fetch(`/accounts/admin/audit-logs/delete/${logId}/`, {
        method: 'POST',
        headers: {
            'X-CSRFToken': csrfToken,
            'Content-Type': 'application/json',
        },
        credentials: 'same-origin'
    })
    .then(response => {
        console.log('Response status:', response.status);
        return response.json();
    })
    .then(data => {
        console.log('Response data:', data);
        
        if (data.success) {
            // Remove row
            const row = buttonElement.closest('tr');
            row.style.opacity = '0';
            setTimeout(() => {
                row.remove();
                alert('✅ Log deleted successfully!');
            }, 300);
        } else {
            alert('❌ Error: ' + data.error);
            buttonElement.disabled = false;
            buttonElement.innerHTML = '<i class="bi bi-trash"></i>';
        }
    })
    .catch(error => {
        console.error('Fetch error:', error);
        alert('❌ Network error: ' + error.message);
        buttonElement.disabled = false;
        buttonElement.innerHTML = '<i class="bi bi-trash"></i>';
    });
}

function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}

console.log('✅ Delete functionality loaded');
</script>
```

This version includes extensive console logging to help debug.

---

## Expected Console Output

When you click a delete button, you should see:

```
🗑️ Delete button clicked!
Log ID: 123
Description: User Login - DagneMan123
User confirmed deletion
Deleting log 123...
CSRF Token: Found
Response status: 200
Response data: {success: true, message: "Audit log deleted successfully."}
✅ Log deleted successfully!
```

---

## Contact Support

If you've tried everything and it still doesn't work, provide:

1. **Console output** (F12 → Console tab)
2. **Network tab** (F12 → Network tab → Click delete → Show request/response)
3. **Django server logs** (terminal where you ran `runserver`)
4. **User status**: Result of `user.is_superuser` check

---

**Most Common Issue**: User is not a superuser. Run this now:

```bash
python manage.py shell
```

```python
from accounts.models import CustomUser
user = CustomUser.objects.get(username='DagneMan123')
user.is_superuser = True
user.save()
print("✅ Done! Refresh your browser and try again.")
```
