# Generated migration for PayoutRequest model

from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0006_rename_accounts_ins_instruc_a8b2c3_idx_accounts_in_instruc_80bfa1_idx_and_more'),
    ]

    operations = [
        migrations.CreateModel(
            name='PayoutRequest',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('amount', models.DecimalField(decimal_places=2, help_text='Payout amount requested', max_digits=10)),
                ('status', models.CharField(choices=[('pending', 'Pending Review'), ('approved', 'Approved'), ('rejected', 'Rejected'), ('paid', 'Paid')], default='pending', help_text='Payout request status', max_length=20)),
                ('bank_account_last_four', models.CharField(blank=True, help_text='Last 4 digits of bank account (for reference)', max_length=4, null=True)),
                ('notes', models.TextField(blank=True, help_text='Admin notes on the payout request', null=True)),
                ('requested_at', models.DateTimeField(auto_now_add=True, help_text='When the payout was requested')),
                ('reviewed_at', models.DateTimeField(blank=True, help_text='When the payout was reviewed', null=True)),
                ('paid_at', models.DateTimeField(blank=True, help_text='When the payout was processed', null=True)),
                ('instructor', models.ForeignKey(help_text='Instructor requesting payout', on_delete=django.db.models.deletion.CASCADE, related_name='payout_requests', to=settings.AUTH_USER_MODEL)),
                ('reviewed_by', models.ForeignKey(blank=True, help_text='Admin who reviewed the payout', null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='reviewed_payouts', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'verbose_name': 'Payout Request',
                'verbose_name_plural': 'Payout Requests',
                'ordering': ['-requested_at'],
            },
        ),
        migrations.AddIndex(
            model_name='payoutrequest',
            index=models.Index(fields=['instructor', 'status'], name='accounts_pa_instruc_idx'),
        ),
        migrations.AddIndex(
            model_name='payoutrequest',
            index=models.Index(fields=['status', '-requested_at'], name='accounts_pa_status_idx'),
        ),
    ]
