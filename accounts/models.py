from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.validators import URLValidator
from django.utils.translation import gettext_lazy as _
from django.utils import timezone


class CustomUser(AbstractUser):
    """Extended User model with role-based access control"""
    
    ROLE_CHOICES = (
        ('student', 'Student'),
        ('instructor', 'Instructor'),
        ('admin', 'Admin'),
    )
    
    VERIFICATION_STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('verified', 'Verified'),
        ('action_required', 'Action Required'),
    )
    
    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
        default='student',
        help_text='User role for dashboard access'
    )
    bio = models.TextField(
        blank=True,
        null=True,
        help_text='User biography'
    )
    profile_picture = models.ImageField(
        upload_to='profile_pictures/',
        blank=True,
        null=True,
        help_text='User profile picture'
    )
    phone_number = models.CharField(
        max_length=20,
        blank=True,
        null=True,
        help_text='Contact phone number'
    )
    is_verified = models.BooleanField(
        default=False,
        help_text='Instructor verification status'
    )
    verification_status = models.CharField(
        max_length=20,
        choices=VERIFICATION_STATUS_CHOICES,
        default='pending',
        help_text='Professional verification status for instructors'
    )
    admin_notes = models.TextField(
        blank=True,
        null=True,
        help_text='Admin notes for verification feedback'
    )
    # Bank Details for Payouts
    bank_name = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        help_text='Bank name for payout transfers'
    )
    bank_account_holder = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        help_text='Account holder name'
    )
    bank_account_number = models.CharField(
        max_length=255,
        blank=True,
        null=True,
        help_text='Encrypted bank account number'
    )
    bank_routing_number = models.CharField(
        max_length=20,
        blank=True,
        null=True,
        help_text='Bank routing number'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = _('User')
        verbose_name_plural = _('Users')
    
    def __str__(self):
        return f"{self.get_full_name() or self.username} ({self.get_role_display()})"
    
    @property
    def is_student(self):
        return self.role == 'student'
    
    @property
    def is_instructor(self):
        return self.role == 'instructor'
    
    @property
    def is_admin_user(self):
        return self.role == 'admin' or self.is_staff
    
    @property
    def needs_verification_action(self):
        """Check if instructor needs to take action on verification"""
        return self.is_instructor and self.verification_status == 'action_required'
    
    def reset_verification_status(self):
        """Reset verification status to pending when profile is updated"""
        if self.is_instructor and self.verification_status == 'action_required':
            self.verification_status = 'pending'
            self.admin_notes = ''  # Clear previous admin notes
            return True
        return False


# Signal to handle verification status reset
from django.db.models.signals import pre_save
from django.dispatch import receiver

@receiver(pre_save, sender=CustomUser)
def handle_verification_status_reset(sender, instance, **kwargs):
    """
    Automatically reset verification status to 'pending' when instructor 
    updates their bio or profile after 'action_required' status
    """
    if instance.pk:  # Only for existing users
        try:
            old_instance = CustomUser.objects.get(pk=instance.pk)
            
            # Check if this is an instructor with 'action_required' status
            if (instance.is_instructor and 
                old_instance.verification_status == 'action_required'):
                
                # Check if bio or profile_picture was updated
                bio_updated = old_instance.bio != instance.bio
                profile_updated = old_instance.profile_picture != instance.profile_picture
                
                if bio_updated or profile_updated:
                    instance.verification_status = 'pending'
                    instance.admin_notes = ''  # Clear previous admin feedback
                    
        except CustomUser.DoesNotExist:
            pass  # New user, no action needed


class AuditLog(models.Model):
    """Model to track user activities and system changes"""
    
    ACTION_TYPES = (
        ('login', 'User Login'),
        ('logout', 'User Logout'),
        ('register', 'User Registration'),
        ('created', 'Created'),
        ('updated', 'Updated'),
        ('deleted', 'Deleted'),
        ('verified', 'Verified'),
        ('rejected', 'Rejected'),
        ('enrolled', 'Enrolled'),
        ('completed', 'Completed'),
        ('published', 'Published'),
        ('unpublished', 'Unpublished'),
        ('flagged', 'Flagged'),
        ('hidden', 'Hidden'),
        ('resolved', 'Resolved'),
        ('resubmitted', 'Resubmitted'),
    )
    
    user = models.ForeignKey(
        CustomUser,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        help_text='User who performed the action'
    )
    action_type = models.CharField(
        max_length=20,
        choices=ACTION_TYPES,
        help_text='Type of action performed'
    )
    object_name = models.CharField(
        max_length=255,
        help_text='Name or description of the object affected'
    )
    object_type = models.CharField(
        max_length=50,
        blank=True,
        null=True,
        help_text='Type of object (Course, User, Lesson, etc.)'
    )
    object_id = models.PositiveIntegerField(
        blank=True,
        null=True,
        help_text='ID of the affected object'
    )
    details = models.TextField(
        blank=True,
        null=True,
        help_text='Additional details about the action'
    )
    ip_address = models.GenericIPAddressField(
        blank=True,
        null=True,
        help_text='IP address of the user'
    )
    user_agent = models.TextField(
        blank=True,
        null=True,
        help_text='User agent string'
    )
    timestamp = models.DateTimeField(
        auto_now_add=True,
        help_text='When the action occurred'
    )
    
    class Meta:
        ordering = ['-timestamp']
        verbose_name = _('Audit Log')
        verbose_name_plural = _('Audit Logs')
        indexes = [
            models.Index(fields=['user', 'timestamp']),
            models.Index(fields=['action_type', 'timestamp']),
            models.Index(fields=['object_type', 'timestamp']),
        ]
    
    def __str__(self):
        user_name = self.user.get_full_name() or self.user.username if self.user else 'System'
        return f"{user_name} {self.get_action_type_display()} {self.object_name}"
    
    @property
    def action_color_class(self):
        """Return CSS class for action type color coding"""
        color_map = {
            'login': 'success',
            'logout': 'secondary',
            'register': 'info',
            'created': 'success',
            'updated': 'warning',
            'deleted': 'danger',
            'verified': 'success',
            'rejected': 'danger',
            'enrolled': 'info',
            'completed': 'success',
            'published': 'success',
            'unpublished': 'warning',
            'flagged': 'warning',
            'hidden': 'danger',
            'resolved': 'success',
            'resubmitted': 'info',
        }
        return color_map.get(self.action_type, 'secondary')
    
    @property
    def action_icon(self):
        """Return Bootstrap icon for action type"""
        icon_map = {
            'login': 'box-arrow-in-right',
            'logout': 'box-arrow-right',
            'register': 'person-plus',
            'created': 'plus-circle',
            'updated': 'pencil-square',
            'deleted': 'trash',
            'verified': 'shield-check',
            'rejected': 'x-circle',
            'enrolled': 'book',
            'completed': 'check-circle',
            'published': 'eye',
            'unpublished': 'eye-slash',
            'flagged': 'flag',
            'hidden': 'eye-slash-fill',
            'resolved': 'check-circle-fill',
            'resubmitted': 'arrow-clockwise',
        }
        return icon_map.get(self.action_type, 'circle')


class PayoutRequest(models.Model):
    """Track payout requests from instructors"""
    
    STATUS_CHOICES = (
        ('pending', 'Pending Review'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('paid', 'Paid'),
    )
    
    instructor = models.ForeignKey(
        CustomUser,
        on_delete=models.CASCADE,
        related_name='payout_requests',
        limit_choices_to={'role': 'instructor'},
        help_text='Instructor requesting payout'
    )
    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        help_text='Payout amount requested'
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending',
        help_text='Payout request status'
    )
    bank_account_last_four = models.CharField(
        max_length=4,
        blank=True,
        null=True,
        help_text='Last 4 digits of bank account (for reference)'
    )
    notes = models.TextField(
        blank=True,
        null=True,
        help_text='Admin notes on the payout request'
    )
    requested_at = models.DateTimeField(
        auto_now_add=True,
        help_text='When the payout was requested'
    )
    reviewed_at = models.DateTimeField(
        blank=True,
        null=True,
        help_text='When the payout was reviewed'
    )
    reviewed_by = models.ForeignKey(
        CustomUser,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reviewed_payouts',
        limit_choices_to={'role': 'admin'},
        help_text='Admin who reviewed the payout'
    )
    paid_at = models.DateTimeField(
        blank=True,
        null=True,
        help_text='When the payout was processed'
    )
    
    class Meta:
        ordering = ['-requested_at']
        verbose_name = _('Payout Request')
        verbose_name_plural = _('Payout Requests')
        indexes = [
            models.Index(fields=['instructor', 'status']),
            models.Index(fields=['status', '-requested_at']),
        ]
    
    def __str__(self):
        return f"Payout - {self.instructor.get_full_name()} - ${self.amount} ({self.get_status_display()})"
    
    @property
    def is_pending(self):
        """Check if payout is pending review"""
        return self.status == 'pending'
    
    @property
    def is_approved(self):
        """Check if payout is approved"""
        return self.status == 'approved'
    
    @property
    def is_paid(self):
        """Check if payout has been paid"""
        return self.status == 'paid'


class InstructorNotification(models.Model):
    """In-app notifications for instructors"""
    
    NOTIFICATION_TYPES = (
        ('course_flagged', 'Course Flagged'),
        ('course_hidden', 'Course Hidden'),
        ('course_approved', 'Course Approved'),
        ('verification_approved', 'Verification Approved'),
        ('verification_rejected', 'Verification Rejected'),
        ('payout_approved', 'Payout Approved'),
        ('payout_rejected', 'Payout Rejected'),
        ('general', 'General Notification'),
    )
    
    instructor = models.ForeignKey(
        CustomUser,
        on_delete=models.CASCADE,
        related_name='notifications',
        limit_choices_to={'role': 'instructor'},
        help_text='Instructor receiving the notification'
    )
    notification_type = models.CharField(
        max_length=25,
        choices=NOTIFICATION_TYPES,
        help_text='Type of notification'
    )
    title = models.CharField(
        max_length=200,
        help_text='Notification title'
    )
    message = models.TextField(
        help_text='Notification message'
    )
    course = models.ForeignKey(
        'courses.Course',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        help_text='Related course (if applicable)'
    )
    admin_user = models.ForeignKey(
        CustomUser,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='sent_notifications',
        limit_choices_to={'role': 'admin'},
        help_text='Admin who triggered the notification'
    )
    is_read = models.BooleanField(
        default=False,
        help_text='Whether notification has been read'
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        help_text='When notification was created'
    )
    read_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text='When notification was read'
    )
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = _('Instructor Notification')
        verbose_name_plural = _('Instructor Notifications')
        indexes = [
            models.Index(fields=['instructor', 'is_read']),
            models.Index(fields=['notification_type', 'created_at']),
        ]
    
    def __str__(self):
        return f"{self.instructor.username} - {self.title}"
    
    def mark_as_read(self):
        """Mark notification as read"""
        if not self.is_read:
            self.is_read = True
            self.read_at = timezone.now()
            self.save(update_fields=['is_read', 'read_at'])
    
    @property
    def icon_class(self):
        """Return Bootstrap icon class for notification type"""
        icon_map = {
            'course_flagged': 'exclamation-triangle',
            'course_hidden': 'eye-slash',
            'course_approved': 'check-circle',
            'verification_approved': 'shield-check',
            'verification_rejected': 'shield-x',
            'general': 'info-circle',
        }
        return icon_map.get(self.notification_type, 'bell')
    
    @property
    def color_class(self):
        """Return Bootstrap color class for notification type"""
        color_map = {
            'course_flagged': 'warning',
            'course_hidden': 'danger',
            'course_approved': 'success',
            'verification_approved': 'success',
            'verification_rejected': 'danger',
            'general': 'info',
        }
        return color_map.get(self.notification_type, 'secondary')



