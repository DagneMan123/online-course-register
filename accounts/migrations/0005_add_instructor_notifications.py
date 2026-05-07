# Generated manually for instructor notification system

from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion
import django.utils.timezone


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0004_rename_accounts_au_user_id_b8e5a7_idx_accounts_au_user_id_d4cccd_idx_and_more'),
        ('courses', '0001_initial'),
    ]

    operations = [
        # Update AuditLog ACTION_TYPES to include new moderation actions
        migrations.AlterField(
            model_name='auditlog',
            name='action_type',
            field=models.CharField(
                choices=[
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
                ],
                help_text='Type of action performed',
                max_length=20
            ),
        ),
        
        # Create InstructorNotification model
        migrations.CreateModel(
            name='InstructorNotification',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('notification_type', models.CharField(
                    choices=[
                        ('course_flagged', 'Course Flagged'),
                        ('course_hidden', 'Course Hidden'),
                        ('course_approved', 'Course Approved'),
                        ('verification_approved', 'Verification Approved'),
                        ('verification_rejected', 'Verification Rejected'),
                        ('general', 'General Notification'),
                    ],
                    help_text='Type of notification',
                    max_length=25
                )),
                ('title', models.CharField(help_text='Notification title', max_length=200)),
                ('message', models.TextField(help_text='Notification message')),
                ('is_read', models.BooleanField(default=False, help_text='Whether notification has been read')),
                ('created_at', models.DateTimeField(auto_now_add=True, help_text='When notification was created')),
                ('read_at', models.DateTimeField(blank=True, help_text='When notification was read', null=True)),
                ('admin_user', models.ForeignKey(
                    blank=True,
                    help_text='Admin who triggered the notification',
                    limit_choices_to={'role': 'admin'},
                    null=True,
                    on_delete=django.db.models.deletion.SET_NULL,
                    related_name='sent_notifications',
                    to=settings.AUTH_USER_MODEL
                )),
                ('course', models.ForeignKey(
                    blank=True,
                    help_text='Related course (if applicable)',
                    null=True,
                    on_delete=django.db.models.deletion.CASCADE,
                    to='courses.course'
                )),
                ('instructor', models.ForeignKey(
                    help_text='Instructor receiving the notification',
                    limit_choices_to={'role': 'instructor'},
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='notifications',
                    to=settings.AUTH_USER_MODEL
                )),
            ],
            options={
                'verbose_name': 'Instructor Notification',
                'verbose_name_plural': 'Instructor Notifications',
                'ordering': ['-created_at'],
            },
        ),
        
        # Add indexes for InstructorNotification
        migrations.AddIndex(
            model_name='instructornotification',
            index=models.Index(fields=['instructor', 'is_read'], name='accounts_ins_instruc_a8b2c3_idx'),
        ),
        migrations.AddIndex(
            model_name='instructornotification',
            index=models.Index(fields=['notification_type', 'created_at'], name='accounts_ins_notific_d4e5f6_idx'),
        ),
    ]