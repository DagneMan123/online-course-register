# Audit Log Deletion - Code Snippets

## 📝 Complete Implementation Code

### 1. Django View (`accounts/views.py`)

```python
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.shortcuts import get_object_or_404
from .models import AuditLog
from .audit_utils import log_activity

@login_required(login_url='login')
@admin_required
@require_http_methods(["POST"])
def delete_audit_log(request, log_id):
    """
    Delete a single audit log entry (superuser only)
    AJAX endpoint for deleting individual logs
    """
    # Additional security: Only superusers can delete logs
    if not request.user.is_superuser:
        return JsonResponse({
            'success': False,
            'error': 'Only superusers can delete audit logs.'
        }, status=403)
    
    try:
        log = get_object_or_404(AuditLog, id=log_id)
        log_description = f"{log.get_action_type_display()} - {log.object_name}"
        log.delete()
        
        # Log the deletion action itself
        log_activity(
            user=request.user,
            action_type='deleted',
            object_name=f"Audit Log: {log_description}",
            object_type='AuditLog',
            object_id=log_id,
            details=f"Deleted audit log entry: {log_description}",
            request=request
        )
        
        return JsonResponse({
            'success': True,
            'message': 'Audit log deleted successfully.'
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)
```

---

### 2. URL Route (`accounts/urls.py`)

```python
urlpatterns = [
    # ... other URLs ...
    
    # Audit Log Management
    path('admin/audit-logs/', views.admin_audit_logs, name='admin_audit_logs'),
    path('admin/audit-logs/delete/<int:log_id>/', views.delete_audit_log, name='delete_audit_log'),
    
    # ... other URLs ...
]
```

---

### 3. HTML Template - Trash Icon Button (`templates/accounts/admin/audit_logs.html`)

#### Add Actions Column Header
```html
<thead class="table-light">
    <tr>
        <th>Timestamp</th>
        <th>User</th>
        <th>Action</th>
        <th>Object</th>
        <th>Details</th>
        <th>IP Address</th>
        {% if user.is_superuser %}
            <th style="width: 80px;">Actions</th>
        {% endif %}
    </tr>
</thead>
```

#### Add Delete Button in Each Row
```html
<tbody>
    {% for log in logs %}
        <tr>
            <td>{{ log.timestamp|date:"M d, Y" }}</td>
            <td>{{ log.user.get_full_name }}</td>
            <td>{{ log.get_action_type_display }}</td>
            <td>{{ log.object_name }}</td>
            <td>{{ log.details|truncatewords:10 }}</td>
            <td>{{ log.ip_address }}</td>
            
            {% if user.is_superuser %}
                <td class="text-center">
                    <button type="button" 
                            class="btn btn-sm btn-outline-danger delete-log-btn" 
                            data-log-id="{{ log.id }}"
                            data-log-description="{{ log.get_action_type_display }} - {{ log.object_name }}"
                            title="Delete this log entry">
                        <i class="bi bi-trash"></i>
                    </button>
                </td>
            {% endif %}
        </tr>
    {% endfor %}
</tbody>
```

---

### 4. JavaScript - Delete Function

#### Main Delete Function
```javascript
/**
 * Delete a single audit log entry
 */
function deleteAuditLog(logId, logDescription, buttonElement) {
    // Confirmation dialog
    if (!confirm(`Are you sure you want to delete this audit log?\n\n"${logDescription}"\n\nThis action cannot be undone.`)) {
        return;
    }
    
    // Get CSRF token
    const csrfToken = getCsrfToken();
    
    // Disable button during request
    buttonElement.disabled = true;
    buttonElement.innerHTML = '<i class="bi bi-hourglass-split"></i>';
    
    // Send DELETE request
    fetch(`/accounts/admin/audit-logs/delete/${logId}/`, {
        method: 'POST',
        headers: {
            'X-CSRFToken': csrfToken,
            'Content-Type': 'application/json',
        },
        credentials: 'same-origin'
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            // Remove the row from the table with animation
            const row = buttonElement.closest('tr');
            row.style.transition = 'opacity 0.3s ease-out';
            row.style.opacity = '0';
            
            setTimeout(() => {
                row.remove();
                showNotification('success', data.message || 'Audit log deleted successfully.');
                
                // Check if table is now empty
                const tbody = document.querySelector('tbody');
                if (tbody && tbody.children.length === 0) {
                    window.location.reload();
                }
            }, 300);
        } else {
            showNotification('error', data.error || 'Failed to delete audit log.');
            buttonElement.disabled = false;
            buttonElement.innerHTML = '<i class="bi bi-trash"></i>';
        }
    })
    .catch(error => {
        console.error('Error:', error);
        showNotification('error', 'An error occurred while deleting the audit log.');
        buttonElement.disabled = false;
        buttonElement.innerHTML = '<i class="bi bi-trash"></i>';
    });
}
```

#### CSRF Token Helper
```javascript
/**
 * Get CSRF token from cookie
 */
function getCsrfToken() {
    const name = 'csrftoken';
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
```