class PlatformSettings(models.Model):
    """Global platform configuration settings"""
    
    site_name = models.CharField(
        max_length=100,
        default='EduFlow',
        help_text='Platform name'
    )
    support_email = models.EmailField(
        default='support@eduflow.com',
        help_text='Support contact email'
    )
    instructor_commission_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=70.00,
        help_text='Instructor commission percentage (0-100)'
    )
    minimum_payout_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=50.00,
        help_text='Minimum amount for payout request'
    )
    updated_at = models.DateTimeField(auto_now=True)
    updated_by = models.ForeignKey(
        CustomUser,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='settings_updates',
        help_text='Admin who last updated settings'
    )
    
    class Meta:
        verbose_name = _('Platform Settings')
        verbose_name_plural = _('Platform Settings')
    
    def __str__(self):
        return f"Platform Settings - {self.site_name}"
    
    @classmethod
    def get_settings(cls):
        """Get or create default settings"""
        settings, created = cls.objects.get_or_create(pk=1)
        return settings


class SalesTransaction(models.Model):
    """Track all course purchases for revenue tracking"""
    
    PAYMENT_METHOD_CHOICES = (
        ('credit_card', 'Credit Card'),
        ('debit_card', 'Debit Card'),
        ('paypal', 'PayPal'),
        ('stripe', 'Stripe'),
        ('bank_transfer', 'Bank Transfer'),
        ('other', 'Other'),
    )
    
    student = models.ForeignKey(
        CustomUser,
        on_delete=models.CASCADE,
        related_name='sales_transactions',
        limit_choices_to={'role': 'student'},
        help_text='Student who purchased'
    )
    course = models.ForeignKey(
        'courses.Course',
        on_delete=models.CASCADE,
        related_name='sales_transactions',
        help_text='Course purchased'
    )
    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        help_text='Purchase amount'
    )
    payment_method = models.CharField(
        max_length=20,
        choices=PAYMENT_METHOD_CHOICES,
        default='credit_card',
        help_text='Payment method used'
    )
    transaction_id = models.CharField(
        max_length=100,
        unique=True,
        help_text='Unique transaction identifier'
    )
    purchased_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-purchased_at']
        indexes = [
            models.Index(fields=['student', 'purchased_at']),
            models.Index(fields=['course', 'purchased_at']),
            models.Index(fields=['purchased_at']),
        ]
    
    def __str__(self):
        return f"{self.student.username} - {self.course.title} - ${self.amount}"


