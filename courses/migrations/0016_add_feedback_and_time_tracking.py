# Generated migration for adding teacher feedback and time tracking

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('courses', '0015_add_video_file_to_lesson'),
    ]

    operations = [
        migrations.AddField(
            model_name='quizattempt',
            name='teacher_feedback',
            field=models.TextField(blank=True, help_text='Instructor feedback on this quiz attempt', null=True),
        ),
        migrations.AddField(
            model_name='studentanswer',
            name='time_spent',
            field=models.PositiveIntegerField(default=0, help_text='Time spent on this question in seconds'),
        ),
    ]
