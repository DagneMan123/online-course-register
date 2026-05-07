from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import CustomUser, AuditLog, InstructorNotification


@admin.register(CustomUser)
class CustomUserAdmin(BaseUserAdmin):
    fieldsets = BaseUserAdmin.fieldsets + (
        ('Profile Information', {
            'fields': ('role', 'bio', 'profile_picture', 'phone_number')
        }),
        ('Verification Status', {
            'fields': ('is_verified', 'verification_status', 'admin_notes'),
            'description': 'Professional verification workflow for instructors'
        }),
    )
    list_display = ('username', 'email', 'get_full_name', 'role', 'verification_status', 'is_verified', 'created_at')
    list_filter = ('role', 'verification_status', 'is_verified', 'created_at')
    search_fields = ('username', 'email', 'first_name', 'last_name')
    ordering = ('-created_at',)
    
    def get_readonly_fields(self, request, obj=None):
        """Make certain fields readonly based on context"""
        readonly_fields = list(super().get_readonly_fields(request, obj))
        
        # If user is not an instructor, make verification fields readonly
        if obj and not obj.is_instructor:
            readonly_fields.extend(['verification_status', 'admin_notes'])
        
        return readonly_fields
    
    def save_model(self, request, obj, form, change):
        """Handle verification status changes with validation"""
        if change and obj.is_instructor:
            # If setting status to 'action_required', ensure admin_notes is provided
            if (obj.verification_status == 'action_required' and 
                not obj.admin_notes.strip()):
                from django.contrib import messages
                messages.error(request, 
                    'Admin notes are required when setting status to "Action Required"')
                return
            
            # If setting status to 'verified', update is_verified flag
            if obj.verification_status == 'verified':
                obj.is_verified = True
            elif obj.verification_status in ['pending', 'action_required']:
                obj.is_verified = False
        
        super().save_model(request, obj, form, change)


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ('timestamp', 'user', 'action_type', 'object_name', 'object_type', 'ip_address')
    list_filter = ('action_type', 'object_type', 'timestamp')
    search_fields = ('user__username', 'user__email', 'object_name', 'details', 'ip_address')
    readonly_fields = ('timestamp', 'user', 'action_type', 'object_name', 'object_type', 
                      'object_id', 'details', 'ip_address', 'user_agent')
    ordering = ('-timestamp',)
    date_hierarchy = 'timestamp'
    
    def has_add_permission(self, request):
        """Prevent manual creation of audit logs"""
        return False
    
    def has_change_permission(self, request, obj=None):
        """Make audit logs read-only"""
        return False
    
    def has_delete_permission(self, request, obj=None):
        """Prevent deletion of audit logs"""
        return request.user.is_superuser  # Only superusers can delete logs


@admin.register(InstructorNotification)
class InstructorNotificationAdmin(admin.ModelAdmin):
    list_display = ('instructor', 'notification_type', 'title', 'course', 'is_read', 'created_at')
    list_filter = ('notification_type', 'is_read', 'created_at')
    search_fields = ('instructor__username', 'instructor__email', 'title', 'message', 'course__title')
    readonly_fields = ('created_at', 'read_at')
    ordering = ('-created_at',)
    date_hierarchy = 'created_at'
    
    fieldsets = (
        ('Notification Details', {
            'fields': ('instructor', 'notification_type', 'title', 'message')
        }),
        ('Related Objects', {
            'fields': ('course', 'admin_user')
        }),
        ('Status', {
            'fields': ('is_read', 'created_at', 'read_at')
        }),
    )
    
    def get_readonly_fields(self, request, obj=None):
        """Make certain fields readonly for existing notifications"""
        readonly_fields = list(super().get_readonly_fields(request, obj))
        
        if obj:  # Editing existing notification
            readonly_fields.extend(['instructor', 'notification_type', 'course', 'admin_user'])
        
        return readonly_fields