#### Notification Helper
```javascript
/**
 * Show notification message
 */
function showNotification(type, message) {
    // Remove existing notifications
    const existingNotifications = document.querySelectorAll('.custom-notification');
    existingNotifications.forEach(notif => notif.remove());
    
    // Create notification element
    const notification = document.createElement('div');
    notification.className = `custom-notification alert alert-${type === 'success' ? 'success' : type === 'error' ? 'danger' : 'info'} alert-dismissible fade show`;
    notification.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        z-index: 9999;
        min-width: 300px;
        max-width: 500px;
        box-shadow: 0 4px 12px rgba(0,0,0,0.15);
    `;
    
    notification.innerHTML = `
        <div class="d-flex align-items-center">
            <i class="bi bi-${type === 'success' ? 'check-circle' : type === 'error' ? 'exclamation-triangle' : 'info-circle'} me-2"></i>
            <div>${message}</div>
        </div>
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    
    document.body.appendChild(notification);
    
    // Auto-remove after 5 seconds
    setTimeout(() => {
        notification.remove();
    }, 5000);
}
```

#### Event Listener Setup
```javascript
document.addEventListener('DOMContentLoaded', function() {
    // Delete individual log functionality
    const deleteButtons = document.querySelectorAll('.delete-log-btn');
    deleteButtons.forEach(button => {
        button.addEventListener('click', function() {
            const logId = this.getAttribute('data-log-id');
            const logDescription = this.getAttribute('data-log-description');
            deleteAuditLog(logId, logDescription, this);
        });
    });
});
```

---

### 5. CSS Styling

```css
/* Delete button styling */
.delete-log-btn {
    transition: all 0.2s ease-in-out;
    border-radius: 6px;
    padding: 0.25rem 0.5rem;
}

.delete-log-btn:hover {
    transform: scale(1.1);
    box-shadow: 0 2px 4px rgba(220, 53, 69, 0.3);
}

.delete-log-btn:disabled {
    opacity: 0.6;
    cursor: not-allowed;
}

/* Row fade-out animation */
tr {
    transition: opacity 0.3s ease-out;
}
```

---

## 🔄 Complete Flow Diagram

```
User clicks trash icon
        ↓
Confirmation dialog appears
        ↓
User clicks "OK"
        ↓
JavaScript: Button disabled, shows loading icon
        ↓
JavaScript: Fetch API sends POST request
        ↓
Django: Receives request at /accounts/admin/audit-logs/delete/<id>/
        ↓
Django: Checks if user.is_superuser
        ↓
Django: Deletes log from database
        ↓
Django: Logs the deletion action
        ↓
Django: Returns JSON response {"success": true}
        ↓
JavaScript: Receives response
        ↓
JavaScript: Fades out row (0.3s animation)
        ↓
JavaScript: Removes row from DOM
        ↓
JavaScript: Shows success notification
        ↓
Done! ✅
```

---

## 🧪 Testing the Implementation

### Test in Browser Console
```javascript
// 1. Check if function exists
console.log(typeof deleteAuditLog); // Should output: "function"

// 2. Check if buttons exist
console.log(document.querySelectorAll('.delete-log-btn').length); // Should output: number of logs

// 3. Get CSRF token
console.log(getCsrfToken()); // Should output: token string

// 4. Test notification
showNotification('success', 'Test notification!');
```

### Test in Django Shell
```python
# 1. Check if view is accessible
from accounts.views import delete_audit_log
print(delete_audit_log)  # Should output: function object

# 2. Check audit logs exist
from accounts.models import AuditLog
print(AuditLog.objects.count())  # Should output: number of logs

# 3. Make user superuser
from accounts.models import CustomUser
user = CustomUser.objects.get(username='admin')
user.is_superuser = True
user.save()
print(f"Is superuser: {user.is_superuser}")  # Should output: True
```

---

## 🎯 Key Points

1. **Security**: Only superusers can delete logs (checked in both UI and backend)
2. **CSRF Protection**: Token automatically included in all requests
3. **Confirmation**: User must confirm before deletion
4. **Feedback**: Visual feedback with animations and notifications
5. **Audit Trail**: Deletion action is logged for accountability
6. **No Page Refresh**: Row removed via JavaScript (AJAX)

---

## 📦 Files Modified

1. ✅ `accounts/views.py` - Added `delete_audit_log()` function
2. ✅ `accounts/urls.py` - Added URL route
3. ✅ `templates/accounts/admin/audit_logs.html` - Added button and JavaScript

---

## 🚀 Quick Copy-Paste

If you need to implement this from scratch, copy these three sections:

### 1. Add to `accounts/views.py`
```python
@login_required(login_url='login')
@admin_required
@require_http_methods(["POST"])
def delete_audit_log(request, log_id):
    if not request.user.is_superuser:
        return JsonResponse({'success': False, 'error': 'Only superusers can delete audit logs.'}, status=403)
    try:
        log = get_object_or_404(AuditLog, id=log_id)
        log_description = f"{log.get_action_type_display()} - {log.object_name}"
        log.delete()
        log_activity(user=request.user, action_type='deleted', object_name=f"Audit Log: {log_description}", 
                     object_type='AuditLog', object_id=log_id, details=f"Deleted audit log entry: {log_description}", request=request)
        return JsonResponse({'success': True, 'message': 'Audit log deleted successfully.'})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)
```

### 2. Add to `accounts/urls.py`
```python
path('admin/audit-logs/delete/<int:log_id>/', views.delete_audit_log, name='delete_audit_log'),
```

### 3. Add to template (see full code above)

---

**That's it!** The implementation is complete and ready to use. 🎉
