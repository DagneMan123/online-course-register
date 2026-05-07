# Generated migration for adding video_file field to Lesson model

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('courses', '0014_course_approval_system'),
    ]

    operations = [
        migrations.AddField(
            model_name='lesson',
            name='video_file',
            field=models.FileField(blank=True, help_text='Direct video file upload (MP4, WebM, OGG)', null=True, upload_to='videos/'),
        ),
    ]
