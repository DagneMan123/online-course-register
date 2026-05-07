# Generated manually for verification workflow

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='customuser',
            name='verification_status',
            field=models.CharField(
                choices=[
                    ('pending', 'Pending'),
                    ('verified', 'Verified'),
                    ('action_required', 'Action Required')
                ],
                default='pending',
                help_text='Professional verification status for instructors',
                max_length=20
            ),
        ),
        migrations.AddField(
            model_name='customuser',
            name='admin_notes',
            field=models.TextField(
                blank=True,
                help_text='Admin notes for verification feedback',
                null=True
            ),
        ),
    ]