class SupportTicket(models.Model):
    """Support ticket system for user complaints and issues"""
    
    STATUS_CHOICES = (
        ('open', 'Open'),
        ('in_progress', 'In Progress'),
        ('resolved', 'Resolved'),
        ('closed', 'Closed'),
    )
    
    PRIORITY_CHOICES = (
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('urgent', 'Urgent'),
    )
    
    user = models.ForeignKey(
        CustomUser,
        on_delete=models.CASCADE,
        related_name='support_tickets',
        help_text='User who created ticket'
    )
    subject = models.CharField(
        max_length=200,
        help_text='Ticket subject'
    )
    description = models.TextField(
        help_text='Detailed description of issue'
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='open',
        help_text='Ticket status'
    )
    priority = models.CharField(
        max_length=20,
        choices=PRIORITY_CHOICES,
        default='medium',
        help_text='Ticket priority'
    )
    assigned_to = models.ForeignKey(
        CustomUser,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assigned_tickets',
        limit_choices_to={'role': 'admin'},
        help_text='Admin assigned to ticket'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    resolved_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text='When ticket was resolved'
    )
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', '-created_at']),
            models.Index(fields=['user', 'status']),
            models.Index(fields=['assigned_to', 'status']),
        ]
    
    def __str__(self):
        return f"Ticket #{self.id} - {self.subject}"


