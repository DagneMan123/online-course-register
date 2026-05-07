# Generated manually for moderation features

from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('courses', '0001_initial'),
    ]

    operations = [
        # Update Course status choices to include 'hidden'
        migrations.AlterField(
            model_name='course',
            name='status',
            field=models.CharField(
                choices=[
                    ('draft', 'Draft'), 
                    ('published', 'Published'), 
                    ('archived', 'Archived'), 
                    ('hidden', 'Hidden (Moderated)')
                ],
                default='draft',
                help_text='Course publication status',
                max_length=20
            ),
        ),
        
        # Create ModerationFlag model
        migrations.CreateModel(
            name='ModerationFlag',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('reason', models.CharField(choices=[('low_quality', 'Low Quality Content'), ('inappropriate', 'Inappropriate Content'), ('spam', 'Spam or Misleading'), ('copyright', 'Copyright Violation'), ('offensive', 'Offensive Language'), ('other', 'Other')], help_text='Reason for flagging', max_length=20)),
                ('action_type', models.CharField(choices=[('flagged', 'Flagged for Review'), ('hidden', 'Hidden from Students'), ('resolved', 'Issue Resolved'), ('dismissed', 'Flag Dismissed')], default='flagged', help_text='Type of moderation action taken', max_length=20)),
                ('notes', models.TextField(blank=True, help_text='Additional notes from moderator', null=True)),
                ('is_resolved', models.BooleanField(default=False, help_text='Whether the issue has been resolved')),
                ('created_at', models.DateTimeField(auto_now_add=True, help_text='When the flag was created')),
                ('resolved_at', models.DateTimeField(blank=True, help_text='When the issue was resolved', null=True)),
                ('course', models.ForeignKey(help_text='Course being moderated', on_delete=django.db.models.deletion.CASCADE, related_name='moderation_flags', to='courses.course')),
                ('moderator', models.ForeignKey(blank=True, help_text='Admin who performed the moderation action', null=True, on_delete=django.db.models.deletion.SET_NULL, to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'verbose_name': 'Moderation Flag',
                'verbose_name_plural': 'Moderation Flags',
                'ordering': ['-created_at'],
            },
        ),
        
        # Add indexes for ModerationFlag
        migrations.AddIndex(
            model_name='moderationflag',
            index=models.Index(fields=['course', 'is_resolved'], name='courses_mo_course__8f2a1e_idx'),
        ),
        migrations.AddIndex(
            model_name='moderationflag',
            index=models.Index(fields=['moderator', 'created_at'], name='courses_mo_moderat_4b7c9d_idx'),
        ),
        migrations.AddIndex(
            model_name='moderationflag',
            index=models.Index(fields=['action_type', 'created_at'], name='courses_mo_action__e5f8a2_idx'),
        ),
    ]