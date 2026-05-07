# Generated migration for Course Approval System

from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('courses', '0013_add_max_attempts_to_quiz'),
    ]

    operations = [
        # Update status field choices
        migrations.AlterField(
            model_name='course',
            name='status',
            field=models.CharField(
                choices=[
                    ('draft', 'Draft'),
                    ('pending', 'Pending Approval'),
                    ('published', 'Published'),
                    ('rejected', 'Rejected'),
                    ('archived', 'Archived')
                ],
                default='draft',
                help_text='Course publication status',
                max_length=20
            ),
        ),
        # Add rejection_reason field
        migrations.AddField(
            model_name='course',
            name='rejection_reason',
            field=models.TextField(
                blank=True,
                help_text='Reason for rejection (visible to instructor)',
                null=True
            ),
        ),
        # Add reviewed_by field
        migrations.AddField(
            model_name='course',
            name='reviewed_by',
            field=models.ForeignKey(
                blank=True,
                help_text='Admin who reviewed this course',
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name='reviewed_courses',
                to=settings.AUTH_USER_MODEL
            ),
        ),
        # Add reviewed_at field
        migrations.AddField(
            model_name='course',
            name='reviewed_at',
            field=models.DateTimeField(
                blank=True,
                help_text='When the course was last reviewed',
                null=True
            ),
        ),
    ]
