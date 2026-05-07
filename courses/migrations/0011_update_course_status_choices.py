# Generated manually for course status updates

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('courses', '0010_rename_courses_mo_course__8f2a1e_idx_courses_mod_course__4be369_idx_and_more'),
    ]

    operations = [
        # Update Course STATUS_CHOICES to include new statuses
        migrations.AlterField(
            model_name='course',
            name='status',
            field=models.CharField(
                choices=[
                    ('draft', 'Draft'),
                    ('pending_review', 'Pending Review'),
                    ('published', 'Published'),
                    ('flagged', 'Flagged for Review'),
                    ('hidden', 'Hidden (Moderated)'),
                    ('archived', 'Archived'),
                ],
                default='draft',
                help_text='Course publication status',
                max_length=20
            ),
        ),
    ]