class TicketReply(models.Model):
    """Replies to support tickets"""
    
    ticket = models.ForeignKey(
        SupportTicket,
        on_delete=models.CASCADE,
        related_name='replies',
        help_text='Associated ticket'
    )
    author = models.ForeignKey(
        CustomUser,
        on_delete=models.CASCADE,
        related_name='ticket_replies',
        help_text='Reply author'
    )
    message = models.TextField(
        help_text='Reply message'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['created_at']
        indexes = [
            models.Index(fields=['ticket', 'created_at']),
        ]
    
    def __str__(self):
        return f"Reply to Ticket #{self.ticket.id}"


class Announcement(models.Model):
    """Global announcements sent to all users"""
    
    AUDIENCE_CHOICES = (
        ('all', 'All Users'),
        ('students', 'Students Only'),
        ('instructors', 'Instructors Only'),
        ('admins', 'Admins Only'),
    )
    
    title = models.CharField(
        max_length=200,
        help_text='Announcement title'
    )
    message = models.TextField(
        help_text='Announcement message'
    )
    audience = models.CharField(
        max_length=20,
        choices=AUDIENCE_CHOICES,
        default='all',
        help_text='Target audience'
    )
    created_by = models.ForeignKey(
        CustomUser,
        on_delete=models.CASCADE,
        related_name='announcements_created',
        limit_choices_to={'role': 'admin'},
        help_text='Admin who created announcement'
    )
    is_active = models.BooleanField(
        default=True,
        help_text='Whether announcement is active'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['is_active', '-created_at']),
        ]
    
    def __str__(self):
        return self.title
