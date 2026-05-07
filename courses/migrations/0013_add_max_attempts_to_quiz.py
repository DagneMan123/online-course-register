# Generated manually for adding max_attempts field to Quiz model

from django.db import migrations, models
import django.core.validators


class Migration(migrations.Migration):

    dependencies = [
        ('courses', '0012_quiz_course_quiz_lessons_quiz_quiz_type_and_more'),
    ]

    operations = [
        migrations.AddField(
            model_name='quiz',
            name='max_attempts',
            field=models.PositiveIntegerField(
                default=3,
                help_text='Maximum number of attempts allowed per student',
                validators=[
                    django.core.validators.MinValueValidator(1),
                    django.core.validators.MaxValueValidator(10)
                ]
            ),
        ),
    ]